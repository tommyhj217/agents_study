"""A6 실습: 문서 읽기 결과를 조각내고, 두 검색을 RRF 로 합치기 (시작 코드).
단어 검색과 벡터 검색은 만들어 두었습니다. 조각내기, 합치기, 채점을 채우세요.
실행: python practice/a6_hybrid.py
"""
import json
import math
import pathlib
import re
from collections import Counter

DATA = pathlib.Path(__file__).resolve().parent.parent / "data"


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


# ---- 1. 조각내기 -----------------------------------------------------------
def to_chunks(layout, min_conf=0.8):
    """TODO 1: 제목(sectionHeading)마다 조각 하나
    {"title": 문서 제목, "heading": 절 제목, "page": 쪽, "text": 본문을 줄바꿈으로 이은 것, "check": 확신도가 min_conf 미만인 글자}
    role 이 title 이면 문서 제목으로 기억하고, pageNumber 는 버립니다. 표(table)는 text 를 그대로 붙입니다."""
    raise NotImplementedError("TODO 1")


# ---- 2. 두 가지 검색 (주어진 코드) --------------------------------------------
def tokens(text):
    return re.findall(r"[A-Za-z]+-?\d+[A-Za-z]?|[가-힣]+|\d+\w*", text)


def keyword_rank(query, docs, k1=1.2, b=0.75):
    toks = {d["id"]: tokens(d["text"]) for d in docs}
    avg = sum(map(len, toks.values())) / len(docs)
    df = Counter(t for ts in toks.values() for t in set(ts))
    score = {}
    for i, ts in toks.items():
        tf = Counter(ts)
        s = sum(math.log(1 + (len(docs) - df[q] + .5) / (df[q] + .5)) * tf[q] * (k1 + 1)
                / (tf[q] + k1 * (1 - b + b * len(ts) / avg)) for q in tokens(query) if q in tf)
        if s > 0:
            score[i] = s
    return sorted(score, key=lambda i: (-score[i], i))


def vector_rank(vec, docs):
    cos = lambda a, c: sum(x * y for x, y in zip(a, c)) / (math.hypot(*a) * math.hypot(*c))
    return sorted((d["id"] for d in docs), key=lambda i: -cos(vec, next(d["vector"] for d in docs if d["id"] == i)))


# ---- 3. 합치기와 채점 --------------------------------------------------------
def rrf(rankings, k=60):
    """TODO 2: 순위 목록 여러 개를 합치기. 문서마다 1 / (k + 순위) 를 더하고(순위는 1부터) 큰 순으로.
    점수가 같으면 id 순"""
    raise NotImplementedError("TODO 2")


def recall_at(ranked, answers, k):
    """TODO 3: 위에서 k 개 안에 정답 문서가 얼마나 들어왔나 (들어온 정답 수 / 전체 정답 수)"""
    raise NotImplementedError("TODO 3")


def check():
    docs, qs = load("a6_docs.json")["docs"], load("a6_questions.json")["questions"]
    try:
        chunks = to_chunks(load("a6_layout.json"))
        toy = rrf([["a", "b", "c"], ["c", "a"]])
        avg = {"단어": 0, "벡터": 0, "합침": 0}
        for q in qs:
            kw, ve = keyword_rank(q["text"], docs), vector_rank(q["vector"], docs)
            for name, r in (("단어", kw), ("벡터", ve), ("합침", rrf([kw, ve]))):
                avg[name] += recall_at(r, q["answer_docs"], 2) / len(qs)
    except NotImplementedError as e:
        print("아직:", e)
        return
    tests = [
        ("조각 3개", len(chunks) == 3),
        ("전원 조각에 표가 붙어 있음", "| 소음 | 29dB |" in chunks[1]["text"]),
        ("다시 볼 글자 45W, F-14A", [c["check"] for c in chunks] == [[], ["45W"], ["F-14A"]]),
        ("a, c, b 순서로 합쳐짐", toy == ["a", "c", "b"]),
        ("recall@2: 합침 0.94 > 벡터 0.81 > 단어 0.38",
         (round(avg["합침"], 2), round(avg["벡터"], 2), round(avg["단어"], 2)) == (0.94, 0.81, 0.38)),
    ]
    for name, ok in tests:
        print(f"{'통과' if ok else '다시 보기'}  {name}")
    print("\n더 생각하기: '필터를' 로 물으면 단어 검색이 '필터' 를 못 찾습니다. 어느 설정이 이걸 도와줄까요?")


if __name__ == "__main__":
    check()
