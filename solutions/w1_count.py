"""1주 풀이: 실패 분류 세기. 실습실 페이지에서 내려받은 my_labels.csv (id,category,note) 를 세고
정답 라벨(solutions/w1_labels.json)과 비교합니다. 데이터는 가짜(FAKE)입니다.
실행: python solutions/w1_count.py [my_labels.csv]
"""
import csv
import json
import pathlib
import sys
from collections import Counter

ROOT = pathlib.Path(__file__).resolve().parent.parent


def count(labels):
    """{id: category} -> [(category, 건수)] 많은 순"""
    return Counter(labels.values()).most_common()


def main():
    ref = {k: v["category"] for k, v in json.loads((ROOT / "solutions" / "w1_labels.json").read_text(encoding="utf-8")).items()}
    print("[정답 라벨 분포]")
    for cat, n in count(ref):
        print(f"  {cat:<12} {n:>2}건 {'#' * n}")
    if len(sys.argv) > 1:
        with open(sys.argv[1], encoding="utf-8-sig") as f:
            mine = {r["id"]: r["category"] for r in csv.DictReader(f) if r.get("category")}
        print(f"\n[내 라벨 분포] {len(mine)}건 분류함")
        for cat, n in count(mine):
            print(f"  {cat:<12} {n:>2}건 {'#' * n}")
        # 이름이 달라도 같은 묶음인지 보려면, 내 범주별로 정답 범주가 어떻게 섞였는지 본다
        print("\n[내 범주 -> 정답 범주]")
        for cat in sorted(set(mine.values())):
            mix = Counter(ref[i] for i, c in mine.items() if c == cat and i in ref)
            print(f"  {cat}: " + ", ".join(f"{k} {v}" for k, v in mix.most_common()))


if __name__ == "__main__":
    main()
