"""SQLite 存储:评审/作业落库与查询(含班级统计与查重候选读取)。"""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime

from .config import settings

_SCHEMA = """
CREATE TABLE IF NOT EXISTS reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    title TEXT,
    filename TEXT,
    student TEXT,
    language TEXT NOT NULL,
    language_display TEXT NOT NULL,
    code TEXT NOT NULL,
    overall INTEGER NOT NULL,
    verdict TEXT,
    summary TEXT,
    result_json TEXT NOT NULL,
    metrics_json TEXT,
    tests_json TEXT,
    test_result_json TEXT,
    model TEXT,
    mode TEXT,
    tokens INTEGER DEFAULT 0,
    elapsed_ms INTEGER DEFAULT 0,
    assignment_id INTEGER,
    blind INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS assignments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    title TEXT NOT NULL,
    note TEXT,
    tests_json TEXT NOT NULL DEFAULT '[]'
);
CREATE TABLE IF NOT EXISTS human_scores (
    review_id INTEGER PRIMARY KEY,
    human_score INTEGER NOT NULL,
    grader TEXT,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS eval_pairs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    review_id INTEGER UNIQUE,
    blind_review_id INTEGER,
    blind_overall INTEGER,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    name TEXT,
    role TEXT,
    q1_useful TEXT,
    q2_confusing TEXT,
    q3_quote TEXT
);
CREATE TABLE IF NOT EXISTS ai_calls (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    kind TEXT NOT NULL,
    model TEXT NOT NULL,
    mode TEXT NOT NULL,
    review_id INTEGER,
    prompt_chars INTEGER DEFAULT 0,
    response_chars INTEGER DEFAULT 0,
    tokens INTEGER DEFAULT 0,
    elapsed_ms INTEGER DEFAULT 0,
    prompt_text TEXT,
    response_text TEXT
);
"""

# 旧库平滑迁移:补列
_MIGRATIONS = [
    ("student", "TEXT"),
    ("tests_json", "TEXT"),
    ("test_result_json", "TEXT"),
    ("assignment_id", "INTEGER"),
    ("blind", "INTEGER DEFAULT 0"),
]


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(settings.db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db() -> None:
    with get_conn() as conn:
        conn.executescript(_SCHEMA)
        cols = {r[1] for r in conn.execute("PRAGMA table_info(reviews)").fetchall()}
        for col, ddl in _MIGRATIONS:
            if col not in cols:
                conn.execute(f"ALTER TABLE reviews ADD COLUMN {col} {ddl}")


# ---------------- 评审记录 ----------------

def save_review(*, title: str | None, filename: str | None, student: str | None,
                assignment_id: int | None, language: str, language_display: str,
                code: str, result: dict, metrics: dict, tests: list[dict] | None,
                test_result: dict | None, model: str, mode: str, tokens: int,
                elapsed_ms: int, blind: bool = False) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO reviews (created_at, title, filename, student, assignment_id,"
            " language, language_display, code, overall, verdict, summary, result_json,"
            " metrics_json, tests_json, test_result_json, model, mode, tokens,"
            " elapsed_ms, blind) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                datetime.now().isoformat(timespec="seconds"), title, filename, student,
                assignment_id, language, language_display, code, result["overall"],
                result.get("verdict", ""), result.get("summary", ""),
                json.dumps(result, ensure_ascii=False),
                json.dumps(metrics, ensure_ascii=False),
                json.dumps(tests or [], ensure_ascii=False),
                json.dumps(test_result, ensure_ascii=False) if test_result else None,
                model, mode, tokens, elapsed_ms, 1 if blind else 0,
            ),
        )
        return int(cur.lastrowid)


def _row_to_summary(row: sqlite3.Row) -> dict:
    result = json.loads(row["result_json"])
    return {
        "id": row["id"], "created_at": row["created_at"], "title": row["title"],
        "filename": row["filename"], "student": row["student"],
        "assignment_id": row["assignment_id"],
        "blind": bool(row["blind"]) if "blind" in row.keys() else False,
        "language": row["language"], "language_display": row["language_display"],
        "overall": row["overall"], "verdict": row["verdict"],
        "summary": row["summary"], "issue_count": len(result.get("issues", [])),
        "model": row["model"], "mode": row["mode"], "elapsed_ms": row["elapsed_ms"],
    }


def list_reviews(limit: int = 100) -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM reviews ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    return [_row_to_summary(r) for r in rows]


def get_review(rid: int) -> dict | None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM reviews WHERE id = ?", (rid,)).fetchone()
    if row is None:
        return None
    record = _row_to_summary(row)
    record["result"] = json.loads(row["result_json"])
    record["code"] = row["code"]
    record["metrics"] = json.loads(row["metrics_json"]) if row["metrics_json"] else {}
    record["tests"] = json.loads(row["tests_json"]) if row["tests_json"] else []
    record["test_result"] = json.loads(row["test_result_json"]) if row["test_result_json"] else None
    return record


def delete_review(rid: int) -> bool:
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM reviews WHERE id = ?", (rid,))
        return cur.rowcount > 0


