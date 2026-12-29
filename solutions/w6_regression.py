"""6주 풀이: 버전 확인 -> 회귀 게이트 -> 능력 향상 -> 회귀 세트로 옮길 후보. 데이터는 가짜(FAKE)입니다.
실행: python solutions/w6_regression.py v1 v2      (v2 v3 도 돌려 보세요)
끝 코드: 0 = 통과, 1 = 회귀 있음, 2 = 비교하면 안 됨
"""
import json
import pathlib
import sys

DATA = pathlib.Path(__file__).resolve().parent.parent / "data"
MUST_MATCH = ["dataset", "judge_prompt"]   # 다르면 점수 비교 자체가 의미 없음
REG_MIN = 0.95                              # 회귀 세트 통과율 하한


def load(ver):
    with open(DATA / f"w6_results_{ver}.jsonl", encoding="utf-8") as f:
        return {r["case"]: r for r in (json.loads(l) for l in f if l.strip())}


def rate(rows, suite):
    xs = [r["passed"] for r in rows.values() if r["suite"] == suite]
    return sum(xs) / len(xs)


def main(old, new):
    runs = json.loads((DATA / "w6_runs.json").read_text(encoding="utf-8"))
    diff = {k: (runs[old][k], runs[new][k]) for k in runs[old] if runs[old][k] != runs[new][k]}
    print(f"{old} -> {new} 바뀐 것: " + (", ".join(f"{k} {a}->{b}" for k, (a, b) in diff.items()) or "없음"))
    blocked = [k for k in MUST_MATCH if k in diff]
    if blocked:
        print(f"비교 중단: {', '.join(blocked)} 이(가) 달라 점수를 나란히 놓을 수 없습니다.")
        print("  -> 예전 결과를 새 채점기로 다시 채점하거나, 채점기를 되돌려 새 버전을 다시 채점하세요.")
        return 2

    a, b = load(old), load(new)
    reg_a, reg_b = rate(a, "regression"), rate(b, "regression")
    cap_a, cap_b = rate(a, "capability"), rate(b, "capability")
    print(f"회귀 세트 통과율 {reg_a:.0%} -> {reg_b:.0%} | 능력 세트 통과율 {cap_a:.0%} -> {cap_b:.0%}")
    regressed = [c for c in a if a[c]["passed"] and not b[c]["passed"]]
    improved = [c for c in a if not a[c]["passed"] and b[c]["passed"]]
    print("나빠진 건:", ", ".join(f"{c}({a[c]['suite']})" for c in regressed) or "없음")
    print("좋아진 건:", ", ".join(improved) or "없음")
    grads = [c for c in b if b[c]["suite"] == "capability" and a[c]["passed"] and b[c]["passed"]]
    print("회귀 세트로 옮길 후보 (두 버전 연속 통과한 능력 문제):", ", ".join(grads) or "없음")

    reg_broken = [c for c in regressed if a[c]["suite"] == "regression"]
    if reg_broken or reg_b < REG_MIN:
        print(f"게이트: 실패 (회귀 세트에서 나빠진 건 {len(reg_broken)}건, 통과율 {reg_b:.0%} / 하한 {REG_MIN:.0%})")
        return 1
    print("게이트: 통과")
    return 0


if __name__ == "__main__":
    old, new = (sys.argv[1:3] if len(sys.argv) >= 3 else ("v1", "v2"))
    sys.exit(main(old, new))
