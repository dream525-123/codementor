"""把评分人填好的 盲打表.csv 回填到平台(人工分 + 评分人署名),然后自动运行无执行证据对照。

前置:服务已启动(http://127.0.0.1:8000);盲打表.csv 的"人工评分"与"评分人"列已填写。
"""
import csv
import json
import os
import urllib.request

BASE = "http://127.0.0.1:8000"
HERE = os.path.dirname(os.path.abspath(__file__))

mapping = {m["sid"]: m["id"] for m in
           json.load(open(os.path.join(HERE, "编号映射.json"), encoding="utf-8"))}

rows = []
with open(os.path.join(HERE, "盲打表.csv"), encoding="utf-8-sig") as f:
    for line in csv.DictReader(f):
        sid = (line.get("编号") or "").strip()
        score = (line.get("人工评分(0-100)") or "").strip()
        grader = (line.get("评分人") or "").strip()
        if sid in mapping and score:
            rows.append({"id": mapping[sid], "human_score": int(float(score)),
                         "grader": grader or None})

if not rows:
    raise SystemExit("盲打表中没有找到已填写的人工分 —— 请确认评分列已填。")

req = urllib.request.Request(BASE + "/api/eval/import",
                             data=json.dumps({"rows": rows}).encode(),
                             headers={"Content-Type": "application/json"}, method="POST")
print("回填:", json.loads(urllib.request.urlopen(req, timeout=60).read()))

req = urllib.request.Request(BASE + "/api/eval/ab-run",
                             data=json.dumps({"limit": 50}).encode(),
                             headers={"Content-Type": "application/json"}, method="POST")
print("无执行证据对照:", json.loads(urllib.request.urlopen(req, timeout=300).read()))

summary = json.loads(urllib.request.urlopen(BASE + "/api/eval/summary", timeout=60).read())
print("\n===== 一致性指标 =====")
print("证据锚定组:", summary["anchored"])
print("无执行证据组:", summary["blind"])
print("配对比较:", summary["paired"])
print("评分人:", summary["graders"])
print("结论:", summary["verdict"])
print("\n打开看板(http://127.0.0.1:8000/class)截图进 PPT 第 7 页。")
