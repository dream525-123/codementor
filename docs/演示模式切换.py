"""现场演示模式切换:在「离线演示(秒出)」与「真实模型(约25秒)」之间切换。

用法:
  python 演示模式切换.py mock    # 切到离线演示模式(评审秒出,不走模型)
  python 演示模式切换.py real    # 切回真实模型口径
切换后重启服务生效:
  cd backend && python -m uvicorn app.main:app --port 8000
原理:mock 模式将 .env 中的 LLM_API_KEY 行注释掉(原值保留,切回即恢复)。
"""
import re
import sys

ENV = r"D:\zcode-workspaces\码鉴\backend\.env"
src = open(ENV, encoding="utf-8").read()

mode = sys.argv[1] if len(sys.argv) > 1 else ""
if mode == "mock":
    # 注释掉 Key 行(原值保存在注释里,随时可切回)
    src = re.sub(r"^LLM_API_KEY=(.+)$", r"# [演示模式暂存] LLM_API_KEY=\1", src, flags=re.M)
    src = re.sub(r"^(# \[演示模式暂存\] )?LLM_MODEL2=", r"# [演示模式暂存] LLM_MODEL2=", src, flags=re.M)
    src = re.sub(r"^LLM_API_KEY=$", "# [演示模式] LLM_API_KEY=(已切至离线演示)", src, flags=re.M)
    out = "已切换为【离线演示模式】:评审秒出,不调用模型。重启服务后生效。"
elif mode == "real":
    # 恢复暂存的 Key
    m = re.search(r"^# \[演示模式暂存\] LLM_API_KEY=(.+)$", src, flags=re.M)
    if not m:
        raise SystemExit("没有找到暂存的 Key —— 当前可能已是真实模型口径,或 Key 从未配置。")
    key = m.group(1).strip()
    src = re.sub(r"^# \[演示模式暂存\] LLM_API_KEY=.+$", f"LLM_API_KEY={key}", src, flags=re.M)
    m2 = re.search(r"^# \[演示模式暂存\] LLM_MODEL2=(.+)$", src, flags=re.M)
    if m2:
        src = re.sub(r"^# \[演示模式暂存\] LLM_MODEL2=.+$", f"LLM_MODEL2={m2.group(1).strip()}", src, flags=re.M)
    out = "已切换为【真实模型口径】:评审约 25 秒,走平台模型。重启服务后生效。"
else:
    cur = "真实模型口径" if re.search(r"^LLM_API_KEY=.+", src, flags=re.M) else "离线演示模式"
    raise SystemExit(f"用法: python 演示模式切换.py mock|real 。当前口径:{cur}")

open(ENV, "w", encoding="utf-8").write(src)
print(out)
