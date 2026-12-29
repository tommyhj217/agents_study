"""5주 풀이 1: 도구 호출 정확도, trajectory, pass@3 / pass^3, 경로 효율. 데이터는 가짜(FAKE)입니다.
실행: python solutions/w5_tool_eval.py
"""
import json
import pathlib
from collections import Counter

DATA = pathlib.Path(__file__).resolve().parent.parent / "data"


def load(name):
    with open(DATA / name, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def key(call):
    return (call["name"], json.dumps(call["args"], sort_keys=True, ensure_ascii=False))


def tool_scores(expected, called):
    """이름 재현율, 이름+인자 재현율, 순서(중간 허용), 완전 일치, 불필요한 호출 수"""
    if not expected:
        return {"name": 1.0 if not called else 0.0, "args": 1.0 if not called else 0.0,
                "in_order": not called, "exact": not called, "extra": len(called)}
    exp_names = Counter(c["name"] for c in expected)
    got_names = Counter(c["name"] for c in called)
    name_hit = sum((exp_names & got_names).values())
    full_hit = sum((Counter(map(key, expected)) & Counter(map(key, called))).values())
    it = iter(map(key, called))
    in_order = all(k in it for k in map(key, expected))   # 기대 호출이 차례대로 들어 있나
    return {"name": name_hit / len(expected), "args": full_hit / len(expected),
            "in_order": in_order, "exact": list(map(key, called)) == list(map(key, expected)),
            "extra": len(called) - full_hit}


def main():
    cases = load("w5_tool_cases.jsonl")
    print("case  시도  이름  인자  순서  완전  추가호출  통과")
    total_len, opt_len = 0, 0
    for c in cases:
        for i, t in enumerate(c["trials"], 1):
            s = tool_scores(c["expected"], t["calls"])
            print(f"{c['id']}   {i}   {s['name']:>4.0%} {s['args']:>5.0%}   {'O' if s['in_order'] else 'X'}     "
                  f"{'O' if s['exact'] else 'X'}      {s['extra']}       {'O' if t['passed'] else 'X'}")
    print()
    at3 = [any(t["passed"] for t in c["trials"]) for c in cases]
    hat3 = [all(t["passed"] for t in c["trials"]) for c in cases]
    per_trial = [t["passed"] for c in cases for t in c["trials"]]
    print(f"시도 1회 통과율 {sum(per_trial)}/{len(per_trial)} = {sum(per_trial)/len(per_trial):.0%}")
    print(f"pass@3 = {sum(at3)}/{len(cases)} = {sum(at3)/len(cases):.0%}")
    print(f"pass^3 = {sum(hat3)}/{len(cases)} = {sum(hat3)/len(cases):.0%}")
    flaky = [c["id"] for c, a, h in zip(cases, at3, hat3) if a and not h]
    print("들쭉날쭉한 건 (한 번 이상 통과, 매번은 아님):", ", ".join(flaky))

    # 경로 효율: 기대 호출 수가 1개 이상인 건만. 최적 길이 / 평균 길이 (1에 가까울수록 낭비 없음)
    print("\n경로 효율 (기대 호출 수 / 평균 실제 호출 수), 통과한 시도만")
    for c in cases:
        lens = [len(t["calls"]) for t in c["trials"] if t["passed"]]
        if c["expected"] and lens:
            conv = len(c["expected"]) / (sum(lens) / len(lens))
            mark = "  <- 낭비" if conv < 0.9 else ""
            print(f"  {c['id']}: {conv:.2f}{mark}")


if __name__ == "__main__":
    main()
