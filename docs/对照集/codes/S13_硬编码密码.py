# 学生代码:登录校验,密码硬编码在源码里
PASSWORD = "whu2026admin"

def login(pwd):
    return pwd == PASSWORD

pwd = input("密码: ")
print("登录成功" if login(pwd) else "登录失败")
