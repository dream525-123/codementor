"""PyMETA 公开基准 · 产品链路对照实验(证据锚定组 vs 无执行证据组,均走真实 /api/review)。

与 跑锚定诊断.py 的区别(诚实声明):
  跑锚定诊断.py 是"机制自检"(差分测试能否复现 OJ 标签),不经过产品,不作为评审能力证据。
  本脚本才是核心主张的验证:同一批真实学生提交,
    - 证据锚定组:/api/review + PyMETA 参考答案生成的测试用例(执行证据注入)
    - 无执行证据组:/api/review + blind=true(不注入执行结果)
  比较两组 correctness 维度分与官方 OJ 标签的吻合度(二分类检出率 + 分组均值分离度)。

口径说明:当前平台为 Mock 规则评审(未配置模型 Key)。本实验证明的是
"执行证据注入机制"对正确性判定的增益;配置 LLM_API_KEY 后同一脚本可直接复跑,得到含真实模型的口径。
"""
import csv
import json
import os
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from 跑锚定诊断 import load_and_sample, run_once, norm, QUESTION_INPUTS  # noqa: E402

BASE = "http://127.0.0.1:8000"
THRESHOLD = 75  # correctness < 75 判定为"存在错误"(Mock 口径:测试未全过 ≤65,语法 ≤40,全过 90)


def call(path, payload):
    data = json.dumps(payload).encode()
    req = urllib.request.Request(BASE + path, data=data,
                                 headers={"Content-Type": "application/json"}, method="POST")
    return json.loads(urllib.request.urlopen(req, timeout=180).read())


def build_tests(reference: str, inputs: list[str]) -> list[dict]:
    """用数据集参考答案生成测试用例(期望输出 = 参考答案真实运行结果)。"""
    import tempfile
    tests = []
    with tempfile.TemporaryDirectory() as td:
        path = os.path.join(td, "reference.py")
        for stdin in inputs:
            out, err, rc = run_once(reference, stdin, td, path)
            if rc == -9 or rc != 0:
                continue  # 参考答案在该输入下异常/超时,跳过(不造非法期望)
            tests.append({"stdin": stdin, "expected": norm(out)})
    return tests


def truth_group(r: dict) -> str:
    if r["all_errortype"] in ("SyntaxError", "IndentationError", "TabError"):
        return "语法错误"
    if r["all_errortype"] != "No error":
        return "运行时错误"
    if r["all_errortype2"] == "LogicError":
        return "逻辑错误"
    return "无错误"


def main() -> None:
    sample = load_and_sample()
    print(f"抽样 {len(sample)} 份,开始走产品链路(锚定组含沙箱执行,预计数分钟)...\n")

    results = []
    for i, r in enumerate(sample, 1):
        tests = build_tests(r["exceptedAnswer"], r["_inputs"])
        common = {"code": r["studentAnswer"], "student": f"PyMETA-{i:03d}",
                  "title": f"PyMETA 对照 · {truth_group(r)}",
                  "filename": f"pymeta_{r['Unnamed: 0']}.py"}
        anchored = call("/api/review", {**common, "tests": tests})
        blind = call("/api/review", {**common, "blind": True})
        ca = anchored["result"]["dimensions"][0]["score"]  # correctness
        cb = blind["result"]["dimensions"][0]["score"]
        group = truth_group(r)
        results.append({
            "row": r["Unnamed: 0"], "group": group,
            "label": r["_label"], "tests": f"{len(tests)}条",
            "correctness_anchored": ca, "correctness_blind": cb,
            "review_id_anchored": anchored["id"], "review_id_blind": blind["id"],
        })
        print(f"[{i:>3}/{len(sample)}] {group:<6} 锚定={ca:<3} 无执行证据={cb:<3} 测试={len(tests)}条")

    # ---- 指标 ----
    def detect_acc(key):
        ok = sum(1 for x in results
                 if (x[key] < THRESHOLD) == (x["group"] != "无错误"))
        return ok, len(results)

    a_ok, n = detect_acc("correctness_anchored")
    b_ok, _ = detect_acc("correctness_blind")

    def group_mean(key):
        out = {}
        for g in ["语法错误", "运行时错误", "逻辑错误", "无错误"]:
            vals = [x[key] for x in results if x["group"] == g]
            out[g] = round(sum(vals) / len(vals), 1) if vals else None
        return out

    means_a, means_b = group_mean("correctness_anchored"), group_mean("correctness_blind")
    syntax_a = sum(1 for x in results if x["group"] == "语法错误" and x["correctness_anchored"] <= 40)
    syntax_n = sum(1 for x in results if x["group"] == "语法错误")

    print("\n===== 产品链路对照实验(真实 /api/review,Mock 规则口径) =====")
    print(f"样本: {n} 份 PyMETA 真实学生提交 | 判定阈值: correctness < {THRESHOLD} → 存在错误")
    print(f"证据锚定组  二分类检出率: {a_ok}/{n} = {a_ok / n:.1%}")
    print(f"无执行证据组 二分类检出率: {b_ok}/{n} = {b_ok / n:.1%}")
    print(f"锚定组分组均值: {means_a}")
    print(f"无执行证据组均值: {means_b}")
    print(f"语法错误识别(锚定组 ≤40): {syntax_a}/{syntax_n}")

    out = os.path.join(HERE, "结果-产品链路对照.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump({
            "pipeline": "真实 /api/review(Mock 规则口径,LLM_API_KEY 配置后可直接复跑)",
            "threshold": THRESHOLD, "n": n,
            "detection": {"anchored": {"ok": a_ok, "n": n, "rate": round(a_ok / n, 4)},
                          "blind": {"ok": b_ok, "n": n, "rate": round(b_ok / n, 4)}},
            "group_means": {"anchored": means_a, "blind": means_b},
            "syntax_capped": {"anchored": f"{syntax_a}/{syntax_n}"},
            "details": results,
        }, f, ensure_ascii=False, indent=1)
    print("\n结果已写入:", out)


if __name__ == "__main__":
    main()
