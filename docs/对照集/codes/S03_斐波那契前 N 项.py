# 输出斐波那契前 n 项(n<=0 时输出 无)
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
