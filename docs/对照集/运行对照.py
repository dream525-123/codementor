"""运行无执行证据对照(为已人工打分的提交补跑配对),并打印指标。

等价于看板上的"③ 运行无执行证据对照"按钮。
"""
import json
import os
import urllib.request

BASE = "http://127.0.0.1:8000"

req = urllib.request.Request(BASE + "/api/eval/ab-run",
                             data=json.dumps({"limit": 50}).encode(),
                             headers={"Content-Type": "application/json"}, method="POST")
print("对照运行:", json.loads(urllib.request.urlopen(req, timeout=300).read()))

summary = json.loads(urllib.request.urlopen(BASE + "/api/eval/summary", timeout=60).read())
print("\n===== 一致性指标 =====")
print("证据锚定组:", summary["anchored"])
print("无执行证据组:", summary["blind"])
print("配对比较:", summary["paired"])
print("评分人:", summary["graders"])
print("结论:", summary["verdict"])
