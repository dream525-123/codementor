# 学生代码:比较条件写反,输出降序
def bubble(arr):
    arr = list(arr)
    for i in range(len(arr) - 1):
        for j in range(len(arr) - 1 - i):
            if arr[j] < arr[j + 1]:
                arr[j], arr[j + 1] = arr[j + 1], arr[j]
    return arr

input()
arr = [int(x) for x in input().split()]
print(" ".join(str(x) for x in bubble(arr)))
