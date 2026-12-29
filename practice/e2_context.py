"""E2 실습: 컨텍스트 예산 맞추기. 길어진 대화를 지우고 줄이되, 결정과 남은 일은 잃지 않게 합니다.
토큰 수는 데이터에 적힌 가짜 값이고, 모델은 부르지 않습니다 (시작 코드).
실행: python practice/e2_context.py
"""
import copy
import json
import pathlib

DATA = pathlib.Path(__file__).resolve().parent.parent / "data"
SESSION = json.loads((DATA / "e2_session.json").read_text(encoding="utf-8"))
DOCS = json.loads((DATA / "e2_docs.json").read_text(encoding="utf-8"))
STUB = 15  # 지운 자리에 남기는 한 줄의 토큰


def total(messages, system=SESSION["system_tokens"]):
    """TODO 1: 시스템 프롬프트와 모든 메시지의 토큰 합"""
    raise NotImplementedError("TODO 1")


def clear_results(messages, keep=2):
    """TODO 2: 마지막 keep 개를 뺀 tool_result 를 짧은 표시로 바꾼 새 목록. 원본은 그대로 두기
    text 는 "[지움] 다시 보려면 {ref}", tokens 는 STUB. id, kind, ref 는 남깁니다"""
    raise NotImplementedError("TODO 2")


def compact(messages, keep=4):
    """TODO 3: 마지막 keep 개만 그대로 두고, 앞은 메시지 하나로. 앞부분의 decision 과 open 은 글을 그대로 옮기고 나머지는 버림
    {"id": "sum", "kind": "summary", "text": 옮긴 글을 줄바꿈으로 이은 것, "tokens": 옮긴 것들의 토큰 합 + 20}"""
    raise NotImplementedError("TODO 3")


def fit(messages, budget):
    """TODO 4: 예산에 들 때까지 약한 방법부터. (메시지, 쓴 방법 목록) 을 돌려주기
    이미 들면 [], clear_results 로 되면 ["지우기"], 그래도 넘으면 지운 것을 compact 해서 ["지우기", "압축"]"""
    raise NotImplementedError("TODO 4")


def pick_docs(docs, words, budget):
    """TODO 5: 질문의 단어와 about 이 겹치는 수를 토큰으로 나눈 값이 큰 문서부터, 예산 안에 드는 것만 ref 목록으로. 겹침 0 은 제외"""
    raise NotImplementedError("TODO 5")


def check():
    M = SESSION["messages"]
    before = json.dumps(M, ensure_ascii=False)
    try:
        t0, cl = total(M), clear_results(M)
        a, how_a = fit(M, 20000)
        b, how_b = fit(M, 6000)
        c, how_c = fit(M, 3500)
        docs = pick_docs(DOCS, ["AP-300", "AP-500", "소음", "시험"], 1000)
    except NotImplementedError as e:
        print("아직:", e)
        return
    text = "\n".join(m["text"] for m in c)
    tests = [
        ("처음 합 11,436 토큰", t0 == 11436),
        ("오래된 도구 결과 4개만 지움", sum(m["text"].startswith("[지움]") for m in cl) == 4),
        ("지운 자리에 다시 찾을 주소가 남음", all(m["ref"] in m["text"] for m in cl if m["text"].startswith("[지움]"))),
        ("원본은 그대로", json.dumps(M, ensure_ascii=False) == before),
        ("예산이 넉넉하면 손대지 않음", how_a == [] and total(a) == t0),
        ("6,000 이면 지우기만으로 충분", how_b == ["지우기"] and total(b) == 5426),
        ("3,500 이면 압축까지", how_c == ["지우기", "압축"] and total(c) <= 3500),
        ("압축해도 결정 2개와 남은 일이 살아 있음", all(k in text for k in ("2차 시험 값", "모델이 열", "필터 교체 주기"))),
        ("작은 문서 셋을 고르고 큰 로그는 뺌", docs == ["specs/ap300.csv", "specs/ap500.csv", "tests/noise_summary.md"]),
    ]
    for name, ok in tests:
        print(f"{'통과' if ok else '다시 보기'}  {name}")
    print("\n더 생각하기: 압축할 때 '필터 이야기도 넣어 줘'라는 사용자 말은 사라졌습니다. 어떤 종류를 더 남겨야 할까요?")


if __name__ == "__main__":
    check()
