"""编程语言识别:优先按文件扩展名,其次按代码特征正则打分。"""
import re

# key -> (显示名, 扩展名集合)
LANGUAGES: dict[str, tuple[str, set[str]]] = {
    "python": ("Python", {".py", ".pyw"}),
    "java": ("Java", {".java"}),
    "cpp": ("C/C++", {".c", ".cc", ".cpp", ".cxx", ".h", ".hpp"}),
    "javascript": ("JavaScript/TypeScript", {".js", ".mjs", ".cjs", ".ts", ".jsx", ".tsx"}),
    "go": ("Go", {".go"}),
    "rust": ("Rust", {".rs"}),
}

_EXT_MAP = {ext: lang for lang, (_, exts) in LANGUAGES.items() for ext in exts}

_CONTENT_CHECKS: list[tuple[str, list[str]]] = [
    ("python", [r"^\s*def \w+\s*\(", r"^\s*import \w+", r"^\s*from \w+ import", r"print\(", r"^\s*if .*:\s*$"]),
    ("java", [r"\bpublic\s+class\b", r"\bSystem\.out\.print", r"\bprivate\s+\w+\s+\w+;", r"\bvoid\s+main\b"]),
    ("cpp", [r"#include\s*[<\"]", r"\bstd::\w+", r"\bint\s+main\s*\(", r"\bprintf\s*\("]),
    ("javascript", [r"\bfunction\s+\w+\s*\(", r"\bconst\s+\w+\s*=", r"console\.log\(", r"^\s*import .* from"]),
    ("go", [r"\bpackage\s+main\b", r"\bfunc\s+\w+\(", r"\bfmt\.Print", r":=\s"]),
    ("rust", [r"\bfn\s+\w+\s*\(", r"\blet\s+mut\b", r"println!\(", r"->\s*Result<"]),
]


def detect_language(code: str, filename: str = "") -> tuple[str, str]:
    """返回 (语言 key, 显示名)。无法判断时按 Python 兜底。"""
    if filename and "." in filename:
        ext = "." + filename.rsplit(".", 1)[-1].lower()
        if ext in _EXT_MAP:
            lang = _EXT_MAP[ext]
            return lang, LANGUAGES[lang][0]

    best_lang, best_score = "", 0
    for lang, patterns in _CONTENT_CHECKS:
        score = sum(1 for p in patterns if re.search(p, code, re.M))
        if score > best_score:
            best_lang, best_score = lang, score
    if not best_lang:
        best_lang = "python"
    return best_lang, LANGUAGES[best_lang][0]
