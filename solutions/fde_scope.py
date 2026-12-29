"""FDE 실습 1: 무엇부터 만들지 고르고, 시범 결과로 갈지 말지 정하기.
고객사 이름, 업무, 숫자는 모두 지어낸 것입니다 (풀이).
실행: python solutions/fde_scope.py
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
    """한 달에 줄일 수 있는 시간. 건수 x 분 x 맡길 수 있는 비율(share) / 60, 소수 첫째 자리까지"""
    return round(u["cases_per_month"] * u["minutes_per_case"] * u["share"] / 60, 1)


def blockers(u):
    """지금 시작하면 안 되는 이유 목록. 순서대로
    data 가 "있음"이 아니면 "자료", checkable 이 False 면 "정답 확인 불가", harm 이 "높음"이면 "틀리면 위험",
    security 가 "승인"이 아니면 "보안 심사", owner 가 없으면 "담당자 없음" """
    out = []
    if u["data"] != "있음":
        out.append("자료")
    if not u["checkable"]:
        out.append("정답 확인 불가")
    if u["harm"] == "높음":
        out.append("틀리면 위험")
    if u["security"] != "승인":
        out.append("보안 심사")
    if not u["owner"]:
        out.append("담당자 없음")
    return out


def shortlist(usecases, n=3):
    """막힌 이유가 없는 것만, 줄일 시간이 큰 순서로 n 개의 id"""
    ok = [u for u in usecases if not blockers(u)]
    return [u["id"] for u in sorted(ok, key=hours, reverse=True)[:n]]


def measure(rows):
    """{"n", "correct"(비율), "critical"(건수), "used"(비율), "saved_min"(쓴 건의 before-after 평균)}. 비율과 평균은 소수 셋째 자리까지"""
    used = [r for r in rows if r["used"]]
    return {"n": len(rows), "correct": round(sum(r["correct"] for r in rows) / len(rows), 3),
            "critical": sum(r["critical"] for r in rows), "used": round(len(used) / len(rows), 3),
            "saved_min": round(sum(r["before_min"] - r["after_min"] for r in used) / len(used), 3)}


def missed(m):
    """기준에 못 미친 항목 이름 목록 (CRITERIA 순서). critical 은 기준보다 크면, 나머지는 기준보다 작으면 못 미친 것"""
    return [k for k, v in CRITERIA.items() if (m[k] > v if k == "critical" else m[k] < v)]


if __name__ == "__main__":
    print("한 달에 줄일 시간 | 막힌 이유")
    for u in sorted(USECASES, key=hours, reverse=True):
        print(f"{hours(u):>7} 시간  {u['id']} {u['title']}: {', '.join(blockers(u)) or '바로 시작 가능'}")
    print("\n먼저 할 셋:", ", ".join(shortlist(USECASES)))
    print("\n시범 결과 (기준: 정답 85% 이상, 위험한 실수 0건, 쓴 비율 70% 이상, 건당 5분 이상 절약)")
    for name, rows in (("전체", PILOT), ("기존 모델", [r for r in PILOT if r["segment"] == "기존"]), ("신형 모델", [r for r in PILOT if r["segment"] == "신형"])):
        m = measure(rows)
        print(f"{name}: {m['n']}건, 정답 {m['correct']:.1%}, 위험한 실수 {m['critical']}건, 쓴 비율 {m['used']:.1%}, 건당 {m['saved_min']:.1f}분 절약 -> {'통과' if not missed(m) else '미달: ' + ', '.join(missed(m))}")
