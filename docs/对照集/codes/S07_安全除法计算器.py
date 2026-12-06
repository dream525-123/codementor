# 读入两个数,输出商;除数为 0 时给出提示
def main():
    a = float(input())
    b = float(input())
    if b == 0:
        print("除数不能为0")
        return
    print(f"{a / b:g}")

main()
