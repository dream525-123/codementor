"""评审流水线:语言识别 → 静态分析 → 真机测试 → LLM/Mock 评审 → 规范化 → 落库。

另含:成长档案(确定性锚点对比)与双评分歧检测。
"""
from __future__ import annotations

import re
import time

from .config import settings
from .db import (fetch_growth_siblings, fetch_prev_student_metrics, get_assignment,
                 get_review, save_ai_call, save_review)
from .detect import detect_language
from .llm import LLMError, chat_json
from .metrics import FLAG_LABELS, analyze
from .mock import mock_review
from .models import ReviewRequest, ReviewResult
from .prompts import DIMENSIONS, SYSTEM_PROMPT, build_user_prompt
from .sandbox import run_tests

_SEV_VALID = {"high", "medium", "low"}
_SEV_CN = {"高": "high", "中": "medium", "低": "low"}
_SEV_RANK = {"high": 0, "medium": 1, "low": 2}
_TYPES = {"bug", "security", "style", "performance", "maintainability"}


def _clamp_line(value, default: int, total: int) -> int:
    try:
        v = int(value)
    except (TypeError, ValueError):
        return default
    return max(0, min(v, total))


def _score_value(value) -> int | None:
    """稳健解析分值:接受数字或含数字的字符串(如 '25/100'、'25分')。"""
    if isinstance(value, (int, float)):
        return int(value)
    m = re.search(r"\d+", str(value or ""))
    return int(m.group()) if m else None


def _collect_dimensions(parsed: dict) -> dict[str, dict]:
    """兼容两种模型输出格式:
    1. 数组: [{"key": "correctness", "score": 25, ...}, ...]
    2. 对象: {"correctness": {"score": 25, "comment": ...}, ...}(或直接数值)
    同时兼容中文维度名。"""
    alias = {"correctness": "correctness", "正确性": "correctness",
             "security": "security", "安全性": "security",
             "maintainability": "maintainability", "可维护性": "maintainability",
             "style": "style", "代码风格": "style", "风格": "style",
             "performance": "performance", "性能": "performance"}
    raw = parsed.get("dimensions")
    items: dict[str, dict] = {}
    if isinstance(raw, dict):
        for k, v in raw.items():
            key = alias.get(str(k).strip().lower())
            if not key:
                continue
            if isinstance(v, dict):
                items[key] = v
            elif isinstance(v, (int, float, str)):
                items[key] = {"score": v}
    elif isinstance(raw, list):
        for d in raw:
            if isinstance(d, dict):
                key = alias.get(str(d.get("key") or d.get("name") or "").strip().lower())
                if key:
                    items[key] = d
    return items


def _normalize(parsed: dict, metrics_dict: dict) -> ReviewResult:
    """把模型输出修剪成稳定的报告结构:维度齐全、行号越界裁剪、总分按权重重算。"""
    total_lines = metrics_dict.get("total_lines") or 0

    dims_in = _collect_dimensions(parsed)

    dimensions = []
    for key, name, _ in DIMENSIONS:
        d = dims_in.get(key) or {}
        score = _score_value(d.get("score"))
        if score is None:
            score = _score_value(d.get("分数"))
        if score is None:
            score = 80
        score = max(0, min(score, 100))
        dimensions.append({"key": key, "name": name, "score": score,
                           "comment": str(d.get("comment") or d.get("点评") or "")})

    # 总分始终按维度加权重算,保证口径一致
    overall = round(sum(w * next(dd["score"] for dd in dimensions if dd["key"] == k)
                        for k, _, w in DIMENSIONS))

    issues = []
    for it in (parsed.get("issues") or [])[:10]:
        if not isinstance(it, dict):
            continue
        sev = str(it.get("severity", "medium")).strip().lower()
        sev = _SEV_CN.get(sev, sev)
        if sev not in _SEV_VALID:
            sev = "medium"
        itype = str(it.get("type", "style")).strip().lower()
        if itype not in _TYPES:
            itype = next((t for t in _TYPES if t.startswith(itype[:4])), "style")
        ls = _clamp_line(it.get("line_start"), 0, total_lines)
        le = max(ls, _clamp_line(it.get("line_end"), ls, total_lines))
        issues.append({
            "line_start": ls, "line_end": le, "severity": sev, "type": itype,
            "message": str(it.get("message") or "")[:500],
            "suggestion": str(it.get("suggestion") or "")[:500],
        })
    issues.sort(key=lambda x: (_SEV_RANK.get(x["severity"], 3), x["line_start"]))
    issues = issues[:10]

    def _str_list(value, cap: int) -> list[str]:
        if not isinstance(value, list):
            return []
        return [str(v)[:300] for v in value if v][:cap]

    highlights = _str_list(parsed.get("highlights"), 4)
    suggestions = _str_list(parsed.get("suggestions"), 4)

    verdict = str(parsed.get("verdict") or "").strip()
    if verdict not in {"优秀", "良好", "合格", "需改进"}:
        verdict = ("优秀" if overall >= 90 else "良好" if overall >= 75
                   else "合格" if overall >= 60 else "需改进")

    return ReviewResult(
        overall=overall, verdict=verdict,
        summary=str(parsed.get("summary") or "")[:1000],
        dimensions=dimensions, issues=issues,
        highlights=highlights, suggestions=suggestions,
    )


