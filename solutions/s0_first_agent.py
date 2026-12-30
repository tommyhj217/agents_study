"""시작 실습: 가장 작은 agent 를 직접 돌려 봅니다. 가짜 모델이 '도구를 불러 줘'라고 하면 도구를 부르고, 결과를 다시 모델에게 줍니다.
진짜 AI 모델은 부르지 않습니다. 모델 자리에는 정해진 대로 움직이는 가짜가 들어 있습니다 (풀이).
실행: python solutions/s0_first_agent.py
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
    """data/s0_specs.json 을 읽어 사전(dict)으로 돌려주기.
    힌트: json.loads((DATA / "s0_specs.json").read_text(encoding="utf-8"))"""
    return json.loads((DATA / "s0_specs.json").read_text(encoding="utf-8"))


def search_spec(model):
    """도구. 모델이 있으면 그 사양 사전을, 없으면 {"error": "not_found: 모델이름"} 을 돌려주기"""
    specs = load_specs()
    return specs[model] if model in specs else {"error": f"not_found: {model}"}


def run_agent(question, model, log, max_steps=5):
    """agent 한 번 돌리기. 아래 순서를 max_steps 번까지 되풀이합니다.
    1) out = model(messages) 를 부르고 log 에 {"kind": "model", "out": out} 를 남긴다
    2) out 에 "answer" 가 있으면 그 글을 돌려주고 끝
    3) 아니면 도구를 부른다: result = search_spec(**out["args"]), log 에 {"kind": "tool", "name": out["tool"], "args": out["args"], "result": result}
    4) messages 에 {"role": "tool", "content": result} 를 붙이고 1)로
    max_steps 번 돌아도 답이 없으면 "멈춤: 단계가 너무 많아요" 를 돌려준다"""
    messages = [{"role": "user", "content": question}]
    for _ in range(max_steps):
        out = model(messages)
        log.append({"kind": "model", "out": out})
        if "answer" in out:
            return out["answer"]
        result = search_spec(**out["args"])
        log.append({"kind": "tool", "name": out["tool"], "args": out["args"], "result": result})
        messages.append({"role": "tool", "content": result})
    return "멈춤: 단계가 너무 많아요"


def count(log):
    """기록(log)에서 종류별 단계 수 세기. 예: {"model": 2, "tool": 1}"""
    c = {}
    for e in log:
        c[e["kind"]] = c.get(e["kind"], 0) + 1
    return c


if __name__ == "__main__":
    for q in ("AP-300 사양 알려 줘", "AP-900 사양 알려 줘"):
        log = []
        print("질문:", q)
        print("답:  ", run_agent(q, FakeModel(), log))
        for i, e in enumerate(log, 1):
            print(f"   {i}. {e['kind']:<5}", e.get("out") or {"도구": e["name"], "인자": e["args"], "결과": e["result"]})
        print("   단계 수:", count(log))
