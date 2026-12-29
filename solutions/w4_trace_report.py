"""4주 풀이: span 목록과 점수를 묶어 '점수 낮은 실행 -> 그 실행의 단계'로 바로 넘어가는 보고서.
tracing 도구(Langfuse, MLflow 등)가 화면으로 해 주는 일을 표준 라이브러리로 직접 해 봅니다.
데이터는 가짜(FAKE)입니다. 실행: python solutions/w4_trace_report.py
"""
import json
import math
import pathlib
from collections import defaultdict
from statistics import median

DATA = pathlib.Path(__file__).resolve().parent.parent / "data"
# 가짜 단가: 100만 토큰당 달러 (입력, 출력)
PRICE = {"demo-mini": (0.10, 0.40), "demo-large": (2.00, 8.00)}


def load(name):
    with open(DATA / name, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def build_traces(spans):
    """trace_id -> {"root": span, "children": [span...]} (시작 시각 순)"""
    traces = defaultdict(lambda: {"root": None, "children": []})
    for s in spans:
        t = traces[s["trace_id"]]
        if s["parent_id"] is None:
            t["root"] = s
        else:
            t["children"].append(s)
    for t in traces.values():
        t["children"].sort(key=lambda s: s["start_ms"])
    return dict(traces)


def cost_usd(span):
    if span.get("op") != "chat":
        return 0.0
    pin, pout = PRICE[span["model"]]
    return (span["input_tokens"] * pin + span["output_tokens"] * pout) / 1_000_000


def summarize(t):
    kids = t["children"]
    return {
        "latency_ms": t["root"]["end_ms"] - t["root"]["start_ms"],
        "tokens": sum(s.get("input_tokens", 0) + s.get("output_tokens", 0) for s in kids),
        "cost": sum(cost_usd(s) for s in kids),
        "tool_calls": sum(s["op"] == "execute_tool" for s in kids),
        "errors": [s["error"] for s in kids if s.get("error")],
    }


def p95(values):
    """가장 가까운 순위(nearest-rank) 방식: 작은 값부터 세어 ceil(0.95 x n)번째 값"""
    v = sorted(values)
    return v[math.ceil(0.95 * len(v)) - 1]


def main():
    traces = build_traces(load("w4_spans.jsonl"))
    scores = defaultdict(dict)
    for sc in load("w4_scores.jsonl"):
        scores[sc["trace_id"]][sc["name"]] = sc["value"]

    rows = {tid: {**summarize(t), **scores[tid]} for tid, t in sorted(traces.items())}
    lat = [r["latency_ms"] for r in rows.values()]
    print(f"실행 {len(rows)}건 | 지연 중앙값 {median(lat):.0f}ms, p95 {p95(lat)}ms | "
          f"총비용 ${sum(r['cost'] for r in rows.values()):.4f}")

    print("\n[점수 낮은 3건과 그 단계]")
    worst = sorted(rows.items(), key=lambda kv: (kv[1]["grounding"], kv[1]["required_fields"]))[:3]
    for tid, r in worst:
        print(f"{tid}  grounding {r['grounding']}  required_fields {r['required_fields']}  "
              f"{r['latency_ms']}ms  ${r['cost']:.4f}")
        for s in traces[tid]["children"]:
            err = f"  <- {s['error']}" if s.get("error") else ""
            print(f"    {s['name']:<28} {s['end_ms'] - s['start_ms']:>5}ms{err}")

    low = [tid for tid, r in rows.items() if r["grounding"] < 0.8]
    with_err = [tid for tid in low if rows[tid]["errors"]]
    print(f"\n[공통점] grounding < 0.8 인 {len(low)}건 중 {len(with_err)}건에 도구 오류가 있음: "
          + ", ".join(f"{t}({rows[t]['errors'][0]})" for t in with_err))
    print("  -> 도구가 실패했는데 다시 시도하거나 '모른다'고 하지 않고 답을 써 버린 것")

    many = [tid for tid, r in rows.items() if r["tool_calls"] >= 3]
    print(f"\n[느리고 비싼 실행] 같은 도구를 3번 이상 부른 실행: "
          + ", ".join(f"{t}({rows[t]['tool_calls']}회, {rows[t]['latency_ms']}ms, ${rows[t]['cost']:.4f})" for t in many))
    print("  -> 점수는 1.0이라 점수만 보면 안 보임. 지연·비용·도구 호출 수를 같이 봐야 찾을 수 있음")


if __name__ == "__main__":
    main()