def _integrity_flags(req: ReviewRequest, metrics_dict: dict) -> list[dict]:
    """学术诚信参考(最小版):提交过程行为锚点。

    定位:教师参考线索,不作为处分依据。三类锚点:
    ① 粘贴占比(一次粘贴大段代码) ② 输入耗时与代码规模比值 ③ 与该生历史提交的风格突变。
    """
    flags = []
    meta = req.input_meta or {}
    code_chars = len(req.code or "")
    paste_chars = int(meta.get("paste_chars") or 0)
    type_chars = int(meta.get("type_chars") or 0)
    edit_seconds = int(meta.get("edit_seconds") or 0)
    total_in = paste_chars + type_chars
    if total_in > 0 and code_chars > 1200 and paste_chars / total_in > 0.8:
        flags.append({
            "kind": "一次性粘贴大段代码",
            "detail": f"代码约 {code_chars} 字符,其中约 {paste_chars} 字符来自粘贴,"
                      f"输入耗时 {edit_seconds} 秒。",
        })
    if 0 < edit_seconds < 20 and code_chars > 800:
        flags.append({
            "kind": "输入耗时与代码规模不匹配",
            "detail": f"{code_chars} 字符的代码在 {edit_seconds} 秒内完成输入。",
        })
    prev = fetch_prev_student_metrics(req.student)
    if prev:
        cr_prev = prev.get("comment_ratio") or 0.0
        cr_cur = metrics_dict.get("comment_ratio") or 0.0
        cx_prev = prev.get("max_complexity") or 0
        cx_cur = metrics_dict.get("max_complexity") or 0
        jumps = []
        if cr_prev >= 0.10 and cr_cur < 0.03:
            jumps.append(f"注释率从 {cr_prev:.0%} 降至 {cr_cur:.0%}")
        if cx_prev and cx_cur and cx_cur - cx_prev >= 8:
            jumps.append(f"最大圈复杂度从约 {cx_prev} 升至 {cx_cur}")
        if jumps:
            flags.append({
                "kind": "与历史提交风格差异显著",
                "detail": "对比该生此前提交:" + ";".join(jumps) + "。",
            })
    for f in flags:
        f["note"] = "过程行为锚点仅为教师参考线索,不作为处分依据。"
    return flags


