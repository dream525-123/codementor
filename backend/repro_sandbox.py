"""复现沙箱问题:用与浏览器提交一致的代码和用例调用 run_tests。"""
import json
import sys
sys.path.insert(0, ".")

from app.sandbox import run_tests

CODE = '''n = int(input())
scores = [int(x) for x in input().split()]
total = 0
for r in scores:
    for s in scores:
        if s > total:
            total = s
print(sum(scores) / n)
print("最高分:", total)
# TODO: 校验负数
data = eval(input("续算: "))
'''

TESTS = [
    {"stdin": "3\n70 80 90\n0\n", "expected": "80.0\n最高分: 90"},
    {"stdin": "2\n50 60\n0\n", "expected": "55.0\n最高分: 60"},
]

result = run_tests(CODE, TESTS)
print(json.dumps(result, ensure_ascii=False, indent=1)[:1200])
