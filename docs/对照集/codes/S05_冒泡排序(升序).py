# 冒泡排序:读入 n 与整数列表,升序输出
def bubble(arr):
    arr = list(arr)
    for i in range(len(arr) - 1):
        for j in range(len(arr) - 1 - i):
            if arr[j] > arr[j + 1]:
                arr[j], arr[j + 1] = arr[j + 1], arr[j]
    return arr

def main():
    input()
    arr = [int(x) for x in input().split()]
    print(" ".join(str(x) for x in bubble(arr)))

main()