async def run_review(req: ReviewRequest) -> dict:
    """执行完整评审(作业关联 → 静态分析 → 真机测试 → AI)并返回落库后的记录。"""
    assignment = None
    if req.assignment_id:
        assignment = get_assignment(req.assignment_id)
        if assignment is None:
            raise ValueError(f"作业 #{req.assignment_id} 不存在")

    lang, lang_display = detect_language(req.code, req.filename or "")
    metrics = analyze(req.code, lang, lang_display)
    metrics_dict = metrics.to_dict()

    # 测试用例:盲评对照模式不使用任何执行证据;关联作业时以教师预置为权威
    if req.blind:
        tests = []
        test_result = None
    elif assignment and assignment["tests"]:
        tests = assignment["tests"]
    else:
        tests = [t.model_dump() for t in req.tests]

    title = req.title or (assignment["title"] if assignment else None)
    note = req.note or (assignment["note"] if assignment else None)

    # 真机测试:仅 Python;语法错误时不执行(必失败)
    test_result = None
    if tests:
        if metrics.syntax_error:
            test_result = {"ran": False, "passed": 0, "total": len(tests), "cases": [],
                           "reason": "代码存在语法错误,未执行真机测试"}
        elif lang != "python":
            test_result = {"ran": False, "passed": 0, "total": len(tests), "cases": [],
                           "reason": "真机测试当前仅支持 Python 提交"}
        else:
            test_result = run_tests(req.code, tests)

    started = time.perf_counter()
    if settings.use_mock:
        parsed = mock_review(metrics_dict, lang_display, test_result)
        usage: dict = {}
        model, mode = "mock-builtin", "mock"
    else:
        prompt = build_user_prompt(req.code, lang_display, title, note,
                                   metrics_dict, req.student, test_result)
        parsed, usage, meta = await chat_json(SYSTEM_PROMPT, prompt)
        model, mode = settings.llm_model, "api"
    elapsed_ms = int((time.perf_counter() - started) * 1000)

    result = _normalize(parsed, metrics_dict)
    result_dict = result.model_dump()
    if req.blind:
        # 无执行证据对照:刻意不注入执行结果,用于"锚定 vs 无执行证据"一致性对照实验
        result_dict["summary"] = (
            result_dict["summary"] + "(无执行证据对照:本次评审未使用真机执行结果)")[:1100]
    elif not tests:
        # 无真机验证时,明确标注"预估分",避免把 AI 判断冒充执行结论
        result_dict["summary"] = (
            result_dict["summary"] + "(注:本次未提供真机测试用例,"
            "评分为 AI 预估,未经真机验证)")[:1100]

    # EAR 证据冲突消解:当证据源之间矛盾时,以执行证据为准,并生成人工复核标记
    conflicts = []
    if test_result and test_result.get("ran") and test_result["passed"] == test_result["total"]:
        flag_msgs = {f["message"] for f in metrics_dict.get("flags", [])}
        bug_high = [i for i in result_dict["issues"]
                    if i["type"] == "bug" and i["severity"] == "high"
                    and i["message"] not in flag_msgs
                    and not i["message"].startswith("真机测试")]
        if bug_high:
            conflicts.append({
                "kind": "执行证据 vs 模型判断",
                "detail": (f"真机测试 {test_result['passed']}/{test_result['total']} 全部通过,"
                           f"但评审仍报告 {len(bug_high)} 条模型自报的高危缺陷。"
                           "按 EAR 裁决规则以执行证据为准,以下条目请人工复核:"),
                "items": [i["message"][:80] for i in bug_high],
            })
    high_flag_types = {f["type"] for f in metrics_dict.get("flags", [])
                       if f["severity"] == "high"}
    model_security = any(i["type"] == "security" for i in result_dict["issues"])
    if "security" in high_flag_types and not model_security:
        conflicts.append({
            "kind": "静态证据 vs 模型判断",
            "detail": "静态扫描报告了高危安全标记,但评审未输出任何安全问题;"
                      "按 EAR 裁决规则以静态证据为准,建议人工复核。",
            "items": [f["message"] for f in metrics_dict.get("flags", [])
                      if f["severity"] == "high" and f["type"] == "security"][:3],
        })
    if conflicts:
        result_dict["conflicts"] = conflicts
        result_dict["summary"] = (result_dict["summary"] +
                                  "(注意:存在证据分歧标记,已按裁决规则处理,建议人工复核)")[:1150]

    # 学术诚信参考(最小版):提交过程行为锚点,定位为教师参考,不作为处分依据
    integrity = _integrity_flags(req, metrics_dict)
    if integrity:
        result_dict["integrity"] = integrity

    rid = save_review(
        title=title, filename=req.filename, student=req.student,
        assignment_id=req.assignment_id, language=lang,
        language_display=lang_display, code=req.code, result=result_dict,
        metrics=metrics_dict, tests=tests, test_result=test_result,
        model=model, mode=mode, tokens=int(usage.get("total_tokens") or 0),
        elapsed_ms=elapsed_ms, blind=req.blind,
    )
    if mode == "api":
        save_ai_call(kind="review", model=meta["model"], mode="api", review_id=rid,
                        prompt_text=meta["prompt_text"], response_text=meta["response_text"],
                        tokens=int(usage.get("total_tokens") or 0), elapsed_ms=elapsed_ms)
    record = get_review(rid)
    if record is None:
        raise RuntimeError("评审记录落库失败")
    return record


# ---------------- 成长档案(确定性锚点) ----------------

def _deterministic_sigs(flags: list[dict], failed_tests: list[int]) -> set[tuple]:
    """确定性签名:静态规则 + 失败用例。不依赖模型自由文本措辞。"""
    sigs = set()
    for f in flags or []:
        sigs.add(("flag", f["key"], f["line"]))
    for idx in failed_tests or []:
        sigs.add(("testfail", idx))
    return sigs


def _sig_label(sig: tuple) -> str:
    if sig[0] == "flag":
        return f"{FLAG_LABELS.get(sig[1], sig[1])}(第 {sig[2]} 行)"
    return f"真机测试用例 #{sig[1] + 1} 未通过"