def count_reviews(assignment_id: int | None = None) -> int:
    with get_conn() as conn:
        if assignment_id is None:
            return int(conn.execute("SELECT COUNT(*) FROM reviews").fetchone()[0])
        return int(conn.execute(
            "SELECT COUNT(*) FROM reviews WHERE assignment_id = ?",
            (assignment_id,)).fetchone()[0])


def fetch_code_candidates(limit: int = 1000) -> list[dict]:
    """查重候选:id/title/student/assignment_id/code(不含盲评对照记录)。"""
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, title, student, assignment_id, code FROM reviews"
            " WHERE blind = 0 ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]


def fetch_all_full(assignment_id: int | None = None, limit: int = 500) -> list[dict]:
    """班级统计用(排除盲评对照记录)。"""
    with get_conn() as conn:
        if assignment_id is None:
            rows = conn.execute(
                "SELECT * FROM reviews WHERE blind = 0 ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM reviews WHERE assignment_id = ? AND blind = 0"
                " ORDER BY id DESC LIMIT ?",
                (assignment_id, limit),
            ).fetchall()
    out = []
    for r in rows:
        rec = _row_to_summary(r)
        rec["result"] = json.loads(r["result_json"])
        rec["metrics"] = json.loads(r["metrics_json"]) if r["metrics_json"] else {}
        out.append(rec)
    return out


def fetch_growth_siblings(rid: int, student: str | None, title: str | None,
                          assignment_id: int | None = None,
                          limit: int = 5) -> list[dict]:
    """同一学生同一作业的历史提交(早于当前,新的在前;排除盲评对照)。

    优先按 assignment_id 匹配;无作业关联时回退到标题匹配。
    返回确定性对比所需的 flags / 失败用例,不依赖模型自由文本。
    """
    if not student or (not assignment_id and not title):
        return []
    with get_conn() as conn:
        if assignment_id:
            rows = conn.execute(
                "SELECT * FROM reviews WHERE student = ? AND assignment_id = ? AND id < ?"
                " AND blind = 0 ORDER BY id DESC LIMIT ?",
                (student, assignment_id, rid, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM reviews WHERE student = ? AND title = ? AND id < ?"
                " AND blind = 0 ORDER BY id DESC LIMIT ?",
                (student, title, rid, limit),
            ).fetchall()
    out = []
    for r in rows:
        metrics = json.loads(r["metrics_json"]) if r["metrics_json"] else {}
        tr = json.loads(r["test_result_json"]) if r["test_result_json"] else None
        out.append({
            "id": r["id"], "created_at": r["created_at"], "overall": r["overall"],
            "verdict": r["verdict"],
            "flags": [{"key": f["key"], "line": f["line"]}
                      for f in (metrics.get("flags") or [])],
            "failed_tests": ([c["index"] for c in tr.get("cases", []) if not c["passed"]]
                             if tr and tr.get("ran") else []),
        })
    return out


# ---------------- 作业库 ----------------

def save_assignment(title: str, note: str | None, tests: list[dict]) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO assignments (created_at, title, note, tests_json)"
            " VALUES (?,?,?,?)",
            (datetime.now().isoformat(timespec="seconds"), title, note,
             json.dumps(tests, ensure_ascii=False)),
        )
        return int(cur.lastrowid)


def list_assignments() -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT a.*, (SELECT COUNT(*) FROM reviews r WHERE r.assignment_id = a.id)"
            " AS submissions FROM assignments a ORDER BY a.id DESC"
        ).fetchall()
    out = []
    for r in rows:
        item = dict(r)
        item["tests"] = json.loads(r["tests_json"]) if r["tests_json"] else []
        item["test_count"] = len(item["tests"])
        del item["tests_json"]
        out.append(item)
    return out


def get_assignment(aid: int) -> dict | None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM assignments WHERE id = ?", (aid,)).fetchone()
    if row is None:
        return None
    item = dict(row)
    item["tests"] = json.loads(row["tests_json"]) if row["tests_json"] else []
    del item["tests_json"]
    return item


def delete_assignment(aid: int) -> bool:
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM assignments WHERE id = ?", (aid,))
        if cur.rowcount:
            # 关联提交解除关联,避免悬挂引用
            conn.execute("UPDATE reviews SET assignment_id = NULL WHERE assignment_id = ?",
                         (aid,))
            return True
        return False


# ---------------- 评测证据(人工对照 / 盲评对照实验) ----------------

def save_human_score(rid: int, score: int, grader: str | None) -> None:
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO human_scores (review_id, human_score, grader, created_at)"
            " VALUES (?,?,?,?) ON CONFLICT(review_id) DO UPDATE SET"
            " human_score = excluded.human_score, grader = excluded.grader,"
            " created_at = excluded.created_at",
            (rid, score, grader, datetime.now().isoformat(timespec="seconds")),
        )


