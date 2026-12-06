"""内置 Mock 评审器:未配置 API Key 时,基于静态分析 + 真机测试结果生成评审报告。

用于开发联调和离线演示,报告结构与真实模型输出完全一致。
文案口径诚实:明确"基于本地规则",不冒充 AI 评审。
variant="A" 为主评审口径;variant="B" 为双评校验的第二口径(更严格的扣分曲线)。
"""
from __future__ import annotations

from .prompts import DIMENSIONS

# 各问题类型的基础扣分(high/medium/low)
_PENALTY = {"high": 14, "medium": 8, "low": 4}
_TYPE_PENALTY_CAP = 40

_BASE = 90

_TYPE_ADVICE = {
    "security": "优先学习安全编码规范:敏感信息走环境变量、外部输入一律校验、动态执行与 SQL 拼接是红线。",
    "bug": "建议为代码补齐单元测试,用 pytest 覆盖边界条件;异常处理要捕获具体异常类型。",
    "performance": "回顾算法复杂度分析,关注循环嵌套与重复计算;必要时使用哈希结构或缓存优化热点路径。",
    "maintainability": "练习函数拆分与单一职责设计,控制单个函数的长度与复杂度,补充必要注释。",
    "style": "使用 pylint/ruff 等工具自查代码风格,统一命名与行宽规范。",
}


def _test_issues(test_result: dict | None) -> list[dict]:
    """把真机测试失败用例转成问题条目(客观执行结果,优先级高)。"""
    if not test_result or not test_result.get("ran"):
        return []
    issues = []
    for c in test_result.get("cases", []):
        if c["passed"]:
            continue
        detail = c.get("error") or ""
        if c.get("stderr"):
            detail = detail + " " + c["stderr"].strip().splitlines()[-1][:150] \
                if detail else c["stderr"].strip().splitlines()[-1][:150]
        issues.append({
            "line_start": 0, "line_end": 0,
            "severity": "high", "type": "bug",
            "message": f"真机测试用例 #{c['index'] + 1} 未通过:{detail or '输出与期望不符'}",
            "suggestion": f"期望输出 {repr((c.get('expected') or '')[:100])},"
                          f"实际输出 {repr((c.get('actual') or '')[:100])},请核对边界条件与输入处理",
        })
    return issues


