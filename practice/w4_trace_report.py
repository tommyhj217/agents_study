"""4주 실습: span 목록과 점수를 묶어 '점수 낮은 실행 -> 그 실행의 단계'로 넘어가기 (시작 코드).
tracing 도구가 화면으로 해 주는 일을 표준 라이브러리로 직접 해 봅니다. 데이터는 가짜(FAKE)입니다.
실행: python practice/w4_trace_report.py
"""
import json
import math
import pathlib
from collections import defaultdict

DATA = pathlib.Path(__file__).resolve().parent.parent / "data"
PRICE = {"demo-mini": (0.10, 0.40), "demo-large": (2.00, 8.00)}  # 가짜 단가: 100만 토큰당 달러 (입력, 출력)


def load(name):
    with open(DATA / name, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def build_traces(spans):
    """TODO 1: trace_id -> {"root": 뿌리 span(parent_id 가 None), "children": 자식 span 목록(start_ms 순)}"""
    raise NotImplementedError("TODO 1")


def cost_usd(span):
    """TODO 2: op 가 chat 인 span 만 (입력 토큰 x 입력 단가 + 출력 토큰 x 출력 단가) / 1,000,000, 나머지는 0"""
    raise NotImplementedError("TODO 2")


def summarize(t):
    """TODO 3: {"latency_ms": 뿌리 end-start, "tokens": 자식 토큰 합, "cost": 자식 비용 합,
               "tool_calls": op 가 execute_tool 인 자식 수, "errors": 자식의 error 값 목록}"""
    raise NotImplementedError("TODO 3")


def p95(values):
    """가장 가까운 순위 방식: 작은 값부터 세어 ceil(0.95 x n)번째 값"""
    v = sorted(values)
    return v[math.ceil(0.95 * len(v)) - 1]


def check():
    try:
        traces = build_traces(load("w4_spans.jsonl"))
        rows = {tid: summarize(t) for tid, t in traces.items()}
    except NotImplementedError as e:
        print("아직:", e)
        return
    tests = [
        ("실행 12건", len(traces) == 12),
        ("tr05 지연 7105ms", rows["tr05"]["latency_ms"] == 7105),
        ("tr11 도구 호출 4회", rows["tr11"]["tool_calls"] == 4),
        ("tr09 오류 timeout", rows["tr09"]["errors"] == ["timeout"]),
        ("총비용 $0.0330", round(sum(r["cost"] for r in rows.values()), 4) == 0.0330),
        ("p95 7105ms", p95([r["latency_ms"] for r in rows.values()]) == 7105),
    ]
    for name, ok in tests:
        print(f"{'통과' if ok else '다시 보기'}  {name}")
    print("\n다음 단계 TODO 4: data/w4_scores.jsonl 의 grounding 점수로 정렬해 낮은 3건의 자식 span 을 출력하고,")
    print("               낮은 점수 실행들의 공통점을 한 줄로 적어 보세요.")


if __name__ == "__main__":
    check()
