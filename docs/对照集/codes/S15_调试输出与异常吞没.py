# 学生代码:生产代码里遗留调试输出,并吞掉异常
import os

def load(path):
    try:
        f = open(path)
        data = f.read()
        f.close()
        return data
    except Exception:
        pass

print("DEBUG: start")
print(load("data.txt") or "(空)")
print("TOKEN:", os.getenv("TOKEN", "sk-hardcoded-demo-token"))
