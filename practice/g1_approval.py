"""LangGraph 과정 실습: 사람 승인이 들어간 문서 게시 흐름을 LangGraph 로 만듭니다. 같은 흐름을 그냥 Python 으로 쓴 판(plain_flow)과 견줍니다.
필요한 것: pip install langgraph (Python 3.11 이상). 모델은 부르지 않습니다. 이름과 값은 모두 가짜입니다 (시작 코드).
실행: python practice/g1_approval.py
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
    """TODO 1: 검사 다음 갈 곳의 이름을 돌려주기.
    빠진 것(missing)이 없으면 "approve", 있는데 tries 가 2 미만이면 "collect"(한 번 더 모으기), 2 이상이면 "archive" """
    raise NotImplementedError("TODO 1")


def build(checkpointer):
    """TODO 2: 그래프 만들기. StateGraph(State) 에
    노드 다섯 개: "collect"(collect), "check"(check_fields), "approve", "publish", "archive"
    길: START→collect, collect→check, check 다음은 add_conditional_edges("check", after_check, ["approve", "collect", "archive"]),
        approve 다음은 add_conditional_edges("approve", lambda s: "publish" if s["answer"] == "승인" else "archive", ["publish", "archive"]),
        (끝의 목록은 갈 수 있는 곳들. 그림을 그릴 때 씀)
        publish→END, archive→END
    마지막에 compile(checkpointer=checkpointer) 한 것을 돌려주기 (저장 지점이 있어야 멈췄다 이어 갈 수 있음)"""
    raise NotImplementedError("TODO 2")


def start(app, req, thread):
    """TODO 3: 요청 하나로 흐름을 시작하기. config = {"configurable": {"thread_id": thread}}
    out = app.invoke(first_state(req), config). 멈췄으면 out["__interrupt__"][0].value 의 "question" 을, 끝났으면 None 을 돌려주기"""
    raise NotImplementedError("TODO 3")


def resume(app, thread, answer):
    """TODO 4: 멈춘 흐름을 사람의 답으로 이어 가고, 끝난 상태(dict)를 돌려주기.
    app.invoke(Command(resume=answer), {"configurable": {"thread_id": thread}})"""
    raise NotImplementedError("TODO 4")


def check():
    try:
        runs = build.__globals__["RUNS"]  # build 가 쓰는 승인 횟수 칸
        runs["approve"] = 0
        app = build(InMemorySaver())
        q1 = start(app, REQS["d1"], "t1")
        paused = app.get_state({"configurable": {"thread_id": "t1"}})
        q3 = start(app, REQS["d3"], "t3")  # 다른 thread 가 끼어들어도
        e1 = resume(app, "t1", "승인")
        e3 = resume(app, "t3", "반려")
        start(app, REQS["d2"], "t2")
        e2 = resume(app, "t2", "승인")
        p = {k: plain_flow(REQS[k], lambda q: REQS[k]["answer"]) for k in REQS}
    except NotImplementedError as e:
        print("아직:", e)
        return
    tests = [
        ("d1 승인 앞에서 멈추고 질문을 돌려줌", q1 == "'AP-300 사양 요약'을 게시할까요?" and paused.next == ("approve",)),
        ("멈춘 동안에는 아직 게시 안 됨", "게시" not in paused.values["log"]),
        ("승인하면 게시", e1["result"] == "게시" and e1["log"] == ["모으기", "검사", "사람:승인", "게시"]),
        ("반려하면 보관 (thread 가 섞이지 않음)", e3["result"] == "보관" and q3.startswith("'AP-100")),
        ("d2 빠진 값이 있어 한 번 더 모음", e2["log"] == ["모으기", "검사", "모으기", "검사", "사람:승인", "게시"]),
        ("승인 노드는 멈출 때와 이어 갈 때 두 번씩 돈다", runs["approve"] == 6),
        ("그냥 Python 판과 결과가 같음", all(p[k]["result"] == {"d1": e1, "d2": e2, "d3": e3}[k]["result"] for k in p)),
    ]
    for name, ok in tests:
        print(f"{'통과' if ok else '다시 보기'}  {name}")
    print("\n더 생각하기: approve 노드에서 interrupt 앞에 '메일 보내기'가 있으면 몇 번 갈까요? 어디로 옮기면 될까요?")


if __name__ == "__main__":
    check()
