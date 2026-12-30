"""LangGraph 과정 실습: 사람 승인이 들어간 문서 게시 흐름을 LangGraph 로 만듭니다. 같은 흐름을 그냥 Python 으로 쓴 판(plain_flow)과 견줍니다.
필요한 것: pip install langgraph (Python 3.11 이상). 모델은 부르지 않습니다. 이름과 값은 모두 가짜입니다 (풀이).
실행: python solutions/g1_approval.py
"""
import json
import operator
import pathlib
from typing import Annotated, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

DATA = pathlib.Path(__file__).resolve().parent.parent / "data"
REQS = {r["id"]: r for r in json.loads((DATA / "g1_requests.json").read_text(encoding="utf-8"))}
RUNS = {"approve": 0}  # 승인 노드가 몇 번 실행됐는지 (interrupt 앞의 코드가 다시 도는 것을 보려고)


class State(TypedDict, total=False):
    id: str
    title: str
    fields: dict
    need: list
    missing: list
    tries: int
    answer: str
    result: str
    log: Annotated[list, operator.add]  # 덮어쓰지 않고 이어 붙이는 칸 (reducer)


def collect(s):  # 자료 모으기. 두 번째에는 나중에 들어온 값까지 합침
    f = dict(s["fields"])
    if s.get("tries", 0) >= 1:
        f.update(REQS[s["id"]].get("later", {}))
    return {"fields": f, "tries": s.get("tries", 0) + 1, "log": ["모으기"]}


def check_fields(s):
    return {"missing": [k for k in s["need"] if k not in s["fields"]], "log": ["검사"]}


def approve(s):
    RUNS["approve"] += 1
    answer = interrupt({"question": f"'{s['title']}'을 게시할까요?", "fields": s["fields"]})  # 여기서 멈춤
    return {"answer": answer, "log": [f"사람:{answer}"]}


def publish(s):
    return {"result": "게시", "log": ["게시"]}


def archive(s):
    return {"result": "보관", "log": ["보관"]}


def plain_flow(req, ask):
    """같은 흐름을 프레임워크 없이. ask(질문) 가 사람의 답을 바로 돌려줄 때만 됩니다 (멈췄다 며칠 뒤 이어 가기는 안 됨)"""
    s = {"id": req["id"], "title": req["title"], "fields": req["fields"], "need": req["need"], "tries": 0, "log": []}
    while True:
        s.update({k: v for k, v in collect(s).items() if k != "log"}); s["log"].append("모으기")
        s["missing"] = check_fields(s)["missing"]; s["log"].append("검사")
        if not s["missing"]:
            break
        if s["tries"] >= 2:
            s["log"].append("보관"); s["result"] = "보관"
            return s
    s["answer"] = ask(f"'{s['title']}'을 게시할까요?"); s["log"].append(f"사람:{s['answer']}")
    s["result"] = "게시" if s["answer"] == "승인" else "보관"; s["log"].append(s["result"])
    return s


def first_state(req):
    return {"id": req["id"], "title": req["title"], "fields": req["fields"], "need": req["need"], "tries": 0, "log": []}


def after_check(s):
    """검사 다음 갈 곳의 이름을 돌려주기.
    빠진 것(missing)이 없으면 "approve", 있는데 tries 가 2 미만이면 "collect"(한 번 더 모으기), 2 이상이면 "archive" """
    if not s["missing"]:
        return "approve"
    return "collect" if s["tries"] < 2 else "archive"


def build(checkpointer):
    """그래프 만들기. StateGraph(State) 에
    노드 다섯 개: "collect"(collect), "check"(check_fields), "approve", "publish", "archive"
    길: START→collect, collect→check, check 다음은 add_conditional_edges("check", after_check, ["approve", "collect", "archive"]),
        approve 다음은 add_conditional_edges("approve", lambda s: "publish" if s["answer"] == "승인" else "archive", ["publish", "archive"]),
        (끝의 목록은 갈 수 있는 곳들. 그림을 그릴 때 씀)
        publish→END, archive→END
    마지막에 compile(checkpointer=checkpointer) 한 것을 돌려주기 (저장 지점이 있어야 멈췄다 이어 갈 수 있음)"""
    g = StateGraph(State)
    for name, fn in [("collect", collect), ("check", check_fields), ("approve", approve), ("publish", publish), ("archive", archive)]:
        g.add_node(name, fn)
    g.add_edge(START, "collect")
    g.add_edge("collect", "check")
    g.add_conditional_edges("check", after_check, ["approve", "collect", "archive"])
    g.add_conditional_edges("approve", lambda s: "publish" if s["answer"] == "승인" else "archive", ["publish", "archive"])
    g.add_edge("publish", END)
    g.add_edge("archive", END)
    return g.compile(checkpointer=checkpointer)


def start(app, req, thread):
    """요청 하나로 흐름을 시작하기. config = {"configurable": {"thread_id": thread}}
    out = app.invoke(first_state(req), config). 멈췄으면 out["__interrupt__"][0].value 의 "question" 을, 끝났으면 None 을 돌려주기"""
    out = app.invoke(first_state(req), {"configurable": {"thread_id": thread}})
    return out["__interrupt__"][0].value["question"] if "__interrupt__" in out else None


def resume(app, thread, answer):
    """멈춘 흐름을 사람의 답으로 이어 가고, 끝난 상태(dict)를 돌려주기.
    app.invoke(Command(resume=answer), {"configurable": {"thread_id": thread}})"""
    return app.invoke(Command(resume=answer), {"configurable": {"thread_id": thread}})


if __name__ == "__main__":
    app = build(InMemorySaver())
    print(app.get_graph().draw_mermaid())
    for k, r in REQS.items():
        q = start(app, r, k)
        print(f"{k} {r['title']}\n   멈춤: {q}")
        s = resume(app, k, r["answer"])
        print("   지나간 길:", " > ".join(s["log"]), "| 결과:", s["result"])
