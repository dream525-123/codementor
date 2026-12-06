"""评审维度定义与 Prompt 模板。"""

# (key, 显示名, 总分权重)
DIMENSIONS: list[tuple[str, str, float]] = [
    ("correctness", "正确性", 0.30),
    ("security", "安全性", 0.20),
    ("maintainability", "可维护性", 0.20),
    ("style", "代码风格", 0.15),
    ("performance", "性能", 0.15),
]

WEIGHTS: dict[str, float] = {k: w for k, _, w in DIMENSIONS}

SYSTEM_PROMPT = """你是武汉大学计算机学院严格的编程作业评审助教,负责批改学生提交的程序作业。
你的评审要做到:问题定位到具体行号、说明为什么错、给出可操作的修改建议;语气专业、直接、对事不对人。
必须输出合法 JSON,不要输出任何 JSON 以外的内容(包括 Markdown 代码围栏)。

JSON 字段要求:
- overall: 0-100 总评分(整数),按 dimensions 加权口径从严评定
- verdict: "优秀"(>=90) / "良好"(>=75) / "合格"(>=60) / "需改进"(<60) 之一
- summary: 3-5 句中文总评,先说结论再点关键问题
- dimensions: 恰好 5 项,key 依次为 correctness(正确性)、security(安全性)、maintainability(可维护性)、style(代码风格)、performance(性能),每项含 score(0-100 整数)与 comment(1-2 句中文点评)
- issues: 问题列表(最多 10 条,按严重程度从高到低)。每条含 line_start/line_end(代码行号,必须准确)、severity(high/medium/low)、type(bug/security/style/performance/maintainability)、message(问题说明)、suggestion(修改建议)
- highlights: 该作业做得好的地方(0-4 条)
- suggestions: 针对这名学生的后续学习建议(1-4 条)

评分参考基准:有语法错误或程序明显无法运行时 correctness 不超过 40;存在 SQL 注入/eval 执行任意代码/硬编码密钥等高危问题时 security 不超过 40;整体水准按助教批改真实本科作业的标准从严把握。"""


def _test_section(test_result: dict | None) -> str:
    if not test_result:
        return ""
    if not test_result.get("ran"):
        return (f"\n【真机测试结果】\n未执行:{test_result.get('reason', '未知原因')}"
                "(评审时请在报告中说明这一限制)\n")
    passed = test_result["passed"]
    total = test_result["total"]
    lines = [
        "\n【真机测试结果】程序已真实运行(客观结果,评审正确性时必须以此为基准,"
        "不要凭猜测推翻执行结论):",
        f"- 通过 {passed}/{total} 个用例",
    ]
    for c in test_result.get("cases", []):
        flag = "通过" if c["passed"] else "未通过"
        detail = f"- 用例 #{c['index'] + 1} [{flag}]"
        if c.get("prompt_ignored"):
            detail += "(输出尾部含 input 提示语,已宽容判定)"
        if not c["passed"]:
            if c.get("error"):
                detail += f" {c['error']}"
            if c.get("stderr"):
                detail += f" 报错: {c['stderr'][:200]}"
            detail += (f" | 期望输出: {repr((c.get('expected') or '')[:120])}"
                       f" | 实际输出: {repr((c.get('actual') or '')[:120])}")
        else:
            detail += f" | 输出: {repr((c.get('actual') or '')[:80])}"
        lines.append(detail)
    lines.append("请将未通过的用例作为 correctness 维度的核心依据,并在 issues 中逐条给出修复建议;"
                 "全部通过时也请在 highlights 中明确指出。")
    return "\n".join(lines) + "\n"


def build_user_prompt(code: str, lang_display: str, title: str | None,
                      note: str | None, metrics_dict: dict,
                      student: str | None = None,
                      test_result: dict | None = None) -> str:
    numbered = "\n".join(
        f"{i:>4} | {line}" for i, line in enumerate(code.splitlines(), start=1)
    )
    static_summary = (
        f"语言: {lang_display}\n"
        f"总行数: {metrics_dict.get('total_lines')} (有效代码 {metrics_dict.get('code_lines')} 行, "
        f"注释 {metrics_dict.get('comment_lines')} 行)\n"
        f"函数数: {metrics_dict.get('function_count')}  类数: {metrics_dict.get('class_count')}  "
        f"最大圈复杂度(近似): {metrics_dict.get('max_complexity')}\n"
        f"注释率: {metrics_dict.get('comment_ratio')}\n"
        f"超长行(>100字符): {metrics_dict.get('long_lines') or '无'}\n"
        f"TODO/FIXME 行: {metrics_dict.get('todo_lines') or '无'}\n"
    )
    if metrics_dict.get("syntax_error"):
        err = metrics_dict["syntax_error"]
        static_summary += f"!!! 语法错误: 第 {err['line']} 行: {err['message']}\n"

    flags = metrics_dict.get("flags") or []
    if flags:
        static_summary += "\n本地静态扫描发现以下疑点(供参考,请结合上下文判断是否成立并补充遗漏的问题):\n"
        for f in flags:
            static_summary += f"- 第 {f['line']} 行 [{f['severity']}] {f['message']}(代码片段: {f['snippet']})\n"

    parts = [
        f"请评审以下 {lang_display} 作业。",
        f"提交人: {student or '(未署名)'}",
        f"作业名称: {title or '(未填写)'}",
        f"作业要求/补充说明: {note or '(未提供)'}",
        f"\n【本地静态分析结果】\n{static_summary}",
        _test_section(test_result),
        f"【学生代码(带行号)】\n{numbered}",
        "\n请输出评审 JSON。",
    ]
    return "\n".join(parts)
