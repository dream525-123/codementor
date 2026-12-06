"""端到端冒烟测试 v2:真机测试沙箱 + 查重 + 成长档案 + 班级看板。"""
import json
import urllib.request

BASE = "http://127.0.0.1:8000"


def call(path, payload=None, method=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(
        BASE + path, data=data,
        headers={"Content-Type": "application/json"},
        method=method or ("POST" if data else "GET"),
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read())


GOOD_CODE = '''n = int(input())
scores = [int(x) for x in input().split()]
print(sum(scores) / n)
'''

# 1. 真机测试:1 通过 + 1 失败
r1 = call("/api/review", {
    "code": GOOD_CODE, "title": "成绩均值计算", "student": "张三", "filename": "avg.py",
    "tests": [
        {"stdin": "3\n70 80 90\n", "expected": "80.0"},
        {"stdin": "2\n50 60\n", "expected": "60.0"},
    ],
})
tr = r1["test_result"]
print("== 真机测试 ==", f"通过 {tr['passed']}/{tr['total']}, 耗时 {tr['elapsed_ms']}ms")
for c in tr["cases"]:
    print(f"  用例#{c['index']+1} {'PASS' if c['passed'] else 'FAIL'} "
          f"期望={c['expected']!r} 实际={c['actual']!r} {c.get('error','')}")
print("正确性得分:", next(d["score"] for d in r1["result"]["dimensions"] if d["key"] == "correctness"))

# 2. 同代码不同学生 → 查重命中
r2 = call("/api/review", {"code": GOOD_CODE, "title": "成绩均值计算", "student": "李四"})
sim = call(f"/api/reviews/{r2['id']}/similar")
print("== 查重 ==", [(m["student"], m["similarity"], len(m["blocks"])) for m in sim["matches"]])

# 3. 张三修改后重交 → 成长档案
r3 = call("/api/review", {
    "code": GOOD_CODE + "\n",
    "title": "成绩均值计算", "student": "张三",
})
growth = call(f"/api/reviews/{r3['id']}/growth")
print("== 成长档案 == 与上次差值:", growth["delta"], "| 历史提交:", len(growth["siblings"]))

# 4. 班级看板
s = call("/api/stats/class")
print("== 班级看板 ==", f"提交 {s['total']} 份 / {s['students_count']} 人 / 均分 {s['avg_overall']}")
print("  分数分布:", [(d["label"], d["count"]) for d in s["distribution"]])
print("  高频问题:", [(f["label"], f["pct"]) for f in s["top_flags"]])

brief = call("/api/stats/brief", {})
print("== AI 讲评要点 ==")
for p in brief["points"]:
    print("  ·", p)