def growth_for(rid: int) -> dict:
    """成长档案:同一学生同一作业的历史提交与本次对比。

    对比锚点使用确定性信号(静态规则命中 + 失败用例),避免模型措辞波动
    被误判为"修复/新增"问题。
    """
    record = get_review(rid)
    if record is None:
        return {}
    siblings = fetch_growth_siblings(rid, record.get("student"), record.get("title"),
                                     record.get("assignment_id"))
    out: dict = {"siblings": [], "delta": None, "fixed": [], "new": [],
                 "anchor": "deterministic"}
    if not siblings:
        return out
    prev = siblings[0]
    cur_sigs = _deterministic_sigs(
        (record["metrics"] or {}).get("flags", []),
        [c["index"] for c in (record["test_result"] or {}).get("cases", [])
         if not c["passed"]] if record["test_result"] and record["test_result"].get("ran") else [])
    prev_sigs = _deterministic_sigs(prev["flags"], prev["failed_tests"])

    out["delta"] = record["overall"] - prev["overall"]
    out["fixed"] = [_sig_label(s) for s in sorted(prev_sigs - cur_sigs)][:6]
    out["new"] = [_sig_label(s) for s in sorted(cur_sigs - prev_sigs)][:6]
    out["siblings"] = [
        {"id": s["id"], "created_at": s["created_at"],
         "overall": s["overall"], "verdict": s["verdict"]}
        for s in siblings
    ]
    return out


# ---------------- 双评分歧检测 ----------------

async def second_opinion(rid: int) -> dict:
    """第二口径重评同一提交,报告分歧。

    评分公平性机制:分歧明显时提示人工复核,不自动仲裁。
    独立性如实声明:仅当配置了不同第二模型时才是双模型独立评审;
    Mock 口径 B 是扣分曲线敏感性分析,不冒充独立评审源。
    """
    record = get_review(rid)
    if record is None:
        return {}

    metrics_dict = record["metrics"] or {}
    test_result = record["test_result"]
    lang_display = record["language_display"]

    if settings.use_mock:
        parsed = mock_review(metrics_dict, lang_display, test_result, variant="B")
        model_b = "规则口径 B(敏感性分析)"
        independence = "敏感性分析:口径 B 只测试扣分曲线敏感度,不是独立评审源;真实双评请配置 LLM_MODEL2"
    else:
        prompt = build_user_prompt(record["code"], lang_display, record["title"],
                                   None, metrics_dict, record["student"], test_result)
        model_b = settings.llm_model2 or settings.llm_model
        # 双模型用各自默认温度;同模型双评时提高温度增加独立性
        temp = 0.7 if model_b == settings.llm_model else None
        t0 = time.perf_counter()
        parsed, usage, meta = await chat_json(SYSTEM_PROMPT, prompt, model=model_b,
                                              temperature=temp)
        save_ai_call(kind="second_opinion", model=meta["model"], mode="api",
                        review_id=rid, prompt_text=meta["prompt_text"],
                        response_text=meta["response_text"],
                        tokens=int(usage.get("total_tokens") or 0),
                        elapsed_ms=int((time.perf_counter() - t0) * 1000))
        if settings.llm_model2 and settings.llm_model2 != settings.llm_model:
            independence = "双模型独立评审"
        else:
            independence = ("同一模型+更高温度(独立性有限;"
                            "建议配置 LLM_MODEL2 获得真正的第二评审源)")

    result_b = _normalize(parsed, metrics_dict).model_dump()
    a_map = {d["key"]: d["score"] for d in record["result"]["dimensions"]}
    b_map = {d["key"]: d["score"] for d in result_b["dimensions"]}
    dims = []
    for key, name, _ in DIMENSIONS:
        a, b = a_map.get(key, 0), b_map.get(key, 0)
        dims.append({"key": key, "name": name, "a": a, "b": b, "delta": b - a})

    overall_a, overall_b = record["overall"], result_b["overall"]
    ad = abs(overall_b - overall_a)
    level = "一致" if ad <= 5 else ("轻微分歧" if ad <= 15 else "显著分歧")
    message = {
        "一致": "两个评审口径结论一致,评分可信度较高。",
        "轻微分歧": "两个口径存在一定分歧,可参考双方维度分差异定位原因。",
        "显著分歧": "两个口径分歧明显,建议人工复核后再确定成绩。",
    }[level]

    return {
        "mode": "mock" if settings.use_mock else "api",
        "model_b": model_b,
        "independence": independence,
        "dims": dims,
        "overall_a": overall_a,
        "overall_b": overall_b,
        "overall_delta": overall_b - overall_a,
        "level": level,
        "message": message,
    }


