"""E4 실습: 멈출 줄 아는 루프. 한 번에 하나씩 맡기고, 따로 검사하고, 막히면 사람에게 넘깁니다.
일꾼(worker)은 미리 적어 둔 초안을 차례로 내놓는 가짜이고, 언제나 "다 했다"고 말합니다 (풀이).
실행: python solutions/e4_loop.py
"""
import json
import pathlib

DATA = pathlib.Path(__file__).resolve().parent.parent / "data"
ITEMS = json.loads((DATA / "e4_items.json").read_text(encoding="utf-8"))


def worker(item, tries):
    """가짜 agent. tries 번째 초안을 냄(마지막 초안 뒤로는 같은 것 반복). claim 은 언제나 True"""
    return {"text": item["drafts"][min(tries, len(item["drafts"]) - 1)], "claim": True, "cost": item["cost"]}


def new_state():
    """루프 밖에 두는 상태. 그대로 JSON 으로 저장할 수 있습니다"""
    return {"spent": 0, "claimed": 0, "items": {i["id"]: {"status": "todo", "missing": []} for i in ITEMS}}


def verify(item, text):
    """검사하는 쪽. must 가운데 text 에 없는 것의 목록. 비어 있으면 합격"""
    return [m for m in item["must"] if m not in text]


def pick(state):
    """status 가 "todo" 인 것 가운데 priority 가 가장 작은 하나(같으면 ITEMS 순서). 없으면 None"""
    todo = [i for i in ITEMS if state["items"][i["id"]]["status"] == "todo"]
    return min(todo, key=lambda i: i["priority"]) if todo else None


def stuck(missing_history):
    """마지막 두 번이 똑같은 이유로 떨어졌으면 True. 나아지지 않는다는 뜻입니다"""
    return len(missing_history) >= 2 and missing_history[-1] == missing_history[-2]


def loop(state, budget, max_tries=4):
    """한 바퀴 = pick -> (state["spent"] + cost 가 budget 을 넘으면 "예산"으로 멈춤) -> worker(item, 지금까지 시도 수)
    -> spent 와 claimed(claim 이 True 인 횟수)를 더함 -> verify. 합격이면 "done". 아니면 missing 에 기록하고,
    stuck 이거나 시도가 max_tries 번이면 "사람에게". 할 일이 없으면 "끝"으로 멈춤. 멈춘 이유를 돌려주기"""
    while True:
        item = pick(state)
        if item is None:
            return "끝"
        if state["spent"] + item["cost"] > budget:
            return "예산"
        rec = state["items"][item["id"]]
        out = worker(item, len(rec["missing"]))
        state["spent"] += out["cost"]
        state["claimed"] += out["claim"]
        miss = verify(item, out["text"])
        if not miss:
            rec["status"] = "done"
            continue
        rec["missing"].append(miss)
        if stuck(rec["missing"]) or len(rec["missing"]) >= max_tries:
            rec["status"] = "사람에게"


if __name__ == "__main__":
    s = new_state()
    print("예산 5,000:", loop(s, 5000), f"(쓴 토큰 {s['spent']:,})")
    print("이어서 100,000:", loop(s, 100000), f"(쓴 토큰 {s['spent']:,})\n")
    for i in ITEMS:
        r = s["items"][i["id"]]
        tries = len(r["missing"]) + (r["status"] == "done")
        why = f"  계속 빠진 것: {', '.join(r['missing'][-1])}" if r["status"] == "사람에게" else ""
        print(f"{i['id']} {i['title']}  {r['status']}  {tries}번 시도{why}")
    done = sum(r["status"] == "done" for r in s["items"].values())
    print(f"\n일꾼이 '다 했다'고 한 횟수 {s['claimed']}번, 검사에서 합격 {done}번")
