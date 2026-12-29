"""2주 실습: router 평가와 skill 코드 채점 (시작 코드). 데이터는 가짜(FAKE)입니다.
TODO 다섯 개를 채우고 실행하면 맨 아래 자체 확인이 통과/아직을 알려 줍니다.
실행: python practice/w2_router_eval.py
"""
import json
import pathlib
import re

DATA = pathlib.Path(__file__).resolve().parent.parent / "data"
ROUTES = ["spec_summary", "compare", "parts_lookup", "out_of_scope"]
FIELDS = ["소비전력", "소음", "적용면적", "무게", "필터"]
NUM = re.compile(r"(\d+(?:\.\d+)?)\s*(W|dB|㎡|kg|평)")   # 숫자와 단위 뽑기


def load(name):
    with open(DATA / name, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def route_accuracy(rows):
    """TODO 1: expected_route 와 predicted_route 가 같은 비율 (0~1)"""
    raise NotImplementedError("TODO 1")


def per_route(rows):
    """TODO 2: {경로: {"recall": .., "precision": ..}}
    recall    = 그 경로가 정답인 건 중에서 맞힌 비율
    precision = 그 경로로 예측한 건 중에서 정답이 그 경로인 비율 (예측이 0건이면 None)"""
    raise NotImplementedError("TODO 2")


def param_accuracy(rows):
    """TODO 3: 경로를 맞힌 건만 놓고, expected_models 와 predicted_models 가 똑같은 건수
    돌려줄 값: (맞힌 건수, 경로를 맞힌 전체 건수)"""
    raise NotImplementedError("TODO 3")


def grounded(row):
    """TODO 4: answer 에 나온 숫자·단위가 모두 tool_result 값과 맞고, 필터 등급도 맞으면 True
    힌트: NUM.findall(row["answer"]) 는 [('38', 'W'), ('27', 'dB'), ...] 를 돌려줌
          허용 값은 {(38.0,'W'), (27.0,'dB'), (50.0,'㎡'), (5.8,'kg')} 같은 집합으로 만들기"""
    raise NotImplementedError("TODO 4")


def required_fields(row):
    """TODO 5: FIELDS 다섯 낱말이 answer 에 모두 들어 있으면 True"""
    raise NotImplementedError("TODO 5")


def check():
    rows = load("w2_router.jsonl")
    skills = load("w2_skill_outputs.jsonl")
    tests = [
        ("TODO 1 전체 정확도", lambda: round(route_accuracy(rows), 3) == 0.833),
        ("TODO 2 compare 재현율", lambda: round(per_route(rows)["compare"]["recall"], 2) == 0.71),
        ("TODO 2 spec_summary 정밀도", lambda: round(per_route(rows)["spec_summary"]["precision"], 2) == 0.64),
        ("TODO 3 인자 정확도", lambda: param_accuracy(rows) == (17, 20)),
        ("TODO 4 근거 일치 건수", lambda: sum(bool(grounded(s)) for s in skills) == 6),
        ("TODO 5 필수 항목 충족 건수", lambda: sum(bool(required_fields(s)) for s in skills) == 8),
    ]
    for name, fn in tests:
        try:
            print(f"{'통과' if fn() else '다시 보기'}  {name}")
        except NotImplementedError:
            print(f"아직      {name}")


if __name__ == "__main__":
    check()
