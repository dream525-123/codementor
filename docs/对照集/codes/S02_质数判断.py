# 质数判断:处理小于 2 的边界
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
