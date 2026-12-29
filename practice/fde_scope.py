"""FDE 실습 1: 무엇부터 만들지 고르고, 시범 결과로 갈지 말지 정하기.
고객사 이름, 업무, 숫자는 모두 지어낸 것입니다 (시작 코드).
실행: python practice/fde_scope.py
"""
import csv
import json
import pathlib

DATA = pathlib.Path(__file__).resolve().parent.parent / "data"
USECASES = json.loads((DATA / "fde_usecases.json").read_text(encoding="utf-8"))
with open(DATA / "fde_pilot.csv", encoding="utf-8") as f:
    PILOT = [{k: (v if k in ("case", "segment") else int(v)) for k, v in r.items()} for r in csv.DictReader(f)]
# 시범을 시작하기 전에 고객과 합의했다고 치는 기준
CRITERIA = {"correct": 0.85, "critical": 0, "used": 0.7, "saved_min": 5}


def hours(u):
    """TODO 1: 한 달에 줄일 수 있는 시간. 건수 x 분 x 맡길 수 있는 비율(share) / 60, 소수 첫째 자리까지"""
    raise NotImplementedError("TODO 1")


def blockers(u):
    """TODO 2: 지금 시작하면 안 되는 이유 목록. 순서대로
    data 가 "있음"이 아니면 "자료", checkable 이 False 면 "정답 확인 불가", harm 이 "높음"이면 "틀리면 위험",
    security 가 "승인"이 아니면 "보안 심사", owner 가 없으면 "담당자 없음" """
    raise NotImplementedError("TODO 2")


def shortlist(usecases, n=3):
    """TODO 3: 막힌 이유가 없는 것만, 줄일 시간이 큰 순서로 n 개의 id"""
    raise NotImplementedError("TODO 3")


def measure(rows):
    """TODO 4: {"n", "correct"(비율), "critical"(건수), "used"(비율), "saved_min"(쓴 건의 before-after 평균)}. 비율과 평균은 소수 셋째 자리까지"""
    raise NotImplementedError("TODO 4")


def missed(m):
    """TODO 5: 기준에 못 미친 항목 이름 목록 (CRITERIA 순서). critical 은 기준보다 크면, 나머지는 기준보다 작으면 못 미친 것"""
    raise NotImplementedError("TODO 5")


def check():
    seg = lambda s: [r for r in PILOT if r["segment"] == s]
    try:
        h = {u["id"]: hours(u) for u in USECASES}
        b = {u["id"]: blockers(u) for u in USECASES}
        top = shortlist(USECASES)
        m, old, new = measure(PILOT), measure(seg("기존")), measure(seg("신형"))
        miss = [missed(x) for x in (m, old, new)]
    except NotImplementedError as e:
        print("아직:", e)
        return
    tests = [
        ("줄일 시간: u1 126.0, u7 125.0", (h["u1"], h["u7"]) == (126.0, 125.0)),
        ("만능 챗봇은 막힌 이유가 4개", b["u7"] == ["자료", "정답 확인 불가", "보안 심사", "담당자 없음"]),
        ("자동 발주는 위험과 보안 심사", b["u3"] == ["틀리면 위험", "보안 심사"]),
        ("먼저 할 셋: u1, u4, u8", top == ["u1", "u4", "u8"]),
        ("전체 정답률 0.883, 쓴 비율 0.883", (m["correct"], m["used"]) == (0.883, 0.883)),
        ("전체는 위험한 실수 때문에 기준 미달", miss[0] == ["critical"]),
        ("기존 모델만 보면 기준 통과", miss[1] == [] and old["correct"] == 0.975),
        ("신형은 정답률과 위험한 실수 둘 다 미달", miss[2] == ["correct", "critical"] and new["correct"] == 0.7),
    ]
    for name, ok in tests:
        print(f"{'통과' if ok else '다시 보기'}  {name}")
    print("\n더 생각하기: 이 결과로 고객에게 보낼 결론을 두 문장으로 써 보세요. (범위를 나누는 것도 답입니다)")


if __name__ == "__main__":
    check()
