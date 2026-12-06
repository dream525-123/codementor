# 学生代码:循环上界写错,漏检部分因子
def is_prime(n):
    if n < 2:
        return False
    for i in range(2, n - 1):
        if n % i == 0:
            return False
    return True

n = int(input())
print("是质数" if is_prime(n) else "不是质数")
