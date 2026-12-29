"""5주 실습 2: LLM 채점기를 사람 라벨과 맞춰 보기 (시작 코드). 양성 = '문제 있음(fail)'. 데이터는 가짜(FAKE)입니다.
실행: python practice/w5_judge_check.py
"""
import csv
import pathlib

DATA = pathlib.Path(__file__).resolve().parent.parent / "data"


def rates(rows):
    """TODO 1: rows 는 {"human": pass|fail, "judge": pass|fail} 목록
    TPR = 사람이 fail 이라 한 것 중 채점기도 fail 이라 한 비율
    TNR = 사람이 pass 라 한 것 중 채점기도 pass 라 한 비율
    {"TPR": .., "TNR": ..} 를 돌려주기"""
    raise NotImplementedError("TODO 1")


def corrected_fail_rate(observed_fail, tpr, tnr):
    """TODO 2: 관측 실패율 = TPR x 진짜 실패율 + (1 - TNR) x (1 - 진짜 실패율) 을 진짜 실패율에 대해 풀기"""
    raise NotImplementedError("TODO 2")


def check():
    with open(DATA / "w5_judge_labels.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    dev = [r for r in rows if r["split"] == "dev"]
    test = [r for r in rows if r["split"] == "test"]
    tests = [
        ("dev TPR 75%", lambda: rates(dev)["TPR"] == 0.75),
        ("dev TNR 약 92%", lambda: round(rates(dev)["TNR"], 2) == 0.92),
        ("test TPR 62.5%", lambda: rates(test)["TPR"] == 0.625),
        ("보정 실패율 약 18%", lambda: round(corrected_fail_rate(0.25, 0.625, 10 / 12), 2) == 0.18),
    ]
    for name, fn in tests:
        try:
            print(f"{'통과' if fn() else '다시 보기'}  {name}")
        except NotImplementedError:
            print(f"아직      {name}")


if __name__ == "__main__":
    check()
