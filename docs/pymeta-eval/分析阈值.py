"""阈值分析:真实模型口径下,依据四组均值分布的分离点确定检出阈值。

读取 跑产品对照实验.py 的结果 JSON(逐样本 correctness 锚定/无执行证据 + OJ 真值分组),
输出:组均值、分离点阈值、各阈值下的两组检出率、推荐口径(供 PPT 引用)。
"""
import json
import os
import statistics

HERE = os.path.dirname(os.path.abspath(__file__))
res = json.load(open(os.path.join(HERE, "结果-产品链路对照.json"), encoding="utf-8"))
details = res["details"]

a_noerr = [d["correctness_anchored"] for d in details if d["group"] == "无错误"]
a_logic = [d["correctness_anchored"] for d in details if d["group"] == "逻辑错误"]
a_rt = [d["correctness_anchored"] for d in details if d["group"] == "运行时错误"]
a_syn = [d["correctness_anchored"] for d in details if d["group"] == "语法错误"]

print("===== 锚定组分组分布(真实模型口径) =====")
for name, vals in [("无错误", a_noerr), ("逻辑错误", a_logic), ("运行时错误", a_rt), ("语法错误", a_syn)]:
    if vals:
        print(f"{name}: n={len(vals)} 均值={statistics.mean(vals):.1f} "
              f"中位={statistics.median(vals):.1f} 范围={min(vals):.0f}~{max(vals):.0f}")

# 分离点:无错误组均值 与 逻辑错误组均值 的中点
sep = (statistics.mean(a_noerr) + statistics.mean(a_logic)) / 2
threshold = round(sep)
print(f"\n分离点阈值(无错误均值与逻辑错误均值的中点): {threshold}")

print("\n===== 阈值敏感性扫描(锚定组 vs 无执行证据组 检出率) =====")
for t in range(50, 95, 5):
    a_ok = sum(1 for d in details if (d["correctness_anchored"] < t) == (d["group"] != "无错误"))
    b_ok = sum(1 for d in details if (d["correctness_blind"] < t) == (d["group"] != "无错误"))
    print(f"阈值 {t}: 锚定 {a_ok}/{len(details)} = {a_ok/len(details):.1%} | "
          f"无执行证据 {b_ok}/{len(details)} = {b_ok/len(details):.1%} | "
          f"差值 {(a_ok - b_ok)/len(details):+.1%}")

print("\n===== 推荐口径(阈值 = 分离点) =====")
a_ok = sum(1 for d in details if (d["correctness_anchored"] < threshold) == (d["group"] != "无错误"))
b_ok = sum(1 for d in details if (d["correctness_blind"] < threshold) == (d["group"] != "无错误"))
n = len(details)
print(f"证据锚定组检出率: {a_ok}/{n} = {a_ok/n:.1%}")
print(f"无执行证据组检出率: {b_ok}/{n} = {b_ok/n:.1%}")
print(f"差值: {(a_ok - b_ok)/n:+.1%} 个百分点")
print(f"\nPPT 口径:阈值 {threshold} 依据真实模型四组分布的分离点确定(无错误组均值 "
      f"{statistics.mean(a_noerr):.0f} 与 逻辑错误组均值 {statistics.mean(a_logic):.0f} 的中点)")
