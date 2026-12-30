"""시작 실습: 가장 작은 agent 를 직접 돌려 봅니다. 가짜 모델이 '도구를 불러 줘'라고 하면 도구를 부르고, 결과를 다시 모델에게 줍니다.
진짜 AI 모델은 부르지 않습니다. 모델 자리에는 정해진 대로 움직이는 가짜가 들어 있습니다 (시작 코드).
실행: python practice/s0_first_agent.py
"""
import json
import pathlib
import re

DATA = pathlib.Path(__file__).resolve().parent.parent / "data"


class FakeModel:
    """가짜 모델. 대화(messages)를 보고 '도구를 부르겠다' 또는 '답하겠다' 중 하나를 돌려줍니다.
    진짜 모델도 이렇게 둘 중 하나를 돌려준다는 점이 같습니다."""

    def __call__(self, messages):
        last = messages[-1]
        if last["role"] == "user":  # 질문을 처음 받으면: 모델 이름을 찾아 도구를 부르겠다고 함
            m = re.search(r"AP-?\d+", last["content"])
            return {"tool": "search_spec", "args": {"model": m.group(0) if m else ""}}
        result = last["content"]  # 도구 결과를 받으면: 그걸 보고 답함
        if "error" in result:
            return {"answer": f"찾지 못했어요 ({result['error']}). 모델 이름을 다시 알려 주세요."}
        return {"answer": ", ".join(f"{k} {v}" for k, v in result.items())}


class StubbornModel:
    """끝없이 도구만 부르는 가짜 모델. 멈춤 장치를 시험할 때 씁니다"""

    def __call__(self, messages):
        return {"tool": "search_spec", "args": {"model": "AP-300"}}


def load_specs():
    """TODO 1: data/s0_specs.json 을 읽어 사전(dict)으로 돌려주기.
    힌트: json.loads((DATA / "s0_specs.json").read_text(encoding="utf-8"))"""
    raise NotImplementedError("TODO 1")


def search_spec(model):
    """TODO 2: 도구. 모델이 있으면 그 사양 사전을, 없으면 {"error": "not_found: 모델이름"} 을 돌려주기"""
    raise NotImplementedError("TODO 2")


def run_agent(question, model, log, max_steps=5):
    """TODO 3: agent 한 번 돌리기. 아래 순서를 max_steps 번까지 되풀이합니다.
    1) out = model(messages) 를 부르고 log 에 {"kind": "model", "out": out} 를 남긴다
    2) out 에 "answer" 가 있으면 그 글을 돌려주고 끝
    3) 아니면 도구를 부른다: result = search_spec(**out["args"]), log 에 {"kind": "tool", "name": out["tool"], "args": out["args"], "result": result}
    4) messages 에 {"role": "tool", "content": result} 를 붙이고 1)로
    max_steps 번 돌아도 답이 없으면 "멈춤: 단계가 너무 많아요" 를 돌려준다"""
    raise NotImplementedError("TODO 3")


def count(log):
    """TODO 4: 기록(log)에서 종류별 단계 수 세기. 예: {"model": 2, "tool": 1}"""
    raise NotImplementedError("TODO 4")


def check():
    try:
        specs = load_specs()
        miss = search_spec("AP-900")
        log1, log2, log3 = [], [], []
        a1 = run_agent("AP-300 사양 알려 줘", FakeModel(), log1)
        a2 = run_agent("AP-900 사양 알려 줘", FakeModel(), log2)
        a3 = run_agent("AP-300 사양 알려 줘", StubbornModel(), log3)
        c1 = count(log1)
    except NotImplementedError as e:
        print("아직:", e)
        return
    tests = [
        ("파일을 읽어 모델 3개를 찾음", sorted(specs) == ["AP-100", "AP-300", "AP-500"]),
        ("없는 모델은 오류로 알려 줌", miss == {"error": "not_found: AP-900"}),
        ("AP-300 답에 소음 29dB가 들어 있음", "소음 29dB" in a1),
        ("기록이 모델 → 도구 → 모델 순서", [e["kind"] for e in log1] == ["model", "tool", "model"]),
        ("없는 모델이면 지어내지 않고 되물음", "찾지 못했어요" in a2),
        ("도구만 부르는 모델은 5번에서 멈춤", a3.startswith("멈춤") and count(log3) == {"model": 5, "tool": 5}),
        ("단계 수 세기", c1 == {"model": 2, "tool": 1}),
    ]
    for name, ok in tests:
        print(f"{'통과' if ok else '다시 보기'}  {name}")
    print("\n더 생각하기: 기록(log)이 없었다면 a2 가 왜 '찾지 못했어요'라고 했는지 어떻게 알 수 있을까요?")


if __name__ == "__main__":
    check()
