"""静态分析:文本统计 + 语言特定指标 + 常见问题快速标记(纯标准库,无外部依赖)。"""
from __future__ import annotations

import ast
import re
from dataclasses import dataclass, field, asdict

LONG_LINE_LIMIT = 100


@dataclass
class Metrics:
    language: str
    language_display: str
    total_lines: int = 0
    code_lines: int = 0
    comment_lines: int = 0
    blank_lines: int = 0
    comment_ratio: float = 0.0
    max_line_length: int = 0
    long_lines: list[int] = field(default_factory=list)  # 超长行行号
    todo_lines: list[int] = field(default_factory=list)  # TODO/FIXME 行号
    max_indent: int = 0  # 最大缩进深度(列数)
    function_count: int = 0
    class_count: int = 0
    import_count: int = 0
    max_complexity: int = 0  # 最大圈复杂度(近似)
    syntax_error: dict | None = None  # {"line": int, "message": str}
    flags: list[dict] = field(default_factory=list)  # 快速问题标记

    def to_dict(self) -> dict:
        return asdict(self)


# ---------------------------------------------------------------------------
# 快速问题标记:(key, 适用语言(None=全部), severity, 问题类型, 说明, 建议, 正则)
# ---------------------------------------------------------------------------
_FLAG_RULES: list[tuple[str, str | None, str, str, str, str, str]] = [
    ("eval_use", "python", "high", "security",
     "使用了 eval(),存在任意代码执行风险",
     "解析结构化数据请使用 json.loads();确需动态执行时必须严格校验并沙箱隔离",
     r"\beval\s*\("),
    ("exec_use", "python", "high", "security",
     "使用了 exec(),可执行任意代码,属于高危操作",
     "移除 exec,改用显式的分支或映射表分发逻辑",
     r"\bexec\s*\("),
    ("bare_except", "python", "high", "bug",
     "裸 except 会吞掉包括 KeyboardInterrupt 在内的所有异常,掩盖真实错误",
     "改为 except SpecificException as e,并记录或处理异常",
     r"except\s*:"),
    ("hardcoded_secret", None, "high", "security",
     "疑似硬编码密码/密钥,提交到代码仓库会造成泄露",
     "改用环境变量或配置中心读取敏感信息",
     r"(?i)\b(password|passwd|secret|api_key|access_token)\s*=\s*[\"'][^\"']{4,}[\"']"),
    ("sql_concat", None, "high", "security",
     "疑似 SQL 字符串拼接,存在 SQL 注入风险",
     "使用参数化查询(prepared statement)替代字符串拼接",
     r"(?i)\b(select|insert\s+into|update|delete\s+from)\b[^;\"\n]{0,80}(?:%s|\+\s*\w|\.format\s*\(|\{|\bf[\"'])"),
    ("mutable_default", "python", "medium", "bug",
     "可变对象([]/{})作为函数默认参数,多次调用间会共享状态",
     "默认值改为 None,函数体内再创建新对象",
     r"def\s+\w+\s*\([^)]*=\s*(\[\s*\]|\{\s*\})"),
    ("empty_catch", None, "medium", "bug",
     "空的 catch 块会静默吞掉异常,出错时难以排查",
     "至少记录日志或向上抛出异常",
     r"catch\s*\([^)]*\)\s*\{\s*\}"),
    ("global_kw", "python", "medium", "maintainability",
     "使用 global 修改模块级状态,增加耦合、难以测试",
     "改为参数传入/返回值传出,或封装成类",
     r"\bglobal\s+\w+"),
    ("eq_none", None, "low", "style",
     "应使用 is None / is not None 与 None 比较",
     "将 == None 改为 is None,!= None 改为 is not None",
     r"[=!]=\s*None\b"),
    ("while_true", None, "low", "performance",
     "while True 死循环,需确认退出条件清晰且不会阻塞主线程",
     "明确循环退出条件,长时间任务考虑异步或线程池",
     r"while\s+(?:True|\(\s*1\s*\)|1\s*==\s*1)\s*[:{]"),
    ("debug_output", None, "low", "style",
     "遗留调试输出,正式提交前应移除或改用日志",
     "删除调试打印,或统一替换为 logging 模块",
     r"\bconsole\.log\s*\(|\bSystem\.out\.print(?:ln)?\s*\(|\bprintf\s*\("),
    ("sleep_call", None, "low", "performance",
     "固定 sleep 等待通常不可靠,建议改用事件/条件等待",
     "用定时器、事件回调或同步原语替代固定延时",
     r"\b(?:time\.sleep|Thread\.sleep|sleep)\s*\(\s*\d+"),
    ("js_var", "javascript", "low", "style",
     "使用 var 声明变量存在变量提升陷阱",
     "改用 let/const",
     r"\bvar\s+\w+"),
]


