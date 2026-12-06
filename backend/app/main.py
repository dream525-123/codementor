"""码鉴 API 入口:评审、真机测试、查重、作业库、班级看板、成长档案、双评校验、带我修、评测证据。

安全边界(经评审确认):定位为本地教学演示环境,不做公网部署。
- CORS 仅允许本地来源
- 删除类/建作业接口在配置 TEACHER_TOKEN 后需要口令
- 评测证据链:人工对照导入 + 盲评对照实验 + Pearson/MAE 一致性计算
"""
import csv
import io
import statistics
from contextlib import asynccontextmanager
from urllib.parse import urlparse

from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response

from . import db, stats
from .config import BASE_DIR, settings
from .db import (delete_assignment, delete_review, get_assignment, get_review,
                 init_db, list_assignments, list_reviews, save_assignment)
from .llm import LLMError
from .models import (AssignmentCreate, CoachRequest, EvalAbRunRequest,
                     EvalImportRequest, FeedbackRequest, ReviewRecord, ReviewRequest)
from .prompts import DIMENSIONS
from .review import coach_review, growth_for, run_review, second_opinion
from .similarity import find_similar, match_key_of


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title="码鉴 · 编程作业智能评审平台", version="0.3.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173", "http://127.0.0.1:5173",
        "http://localhost:8000", "http://127.0.0.1:8000",
    ],
    allow_methods=["*"], allow_headers=["*"],
)


def _require_teacher(x_teacher_token: str | None = Header(default=None)) -> None:
    """配置了 TEACHER_TOKEN 时校验口令;未配置(纯本地演示)则开放。"""
    if settings.teacher_token and x_teacher_token != settings.teacher_token:
        raise HTTPException(status_code=401, detail="需要教师口令(X-Teacher-Token)")


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "llm_mode": "mock" if settings.use_mock else "api",
        "model": settings.llm_model,
        "model2": settings.llm_model2 or settings.llm_model,
        "base_url_host": urlparse(settings.llm_base_url).hostname or "",
        "teacher_auth": bool(settings.teacher_token),
        "rubric": [{"key": k, "name": n, "weight": w} for k, n, w in DIMENSIONS],
    }


@app.post("/api/review", response_model=ReviewRecord)
async def create_review(req: ReviewRequest):
    try:
        return await run_review(req)
    except LLMError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/api/reviews")
def reviews(limit: int = 100):
    return list_reviews(max(1, min(limit, 500)))


@app.get("/api/reviews/{rid}", response_model=ReviewRecord)
def review_detail(rid: int):
    record = get_review(rid)
    if record is None:
        raise HTTPException(status_code=404, detail="评审记录不存在")
    return record


@app.delete("/api/reviews/{rid}")
def remove_review(rid: int, token: str | None = Header(default=None, alias="X-Teacher-Token")):
    _require_teacher(token)
    if not delete_review(rid):
        raise HTTPException(status_code=404, detail="评审记录不存在")
    return {"status": "deleted", "id": rid}


@app.get("/api/reviews/{rid}/similar")
def review_similar(rid: int):
    """跨提交查重:同一作业(或同标题)范围内查找雷同提交。"""
    record = get_review(rid)
    if record is None:
        raise HTTPException(status_code=404, detail="评审记录不存在")
    candidates = db.fetch_code_candidates()
    match_key = match_key_of(record.get("assignment_id"), record.get("title"))
    matches = find_similar(rid, record["code"], candidates,
                           record.get("student"), match_key)
    return {"match_key": match_key, "matches": matches}


@app.get("/api/reviews/{rid}/growth")
def review_growth(rid: int):
    return growth_for(rid)


@app.post("/api/reviews/{rid}/second-opinion")
async def review_second_opinion(rid: int):
    """双评分歧检测:第二口径重评,分歧明显提示人工复核。"""
    try:
        result = await second_opinion(rid)
    except LLMError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    if not result:
        raise HTTPException(status_code=404, detail="评审记录不存在")
    return result


@app.post("/api/reviews/{rid}/coach")
async def review_coach(rid: int, body: CoachRequest):
    """带我修:针对单个问题给 3 条渐进式提示(苏格拉底式,不给代码)。"""
    try:
        result = await coach_review(rid, body.issue_index)
    except LLMError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not result:
        raise HTTPException(status_code=404, detail="评审记录不存在")
    return result


# ---------------- 评测证据链 ----------------

