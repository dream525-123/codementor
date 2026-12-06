# 反转输入的一行文本(空行也正确处理)
def main():
    text = input()
    print(text[::-1] if text else "(空)")

main()
