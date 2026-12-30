"""E5 실습: 작은 그래프 엔진. 노드, 갈림길, 동시에 하기, 되돌아가기, 사람 승인에서 멈췄다 이어 가기를 직접 만듭니다.
LangGraph 파트에서 써 본 것을 엔진부터 직접 만들어, 안에서 무슨 일이 일어나는지 보는 것이 목적입니다. 모델은 부르지 않습니다 (풀이).
실행: python solutions/e5_graph.py
"""
import copy
import json
import pathlib

DATA = pathlib.Path(__file__).resolve().parent.parent / "data"
E5 = json.loads((DATA / "e5_requests.json").read_text(encoding="utf-8"))
END = "END"
ADD = {"found", "log"}  # 덮어쓰지 않고 뒤에 이어 붙이는 칸 (reducer)


class Pause(Exception):
    """노드가 사람의 답을 기다릴 때 냄"""


def search(kind):  # 자료 하나를 찾는 노드를 만들어 줌
    return lambda s: {"found": [f"{kind}: {E5['notes'][kind][s['model']]}"], "log": [f"찾기:{kind}"]}


def write(s):  # 첫 초안에는 일부러 하나를 빠뜨림
    use = s["found"] if s["tries"] else s["found"][:2]
    return {"draft": " / ".join(use), "tries": s["tries"] + 1, "log": ["쓰기"]}


def approve(s):
    if "answer" not in s:
        raise Pause(f"게시할까요? {s['draft']}")
    return {"log": [f"사람:{s['answer']}"]}


NODES = {
    "분류": lambda s: {"log": ["분류"]},
    "바로 답": lambda s: {"result": E5["notes"]["사양"][s["model"]], "log": ["바로 답"]},
    "사양": search("사양"), "시험": search("시험"), "규정": search("규정"),
    "쓰기": write,
    "검사": lambda s: {"ok": all(f"{k}:" in s["draft"] for k in ("사양", "시험", "규정")), "log": ["검사"]},
    "승인": approve,
    "게시": lambda s: {"result": "게시함", "log": ["게시"]},
    "보관": lambda s: {"result": "게시하지 않고 보관함", "log": ["보관"]},
}
EDGES = {  # 글자 = 늘 그쪽, 목록 = 동시에 여러 곳, 함수 = 상태를 보고 고름
    "분류": lambda s: "바로 답" if s["kind"] == "질문" else ["사양", "시험", "규정"],
    "사양": "쓰기", "시험": "쓰기", "규정": "쓰기",
    "쓰기": "검사",
    "검사": lambda s: "승인" if s["ok"] else "쓰기",
    "승인": lambda s: "게시" if s["answer"] == "승인" else "보관",
    "바로 답": END, "게시": END, "보관": END,
}


def start(req):
    keep = {k: req[k] for k in ("kind", "model", "text")}
    return {"state": {**keep, "found": [], "log": [], "tries": 0}, "next": ["분류"]}


def merge(state, update):
    """새 상태. ADD 에 있는 칸은 뒤에 이어 붙이고, 나머지는 덮어쓰기. 원래 상태는 바꾸지 않기"""
    out = copy.deepcopy(state)
    for k, v in update.items():
        out[k] = out[k] + v if k in ADD else v
    return out


def next_of(name, state):
    """이 노드 다음에 갈 곳의 목록. EDGES 가 함수면 state 를 넣어 부르고, 글자 하나면 목록으로. END 는 뺌"""
    e = EDGES[name]
    e = e(state) if callable(e) else e
    return [x for x in ([e] if isinstance(e, str) else e) if x != END]


def run(ckpt, max_steps=12):
    """ckpt = {"state", "next"} 에서 시작해 next 가 빌 때까지. 한 걸음마다
    1) next 의 노드를 모두 '같은' 상태로 실행하고 2) 결과를 차례로 merge 하고 3) 새 상태로 다음 갈 곳을 모음(겹치면 하나로)
    끝나면 ("done", ckpt). 노드가 Pause 를 내면 이번 걸음을 시작하기 전 ckpt 로 ("paused", ckpt, 질문). max_steps 걸음을 넘으면 ("limit", ckpt)"""
    for _ in range(max_steps):
        state, names = ckpt["state"], ckpt["next"]
        if not names:
            return "done", ckpt
        try:
            updates = [NODES[n](copy.deepcopy(state)) for n in names]
        except Pause as p:
            return "paused", ckpt, str(p)
        for u in updates:
            state = merge(state, u)
        following = []
        for n in names:
            following += [x for x in next_of(n, state) if x not in following]
        ckpt = {"state": state, "next": following}
    return ("done", ckpt) if not ckpt["next"] else ("limit", ckpt)


def resume(ckpt, answer):
    """저장해 둔 ckpt 의 상태에 answer 를 넣고 멈춘 노드부터 다시 run"""
    return run({"state": merge(ckpt["state"], {"answer": answer}), "next": ckpt["next"]})


if __name__ == "__main__":
    for r in E5["requests"]:
        out = run(start(r))
        print(f"{r['id']} {r['text']}")
        if out[0] == "paused":
            print("   멈춤:", out[2])
            out = resume(out[1], r["answer"])
        s = out[1]["state"]
        print("   지나간 길:", " > ".join(s["log"]))
        print("   결과:", s["result"])
