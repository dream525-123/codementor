"""PyMETA 公开基准 · 机制自检工具(差分测试能否复现 OJ 标签)。

⚠️ 口径声明:本脚本不经过码鉴产品管线(不调用 /api/review / app.sandbox / LLM),
它验证的是"沙箱差分测试与 OJ 执行标签的吻合度"这一机制自检,**不作为评审能力证据**。
产品链路的评测见 跑产品对照实验.py(锚定组 vs 无执行证据组,均走真实 /api/review)。
"""
import csv
import json
import os
import random
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CSV = os.path.join(HERE, "test.csv")
TIMEOUT = 6

# 每道题的测试输入(参考答案与学生代码喂同一组输入,做差分)
QUESTION_INPUTS = {
    "sum2": ["3\n4", "9\n10", "0\n5"],
    "leap": ["2024", "2023", "2000", "1900", "2100"],
    "convert": ["15", "5", "10"],
    "ones": ["100010010", "0", "11111"],
    "dict": ["{1:0, 3:1, 5:9, 7:16}", "{0:20, 2:40}", "{}"],
    "sum3": ["1\n2\n3", "6\n7\n8"],
    "fib3": ["0", "5", "7"],
    "debug": [""],
}


def question_key(qid: str, text: str) -> str:
    if "两个值" in text or "两个输入值" in text:
        return "sum2"
    if "闰年" in text:
        return "leap"
    if "convert_num" in text:
        return "convert"
    if "count_ones" in text:
        return "ones"
    if "my_dict" in text:
        return "dict"
    if "三个数" in text or "三个变量" in text:
        return "sum3"
    if "fib_3" in text:
        return "fib3"
    if "语法错误" in text:
        return "debug"
    return "sum2"


def run_once(code: str, stdin: str, td: str, path: str) -> tuple[str, str, int]:
    """运行一段代码,返回 (stdout, stderr, 退出码)。"""
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(code)
    try:
        proc = subprocess.run(
            [sys.executable, "-X", "utf8", "-I", path],
            input=stdin, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=TIMEOUT, cwd=td,
        )
        return proc.stdout or "", proc.stderr or "", proc.returncode
    except subprocess.TimeoutExpired:
        return "", "TimeoutExpired", -9


def norm(text: str) -> str:
    return "\n".join(line.rstrip() for line in (text or "").strip().splitlines()).strip()


def exc_class(stderr: str) -> str:
    tail = stderr.strip().splitlines()[-1] if stderr.strip() else ""
    m = re.match(r"([A-Za-z_]+Error|TimeoutExpired)", tail)
    return m.group(1) if m else "RuntimeError"


def anchored_predict(code: str, reference: str, inputs: list[str]) -> str:
    """证据锚定组预测:编译 → 差分运行 → 分类。"""
    with tempfile.TemporaryDirectory() as td:
        ref_path = os.path.join(td, "reference.py")
        stu_path = os.path.join(td, "student.py")
        compile_ok = True
        compile_err = ""
        for tag, src, path in [("ref", reference, ref_path), ("stu", code, stu_path)]:
            try:
                compile(src, path, "exec")
            except SyntaxError as e:
                compile_err = type(e).__name__
                if tag == "stu":
                    return compile_err  # 语法错误类:SyntaxError/IndentationError/TabError
            except (ValueError,) as e:
                compile_err = "SyntaxError"
                if tag == "stu":
                    return "SyntaxError"
        del compile_ok, compile_err
        mismatch = False
        for stdin in inputs:
            r_out, r_err, r_rc = run_once(reference, stdin, td, ref_path)
            s_out, s_err, s_rc = run_once(code, stdin, td, stu_path)
            if s_rc == -9:
                return "TimeoutError"
            if s_rc != 0:
                return exc_class(s_err)
            if r_rc == -9:
                continue  # 参考答案超时,跳过该输入
            if norm(s_out) != norm(r_out):
                mismatch = True
        return "LogicError" if mismatch else "No error"


