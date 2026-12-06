# 学生代码:未处理空成绩列表
n = int(input())
scores = [int(x) for x in input().split()]
print(sum(scores) / n)
