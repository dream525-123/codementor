# 学生代码:循环次数少一次,输出前 n-1 项
n = int(input())
a, b = 1, 1
out = []
for _ in range(n - 1):
    out.append(str(a))
    a, b = b, a + b
print(" ".join(out))
