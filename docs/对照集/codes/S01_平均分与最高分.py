# 成绩统计:读入 n 与 n 个成绩,输出平均分与最高分(处理空输入)
def main():
    line = input("n: ").strip()
    if not line:
        print("无输入")
        return
    n = int(line)
    if n <= 0:
        print("无成绩")
        return
    scores = [int(x) for x in input("scores: ").split()]
    print(f"{sum(scores) / len(scores):g}")
    print(f"最高分: {max(scores)}")

main()
