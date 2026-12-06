# 学生代码:未找到时应输出 -1,却返回了 0
def main():
    target = int(input())
    arr = [int(x) for x in input().split()]
    lo, hi = 0, len(arr) - 1
    result = 0
    while lo <= hi:
        mid = (lo + hi) // 2
        if arr[mid] == target:
            result = mid
            break
        if arr[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    print(result)

main()
