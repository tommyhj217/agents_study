"""5주 풀이 2: LLM 채점기를 사람 라벨과 맞춰 보기 (TPR / TNR) 와 통과율 보정.
'양성(positive)'은 '문제 있음(fail)'입니다. 데이터는 가짜(FAKE)입니다.
실행: python solutions/w5_judge_check.py
"""
import csv
import pathlib

DATA = pathlib.Path(__file__).resolve().parent.parent / "data"


def rates(rows):
    tp = sum(r["human"] == "fail" and r["judge"] == "fail" for r in rows)
    fn = sum(r["human"] == "fail" and r["judge"] == "pass" for r in rows)
    tn = sum(r["human"] == "pass" and r["judge"] == "pass" for r in rows)
    fp = sum(r["human"] == "pass" and r["judge"] == "fail" for r in rows)
    return {"TPR": tp / (tp + fn), "TNR": tn / (tn + fp), "tp": tp, "fn": fn, "tn": tn, "fp": fp,
            "agree": (tp + tn) / len(rows)}


def corrected_fail_rate(observed_fail, tpr, tnr):
    """채점기가 본 실패율을 TPR/TNR로 보정 (Rogan-Gladen 공식, 통계에서 쓰는 표준 보정)
    관측 실패율 = TPR x 진짜 실패율 + (1 - TNR) x (1 - 진짜 실패율)  을 진짜 실패율에 대해 풂"""
    return (observed_fail + tnr - 1) / (tpr + tnr - 1)


def main():
    with open(DATA / "w5_judge_labels.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for split in ["dev", "test"]:
        r = rates([x for x in rows if x["split"] == split])
        print(f"[{split}] TPR {r['TPR']:.0%} (실패 {r['tp'] + r['fn']}건 중 {r['tp']}건 잡음) | "
              f"TNR {r['TNR']:.0%} (정상 {r['tn'] + r['fp']}건 중 {r['tn']}건 통과) | 단순 일치율 {r['agree']:.0%}")
    t = rates([x for x in rows if x["split"] == "test"])
    # 실사용 1,000건을 이 채점기로 돌렸더니 25%를 실패로 판정했다고 가정
    obs = 0.25
    est = corrected_fail_rate(obs, t["TPR"], t["TNR"])
    print(f"\n채점기가 실사용 결과의 {obs:.0%}를 실패로 판정했다면, test 기준 보정한 실제 실패율은 약 {est:.0%}")


if __name__ == "__main__":
    main()
