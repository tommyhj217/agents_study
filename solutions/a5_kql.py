"""A5 풀이: KQL 로 하는 집계를 파이썬으로 직접 해 보기.
실행: python solutions/a5_kql.py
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
    g = defaultdict(list)
    for r in rows:
        g[r["Name"]].append(r)
    return {n: {"count": len(x), "failed": sum(not r["Success"] for r in x),
                "p95_ms": p95([r["DurationMs"] for r in x if r["Success"]])} for n, x in g.items()}


def tokens_by_deployment(rows):
    out = defaultdict(int)
    for r in rows:
        p = r["Properties"]
        if p.get("gen_ai.operation.name") == "chat":
            out[p["gen_ai.request.model"]] += (p.get("gen_ai.usage.input_tokens", 0)
                                               + p.get("gen_ai.usage.output_tokens", 0))
    return dict(out)


def slowest(rows):
    roots = [r for r in rows if r["ParentId"] == ""]
    top = max(roots, key=lambda r: r["DurationMs"])
    kids = [r for r in rows if r["OperationId"] == top["OperationId"] and r["ParentId"]]
    return top["OperationId"], max(kids, key=lambda r: r["DurationMs"])["Name"]


def minute(r):
    return int(r["TimeGenerated"][11:13]) * 60 + int(r["TimeGenerated"][14:16])


def alert_windows(rows, code="429", size=5, threshold=3):
    count = defaultdict(int)
    for r in rows:
        if r["ResultCode"] == code:
            count[minute(r) // size * size] += 1
    return {f"{m // 60:02d}:{m % 60:02d}": n for m, n in sorted(count.items()) if n > threshold}


if __name__ == "__main__":
    rows = load()
    print(f"기록 {len(rows)}줄, 요청 {len({r['OperationId'] for r in rows})}건")
    for n, s in sorted(by_name(rows).items(), key=lambda x: -x[1]["p95_ms"]):
        print(f"  {n:<26} {s['count']:>3}번  실패 {s['failed']}  p95 {s['p95_ms']}ms")
    print("배포별 토큰:", tokens_by_deployment(rows))
    print("가장 느린 요청과 범인:", *slowest(rows))
    print("5분에 429 가 3번 넘은 때:", alert_windows(rows))
