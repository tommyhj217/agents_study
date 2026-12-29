"""A1 풀이: 리소스 목록과 비용 점검.
실행: python solutions/a1_inventory.py
"""
import csv
import json
import pathlib
from collections import defaultdict

DATA = pathlib.Path(__file__).resolve().parent.parent / "data"
REQUIRED = ["owner", "env", "cost-center"]
ALLOWED = {"koreacentral", "japaneast"}


def load():
    inv = json.loads((DATA / "a1_resources.json").read_text(encoding="utf-8"))
    with open(DATA / "a1_costs.csv", encoding="utf-8") as f:
        costs = [{**r, "cost_usd": float(r["cost_usd"])} for r in csv.DictReader(f)]
    return inv, costs


def missing_tags(resources, required):
    out = {}
    for r in resources:
        miss = [t for t in required if t not in r["tags"]]   # 그룹의 태그는 보지 않는다: 상속되지 않음
        if miss:
            out[r["name"]] = miss
    return out


def out_of_region(resources, allowed):
    return [r["name"] for r in resources if r["location"] not in allowed]


def cost_by_group(costs):
    total = defaultdict(float)
    for c in costs:
        total[c["resource_group"]] += c["cost_usd"]
    return {g: round(v, 2) for g, v in total.items()}


def forecast(costs, days_in_month):
    days = len({c["date"] for c in costs})
    return round(sum(c["cost_usd"] for c in costs) / days * days_in_month, 2)


def alerts(actual, predicted, budget, thresholds):
    out = []
    for kind, pct in thresholds:
        value = actual if kind == "actual" else predicted
        if value >= budget * pct / 100:
            out.append((kind, pct))
    return out


if __name__ == "__main__":
    inv, costs = load()
    rs = inv["resources"]
    print("태그가 빠진 리소스")
    for name, miss in missing_tags(rs, REQUIRED).items():
        print(f"  {name:<14} {', '.join(miss)}")
    print("허용 지역 밖:", ", ".join(out_of_region(rs, ALLOWED)))
    by = cost_by_group(costs)
    for g, v in sorted(by.items(), key=lambda x: -x[1]):
        print(f"  {g:<14} ${v:>7.2f}")
    actual = round(sum(by.values()), 2)
    pred = forecast(costs, 28)
    print(f"20일까지 쓴 돈 ${actual:.2f}, 월말 예상 ${pred:.2f}")
    fired = alerts(actual, pred, 800, [("actual", 50), ("actual", 80), ("actual", 100), ("forecast", 100)])
    print("예산 $800 알림:", ", ".join(f"{k} {p}%" for k, p in fired))
    last5 = [c for c in costs if c["date"] >= "2027-02-16"]
    recent = round(sum(c["cost_usd"] for c in last5) / 5, 2)
    print(f"최근 5일 하루 평균 ${recent:.2f} 로 남은 8일을 다시 계산하면 ${actual + recent * 8:.2f}")
