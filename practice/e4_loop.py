"""E4 실습: 멈출 줄 아는 루프. 한 번에 하나씩 맡기고, 따로 검사하고, 막히면 사람에게 넘깁니다.
일꾼(worker)은 미리 적어 둔 초안을 차례로 내놓는 가짜이고, 언제나 "다 했다"고 말합니다 (시작 코드).
실행: python practice/e4_loop.py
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
    """TODO 1: 검사하는 쪽. must 가운데 text 에 없는 것의 목록. 비어 있으면 합격"""
    raise NotImplementedError("TODO 1")


def pick(state):
    """TODO 2: status 가 "todo" 인 것 가운데 priority 가 가장 작은 하나(같으면 ITEMS 순서). 없으면 None"""
    raise NotImplementedError("TODO 2")


def stuck(missing_history):
    """TODO 3: 마지막 두 번이 똑같은 이유로 떨어졌으면 True. 나아지지 않는다는 뜻입니다"""
    raise NotImplementedError("TODO 3")


def loop(state, budget, max_tries=4):
    """TODO 4: 한 바퀴 = pick -> (state["spent"] + cost 가 budget 을 넘으면 "예산"으로 멈춤) -> worker(item, 지금까지 시도 수)
    -> spent 와 claimed(claim 이 True 인 횟수)를 더함 -> verify. 합격이면 "done". 아니면 missing 에 기록하고,
    stuck 이거나 시도가 max_tries 번이면 "사람에게". 할 일이 없으면 "끝"으로 멈춤. 멈춘 이유를 돌려주기"""
    raise NotImplementedError("TODO 4")


def check():
    try:
        v = verify(ITEMS[1], "AP-200 요약: CADR 280 m3/h, 소음 48 dB")
        st = [stuck([["a"]]), stuck([["a"], ["a"]]), stuck([["a"], ["b"]])]
        s = new_state()
        why = loop(s, 100000)
        small = new_state()
        why1 = loop(small, 5000)
        half = [k for k, r in small["items"].items() if r["status"] == "done"]
        small = json.loads(json.dumps(small))  # 파일에 저장했다 다시 읽은 셈
        why2 = loop(small, 100000)
    except NotImplementedError as e:
        print("아직:", e)
        return
    status = {k: r["status"] for k, r in s["items"].items()}
    tests = [
        ("검사: 빠진 값을 말해 줌", v == ["32 W"]),
        ("막힘: 같은 이유로 두 번이면", st == [False, True, False]),
        ("다섯 개는 끝, i4 는 사람에게", why == "끝" and [k for k, x in status.items() if x == "사람에게"] == ["i4"] and list(status.values()).count("done") == 5),
        ("일꾼은 11번 '다 했다'고 했지만 합격은 5번", s["claimed"] == 11),
        ("i3 은 이유가 달라지는 동안 계속 시도해 세 번째에 합격", len(s["items"]["i3"]["missing"]) == 2),
        ("쓴 토큰 12,000", s["spent"] == 12000),
        ("예산 5,000 이면 넘기 전에 멈춤", why1 == "예산" and small["spent"] == 12000 and half == ["i1", "i2"]),
        ("저장한 상태로 이어서 하면 결과가 같음", why2 == "끝" and small == s),
    ]
    for name, ok in tests:
        print(f"{'통과' if ok else '다시 보기'}  {name}")
    print("\n더 생각하기: i4 는 왜 끝내 안 될까요? 사람에게 넘길 때 어떤 한 줄을 같이 보내야 할지 적어 보세요.")


if __name__ == "__main__":
    check()