# ---------------- 带我修(苏格拉底式引导) ----------------

COACH_SYSTEM = (
    "你是苏格拉底式助教。针对学生代码中的某一个具体问题,给出 3 条渐进式提示:"
    "第 1 条指出问题的方向/位置逻辑,第 2 条给出修改思路,第 3 条给出自查与验证方法。"
    "严格禁止输出任何代码、伪代码或可直接照抄的修复片段,只允许自然语言提示。"
    '只输出 JSON:{"hints": ["提示1", "提示2", "提示3"]}'
)

_MOCK_COACH = {
    "security": [
        "先想清楚这个写法把「执行/拼接」的能力交给了谁:如果输入不是你写的,会发生什么?",
        "回忆标准库里有没有更安全的等价替代(例如解析结构化数据该用哪个模块),把危险操作换成显式、受控的写法。",
        "自查:构造一个恶意输入尝试攻击你自己的程序,确认修复后攻击无效。",
    ],
    "bug": [
        "先复现问题:给出什么输入时程序行为与预期不符?把复现步骤写下来。",
        "沿着数据流检查:从读入、处理到输出,哪一步的状态和你的假设不一致?",
        "修复后用之前失败的输入再跑一遍,并补一个边界用例(空输入/极大值)确认。",
    ],
    "performance": [
        "找到最耗时的那段:它嵌套了几层?每一层的数据规模是多少?",
        "想一想哪些计算在重复进行,能否用一次遍历、哈希查找或提前退出替代。",
        "用一组规模递增的输入计时对比,确认优化确实降低了增长速度。",
    ],
    "maintainability": [
        "找出这个函数里在做的几件不同的事,给每件事起个名字。",
        "把其中一件事拆成独立函数,想想它需要哪些输入、返回什么。",
        "重构后重跑一遍已有用例,确认行为完全不变。",
    ],
    "style": [
        "对照课程规范,逐行找出不一致的地方(命名、行宽、注释)。",
        "借助 pylint/ruff 等工具扫一遍,把工具报出的问题分类批量修复。",
        "修复后请同学快速读一遍:不看注释能否看懂你的意图?",
    ],
}


async def coach_review(rid: int, issue_index: int) -> dict:
    """带我修:针对单个问题给 3 条渐进式提示(不给代码),闭环到成长档案。"""
    record = get_review(rid)
    if record is None:
        return {}
    issues = record["result"]["issues"]
    if issue_index < 0 or issue_index >= len(issues):
        raise ValueError(f"问题序号 {issue_index} 越界(共 {len(issues)} 条)")
    issue = issues[issue_index]

    if settings.use_mock:
        hints = _MOCK_COACH.get(issue["type"], _MOCK_COACH["bug"])
        mode = "mock"
    else:
        snippet = ""
        lines = (record["code"] or "").splitlines()
        if issue["line_start"]:
            lo = max(issue["line_start"] - 1, 0)
            hi = min(issue["line_end"] or issue["line_start"], len(lines))
            snippet = "\n".join(lines[lo:hi])[:600]
        prompt = (
            f"问题类型: {issue['type']} 严重度: {issue['severity']}\n"
            f"问题描述: {issue['message']}\n"
            f"(供你理解背景的参考修改方向,不要直接转述给学生): {issue['suggestion']}\n"
            f"相关代码片段(第 {issue['line_start']}-{issue['line_end']} 行):\n"
            f"{snippet or '(整段代码层面的问题)'}\n"
            "请给出 3 条渐进式提示。"
        )
        t0 = time.perf_counter()
        parsed, usage, meta = await chat_json(COACH_SYSTEM, prompt, temperature=0.4)
        save_ai_call(kind="coach", model=meta["model"], mode="api",
                        review_id=rid, prompt_text=meta["prompt_text"],
                        response_text=meta["response_text"],
                        tokens=int(usage.get("total_tokens") or 0),
                        elapsed_ms=int((time.perf_counter() - t0) * 1000))
        hints = [str(h)[:200] for h in parsed.get("hints", []) if h]
        hints = hints or _MOCK_COACH.get(issue["type"], _MOCK_COACH["bug"])
        mode = "api"

    return {
        "issue_index": issue_index,
        "issue_message": issue["message"],
        "hints": hints[:3],
        "mode": mode,
        "note": ("苏格拉底式引导:只给方向与自查方法,不给代码;"
                 "修复后重新提交,成长档案会自动对比进步。"),
    }
