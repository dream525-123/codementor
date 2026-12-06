"""真机测试沙箱:受限 subprocess 逐用例运行学生代码,用执行结果说话。

说明:每个用例独立进程、限时 5 秒、`-I` 隔离模式 + `-X utf8` 统一编码,
工作目录为一次性临时目录。定位为本地教学演示环境,未做系统级资源隔离。
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time

DEFAULT_TIMEOUT_S = 5.0
MAX_TOTAL_S = 30.0
MAX_OUTPUT = 2000


def _compare(expected: str | None, actual: str | None) -> tuple[bool, bool]:
    """对比期望与实际输出。返回 (是否通过, 是否因忽略行尾提示语而通过)。

    学生写 input("提示: ") 时,提示语会混入 stdout 的行尾;
    若去掉最后一段未以换行结尾的残缺行后与期望一致,则宽容判定为通过。
    """
    e = (expected or "").strip()
    a = (actual or "").strip()
    if not e:
        return a == "", False
    if a == e:
        return True, False
    nl = a.rfind("\n")
    if nl != -1:
        tail = a[nl + 1:].strip()
        if tail and "\n" not in tail and a[:nl].strip() == e:
            return True, True
    return False, False


def run_tests(code: str, tests: list[dict], timeout_s: float = DEFAULT_TIMEOUT_S) -> dict:
    """逐用例运行,返回 {ran, passed, total, cases[], elapsed_ms}。"""
    cases: list[dict] = []
    started_all = time.perf_counter()

    child_env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}

    with tempfile.TemporaryDirectory() as td:
        path = os.path.join(td, "submission.py")
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(code)

        for i, t in enumerate(tests):
            remaining = MAX_TOTAL_S - (time.perf_counter() - started_all)
            if remaining <= 0.3:
                cases.append({
                    "index": i, "passed": False, "prompt_ignored": False,
                    "stdin": t.get("stdin", ""), "expected": t.get("expected", ""),
                    "actual": "", "stderr": "", "error": "总时限耗尽,后续用例未执行",
                    "returncode": None, "duration_ms": 0,
                })
                continue

            started = time.perf_counter()
            try:
                proc = subprocess.run(
                    [sys.executable, "-X", "utf8", "-I", path],
                    input=t.get("stdin", ""),
                    capture_output=True,
                    encoding="utf-8", errors="replace",
                    timeout=min(timeout_s, remaining),
                    cwd=td,
                    env=child_env,
                )
                actual = proc.stdout or ""
                duration = int((time.perf_counter() - started) * 1000)
                passed, prompt_ignored = _compare(t.get("expected"), actual)
                cases.append({
                    "index": i, "passed": passed, "prompt_ignored": prompt_ignored,
                    "stdin": t.get("stdin", ""), "expected": t.get("expected", ""),
                    "actual": actual[:MAX_OUTPUT],
                    "stderr": (proc.stderr or "")[:600],
                    "error": "" if proc.returncode == 0 else f"进程退出码 {proc.returncode}",
                    "returncode": proc.returncode,
                    "duration_ms": duration,
                })
            except subprocess.TimeoutExpired:
                cases.append({
                    "index": i, "passed": False, "prompt_ignored": False,
                    "stdin": t.get("stdin", ""), "expected": t.get("expected", ""),
                    "actual": "", "stderr": "",
                    "error": f"运行超时(>{timeout_s:.0f}s),可能存在死循环或阻塞输入",
                    "returncode": None,
                    "duration_ms": int(timeout_s * 1000),
                })

    passed_count = sum(1 for c in cases if c["passed"])
    return {
        "ran": True,
        "passed": passed_count,
        "total": len(tests),
        "cases": cases,
        "elapsed_ms": int((time.perf_counter() - started_all) * 1000),
    }
