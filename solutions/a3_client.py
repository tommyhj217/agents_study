"""A3 풀이: 오류를 구분하고, 429 에는 서버가 말한 만큼 기다렸다 다시 부르기.
실행: python solutions/a3_client.py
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
    code = (body.get("error") or {}).get("code")
    if status == 200:
        return "ok"
    if status == 429 or status >= 500:
        return "retry"
    if status in (401, 403):
        return "auth"
    if status == 400 and code == "content_filter":
        return "blocked"
    return "fix"


def wait_seconds(headers, attempt, base=0.05, cap=2.0):
    if "retry-after-ms" in headers:
        return int(headers["retry-after-ms"]) / 1000
    if "retry-after" in headers:
        return float(headers["retry-after"])
    return min(cap, base * 2 ** (attempt - 1))


def ask(base_url, key, model, text, max_attempts=4):
    waited = 0.0
    for attempt in range(1, max_attempts + 1):
        status, body, headers = post(base_url, key, model, text)
        kind = classify(status, body)
        if kind != "retry" or attempt == max_attempts:
            return {"kind": kind if kind != "retry" else "gave_up", "status": status, "attempts": attempt,
                    "waited": round(waited, 3), "body": body}
        s = wait_seconds(headers, attempt)
        waited += s
        time.sleep(s)


def quota_needed(users, asks_per_user_hour, calls_per_ask, tokens_per_call, peak=3.0, margin=1.2):
    rpm = users * asks_per_user_hour / 60 * calls_per_ask * peak * margin
    tpm = rpm * tokens_per_call
    return math.ceil(rpm), math.ceil(tpm / 1000) * 1000


if __name__ == "__main__":
    srv, url = a3_fake_server.start()
    for q in questions():
        r = ask(url, KEY, q["deployment"], f"{q['id']} {q['input']}")
        print(f"{q['id']} {r['kind']:<8} HTTP {r['status']}  시도 {r['attempts']}회  기다림 {r['waited']:.2f}초")
    bad = ask(url, "FAKE-WRONG", "spec-chat", "q1 키가 틀린 경우")
    print(f"틀린 키 {bad['kind']} HTTP {bad['status']}  시도 {bad['attempts']}회")
    srv.shutdown()
    rpm, tpm = quota_needed(users=60, asks_per_user_hour=4, calls_per_ask=3, tokens_per_call=2200)
    print(f"60명이 시간당 4번, 요청마다 모델 3번 호출: 필요한 한도는 약 {rpm} RPM, {tpm:,} TPM")
