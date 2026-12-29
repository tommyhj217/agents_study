"""E2 실습: 컨텍스트 예산 맞추기. 길어진 대화를 지우고 줄이되, 결정과 남은 일은 잃지 않게 합니다.
토큰 수는 데이터에 적힌 가짜 값이고, 모델은 부르지 않습니다 (풀이).
실행: python solutions/e2_context.py
"""
import copy
import json
import pathlib

DATA = pathlib.Path(__file__).resolve().parent.parent / "data"
SESSION = json.loads((DATA / "e2_session.json").read_text(encoding="utf-8"))
DOCS = json.loads((DATA / "e2_docs.json").read_text(encoding="utf-8"))
STUB = 15  # 지운 자리에 남기는 한 줄의 토큰


def total(messages, system=SESSION["system_tokens"]):
    """시스템 프롬프트와 모든 메시지의 토큰 합"""
    return system + sum(m["tokens"] for m in messages)


def clear_results(messages, keep=2):
    """마지막 keep 개를 뺀 tool_result 를 짧은 표시로 바꾼 새 목록. 원본은 그대로 두기
    text 는 "[지움] 다시 보려면 {ref}", tokens 는 STUB. id, kind, ref 는 남깁니다"""
    out = copy.deepcopy(messages)
    results = [m for m in out if m["kind"] == "tool_result"]
    for m in results[:len(results) - keep]:
        m["text"], m["tokens"] = f"[지움] 다시 보려면 {m['ref']}", STUB
    return out


def compact(messages, keep=4):
    """마지막 keep 개만 그대로 두고, 앞은 메시지 하나로. 앞부분의 decision 과 open 은 글을 그대로 옮기고 나머지는 버림
    {"id": "sum", "kind": "summary", "text": 옮긴 글을 줄바꿈으로 이은 것, "tokens": 옮긴 것들의 토큰 합 + 20}"""
    old, recent = messages[:-keep], messages[-keep:]
    kept = [m for m in old if m["kind"] in ("decision", "open")]
    summary = {"id": "sum", "kind": "summary", "text": "\n".join(m["text"] for m in kept), "tokens": sum(m["tokens"] for m in kept) + 20}
    return [summary] + copy.deepcopy(recent)


def fit(messages, budget):
    """예산에 들 때까지 약한 방법부터. (메시지, 쓴 방법 목록) 을 돌려주기
    이미 들면 [], clear_results 로 되면 ["지우기"], 그래도 넘으면 지운 것을 compact 해서 ["지우기", "압축"]"""
    if total(messages) <= budget:
        return messages, []
    cleared = clear_results(messages)
    if total(cleared) <= budget:
        return cleared, ["지우기"]
    return compact(cleared), ["지우기", "압축"]


def pick_docs(docs, words, budget):
    """질문의 단어와 about 이 겹치는 수를 토큰으로 나눈 값이 큰 문서부터, 예산 안에 드는 것만 ref 목록으로. 겹침 0 은 제외"""
    hits = lambda d: len(set(words) & set(d["about"]))
    out, left = [], budget
    for d in sorted((d for d in docs if hits(d)), key=lambda d: -hits(d) / d["tokens"]):
        if d["tokens"] <= left:
            out.append(d["ref"])
            left -= d["tokens"]
    return out


if __name__ == "__main__":
    M = SESSION["messages"]
    print(f"처음            {total(M):>6,} 토큰  메시지 {len(M)}개")
    for budget in (6000, 3500):
        out, how = fit(M, budget)
        print(f"예산 {budget:,}      {total(out):>6,} 토큰  메시지 {len(out)}개  방법: {' + '.join(how)}")
    print("\n압축 뒤 맨 앞 메시지:")
    print(fit(M, 3500)[0][0]["text"])
    print("\n질문에 맞는 문서 (예산 1,000):", ", ".join(pick_docs(DOCS, ["AP-300", "AP-500", "소음", "시험"], 1000)))
    print("다 넣었다면:", f"{sum(d['tokens'] for d in DOCS):,} 토큰")