@app.post("/api/eval/import")
def eval_import(body: EvalImportRequest):
    """导入人工评分:rows = [{id: 记录ID, human_score: 0-100, grader: 评分人(可选)}]。"""
    imported, skipped = 0, []
    for row in body.rows[:1000]:
        try:
            rid = int(row["id"])
            score = int(row["human_score"])
            if not 0 <= score <= 100:
                raise ValueError
        except (KeyError, TypeError, ValueError):
            skipped.append(row)
            continue
        if get_review(rid) is None:
            skipped.append(row)
            continue
        db.save_human_score(rid, score, str(row.get("grader") or "") or None)
        imported += 1
    return {"imported": imported, "skipped": len(skipped)}


@app.post("/api/eval/ab-run")
async def eval_ab_run(body: EvalAbRunRequest):
    """AB 对照实验:为已人工打分的提交补跑"盲评"(不注入执行证据)并配对。

    若证据锚定组的评分与人工分的相关性显著高于盲评组,即用数据证明了
    "执行事实锚定"这一核心主张。
    """
    created = 0
    for row in db.reviewed_with_human_without_pair(body.limit):
        blind_req = ReviewRequest(
            code=row["code"], student=row["student"], title=row["title"],
            assignment_id=row["assignment_id"], blind=True,
        )
        try:
            blind_record = await run_review(blind_req)
        except (LLMError, ValueError):
            continue
        db.save_eval_pair(row["id"], blind_record["id"], blind_record["overall"])
        created += 1
    return {"created": created, "total_pairs": len(db.list_eval_pairs())}


@app.get("/api/eval/summary")
def eval_summary():
    """一致性指标:证据锚定组 vs 无执行证据组,各自与人工分的 Pearson r / MAE,
    并给出逐样本配对比较(MAE 差值),配对比较在小样本下比单看相关系数更稳。"""

    def consistency(pairs: list[tuple[float, float]]) -> dict:
        n = len(pairs)
        if not n:
            return {"n": 0, "pearson_r": None, "mae": None}
        xs = [p[0] for p in pairs]
        ys = [p[1] for p in pairs]
        mae = round(sum(abs(x - y) for x, y in pairs) / n, 2)
        try:
            r = round(statistics.correlation(xs, ys), 3)
        except statistics.StatisticsError:
            r = None  # 某一方方差为 0,无法计算相关
        return {"n": n, "pearson_r": r, "mae": mae}

    human_rows = db.list_human_scores()
    anchored = [(h["platform_overall"], h["human_score"])
                for h in human_rows if not h["blind"]]
    pairs = db.list_eval_pairs()
    blind = [(p["blind_overall"], p["human_score"])
             for p in pairs if p["human_score"] is not None]

    anchored_c = consistency(anchored)
    blind_c = consistency(blind)

    # 配对比较:同一份代码,哪一组更接近人工分(MAE 差值的方向性)
    diffs = []
    anchored_closer = blind_closer = ties = 0
    for p_ in pairs:
        if p_["human_score"] is None or p_.get("anchored_overall") is None:
            continue
        da = abs(p_["anchored_overall"] - p_["human_score"])
        db_ = abs(p_["blind_overall"] - p_["human_score"])
        diffs.append(da - db_)
        if da < db_:
            anchored_closer += 1
        elif da > db_:
            blind_closer += 1
        else:
            ties += 1
    n_paired = len(diffs)
    paired = {
        "n": n_paired,
        "anchored_mae": round(sum(abs(p_["anchored_overall"] - p_["human_score"])
                                  for p_ in pairs if p_["human_score"] is not None) / n_paired, 2) if n_paired else None,
        "blind_mae": round(sum(abs(p_["blind_overall"] - p_["human_score"])
                               for p_ in pairs if p_["human_score"] is not None) / n_paired, 2) if n_paired else None,
        "delta_mae": round(sum(diffs) / n_paired, 2) if n_paired else None,
        "anchored_closer": anchored_closer, "blind_closer": blind_closer, "ties": ties,
    }

    graders = sorted({h["grader"] for h in human_rows if h.get("grader")})
    if paired["n"] >= 5:
        verdict = (f"配对比较(n={paired['n']}):MAE 差值 {paired['delta_mae']}"
                   f"(负值=证据锚定组更接近人工分;逐份对比 锚定更近 {anchored_closer} 份 / "
                   f"无执行证据更近 {blind_closer} 份 / 持平 {ties} 份)。")
    elif anchored_c["n"] and anchored_c["pearson_r"] is not None and blind_c["pearson_r"] is not None:
        verdict = (f"样本不足(n={blind_c['n']}):当前两组相关系数差异无统计意义,"
                   "请扩充人工分至 ≥20 份并运行盲评对照后再解读。")
    else:
        verdict = "样本不足:请导入人工分(≥3 条)并运行无执行证据对照,再解读指标。"

    return {
        "anchored": anchored_c,
        "blind": blind_c,
        "paired": paired,
        "graders": graders,
        "total_human_scored": len(human_rows),
        "total_pairs": len(pairs),
        "verdict": verdict,
        "method": ("Pearson 相关系数 + MAE + 逐样本配对比较;"
                   "锚定组=注入真机执行证据;无执行证据组=同一代码与静态规则,仅不注入执行结果"),
    }