def list_human_scores() -> list[dict]:
    """人工分 + 对应平台分(盲评记录不参与主一致性,单独走对照实验)。"""
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT h.review_id, h.human_score, h.grader, h.created_at,"
            " r.overall AS platform_overall, r.blind, r.student, r.title"
            " FROM human_scores h JOIN reviews r ON r.id = h.review_id"
            " ORDER BY h.review_id"
        ).fetchall()
    return [dict(r) for r in rows]


def save_eval_pair(review_id: int, blind_review_id: int, blind_overall: int) -> None:
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO eval_pairs (review_id, blind_review_id, blind_overall, created_at)"
            " VALUES (?,?,?,?) ON CONFLICT(review_id) DO UPDATE SET"
            " blind_review_id = excluded.blind_review_id,"
            " blind_overall = excluded.blind_overall, created_at = excluded.created_at",
            (review_id, blind_review_id, blind_overall,
             datetime.now().isoformat(timespec="seconds")),
        )


def list_eval_pairs() -> list[dict]:
    """已配对的 AB 对照:review_id(证据锚定) + blind_overall(无执行证据) + 人工分。"""
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT p.review_id, p.blind_review_id, p.blind_overall,"
            " r.overall AS anchored_overall, h.human_score, r.student, r.title"
            " FROM eval_pairs p"
            " JOIN reviews r ON r.id = p.review_id"
            " LEFT JOIN human_scores h ON h.review_id = p.review_id"
            " ORDER BY p.review_id"
        ).fetchall()
    return [dict(r) for r in rows]


def fetch_prev_student_metrics(student: str | None) -> dict | None:
    """该学生最近一次提交的静态指标(用于风格突变锚点;排除盲评)。"""
    if not student:
        return None
    with get_conn() as conn:
        row = conn.execute(
            "SELECT metrics_json FROM reviews WHERE student = ? AND blind = 0"
            " ORDER BY id DESC LIMIT 1",
            (student,),
        ).fetchone()
    return json.loads(row["metrics_json"]) if row and row["metrics_json"] else None


def reviewed_with_human_without_pair(limit: int = 20) -> list[dict]:
    """有人工分但还没跑盲评对照的提交(用于 AB 自动配对)。"""
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT r.id, r.code, r.student, r.title, r.assignment_id"
            " FROM human_scores h JOIN reviews r ON r.id = h.review_id"
            " LEFT JOIN eval_pairs p ON p.review_id = r.id"
            " WHERE p.review_id IS NULL AND r.blind = 0"
            " ORDER BY r.id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]


# ---------------- 真实试用反馈收集 ----------------

def save_feedback(*, name: str | None, role: str | None, q1: str, q2: str, q3: str) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO feedback (created_at, name, role, q1_useful, q2_confusing, q3_quote)"
            " VALUES (?,?,?,?,?,?)",
            (datetime.now().isoformat(timespec="seconds"), name, role,
             q1[:500], q2[:500], q3[:500]),
        )
        return int(cur.lastrowid)


def list_feedback() -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM feedback ORDER BY id DESC"
        ).fetchall()
    return [dict(r) for r in rows]


# ---------------- AI 调用台账 ----------------

def save_ai_call(*, kind: str, model: str, mode: str, review_id: int | None = None,
                 prompt_text: str | None = None, response_text: str | None = None,
                 tokens: int = 0, elapsed_ms: int = 0) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO ai_calls (created_at, kind, model, mode, review_id,"
            " prompt_chars, response_chars, tokens, elapsed_ms, prompt_text, response_text)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (datetime.now().isoformat(timespec="seconds"), kind, model, mode, review_id,
             len(prompt_text or ""), len(response_text or ""), tokens, elapsed_ms,
             prompt_text, response_text),
        )
        return int(cur.lastrowid)


def list_ai_calls(limit: int = 60) -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, created_at, kind, model, mode, review_id,"
            " prompt_chars, response_chars, tokens, elapsed_ms"
            " FROM ai_calls ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]


def get_ai_call(cid: int) -> dict | None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM ai_calls WHERE id = ?", (cid,)).fetchone()
    return dict(row) if row else None


def ai_usage_stats() -> dict:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT COUNT(*) AS calls, COALESCE(SUM(tokens),0) AS tokens,"
            " COALESCE(AVG(elapsed_ms),0) AS avg_ms,"
            " COALESCE(SUM(prompt_chars),0) AS prompt_chars,"
            " COALESCE(SUM(response_chars),0) AS response_chars"
            " FROM ai_calls WHERE mode = 'api'"
        ).fetchone()
        by_model = [dict(r) for r in conn.execute(
            "SELECT model, COUNT(*) AS calls, COALESCE(SUM(tokens),0) AS tokens,"
            " COALESCE(AVG(elapsed_ms),0) AS avg_ms"
            " FROM ai_calls WHERE mode = 'api' GROUP BY model ORDER BY calls DESC"
        ).fetchall()]
    return {
        "calls": row["calls"], "tokens": row["tokens"],
        "avg_ms": round(row["avg_ms"]), "prompt_chars": row["prompt_chars"],
        "response_chars": row["response_chars"], "by_model": by_model,
    }
