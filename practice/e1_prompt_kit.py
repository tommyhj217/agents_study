"""E1 실습: 프롬프트를 코드처럼 다루기. 조각을 조립하고, 빠진 것을 검사하고, 세 버전의 답을 같은 문제로 채점합니다.
모델은 부르지 않습니다. data/e1_outputs.json 의 답은 연습용으로 지어낸 것입니다 (시작 코드).
실행: python practice/e1_prompt_kit.py
"""
import json
import pathlib
import re

DATA = pathlib.Path(__file__).resolve().parent.parent / "data"
CASES = json.loads((DATA / "e1_cases.json").read_text(encoding="utf-8"))
PROMPTS = json.loads((DATA / "e1_prompts.json").read_text(encoding="utf-8"))
OUTPUTS = json.loads((DATA / "e1_outputs.json").read_text(encoding="utf-8"))


def clean(doc):
    """TODO 1: 문서 안의 < 와 > 를 &lt; &gt; 로 바꾸기. 문서가 </document> 를 써서 자기 칸을 빠져나오지 못하게 합니다"""
    raise NotImplementedError("TODO 1")


def render(p, doc, question):
    """TODO 2: 조각을 한 글로. 순서는 문서 -> 역할 -> 지시 -> 예시 -> 출력 모양 -> 질문(맨 끝). 빈 조각은 건너뛰기
    칸 이름: <document> <role> <instructions> <examples> 안에 <example> 여러 개, <output_format> <question>"""
    raise NotImplementedError("TODO 2")


def lint(p):
    """TODO 3: 빠진 것의 목록. "출력 모양 없음" / "예시 3개 미만" / "모를 때 규칙 없음"(unknown_rule 이 False) /
    "금지만 있음"(지시가 있고, 모든 지시가 "마세요." 로 끝남). 이 순서로"""
    raise NotImplementedError("TODO 3")


def parse(raw):
    """TODO 4: 답에서 { 부터 } 까지를 찾아 dict 로. 앞뒤에 말이나 ``` 가 붙어도 됩니다. 못 찾거나 깨졌으면 None"""
    raise NotImplementedError("TODO 4")


def score(outputs, cases):
    """TODO 5: {"읽힘": JSON 으로 읽힌 수, "정답": expected 와 똑같은 수, "지어냄": 답이 unknown 이어야 하는데 ok 라고 한 수}"""
    raise NotImplementedError("TODO 5")


def check():
    c11 = next(c for c in CASES if c["id"] == "c11")
    try:
        clean("")
        text = render(PROMPTS["v3"], c11["doc"], c11["question"])
        v1 = render(PROMPTS["v1"], "문서", "질문")
        lints = {k: lint(p) for k, p in PROMPTS.items()}
        parsed = [parse('{"a": 1}'), parse('```json\n{"a": 1}\n```'), parse("답: 7"), parse("{깨짐}")]
        s = {k: score(o, CASES) for k, o in OUTPUTS.items()}
    except NotImplementedError as e:
        print("아직:", e)
        return
    tests = [
        ("문서가 자기 칸을 빠져나오지 못함", text.count("</document>") == 1 and "&lt;/document&gt;" in text),
        ("문서가 맨 앞, 질문이 맨 끝", text.startswith("<document>") and text.endswith("</question>")),
        ("예시 3개가 각각 <example> 안에", text.count("<example>") == 3),
        ("v1 은 빈 조각을 건너뜀", "<role>" not in v1 and "<examples>" not in v1 and "<output_format>" not in v1),
        ("검사: v1 은 4가지, v2 는 2가지, v3 은 0가지", [len(lints[k]) for k in ("v1", "v2", "v3")] == [4, 2, 0]),
        ("읽기: 말이 붙어도 읽고, 깨지면 None", parsed == [{"a": 1}, {"a": 1}, None, None]),
        ("정답 1 / 7 / 11", [s[k]["정답"] for k in ("v1", "v2", "v3")] == [1, 7, 11]),
        ("지어냄 0 / 3 / 0", [s[k]["지어냄"] for k in ("v1", "v2", "v3")] == [0, 3, 0]),
    ]
    for name, ok in tests:
        print(f"{'통과' if ok else '다시 보기'}  {name}")
    print("\n더 생각하기: v3 이 틀린 c08 은 왜 틀렸을까요? 문서의 어떤 말 때문인지 보고, 지시를 한 줄 고쳐 보세요.")


if __name__ == "__main__":
    check()
