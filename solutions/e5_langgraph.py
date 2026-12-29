"""E5 비교: 같은 흐름을 LangGraph 로 (선택). 직접 만든 e5_graph.py 와 한 줄씩 견주어 보세요.
준비: pip install langgraph   (langgraph 1.3.6 에서 실행 확인, 2026-12-29)
실행: python solutions/e5_langgraph.py
"""
import json
import operator
import pathlib
from typing import Annotated, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

E5 = json.loads((pathlib.Path(__file__).resolve().parent.parent / "data" / "e5_requests.json").read_text(encoding="utf-8"))
NOTES = E5["notes"]


class State(TypedDict, total=False):
    kind: str
    model: str
    found: Annotated[list, operator.add]  # 이어 붙이는 칸 (reducer)
    log: Annotated[list, operator.add]
    tries: int
    draft: str
    answer: str
    result: str


def search(kind):
    return lambda s: {"found": [f"{kind}: {NOTES[kind][s['model']]}"], "log": [f"찾기:{kind}"]}


def write(s):
    tries = s.get("tries", 0)
    use = s["found"] if tries else s["found"][:2]
    return {"draft": " / ".join(use), "tries": tries + 1, "log": ["쓰기"]}


def approve(s):
    answer = interrupt(f"게시할까요? {s['draft']}")  # 여기서 멈추고, 이어서 할 때 이 노드의 첫 줄부터 다시 실행됨
    return {"answer": answer, "log": [f"사람:{answer}"]}


g = StateGraph(State)
g.add_node("classify", lambda s: {"log": ["분류"]})
g.add_node("direct", lambda s: {"result": NOTES["사양"][s["model"]], "log": ["바로 답"]})
for name, kind in (("spec", "사양"), ("test", "시험"), ("rule", "규정")):
    g.add_node(name, search(kind))
    g.add_edge(name, "write")
g.add_node("write", write)
g.add_node("approve", approve)
g.add_node("publish", lambda s: {"result": "게시함", "log": ["게시"]})
g.add_node("keep", lambda s: {"result": "게시하지 않고 보관함", "log": ["보관"]})
g.add_edge(START, "classify")
g.add_conditional_edges("classify", lambda s: "direct" if s["kind"] == "질문" else ["spec", "test", "rule"], ["direct", "spec", "test", "rule"])
g.add_conditional_edges("write", lambda s: "approve" if all(f"{k}:" in s["draft"] for k in NOTES) else "write", ["approve", "write"])
g.add_conditional_edges("approve", lambda s: "publish" if s["answer"] == "승인" else "keep", ["publish", "keep"])
for name in ("direct", "publish", "keep"):
    g.add_edge(name, END)
app = g.compile(checkpointer=InMemorySaver())  # 멈추려면 checkpointer 가 꼭 있어야 함

if __name__ == "__main__":
    for r in E5["requests"]:
        config = {"configurable": {"thread_id": r["id"]}, "recursion_limit": 12}
        out = app.invoke({"kind": r["kind"], "model": r["model"]}, config)
        print(f"{r['id']} {r['text']}")
        if "__interrupt__" in out:
            print("   멈춤:", out["__interrupt__"][0].value)
            out = app.invoke(Command(resume=r["answer"]), config)
        print("   지나간 길:", " > ".join(out["log"]))
        print("   결과:", out["result"])