def load_and_sample() -> list[dict]:
    rows = list(csv.DictReader(open(CSV, encoding="utf-8")))
    valid = [r for r in rows
             if r["studentAnswer"].strip()
             and r["studentAnswer"].strip() != r["answer_preload"].strip()
             and question_key(r["questionId"], r["question"]) != "debug"]

    def label(r):
        return "LogicError" if r["all_errortype"] == "No error" and r["all_errortype2"] == "LogicError" \
            else r["all_errortype"]

    buckets: dict[str, list] = {}
    for r in valid:
        buckets.setdefault(label(r), []).append(r)

    want = {"No error": 30, "LogicError": 35, "SyntaxError": 12, "IndentationError": 5,
            "NameError": 8, "TypeError": 6, "KeyError": 3, "UnboundLocalError": 4,
            "ValueError": 2, "RuntimeError": 2, "AttributeError": 2, "IndexError": 2,
            "EOFError": 2, "RecursionError": 1}
    random.seed(2026)  # 可复现抽样
    sample = []
    for lab, n in want.items():
        pool = buckets.get(lab, [])
        sample += random.sample(pool, min(n, len(pool)))
    for r in sample:
        r["_label"] = label(r)
        r["_inputs"] = QUESTION_INPUTS[question_key(r["questionId"], r["question"])]
        r["_reference"] = r["exceptedAnswer"]
    return sample


def main() -> None:
    sample = load_and_sample()
    print(f"抽样 {len(sample)} 份(覆盖 {len(set(r['_label'] for r in sample))} 类标签)\n")
    results = []
    correct = binary_correct = 0
    per_class: dict[str, list[int]] = {}
    for i, r in enumerate(sample, 1):
        pred = anchored_predict(r["studentAnswer"], r["_reference"], r["_inputs"])
        ok = pred == r["_label"]
        correct += ok
        truth_is_err = r["_label"] != "No error"
        pred_is_err = pred != "No error"
        binary_correct += truth_is_err == pred_is_err
        c = per_class.setdefault(r["_label"], [0, 0])
        c[0] += ok
        c[1] += 1
        results.append({
            "row": r["Unnamed: 0"], "questionId": r["questionId"],
            "label": r["_label"], "predicted": pred, "match": ok,
            "student_code": r["studentAnswer"], "reference": r["_reference"],
            "inputs": r["_inputs"],
        })
        print(f"[{i:>2}/{len(sample)}] 真值={r['_label']:<18} 预测={pred:<18} {'PASS' if ok else 'MISS'}")

    print("\n===== 证据锚定组(沙箱差分测试) vs PyMETA 官方 OJ 标签 =====")
    print(f"样本数: {len(sample)}(真实学生提交,分层抽样,seed=2026 可复现)")
    print(f"全类诊断一致率: {correct}/{len(sample)} = {correct / len(sample):.1%}")
    print(f"二分类(有无错误)准确率: {binary_correct}/{len(sample)} = {binary_correct / len(sample):.1%}")
    for lab, (ok, n) in sorted(per_class.items(), key=lambda kv: -kv[1][1]):
        print(f"  {lab:<18} {ok}/{n}")

    out = os.path.join(HERE, "结果-证据锚定组.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump({
            "dataset": "CircleCat/pymeta (test.csv, CC BY-NC 4.0)",
            "sample_size": len(sample), "seed": 2026,
            "exact_match": {"correct": correct, "n": len(sample),
                            "rate": round(correct / len(sample), 4)},
            "binary": {"correct": binary_correct, "n": len(sample),
                       "rate": round(binary_correct / len(sample), 4)},
            "per_class": {k: {"match": v[0], "n": v[1]} for k, v in per_class.items()},
            "details": results,
        }, f, ensure_ascii=False, indent=1)
    print("\n结果已写入:", out)


if __name__ == "__main__":
    main()
