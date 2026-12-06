# 统计一行文本中的元音字母个数(大小写均计)
VOWELS = set("aeiouAEIOU")

def main():
    text = input()
    print(sum(1 for ch in text if ch in VOWELS))

main()
