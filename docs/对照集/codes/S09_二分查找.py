# 在有序列表中二分查找,输出下标(从 0 开始),找不到输出 -1
def main():
    target = int(input())
    arr = [int(x) for x in input().split()]
    lo, hi = 0, len(arr) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if arr[mid] == target:
            print(mid)
            return
        if arr[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    print(-1)

main()
