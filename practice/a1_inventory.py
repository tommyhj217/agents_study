"""A1 실습: 리소스 목록과 비용 점검 (시작 코드).
포털 화면 대신 가짜 목록으로 '태그가 빠진 것, 지역이 어긋난 것, 예산을 넘길 것'을 찾습니다.
실행: python practice/a1_inventory.py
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
    """TODO 1: 태그가 빠진 리소스만 {이름: [빠진 태그...]} 로. 태그 순서는 required 순서.
    주의: 리소스 그룹에 붙은 태그는 안의 리소스로 내려오지 않습니다. 리소스 자신의 tags 만 보세요."""
    raise NotImplementedError("TODO 1")


def out_of_region(resources, allowed):
    """TODO 2: location 이 allowed 에 없는 리소스 이름 목록"""
    raise NotImplementedError("TODO 2")


def cost_by_group(costs):
    """TODO 3: {리소스 그룹: 비용 합} (소수 둘째 자리까지 반올림)"""
    raise NotImplementedError("TODO 3")


def forecast(costs, days_in_month):
    """TODO 4: 지금까지의 하루 평균 x 이번 달 날수 (소수 둘째 자리까지 반올림)"""
    raise NotImplementedError("TODO 4")


def alerts(actual, predicted, budget, thresholds):
    """TODO 5: thresholds 는 [("actual", 50), ("forecast", 100), ...]. 넘긴(같아도 포함) 것만 돌려주기"""
    raise NotImplementedError("TODO 5")


def check():
    inv, costs = load()
    rs = inv["resources"]
    try:
        miss = missing_tags(rs, REQUIRED)
        region = out_of_region(rs, ALLOWED)
        by = cost_by_group(costs)
        pred = forecast(costs, 28)
        fired = alerts(544.0, pred, 800, [("actual", 50), ("actual", 80), ("actual", 100), ("forecast", 100)])
    except NotImplementedError as e:
        print("아직:", e)
        return
    tests = [
        ("태그가 빠진 리소스 5개", len(miss) == 5),
        ("appi-spec-dev 는 셋 다 없음 (그룹 태그는 안 내려옴)", miss.get("appi-spec-dev") == REQUIRED),
        ("허용 지역 밖 3개", sorted(region) == ["srch-test", "ststorage9", "vm-test-01"]),
        ("rg-spec-prod 비용 294.00", by.get("rg-spec-prod") == 294.0),
        ("월말 예상 761.60", pred == 761.6),
        ("예산 800 에서 울린 알림은 실제 50% 하나", fired == [("actual", 50)]),
    ]
    for name, ok in tests:
        print(f"{'통과' if ok else '다시 보기'}  {name}")
    print("\n더 생각하기: 15일부터 비용이 늘었습니다. 최근 5일 평균으로 다시 예상하면 800 을 넘나요?")


if __name__ == "__main__":
    check()
