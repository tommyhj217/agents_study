"""A5 실습: KQL 로 하는 집계를 파이썬으로 직접 해 보기 (시작 코드).
Application Insights 의 AppDependencies 표를 흉내 낸 가짜 기록을 씁니다. 같은 일을 하는 KQL 은 페이지에 나란히 있습니다.
실행: python practice/a5_kql.py
"""
import json
import math
import pathlib
from collections import defaultdict

DATA = pathlib.Path(__file__).resolve().parent.parent / "data"


def load():
    text = (DATA / "a5_dependencies.jsonl").read_text(encoding="utf-8")
    return [json.loads(x) for x in text.splitlines()]


def p95(values):
    v = sorted(values)
    return v[math.ceil(0.95 * len(v)) - 1]


def by_name(rows):
    """TODO 1: Name 별 {"count": 개수, "failed": Success 가 False 인 수, "p95_ms": 성공한 것들의 p95}"""
    raise NotImplementedError("TODO 1")


def tokens_by_deployment(rows):
    """TODO 2: Properties 의 gen_ai.operation.name 이 chat 인 줄만, gen_ai.request.model 별 입력+출력 토큰 합.
    실패한 호출에는 토큰 칸이 없습니다."""
    raise NotImplementedError("TODO 2")


def slowest(rows):
    """TODO 3: 뿌리(ParentId 가 빈 문자열) 중 가장 느린 요청의 (OperationId, 그 안에서 가장 느린 자식 Name)"""
    raise NotImplementedError("TODO 3")


def minute(r):
    return int(r["TimeGenerated"][11:13]) * 60 + int(r["TimeGenerated"][14:16])


def alert_windows(rows, code="429", size=5, threshold=3):
    """TODO 4: ResultCode 가 code 인 줄을 size 분 창으로 세어, threshold 를 넘은 창만 {"09:30": 개수}"""
    raise NotImplementedError("TODO 4")


def check():
    rows = load()
    try:
        names, tok, slow, fire = by_name(rows), tokens_by_deployment(rows), slowest(rows), alert_windows(rows)
    except NotImplementedError as e:
        print("아직:", e)
        return
    tests = [
        ("chat spec-chat 21번 중 9번 실패", (names["chat spec-chat"]["count"], names["chat spec-chat"]["failed"]) == (21, 9)),
        ("search_spec 의 p95 는 4200ms", names["execute_tool search_spec"]["p95_ms"] == 4200),
        ("spec-chat 토큰 24,156", tok.get("spec-chat") == 24156),
        ("가장 느린 요청은 op04, 범인은 검색 도구", slow == ("op04", "execute_tool search_spec")),
        ("알림이 울릴 창은 09:30 하나 (8건)", fire == {"09:30": 8}),
    ]
    for name, ok in tests:
        print(f"{'통과' if ok else '다시 보기'}  {name}")
    print("\n더 생각하기: 09:50 창의 429 한 건은 알림이 안 울립니다. 기준을 1 로 낮추면 좋을까요?")


if __name__ == "__main__":
    check()
