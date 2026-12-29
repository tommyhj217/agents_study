"""5주 실습 1: 도구 호출 정확도, pass@3 / pass^3 (시작 코드). 데이터는 가짜(FAKE)입니다.
실행: python practice/w5_tool_eval.py
"""
import json
import pathlib

DATA = pathlib.Path(__file__).resolve().parent.parent / "data"


def load(name):
    with open(DATA / name, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def tool_scores(expected, called):
    """expected, called: [{"name": .., "args": {..}}, ...]
    TODO 1: 아래 다섯 값을 담은 dict 를 돌려주기
      name     : 기대 호출 중 이름이 맞은 비율 (같은 이름이 여러 번이면 개수까지 맞춰 셈)
      args     : 기대 호출 중 이름과 인자까지 맞은 비율
      in_order : 기대 호출이 실제 호출 안에 차례대로 들어 있나 (중간에 다른 호출은 허용)
      exact    : 실제 호출 목록이 기대와 순서까지 똑같나
      extra    : 실제 호출 수 - 이름과 인자까지 맞은 수
    기대 호출이 하나도 없으면(범위 밖 요청): 아무것도 안 불렀을 때만 1.0 / True
    힌트: collections.Counter 의 & 연산, json.dumps(args, sort_keys=True) 로 비교용 키 만들기"""
    raise NotImplementedError("TODO 1")


def pass_at_k(trials):
    """TODO 2: 시도 중 한 번이라도 passed"""
    raise NotImplementedError("TODO 2")


def pass_hat_k(trials):
    """TODO 3: 시도가 모두 passed"""
    raise NotImplementedError("TODO 3")


def check():
    cases = {c["id"]: c for c in load("w5_tool_cases.jsonl")}
    def s(cid, i):
        return tool_scores(cases[cid]["expected"], cases[cid]["trials"][i]["calls"])
    tests = [
        ("c04 1회차: 인자 100%, 추가 호출 1", lambda: (s("c04", 0)["args"], s("c04", 0)["extra"]) == (1.0, 1)),
        ("c04 3회차: 인자 0%", lambda: s("c04", 2)["args"] == 0.0),
        ("c07 1회차: 순서 X, 이름 100%", lambda: (s("c07", 0)["in_order"], s("c07", 0)["name"]) == (False, 1.0)),
        ("c06 3회차: 범위 밖인데 도구 호출", lambda: s("c06", 2)["name"] == 0.0),
        ("c05 1회차: 추가 호출 2", lambda: s("c05", 0)["extra"] == 2),
        ("pass@3 = 100%", lambda: sum(pass_at_k(c["trials"]) for c in cases.values()) == 10),
        ("pass^3 = 50%", lambda: sum(pass_hat_k(c["trials"]) for c in cases.values()) == 5),
    ]
    for name, fn in tests:
        try:
            print(f"{'통과' if fn() else '다시 보기'}  {name}")
        except NotImplementedError:
            print(f"아직      {name}")


if __name__ == "__main__":
    check()
