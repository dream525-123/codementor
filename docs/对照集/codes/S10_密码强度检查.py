# 密码强度:长度>=8 且含数字与字母为强;仅字母或仅数字为中;其余为弱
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
