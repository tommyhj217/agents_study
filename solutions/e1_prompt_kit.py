"""E1 실습: 프롬프트를 코드처럼 다루기. 조각을 조립하고, 빠진 것을 검사하고, 세 버전의 답을 같은 문제로 채점합니다.
모델은 부르지 않습니다. data/e1_outputs.json 의 답은 연습용으로 지어낸 것입니다 (풀이).
실행: python solutions/e1_prompt_kit.py
"""
import json
import pathlib
import re

DATA = pathlib.Path(__file__).resolve().parent.parent / "data"
CASES = json.loads((DATA / "e1_cases.json").read_text(encoding="utf-8"))
PROMPTS = json.loads((DATA / "e1_prompts.json").read_text(encoding="utf-8"))
OUTPUTS = json.loads((DATA / "e1_outputs.json").read_text(encoding="utf-8"))


def clean(doc):
    """문서 안의 < 와 > 를 &lt; &gt; 로 바꾸기. 문서가 </document> 를 써서 자기 칸을 빠져나오지 못하게 합니다"""
    return doc.replace("<", "&lt;").replace(">", "&gt;")


def render(p, doc, question):
    """조각을 한 글로. 순서는 문서 -> 역할 -> 지시 -> 예시 -> 출력 모양 -> 질문(맨 끝). 빈 조각은 건너뛰기
    칸 이름: <document> <role> <instructions> <examples> 안에 <example> 여러 개, <output_format> <question>"""
    out = [f"<document>\n{clean(doc)}\n</document>"]
    if p["role"]:
        out.append(f"<role>{p['role']}</role>")
    if p["instructions"]:
        out.append("<instructions>\n" + "\n".join(f"- {x}" for x in p["instructions"]) + "\n</instructions>")
    if p["examples"]:
        ex = "\n".join(f"<example>{e['q']} => {json.dumps(e['a'], ensure_ascii=False)}</example>" for e in p["examples"])
        out.append(f"<examples>\n{ex}\n</examples>")
    if p["output_format"]:
        out.append(f"<output_format>{p['output_format']}</output_format>")
    out.append(f"<question>{question}</question>")
    return "\n\n".join(out)


def lint(p):
    """빠진 것의 목록. "출력 모양 없음" / "예시 3개 미만" / "모를 때 규칙 없음"(unknown_rule 이 False) /
    "금지만 있음"(지시가 있고, 모든 지시가 "마세요." 로 끝남). 이 순서로"""
    bad = []
    if not p["output_format"]:
        bad.append("출력 모양 없음")
    if len(p["examples"]) < 3:
        bad.append("예시 3개 미만")
    if not p["unknown_rule"]:
        bad.append("모를 때 규칙 없음")
    if p["instructions"] and all(x.endswith("마세요.") for x in p["instructions"]):
        bad.append("금지만 있음")
    return bad


def parse(raw):
    """답에서 { 부터 } 까지를 찾아 dict 로. 앞뒤에 말이나 ``` 가 붙어도 됩니다. 못 찾거나 깨졌으면 None"""
    m = re.search(r"\{.*\}", raw, re.S)
    try:
        return json.loads(m[0]) if m else None
    except json.JSONDecodeError:
        return None


def score(outputs, cases):
    """{"읽힘": JSON 으로 읽힌 수, "정답": expected 와 똑같은 수, "지어냄": 답이 unknown 이어야 하는데 ok 라고 한 수}"""
    r = {"읽힘": 0, "정답": 0, "지어냄": 0}
    for c in cases:
        got = parse(outputs[c["id"]])
        r["읽힘"] += got is not None
        r["정답"] += got == c["expected"]
        r["지어냄"] += bool(got) and got.get("status") == "ok" and c["expected"]["status"] == "unknown"
    return r


if __name__ == "__main__":
    print(render(PROMPTS["v3"], CASES[10]["doc"], CASES[10]["question"]))
    print("\n버전   읽힘   정답   지어냄   빠진 것")
    for k, p in PROMPTS.items():
        s = score(OUTPUTS[k], CASES)
        print(f"{k}   {s['읽힘']:>3}/12  {s['정답']:>3}/12  {s['지어냄']:>4}건   {', '.join(lint(p)) or '없음'}")
    print("\nv3 이 틀린 문제:")
    for c in CASES:
        if parse(OUTPUTS["v3"][c["id"]]) != c["expected"]:
            print(f"  {c['id']} {c['question']}  기대 {c['expected']}  답 {OUTPUTS['v3'][c['id']]}")
