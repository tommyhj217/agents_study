"""1주 실습: 실패 분류 세기 (시작 코드). 데이터는 가짜(FAKE)입니다.
실습실 페이지에서 '내 분류 CSV로 내려받기'로 받은 파일을 넣어 돌립니다.
실행: python practice/w1_count.py my_labels.csv
"""
import csv
import sys
from collections import Counter


def count(labels):
    """labels: {trace id: 내가 붙인 범주}  ->  [(범주, 건수)] 를 건수가 많은 순으로 돌려주기"""
    # TODO: Counter 를 써서 범주별 건수를 세고 많은 순으로 정렬
    raise NotImplementedError("TODO: count() 를 채우세요")


def check():
    sample = {"t01": "정상", "t02": "숫자 지어냄", "t03": "항목 빠짐", "t09": "숫자 지어냄"}
    try:
        got = count(sample)
    except NotImplementedError as e:
        print("아직:", e)
        return False
    ok = got[0] == ("숫자 지어냄", 2) and len(got) == 3
    print("자체 확인:", "통과" if ok else f"다시 보기 (받은 값 {got})")
    return ok


if __name__ == "__main__":
    if check() and len(sys.argv) > 1:
        with open(sys.argv[1], encoding="utf-8-sig") as f:
            mine = {r["id"]: r["category"] for r in csv.DictReader(f) if r.get("category")}
        for cat, n in count(mine):
            print(f"{cat:<12} {n:>2}건 {'#' * n}")
