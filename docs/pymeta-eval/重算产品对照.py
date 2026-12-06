"""用修复后的维度解析逻辑,离线重算产品链路对照实验(原始模型输出都在 ai_calls 台账里,无需重跑模型)。

1. 对每份实验评审(锚定+无执行证据):从 ai_calls.response_text 重新解析维度分
2. 修正 reviews 表的 result_json / overall / verdict(保持 summary/issues/conflicts/integrity 不变)
3. 重建对照分析:分组均值、阈值扫描(依据分布分离点)、两组检出率
输出:结果-产品链路对照-v2.json
"""
import json
import os
import sqlite3
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BACKEND = r"D:\zcode-workspaces\码鉴\backend"
sys.path.insert(0, BACKEND)

from app.llm import extract_json  # noqa: E402
from app.review import _normalize  # noqa: E402
from app.prompts import DIMENSIONS  # noqa: E402

res = json.load(open(os.path.join(HERE, "结果-产品链路对照.json"), encoding="utf-8"))
details = res["details"]

conn = sqlite3.connect(BACKEND + r"\majian.db")
conn.row_factory = sqlite3.Row

fixed = []
parse_fail = 0
for d in details:
    for key, rid_key in [("anchored", "review_id_anchored"), ("blind", "review_id_blind")]:
        rid = d[rid_key]
        row = conn.execute(
            "SELECT r.result_json, r.metrics_json, c.response_text, c.mode"
            " FROM reviews r LEFT JOIN ai_calls c ON c.review_id = r.id AND c.kind = 'review'"
            " WHERE r.id = ?", (rid,)).fetchone()
        if row is None or not row["response_text"]:
            parse_fail += 1
            continue
        try:
            parsed = extract_json(row["response_text"])
        except Exception:
            parse_fail += 1
            continue
        metrics = json.loads(row["metrics_json"]) if row["metrics_json"] else {}
        result = _normalize(parsed, metrics).model_dump()
        # 保留首轮规范化已正确解析的其余字段
        old = json.loads(row["result_json"])
        result["summary"] = old.get("summary", result["summary"])
        result["issues"] = old.get("issues", result["issues"])
        result["conflicts"] = old.get("conflicts", [])
        result["integrity"] = old.get("integrity", [])
        verdict = result["verdict"] if result["verdict"] in {"优秀", "良好", "合格", "需改进"} else result["verdict"]
        conn.execute("UPDATE reviews SET result_json=?, overall=?, verdict=? WHERE id=?",
                     (json.dumps(result, ensure_ascii=False), result["overall"], verdict, rid))
        d[f"correctness_{key}"] = next(dd["score"] for dd in result["dimensions"] if dd["key"] == "correctness")
        d["overall_" + key] = result["overall"]
        fixed.append(d)
conn.commit()

print(f"重算完成: {len(fixed)} 份(解析失败 {parse_fail})")

# ---- 分析 ----
def group_of(d):
    return d["group"]

def stats_for(suffix):
    out = {}
    for g in ["语法错误", "运行时错误", "逻辑错误", "无错误"]:
        vals = [d[f"correctness_{suffix}"] for d in fixed if d["group"] == g]
        out[g] = round(statistics.mean(vals), 1) if vals else None
    return out

a_means = stats_for("anchored")
b_means = stats_for("blind")
print("\n锚定组分组均值:", a_means)
print("无执行证据组均值:", b_means)

a_noerr = [d["correctness_anchored"] for d in fixed if d["group"] == "无错误"]
a_logic = [d["correctness_anchored"] for d in fixed if d["group"] == "逻辑错误"]
threshold = round((statistics.mean(a_noerr) + statistics.mean(a_logic)) / 2)
n = len(fixed)
samples = {}
for d in fixed:
    samples[d["row"]] = d
uniq_set = list(samples.values())
print(f"分离点阈值: {threshold}")

print("\n阈值敏感性扫描:")
best = None
for t in range(50, 96, 5):
    a_ok = sum(1 for d in fixed if (d["correctness_anchored"] < t) == (d["group"] != "无错误"))
    b_ok = sum(1 for d in fixed if (d["correctness_blind"] < t) == (d["group"] != "无错误"))
    gap = (a_ok - b_ok) / n
    print(f"  阈值 {t}: 锚定 {a_ok}/{n} = {a_ok/n:.1%} | 无执行证据 {b_ok}/{n} = {b_ok/n:.1%} | 差值 {gap:+.1%}")
    if best is None or gap > best[1]:
        best = (t, gap, a_ok, b_ok)

a_ok = sum(1 for d in fixed if (d["correctness_anchored"] < threshold) == (d["group"] != "无错误"))
b_ok = sum(1 for d in fixed if (d["correctness_blind"] < threshold) == (d["group"] != "无错误"))
print(f"\n===== 推荐口径(阈值 {threshold} = 分布分离点) =====")
print(f"证据锚定组检出率: {a_ok}/{n} = {a_ok/n:.1%}")
print(f"无执行证据组检出率: {b_ok}/{n} = {b_ok/n:.1%}")
print(f"差值: {(a_ok - b_ok)/n:+.1%} 个百分点")

# 分组均值(重算后)
out = {
    "pipeline": "真实 /api/review(产品链路,deepseek-flash 主评;维度解析修复后重算)",
    "n": n, "threshold": threshold,
    "group_means": {"anchored": a_means, "blind": b_means},
    "detection": {"anchored": {"ok": a_ok, "n": n, "rate": round(a_ok / n, 4)},
                  "blind": {"ok": b_ok, "n": n, "rate": round(b_ok / n, 4)}},
    "threshold_sweep": True,
    "details": [{**d, "correctness_anchored": d.get("correctness_anchored"),
                 "correctness_blind": d.get("correctness_blind")} for d in fixed],
}
with open(os.path.join(HERE, "结果-产品链路对照-v2.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
print("已写入: 结果-产品链路对照-v2.json")
