"""班级看板统计:分数分布、维度均分、高频问题、学生汇总。

这是单聊大模型做不到的"数据聚合"层 —— 只有平台把全班提交存下来才可能算出来。
统计范围透明化:返回 counted/total_in_db,超限截断时前端明确提示。
"""
from __future__ import annotations

from collections import Counter, defaultdict

from . import db
from .metrics import FLAG_LABELS
from .prompts import DIMENSIONS

TYPE_LABELS = {
    "bug": "缺陷",
    "security": "安全",
    "style": "风格",
    "performance": "性能",
    "maintainability": "可维护性",
}

STATS_LIMIT = 500


def class_stats(assignment_id: int | None = None) -> dict:
    rows = db.fetch_all_full(assignment_id=assignment_id, limit=STATS_LIMIT)
    total = len(rows)
    total_in_db = db.count_reviews(assignment_id=assignment_id)

    overall_values = [r["overall"] for r in rows]
    avg_overall = round(sum(overall_values) / total) if total else 0

    # 分数分布
    buckets = [("90-100", 90, 101), ("80-89", 80, 90), ("70-79", 70, 80),
               ("60-69", 60, 70), ("0-59", 0, 60)]
    distribution = [{"label": lb, "count": sum(1 for v in overall_values if lo <= v < hi)}
                    for lb, lo, hi in buckets]

    # 维度均分
    dim_names = {k: n for k, n, _ in DIMENSIONS}
    dim_scores: dict[str, list[int]] = defaultdict(list)
    for r in rows:
        for d in r["result"].get("dimensions", []):
            dim_scores[d["key"]].append(d["score"])
    dim_averages = [{"key": k, "name": dim_names.get(k, k),
                     "score": round(sum(dim_scores[k]) / len(dim_scores[k]))
                     if dim_scores.get(k) else 0}
                    for k, n, _ in DIMENSIONS]

    # 高频静态问题(按提交数)
    flag_counter: Counter = Counter()
    for r in rows:
        keys = {f["key"] for f in (r["metrics"].get("flags") or [])}
        flag_counter.update(keys)
    top_flags = [{"label": FLAG_LABELS.get(k, k), "count": n,
                  "pct": round(n * 100 / total) if total else 0}
                 for k, n in flag_counter.most_common(6)]

    # 评审问题类型分布
    type_counter: Counter = Counter()
    for r in rows:
        type_counter.update(i.get("type", "style")
                            for i in r["result"].get("issues", []))
    issue_types = [{"type": k, "label": TYPE_LABELS.get(k, k), "count": n}
                   for k, n in type_counter.most_common()]

    # 按学生汇总
    by_student: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        by_student[r["student"] or "未署名"].append(r)
    students = []
    for name, rs in by_student.items():
        scores = [r["overall"] for r in rs]
        students.append({
            "student": name,
            "submissions": len(rs),
            "avg": round(sum(scores) / len(scores)),
            "best": max(scores),
            "last": rs[0],  # fetch_all_full 按 id 倒序,首个即最新
        })
    students.sort(key=lambda s: -s["avg"])

    return {
        "assignment_id": assignment_id,
        "total": total,
        "counted": total,
        "total_in_db": total_in_db,
        "truncated": total < total_in_db,
        "students_count": len(by_student),
        "avg_overall": avg_overall,
        "distribution": distribution,
        "dim_averages": dim_averages,
        "top_flags": top_flags,
        "issue_types": issue_types,
        "students": students[:30],
    }
