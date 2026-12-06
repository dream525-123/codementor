# 辗转相除法求最大公约数(处理 0 的情况)
def gcd(a, b):
    a, b = abs(a), abs(b)
    while b:
        a, b = b, a % b
    return a

def main():
    a, b = int(input()), int(input())
    print(gcd(a, b) if a or b else "未定义")

main()