def mock_review(metrics: dict, lang_display: str, test_result: dict | None = None,
                variant: str = "A") -> dict:
    base = _BASE if variant == "A" else 86
    scale = 1.0 if variant == "A" else 1.3

    def p(sev: str) -> int:
        """按口径缩放后的扣分。"""
        return round(_PENALTY[sev] * scale)

    total_lines = metrics.get("total_lines") or 1
    code_lines = metrics.get("code_lines") or 0
    penalty_by_type: dict[str, int] = {}
    issues: list[dict] = []

    syntax_error = metrics.get("syntax_error")
    if syntax_error:
        issues.append({
            "line_start": syntax_error.get("line", 0), "line_end": syntax_error.get("line", 0),
            "severity": "high", "type": "bug",
            "message": f"语法错误,代码无法通过编译/解释: {syntax_error.get('message', '')}",
            "suggestion": "先修复语法错误,再提交评审",
        })
        penalty_by_type["bug"] = p("high") * 2

    for flag in metrics.get("flags", []):
        issues.append({
            "line_start": flag["line"], "line_end": flag["line"],
            "severity": flag["severity"], "type": flag["type"],
            "message": flag["message"], "suggestion": flag["suggestion"],
        })
        penalty_by_type[flag["type"]] = min(
            penalty_by_type.get(flag["type"], 0) + p(flag["severity"]), _TYPE_PENALTY_CAP)

    # 真机测试结果:客观执行证据,直接决定正确性扣分
    test_issues = _test_issues(test_result)
    issues.extend(test_issues)
    if test_issues:
        penalty_by_type["bug"] = min(penalty_by_type.get("bug", 0) + len(test_issues) * 8,
                                     _TYPE_PENALTY_CAP)

    long_lines = metrics.get("long_lines") or []
    if long_lines:
        issues.append({
            "line_start": long_lines[0], "line_end": long_lines[-1],
            "severity": "low", "type": "style",
            "message": f"存在 {len(long_lines)} 处超过 100 字符的超长行,影响可读性",
            "suggestion": "拆分长表达式,单行控制在 100 字符以内",
        })
        penalty_by_type["style"] = min(penalty_by_type.get("style", 0) + p("low"), _TYPE_PENALTY_CAP)

    todo_lines = metrics.get("todo_lines") or []
    if todo_lines:
        issues.append({
            "line_start": todo_lines[0], "line_end": todo_lines[-1],
            "severity": "low", "type": "maintainability",
            "message": f"遗留 {len(todo_lines)} 处 TODO/FIXME 未完成",
            "suggestion": "提交作业前处理完所有 TODO,或在报告中说明已知限制",
        })
        penalty_by_type["maintainability"] = min(
            penalty_by_type.get("maintainability", 0) + p("low"), _TYPE_PENALTY_CAP)

    comment_ratio = metrics.get("comment_ratio") or 0.0
    if code_lines > 30 and comment_ratio < 0.05:
        penalty_by_type["maintainability"] = min(
            penalty_by_type.get("maintainability", 0) + round(8 * scale), _TYPE_PENALTY_CAP)
    if (metrics.get("max_complexity") or 0) > 12:
        issues.append({
            "line_start": 0, "line_end": 0,
            "severity": "medium", "type": "maintainability",
            "message": f"最复杂函数的圈复杂度约为 {metrics['max_complexity']},分支过多难以测试",
            "suggestion": "将复杂函数拆分为多个职责单一的子函数",
        })
        penalty_by_type["maintainability"] = min(
            penalty_by_type.get("maintainability", 0) + p("medium"), _TYPE_PENALTY_CAP)

    severity_rank = {"high": 0, "medium": 1, "low": 2}
    issues.sort(key=lambda x: (severity_rank.get(x["severity"], 3), x["line_start"]))
    issues = issues[:10]

    dimensions = []
    for key, name, _ in DIMENSIONS:
        score = max(35, min(98, base - penalty_by_type.get(key, 0)))
        if syntax_error and key == "correctness":
            score = min(score, 40)
        if test_result and test_result.get("ran") and key == "correctness":
            rate = test_result["passed"] / max(test_result["total"], 1)
            score = min(score, round(35 + 60 * rate))
        dimensions.append({
            "key": key, "name": name, "score": score,
            "comment": _dim_comment(key, score, issues),
        })

    overall = 0
    for key, _, weight in DIMENSIONS:
        overall += weight * next(d["score"] for d in dimensions if d["key"] == key)
    overall = round(overall)

    high_n = sum(1 for i in issues if i["severity"] == "high")
    test_head = ""
    if test_result and test_result.get("ran"):
        test_head = f"真机执行 {test_result['passed']}/{test_result['total']} 个测试用例,"
        test_head += ("存在未通过的用例,正确性以此为准;" if test_result["passed"] < test_result["total"]
                      else "全部通过;")
    checked_by = ("静态扫描与真机执行检查" if test_result and test_result.get("ran")
                  else "静态扫描")
    if not issues:
        summary = (f"本次提交 {code_lines} 行 {lang_display} 代码,{test_head}"
                   "结构清晰,未发现明显缺陷,整体质量高于平均水平。")
    else:
        summary = (f"本次提交 {code_lines} 行 {lang_display} 代码,{test_head}"
                   f"{checked_by}共发现 {len(issues)} 处问题(高危 {high_n} 处)。")
        if syntax_error:
            summary += "代码当前存在语法错误无法运行,这是最优先要解决的问题。"
        elif high_n:
            summary += "存在高危问题,涉及安全或正确性,建议优先修复后再提交。"
        else:
            summary += "问题以规范与健壮性为主,逐条按建议修改即可明显提分。"

    highlights = []
    if test_result and test_result.get("ran") and test_result["passed"] == test_result["total"]:
        highlights.append(f"真机测试 {test_result['passed']}/{test_result['total']} 全部通过")
    if comment_ratio >= 0.10:
        highlights.append("注释率较好,关键逻辑有说明")
    if (metrics.get("max_complexity") or 0) <= 8 and (metrics.get("function_count") or 0) > 0:
        highlights.append("函数拆分合理,控制流简单清晰")
    if not any(i["type"] == "security" for i in issues):
        highlights.append("未发现明显安全风险")

    suggestions = []
    if test_issues:
        suggestions.append("优先让未通过的真机测试全部转绿:先在本地复现失败用例,再对照期望输出逐行排查。")
    for key, _, _ in DIMENSIONS:
        if penalty_by_type.get(key, 0) >= 8 and key in _TYPE_ADVICE and key != "bug":
            suggestions.append(_TYPE_ADVICE[key])
    if not suggestions:
        suggestions.append("本组作业完成度较好,可以尝试挑战更优的复杂度与更完整的测试覆盖。")
    suggestions.append("建议每次提交前用 pylint/ruff 自查一遍,把机器能发现的问题提前解决。")

    verdict = "优秀" if overall >= 90 else "良好" if overall >= 75 else "合格" if overall >= 60 else "需改进"
    return {
        "overall": overall, "verdict": verdict, "summary": summary,
        "dimensions": dimensions, "issues": issues,
        "highlights": highlights[:4], "suggestions": suggestions[:4],
    }


def _dim_comment(key: str, score: int, issues: list[dict]) -> str:
    related = [i for i in issues if i["type"] == key]
    if not related:
        return {"correctness": "逻辑正确性未见明显问题", "security": "未发现安全隐患",
                "maintainability": "结构合理,易于维护", "style": "风格符合规范",
                "performance": "未见明显性能问题"}[key]
    if score < 60:
        return f"存在 {len(related)} 处高危问题,需要重点修复" if related[0]["severity"] == "high" \
            else f"存在 {len(related)} 处问题,需要修复"
    return f"有 {len(related)} 处可改进点,详见问题列表"
