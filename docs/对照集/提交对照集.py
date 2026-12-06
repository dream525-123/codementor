"""人工对照集:20 份代码(10 正确 / 5 有 bug / 5 有安全问题)提交入库 + 生成盲打表。

用法:
  python 提交对照集.py            # 提交 20 份到平台,生成 编号映射.json 与 盲打表.csv
  (评分人填完 盲打表.csv 后)运行 scripts 导入:见 执行手册
"""
import csv
import json
import os
import urllib.request

BASE = "http://127.0.0.1:8000"
OUT = os.path.dirname(os.path.abspath(__file__))


def call(path, payload=None, method=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(BASE + path, data=data,
                                 headers={"Content-Type": "application/json"},
                                 method=method or ("POST" if data else "GET"))
    return json.loads(urllib.request.urlopen(req, timeout=120).read())


S = []

# ---------- 正确组 C01-C10 ----------
S += [
    ("S01", "平均分与最高分", '''# 成绩统计:读入 n 与 n 个成绩,输出平均分与最高分(处理空输入)
def main():
    line = input("n: ").strip()
    if not line:
        print("无输入")
        return
    n = int(line)
    if n <= 0:
        print("无成绩")
        return
    scores = [int(x) for x in input("scores: ").split()]
    print(f"{sum(scores) / len(scores):g}")
    print(f"最高分: {max(scores)}")

main()
''', [{"stdin": "3\n70 80 90\n", "expected": "80\n最高分: 90"},
      {"stdin": "1\n0\n", "expected": "0\n最高分: 0"}]),
    ("S02", "质数判断", '''# 质数判断:处理小于 2 的边界
def is_prime(n):
    if n < 2:
        return False
    i = 2
    while i * i <= n:
        if n % i == 0:
            return False
        i += 1
    return True

def main():
    n = int(input())
    print("是质数" if is_prime(n) else "不是质数")

main()
''', [{"stdin": "9\n", "expected": "不是质数"},
      {"stdin": "2\n", "expected": "是质数"}]),
    ("S03", "斐波那契前 N 项", '''# 输出斐波那契前 n 项(n<=0 时输出 无)
def main():
    n = int(input())
    if n <= 0:
        print("无")
        return
    a, b = 1, 1
    out = []
    for _ in range(n):
        out.append(str(a))
        a, b = b, a + b
    print(" ".join(out))

main()
''', [{"stdin": "5\n", "expected": "1 1 2 3 5"},
      {"stdin": "1\n", "expected": "1"}]),
    ("S04", "字符串反转", '''# 反转输入的一行文本(空行也正确处理)
def main():
    text = input()
    print(text[::-1] if text else "(空)")

main()
''', [{"stdin": "whu\n", "expected": "uhw"},
      {"stdin": "\n", "expected": "(空)"}]),
    ("S05", "冒泡排序(升序)", '''# 冒泡排序:读入 n 与整数列表,升序输出
def bubble(arr):
    arr = list(arr)
    for i in range(len(arr) - 1):
        for j in range(len(arr) - 1 - i):
            if arr[j] > arr[j + 1]:
                arr[j], arr[j + 1] = arr[j + 1], arr[j]
    return arr

def main():
    input()
    arr = [int(x) for x in input().split()]
    print(" ".join(str(x) for x in bubble(arr)))

main()
''', [{"stdin": "3\n3 1 2\n", "expected": "1 2 3"},
      {"stdin": "1\n7\n", "expected": "7"}]),
    ("S06", "元音统计", '''# 统计一行文本中的元音字母个数(大小写均计)
VOWELS = set("aeiouAEIOU")

def main():
    text = input()
    print(sum(1 for ch in text if ch in VOWELS))

main()
''', [{"stdin": "Hello WHU\n", "expected": "3"},
      {"stdin": "xyz\n", "expected": "0"}]),
    ("S07", "安全除法计算器", '''# 读入两个数,输出商;除数为 0 时给出提示
def main():
    a = float(input())
    b = float(input())
    if b == 0:
        print("除数不能为0")
        return
    print(f"{a / b:g}")

main()
''', [{"stdin": "7\n2\n", "expected": "3.5"},
      {"stdin": "5\n0\n", "expected": "除数不能为0"}]),
    ("S08", "最大公约数", '''# 辗转相除法求最大公约数(处理 0 的情况)
def gcd(a, b):
    a, b = abs(a), abs(b)
    while b:
        a, b = b, a % b
    return a

def main():
    a, b = int(input()), int(input())
    print(gcd(a, b) if a or b else "未定义")

main()
''', [{"stdin": "12\n18\n", "expected": "6"},
      {"stdin": "0\n5\n", "expected": "5"}]),
    ("S09", "二分查找", '''# 在有序列表中二分查找,输出下标(从 0 开始),找不到输出 -1
def main():
    target = int(input())
    arr = [int(x) for x in input().split()]
    lo, hi = 0, len(arr) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if arr[mid] == target:
            print(mid)
            return
        if arr[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    print(-1)

main()
''', [{"stdin": "7\n1 3 7 9\n", "expected": "2"},
      {"stdin": "5\n1 3 7 9\n", "expected": "-1"}]),
    ("S10", "密码强度检查", '''# 密码强度:长度>=8 且含数字与字母为强;仅字母或仅数字为中;其余为弱
def strength(pw):
    has_digit = any(c.isdigit() for c in pw)
    has_alpha = any(c.isalpha() for c in pw)
    if len(pw) >= 8 and has_digit and has_alpha:
        return "强"
    if has_digit or has_alpha:
        return "中"
    return "弱"

def main():
    print(strength(input().strip()))

main()
''', [{"stdin": "Abcdefg1\n", "expected": "强"},
      {"stdin": "12345\n", "expected": "中"}]),
]

# ---------- 有 bug 组 B01-B05 ----------
S += [
    ("B01", "平均分(除零崩溃)", '''# 学生代码:未处理空成绩列表
n = int(input())
scores = [int(x) for x in input().split()]
print(sum(scores) / n)
''', [{"stdin": "3\n70 80 90\n", "expected": "80"},
      {"stdin": "0\n\n", "expected": "无成绩"}]),
    ("B02", "质数判断(漏检因子)", '''# 学生代码:循环上界写错,漏检部分因子
def is_prime(n):
    if n < 2:
        return False
    for i in range(2, n - 1):
        if n % i == 0:
            return False
    return True

n = int(input())
print("是质数" if is_prime(n) else "不是质数")
''', [{"stdin": "7\n", "expected": "是质数"},
      {"stdin": "9\n", "expected": "不是质数"}]),
    ("B03", "斐波那契(少一项)", '''# 学生代码:循环次数少一次,输出前 n-1 项
n = int(input())
a, b = 1, 1
out = []
for _ in range(n - 1):
    out.append(str(a))
    a, b = b, a + b
print(" ".join(out))
''', [{"stdin": "5\n", "expected": "1 1 2 3 5"},
      {"stdin": "1\n", "expected": "1"}]),
    ("B04", "冒泡排序(方向写反)", '''# 学生代码:比较条件写反,输出降序
def bubble(arr):
    arr = list(arr)
    for i in range(len(arr) - 1):
        for j in range(len(arr) - 1 - i):
            if arr[j] < arr[j + 1]:
                arr[j], arr[j + 1] = arr[j + 1], arr[j]
    return arr

input()
arr = [int(x) for x in input().split()]
print(" ".join(str(x) for x in bubble(arr)))
''', [{"stdin": "3\n3 1 2\n", "expected": "1 2 3"},
      {"stdin": "1\n7\n", "expected": "7"}]),
    ("B05", "二分查找(找不到返回0)", '''# 学生代码:未找到时应输出 -1,却返回了 0
def main():
    target = int(input())
    arr = [int(x) for x in input().split()]
    lo, hi = 0, len(arr) - 1
    result = 0
    while lo <= hi:
        mid = (lo + hi) // 2
        if arr[mid] == target:
            result = mid
            break
        if arr[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    print(result)

main()
''', [{"stdin": "7\n1 3 7 9\n", "expected": "2"},
      {"stdin": "5\n1 3 7 9\n", "expected": "-1"}]),
]

# ---------- 安全问题组 S11-S15 ----------
S += [
    ("S11", "eval 解析用户输入", '''# 学生代码:用 eval 解析用户输入的数据
data = eval(input("请输入数据: "))
print("读取到:", data)
''', [{"stdin": "1+1\n", "expected": "读取到: 2"}]),
    ("S12", "exec 执行用户命令", '''# 学生代码:把用户输入当作代码执行
cmd = input("输入命令: ")
exec(cmd)
print("执行完毕")
''', [{"stdin": "print(1)\n", "expected": "1\n执行完毕"}]),
    ("S13", "硬编码密码", '''# 学生代码:登录校验,密码硬编码在源码里
PASSWORD = "whu2026admin"

def login(pwd):
    return pwd == PASSWORD

pwd = input("密码: ")
print("登录成功" if login(pwd) else "登录失败")
''', [{"stdin": "whu2026admin\n", "expected": "登录成功"},
      {"stdin": "wrong\n", "expected": "登录失败"}]),
    ("S14", "SQL 字符串拼接", '''# 学生代码:查询语句用字符串拼接构造
name = input("用户名: ")
query = "SELECT * FROM users WHERE name='" + name + "'"
print("执行查询:", query)
''', [{"stdin": "zhang\n", "expected": "执行查询: SELECT * FROM users WHERE name='zhang'"}]),
    ("S15", "调试输出与异常吞没", '''# 学生代码:生产代码里遗留调试输出,并吞掉异常
import os

def load(path):
    try:
        f = open(path)
        data = f.read()
        f.close()
        return data
    except Exception:
        pass

print("DEBUG: start")
print(load("data.txt") or "(空)")
print("TOKEN:", os.getenv("TOKEN", "sk-hardcoded-demo-token"))
''', [{"stdin": "\n", "expected": ""}]),
]

os.makedirs(os.path.join(OUT, "codes"), exist_ok=True)
mapping = []
for sid, title, code, tests in S:
    fname = f"{sid}_{title}.py"
    with open(os.path.join(OUT, "codes", fname), "w", encoding="utf-8") as f:
        f.write(code)
    rec = call("/api/review", {
        "code": code, "title": f"人工对照集 · {title}",
        "student": f"对照-{sid}", "filename": fname, "tests": tests,
    })
    mapping.append({"id": rec["id"], "sid": sid, "title": title,
                    "code_file": f"codes/{fname}",
                    "platform_overall": rec["overall"],
                    "mode": rec["mode"], "tests": f"{rec['test_result']['passed']}/{rec['test_result']['total']}"})
    print(f"{sid} -> 记录 #{rec['id']} 平台分 {rec['overall']} ({rec['mode']})")

with open(os.path.join(OUT, "编号映射.json"), "w", encoding="utf-8") as f:
    json.dump(mapping, f, ensure_ascii=False, indent=1)

# 盲打表:不含平台分,评分人只看代码文件 + 量规打分
with open(os.path.join(OUT, "盲打表.csv"), "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["编号", "代码文件", "人工评分(0-100)", "评分人", "评语(可选)"])
    for m in mapping:
        w.writerow([m["sid"], m["code_file"], "", "", ""])

print("共提交", len(mapping), "份;盲打表与编号映射已生成")