def _line_of_offset(code: str, offset: int) -> int:
    return code.count("\n", 0, offset) + 1


def _text_metrics(code: str, m: Metrics, comment_re: str) -> None:
    lines = code.splitlines()
    m.total_lines = len(lines)
    for i, line in enumerate(lines, start=1):
        stripped = line.strip()
        if not stripped:
            m.blank_lines += 1
        elif re.match(comment_re, stripped):
            m.comment_lines += 1
        if len(line.rstrip()) > LONG_LINE_LIMIT:
            m.long_lines.append(i)
        if re.search(r"\b(TODO|FIXME|XXX|HACK)\b", line):
            m.todo_lines.append(i)
        indent = len(line) - len(line.lstrip(" "))
        m.max_indent = max(m.max_indent, indent)
    m.code_lines = m.total_lines - m.blank_lines - m.comment_lines
    m.max_line_length = max((len(l.rstrip()) for l in lines), default=0)
    if m.code_lines > 0:
        m.comment_ratio = round(m.comment_lines / m.code_lines, 3)


def _python_specific(code: str, m: Metrics) -> None:
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        m.syntax_error = {"line": e.lineno or 0, "message": e.msg or "语法错误"}
        return
    nodes = list(ast.walk(tree))
    funcs = [n for n in nodes if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    m.function_count = len(funcs)
    m.class_count = sum(isinstance(n, ast.ClassDef) for n in nodes)
    m.import_count = sum(isinstance(n, (ast.Import, ast.ImportFrom)) for n in nodes)

    def complexity(fn) -> int:
        score = 1
        for n in ast.walk(fn):
            if isinstance(n, (ast.If, ast.For, ast.While, ast.AsyncFor, ast.ExceptHandler,
                              ast.With, ast.AsyncWith, ast.Assert, ast.IfExp, ast.Match)):
                score += 1
            elif isinstance(n, ast.BoolOp):
                score += max(len(n.values) - 1, 0)
            elif isinstance(n, ast.comprehension):
                score += 1
        return score

    m.max_complexity = max((complexity(f) for f in funcs), default=0)


def _generic_specific(code: str, m: Metrics) -> None:
    branches = len(re.findall(r"\b(if|else\s+if|elif|for|while|case|catch)\b", code))
    m.function_count = len(re.findall(
        r"\bdef\s+\w+|\bfunction\s+\w+|\bfn\s+\w+|\bfunc\s+\w+|\)\s*(?:->\s*[\w<>\[\]]+\s*)?\{", code))
    m.class_count = len(re.findall(r"\bclass\s+\w+", code))
    m.import_count = len(re.findall(r"#include|^\s*import\s|^\s*from\s|package\s+\w+", code, re.M))
    if m.function_count > 0:
        m.max_complexity = max(1, round(branches / m.function_count))


_COMMENT_RE = {
    "python": r"^#",
    "cpp": r"^(//|/\*|\*)",
    "java": r"^(//|/\*|\*)",
    "javascript": r"^(//|/\*|\*)",
    "go": r"^(//|/\*|\*)",
    "rust": r"^(//|/\*|\*)",
}


def analyze(code: str, lang: str, lang_display: str) -> Metrics:
    m = Metrics(language=lang, language_display=lang_display)
    _text_metrics(code, m, _COMMENT_RE.get(lang, r"^(//|/\*|\*)"))
    if lang == "python":
        _python_specific(code, m)
    else:
        _generic_specific(code, m)

    seen: set[str] = set()
    for key, only_lang, severity, itype, message, suggestion, pattern in _FLAG_RULES:
        if only_lang and only_lang != lang:
            continue
        count = 0
        for match in re.finditer(pattern, code):
            line = _line_of_offset(code, match.start())
            m.flags.append({
                "key": key, "line": line, "severity": severity, "type": itype,
                "message": message, "suggestion": suggestion,
                "snippet": match.group(0)[:80],
            })
            count += 1
            if count >= 3:
                break
        if count:
            seen.add(key)
    return m


# 静态规则 key → 展示名(与 _FLAG_RULES 对应;班级看板与成长档案共用)
FLAG_LABELS = {
    "eval_use": "使用 eval()",
    "exec_use": "使用 exec()",
    "bare_except": "裸 except 吞异常",
    "hardcoded_secret": "硬编码密码/密钥",
    "sql_concat": "SQL 字符串拼接",
    "mutable_default": "可变对象默认参数",
    "empty_catch": "空 catch 块",
    "global_kw": "滥用 global",
    "eq_none": "用 == 比较 None",
    "while_true": "while True 死循环",
    "debug_output": "遗留调试输出",
    "sleep_call": "固定 sleep 等待",
    "js_var": "var 声明(应为 let/const)",
}
