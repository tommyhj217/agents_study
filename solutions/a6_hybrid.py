"""A6 풀이: 문서 읽기 결과를 조각내고, 두 검색을 RRF 로 합치기.
실행: python solutions/a6_hybrid.py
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
    chunks, title = [], ""
    for b in layout["blocks"]:
        if b["role"] == "title":
            title = b["text"]
        elif b["role"] == "pageNumber":
            continue
        elif b["role"] == "sectionHeading":
            chunks.append({"title": title, "heading": b["text"], "page": b["page"], "text": "", "check": []})
        else:
            c = chunks[-1]
            c["text"] = (c["text"] + "\n" + b["text"]).strip()
            c["check"] += [w["content"] for w in b["words"] if w["confidence"] < min_conf]
    return chunks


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
    score = Counter()
    for ranking in rankings:
        for pos, doc in enumerate(ranking, start=1):
            score[doc] += 1 / (k + pos)
    return sorted(score, key=lambda d: (-score[d], d))


def recall_at(ranked, answers, k):
    return len(set(ranked[:k]) & set(answers)) / len(answers)


if __name__ == "__main__":
    for c in to_chunks(load("a6_layout.json")):
        print(f"[{c['page']}쪽] {c['heading']}  {len(c['text'])}자" + (f"  다시 볼 글자: {', '.join(c['check'])}" if c["check"] else ""))
    docs, qs = load("a6_docs.json")["docs"], load("a6_questions.json")["questions"]
    for k in (1, 2, 3):
        total = Counter()
        for q in qs:
            kw, ve = keyword_rank(q["text"], docs), vector_rank(q["vector"], docs)
            for name, r in (("단어", kw), ("벡터", ve), ("합침", rrf([kw, ve]))):
                total[name] += recall_at(r, q["answer_docs"], k)
        print(f"recall@{k}  " + "  ".join(f"{n} {v / len(qs):.2f}" for n, v in total.items()))
    for q in qs:
        kw, ve = keyword_rank(q["text"], docs), vector_rank(q["vector"], docs)
        print(f"{q['id']} {q['text']}\n   정답 {q['answer_docs']}  단어 {kw[:3]}  벡터 {ve[:3]}  합침 {rrf([kw, ve])[:3]}")
