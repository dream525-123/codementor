"""下载 PyMETA 数据集(经 hf-mirror.com 镜像)并查看结构。"""
import csv
import os
import urllib.request

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)))
os.makedirs(OUT, exist_ok=True)

for fname in ["test.csv", "metadata/multi_error_subset_97_ids.csv", "metadata/question_groups.csv"]:
    url = "https://hf-mirror.com/datasets/CircleCat/pymeta/resolve/main/" + fname
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    data = urllib.request.urlopen(req, timeout=120).read()
    local = os.path.join(OUT, fname.replace("/", "_"))
    with open(local, "wb") as f:
        f.write(data)
    print(fname, "->", len(data) // 1024, "KB")

rows = list(csv.DictReader(open(os.path.join(OUT, "test.csv"), encoding="utf-8")))
print("\ntest.csv 行数:", len(rows))
print("字段:", list(rows[0].keys()))
import collections

for k in rows[0].keys():
    vals = collections.Counter(r[k] for r in rows)
    if len(vals) <= 16:
        print(f"{k} 分布:", dict(vals.most_common(14)))
