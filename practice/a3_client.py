"""A3 실습: 오류를 구분하고, 429 에는 서버가 말한 만큼 기다렸다 다시 부르기 (시작 코드).
가짜 서버(practice/a3_fake_server.py)가 내 PC 안에서 같이 뜹니다. Azure 계정도 인터넷도 필요 없습니다.
실행: python practice/a3_client.py
"""
import json
import math
import pathlib
import sys
import time
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "practice"))
import a3_fake_server  # noqa: E402

KEY = "FAKE-KEY-1"


def questions():
    text = (ROOT / "data" / "a3_questions.jsonl").read_text(encoding="utf-8")
    return [json.loads(x) for x in text.splitlines()]


def post(base_url, key, model, text):
    """(상태 코드, 본문 dict, 헤더 dict) 를 돌려줌. 오류도 예외 대신 같은 모양으로 돌려줌"""
    req = urllib.request.Request(base_url + "responses", method="POST",
                                 data=json.dumps({"model": model, "input": text}).encode(),
                                 headers={"content-type": "application/json", "api-key": key})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(req, timeout=10) as r:
            return r.status, json.loads(r.read()), {k.lower(): v for k, v in r.headers.items()}
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read()), {k.lower(): v for k, v in e.headers.items()}


def classify(status, body):
    """TODO 1: 상태 코드와 오류 코드로 다음 중 하나를 돌려주기
    "ok"(200) / "retry"(429, 5xx) / "auth"(401, 403) / "blocked"(400 이고 code 가 content_filter) / "fix"(나머지)"""
    raise NotImplementedError("TODO 1")


def wait_seconds(headers, attempt, base=0.05, cap=2.0):
    """TODO 2: 기다릴 초. retry-after-ms(밀리초) > retry-after(초) > base x 2^(attempt-1) (cap 을 넘지 않게)"""
    raise NotImplementedError("TODO 2")


def ask(base_url, key, model, text, max_attempts=4):
    """TODO 3: post -> classify. "retry" 면 wait_seconds 만큼 쉬고 다시. max_attempts 번 해도 안 되면 kind 는 "gave_up".
    돌려줄 모양: {"kind", "status", "attempts", "waited"(쉰 시간 합), "body"}"""
    raise NotImplementedError("TODO 3")


def quota_needed(users, asks_per_user_hour, calls_per_ask, tokens_per_call, peak=3.0, margin=1.2):
    """TODO 4: (RPM, TPM). RPM = 사용자 x 시간당 요청 / 60 x 요청당 모델 호출 x peak x margin,
    TPM = RPM(올림하기 전 값) x 호출당 토큰. RPM 은 올림, TPM 은 1,000 단위로 올림"""
    raise NotImplementedError("TODO 4")


def check():
    srv, url = a3_fake_server.start()
    try:
        kinds = [classify(*x) for x in ((200, {}), (429, {}), (503, {}), (401, {}), (404, {}),
                                        (400, {"error": {"code": "content_filter"}}))]
        waits = (wait_seconds({"retry-after-ms": "1500"}, 1), wait_seconds({"retry-after": "3"}, 1),
                 wait_seconds({}, 3), wait_seconds({}, 20))
        got = {q["id"]: ask(url, KEY, q["deployment"], f"{q['id']} {q['input']}") for q in questions()}
        bad = ask(url, "FAKE-WRONG", "spec-chat", "q1 키가 틀린 경우")
        quota = quota_needed(users=60, asks_per_user_hour=4, calls_per_ask=3, tokens_per_call=2200)
    except NotImplementedError as e:
        print("아직:", e)
        return
    finally:
        srv.shutdown()
    tests = [
        ("오류 구분", kinds == ["ok", "retry", "retry", "auth", "fix", "blocked"]),
        ("기다릴 시간 1.5 / 3 / 0.2 / 2.0초", [round(w, 3) for w in waits] == [1.5, 3.0, 0.2, 2.0]),
        ("q3 은 두 번 막히고 세 번째에 성공", (got["q3"]["kind"], got["q3"]["attempts"]) == ("ok", 3)),
        ("q3 은 서버가 말한 0.24초를 기다림", abs(got["q3"]["waited"] - 0.24) < 0.001),
        ("q4 없는 배포 이름은 다시 부르지 않음", (got["q4"]["kind"], got["q4"]["attempts"]) == ("fix", 1)),
        ("q6 필터에 막힌 질문은 다시 부르지 않음", (got["q6"]["kind"], got["q6"]["attempts"]) == ("blocked", 1)),
        ("q8 은 4번에서 포기", (got["q8"]["kind"], got["q8"]["attempts"]) == ("gave_up", 4)),
        ("틀린 키는 바로 멈춤", (bad["kind"], bad["attempts"]) == ("auth", 1)),
        ("필요한 한도 44 RPM, 96,000 TPM", quota == (44, 96000)),
    ]
    for name, ok in tests:
        print(f"{'통과' if ok else '다시 보기'}  {name}")
    print("\n더 생각하기: q8 처럼 끝까지 안 될 때 사용자에게 무엇을 보여 줄지 한 줄로 적어 보세요.")


if __name__ == "__main__":
    check()
