"""2주 풀이: router 평가와 skill(사양 요약) 코드 채점. 데이터는 가짜(FAKE)입니다.
실행: python solutions/w2_router_eval.py
"""
import json
import pathlib
import re
from collections import Counter, defaultdict

DATA = pathlib.Path(__file__).resolve().parent.parent / "data"
ROUTES = ["spec_summary", "compare", "parts_lookup", "out_of_scope"]
FIELDS = ["소비전력", "소음", "적용면적", "무게", "필터"]


def load(name):
    with open(DATA / name, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


# ---------- 과제 1: router ----------
def route_accuracy(rows):
    return sum(r["expected_route"] == r["predicted_route"] for r in rows) / len(rows)


def confusion(rows):
    """(정답 경로, 예측 경로) -> 건수"""
    return Counter((r["expected_route"], r["predicted_route"]) for r in rows)


def per_route(rows):
    """경로마다 재현율(recall)과 정밀도(precision)"""
    out = {}
    for route in ROUTES:
        tp = sum(r["expected_route"] == route and r["predicted_route"] == route for r in rows)
        exp = sum(r["expected_route"] == route for r in rows)
        pred = sum(r["predicted_route"] == route for r in rows)
        out[route] = {"recall": tp / exp if exp else None, "precision": tp / pred if pred else None,
                      "n": exp}
    return out


def param_accuracy(rows):
    """경로를 맞힌 건만 놓고, 모델명 목록이 정확히 같은 비율"""
    ok = [r for r in rows if r["expected_route"] == r["predicted_route"]]
    hit = sum(r["expected_models"] == r["predicted_models"] for r in ok)
    return hit, len(ok)


# ---------- 과제 2: skill 코드 채점 ----------
NUM = re.compile(r"(\d+(?:\.\d+)?)\s*(W|dB|㎡|kg|평)")


def numbers_in_answer(answer):
    return [(float(v), unit) for v, unit in NUM.findall(answer)]


def grounded(row):
    """답에 나온 숫자가 모두 도구 결과의 값과 단위까지 맞는가"""
    t = row["tool_result"]
    allowed = {(float(t["power_w"]), "W"), (float(t["noise_db"]), "dB"),
               (float(t["area_m2"]), "㎡"), (float(t["weight_kg"]), "kg")}
    bad = [n for n in numbers_in_answer(row["answer"]) if n not in allowed]
    filt_ok = t["filter"] in row["answer"] or "필터" not in row["answer"]
    return (not bad and filt_ok), bad, filt_ok


def required_fields(row):
    missing = [f for f in FIELDS if f not in row["answer"]]
    return not missing, missing


def main():
    rows = load("w2_router.jsonl")
    print(f"[router] 전체 정확도: {route_accuracy(rows):.0%} ({sum(r['expected_route']==r['predicted_route'] for r in rows)}/{len(rows)})")
    print("\n[router] 경로별 재현율 / 정밀도")
    for route, m in per_route(rows).items():
        rec = "-" if m["recall"] is None else f"{m['recall']:.0%}"
        pre = "-" if m["precision"] is None else f"{m['precision']:.0%}"
        print(f"  {route:<13} 재현율 {rec:>4}  정밀도 {pre:>4}  (정답 {m['n']}건)")
    print("\n[router] 틀린 건 (정답 -> 예측)")
    for (e, p), n in sorted(confusion(rows).items()):
        if e != p:
            print(f"  {e} -> {p}: {n}건")
    hit, total = param_accuracy(rows)
    print(f"\n[router] 인자(모델명) 정확도: {hit}/{total} = {hit/total:.0%}  (경로를 맞힌 건 기준)")
    for r in rows:
        if r["expected_route"] == r["predicted_route"] and r["expected_models"] != r["predicted_models"]:
            print(f"  {r['id']} {r['request']!r}: 정답 {r['expected_models']} / 예측 {r['predicted_models']}")

    print("\n[skill] 사양 요약 코드 채점")
    g_pass = f_pass = 0
    for row in load("w2_skill_outputs.jsonl"):
        g, bad, filt_ok = grounded(row)
        f, missing = required_fields(row)
        g_pass += g
        f_pass += f
        why = []
        if bad:
            why.append("도구에 없는 값 " + ", ".join(f"{v:g}{u}" for v, u in bad))
        if not filt_ok:
            why.append("필터 등급 불일치")
        if missing:
            why.append("빠진 항목 " + ", ".join(missing))
        print(f"  {row['id']} 근거 {'O' if g else 'X'}  항목 {'O' if f else 'X'}  {' / '.join(why)}")
    print(f"\n[skill] 근거 일치율 {g_pass}/10, 필수 항목 충족률 {f_pass}/10")


if __name__ == "__main__":
    main()