# ---------------- 作业库 ----------------

@app.get("/api/assignments")
def assignments():
    return list_assignments()


@app.post("/api/assignments")
def create_assignment(body: AssignmentCreate,
                      token: str | None = Header(default=None, alias="X-Teacher-Token")):
    _require_teacher(token)
    aid = save_assignment(body.title.strip(), body.note,
                          [t.model_dump() for t in body.tests])
    return get_assignment(aid)


@app.delete("/api/assignments/{aid}")
def remove_assignment(aid: int,
                      token: str | None = Header(default=None, alias="X-Teacher-Token")):
    _require_teacher(token)
    if not delete_assignment(aid):
        raise HTTPException(status_code=404, detail="作业不存在")
    return {"status": "deleted", "id": aid}


# ---------------- 班级看板 ----------------

@app.get("/api/stats/class")
def class_stats(assignment_id: int | None = None):
    return stats.class_stats(assignment_id)


# ---------------- 导出 ----------------

@app.get("/api/export/human-compare.csv")
def export_human_compare():
    """导出人工对照表:老师/助教填入人工分后,即可核对平台评分一致性。"""
    rows = list_reviews(1000)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["记录ID", "提交时间", "提交人", "作业名称", "语言",
                     "平台评分", "评审口径", "人工评分(待填)", "人工评语(待填)"])
    for r in rows:
        writer.writerow([r["id"], r["created_at"], r["student"] or "", r["title"] or "",
                         r["language_display"], r["overall"], r["mode"], "", ""])
    content = "\ufeff" + buf.getvalue()  # BOM:保证 Excel 正确识别 UTF-8
    return Response(
        content=content, media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=human-compare.csv"},
    )


@app.get("/api/ai-usage")
def ai_usage():
    """AI 调用台账:真实模型调用的次数 / Token / 耗时 / Prompt→Response 留痕。"""
    return {
        "mode": "mock" if settings.use_mock else "api",
        "model": settings.llm_model,
        "model2": settings.llm_model2 or "",
        "stats": db.ai_usage_stats(),
        "calls": db.list_ai_calls(60),
    }


@app.get("/api/ai-calls/{cid}")
def ai_call_detail(cid: int):
    row = db.get_ai_call(cid)
    if row is None:
        raise HTTPException(status_code=404, detail="调用记录不存在")
    return row


# ---------------- 真实试用反馈收集 ----------------

@app.post("/api/feedback")
def submit_feedback(body: FeedbackRequest):
    """试用同学提交反馈:哪个功能最有用 / 哪里看不懂 / 一句话评价(原话入库)。"""
    fid = db.save_feedback(name=body.name, role=body.role,
                           q1=body.q1_useful.strip(), q2=body.q2_confusing.strip(),
                           q3=body.q3_quote.strip())
    return {"status": "ok", "id": fid,
            "message": "反馈已收到,感谢!你的原话会用于比赛展示页。"}

@app.get("/api/feedback")
def list_feedback():
    return db.list_feedback()

@app.get("/api/feedback/export.csv")
def export_feedback():
    rows = db.list_feedback()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["编号", "时间", "姓名", "身份", "最有用的功能", "看不懂/建议", "一句话评价(原话)"])
    for r in rows:
        writer.writerow([r["id"], r["created_at"], r["name"] or "", r["role"] or "",
                         r["q1_useful"], r["q2_confusing"], r["q3_quote"]])
    content = "\ufeff" + buf.getvalue()
    return Response(
        content=content, media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=trial-feedback.csv"},
    )


# 生产模式:由后端托管前端构建产物,并对 SPA history 路由做 index.html 回退
FRONTEND_DIST = BASE_DIR.parent / "frontend" / "dist"
if FRONTEND_DIST.exists():
    @app.get("/{full_path:path}", include_in_schema=False)
    def spa_fallback(full_path: str):
        """API 路由优先匹配;其余路径:命中静态文件则返回文件,否则回退 index.html。"""
        if full_path.startswith("api/") or full_path == "api":
            raise HTTPException(status_code=404, detail="接口不存在")
        candidate = FRONTEND_DIST / full_path
        if full_path and candidate.is_file() and FRONTEND_DIST in candidate.resolve().parents:
            return FileResponse(candidate)
        return FileResponse(FRONTEND_DIST / "index.html")
