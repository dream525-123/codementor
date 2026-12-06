"""跨提交查重:规范化指纹 + Jaccard 相似度 + difflib 雷同片段定位。

这是"平台"相对单聊大模型的核心能力:库里存着全部提交,才能做两两对比。
"""
from __future__ import annotations

import difflib
import re

MIN_SIMILARITY = 0.30  # 低于 30% 视为无关
TOP_K = 5


def _normalize(code: str) -> str:
    """去注释、压缩空白、转小写 —— 抹掉改变量名/加注释这类廉价伪装。"""
    out = []
    for line in code.splitlines():
        line = re.sub(r"#.*$", "", line)
        line = re.sub(r"//.*$", "", line)
        line = re.sub(r"/\*.*?\*/", "", line)
        line = "".join(line.split()).lower()
        if line:
            out.append(line)
    return "\n".join(out)


def _shingles(code: str, k: int = 8) -> set[str]:
    text = _normalize(code).replace("\n", "")
    if not text:
        return set()
    if len(text) <= k:
        return {text}
    return {text[i: i + k] for i in range(len(text) - k + 1)}


def matched_blocks(code_a: str, code_b: str, min_lines: int = 3, cap: int = 4) -> list[dict]:
    """用 difflib 定位两份代码中连续雷同的片段(用于高亮展示)。"""
    la, lb = code_a.splitlines(), code_b.splitlines()
    sm = difflib.SequenceMatcher(None, [l.strip() for l in la], [l.strip() for l in lb])
    blocks = []
    for blk in sm.get_matching_blocks():
        if blk.size >= min_lines:
            blocks.append({
                "left": [blk.a + 1, blk.a + blk.size],
                "right": [blk.b + 1, blk.b + blk.size],
                "text": "\n".join(la[blk.a: blk.a + blk.size])[:600],
            })
    return blocks[:cap]


def jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def similarity_score(code_a: str, code_b: str) -> float:
    return jaccard(_shingles(code_a), _shingles(code_b))


def match_key_of(assignment_id: int | None, title: str | None) -> str | None:
    """查重范围键:有作业按作业,无作业按标题,都没有则不限定。"""
    if assignment_id:
        return f"a:{assignment_id}"
    if title:
        return f"t:{title}"
    return None


def find_similar(target_id: int, code: str, candidates: list[dict],
                 student: str | None = None,
                 match_key: str | None = None) -> list[dict]:
    """查找雷同作业。

    - 同一学生的历史提交不算抄袭(走成长档案),自动排除
    - 指定 match_key 时只在同作业/同标题范围内比对,避免跨作业误报
    """
    own = _shingles(code)
    hits = []
    for c in candidates:
        if c["id"] == target_id:
            continue
        if match_key:
            c_key = match_key_of(c.get("assignment_id"), c.get("title"))
            if c_key != match_key:
                continue
        if student and c.get("student") and c["student"] == student:
            continue
        sim = jaccard(own, _shingles(c["code"]))
        if sim >= MIN_SIMILARITY:
            hits.append({
                "id": c["id"], "title": c.get("title"), "student": c.get("student"),
                "similarity": round(sim * 100),
            })
    hits.sort(key=lambda x: -x["similarity"])
    hits = hits[:TOP_K]
    for item in hits:
        src = next(x for x in candidates if x["id"] == item["id"])
        item["blocks"] = matched_blocks(code, src["code"])
    return hits
