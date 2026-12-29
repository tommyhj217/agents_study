"""6주 실습: 버전 확인 -> 회귀 게이트 (시작 코드). 데이터는 가짜(FAKE)입니다.
실행: python practice/w6_regression.py v1 v2
끝 코드: 0 = 통과, 1 = 회귀 있음, 2 = 비교하면 안 됨
"""
import json
import pathlib
import sys

DATA = pathlib.Path(__file__).resolve().parent.parent / "data"
MUST_MATCH = ["dataset", "judge_prompt"]
REG_MIN = 0.95


def load(ver):
    with open(DATA / f"w6_results_{ver}.jsonl", encoding="utf-8") as f:
        return {r["case"]: r for r in (json.loads(l) for l in f if l.strip())}


def comparable(runs, old, new):
    """TODO 1: MUST_MATCH 항목 중 두 버전에서 값이 다른 이름 목록을 돌려주기 (빈 목록이면 비교 가능)"""
    raise NotImplementedError("TODO 1")


def regressed(a, b):
    """TODO 2: 예전(a)에서 통과했는데 새 버전(b)에서 실패한 case 목록"""
    raise NotImplementedError("TODO 2")


def gate(a, b):
    """TODO 3: 회귀 세트(suite == regression)에서 나빠진 건이 하나라도 있거나
    새 버전의 회귀 세트 통과율이 REG_MIN 보다 낮으면 1, 아니면 0"""
    raise NotImplementedError("TODO 3")


def check():
    runs = json.loads((DATA / "w6_runs.json").read_text(encoding="utf-8"))
    v1, v2 = load("v1"), load("v2")
    tests = [
        ("v1 -> v2 는 비교 가능", lambda: comparable(runs, "v1", "v2") == []),
        ("v2 -> v3 는 judge_prompt 때문에 비교 금지", lambda: comparable(runs, "v2", "v3") == ["judge_prompt"]),
        ("v1 -> v2 나빠진 건 g07", lambda: regressed(v1, v2) == ["g07"]),
        ("v1 -> v2 게이트 실패", lambda: gate(v1, v2) == 1),
        ("v1 -> v1 게이트 통과", lambda: gate(v1, v1) == 0),
    ]
    for name, fn in tests:
        try:
            print(f"{'통과' if fn() else '다시 보기'}  {name}")
        except NotImplementedError:
            print(f"아직      {name}")


if __name__ == "__main__":
    check()
