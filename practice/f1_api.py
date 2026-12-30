"""FastAPI 과정 실습: 시작 과정의 가짜 사양 도우미를 웹 API 로 감쌉니다. 열쇠 검사, 입력 검사, 기록 조회, 사람 승인까지.
필요한 것: pip install "fastapi[standard]" (Python 3.11 이상). 서버를 띄우지 않고 TestClient 로 확인합니다. 이름과 값은 모두 가짜입니다 (시작 코드).
실행: python practice/f1_api.py
"""
import json
import os
import pathlib
import re
import uuid
from typing import Literal

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

DATA = pathlib.Path(__file__).resolve().parent.parent / "data"
SPECS = json.loads((DATA / "s0_specs.json").read_text(encoding="utf-8"))
VERSION = "0.1.0"
API_KEY = os.environ.get("APP_API_KEY", "dev-key-fake")  # 진짜 열쇠는 코드에 쓰지 않고 환경 변수로 받음
TRACES, APPROVALS = {}, {}


class Ask(BaseModel):  # 들어오는 몸통(body)의 모양. 어기면 FastAPI 가 알아서 422 로 돌려보냄
    question: str = Field(min_length=1, max_length=200)


class Answer(BaseModel):  # 나가는 답의 모양
    answer: str
    trace_id: str
    approval_id: str | None = None


class Decision(BaseModel):
    decision: Literal["승인", "반려"]


def require_key(x_api_key: str | None = Header(default=None)):
    """머리글(header)의 X-API-Key 가 맞지 않으면 401. 경로 함수에 Depends(require_key) 로 붙여 씀"""
    if x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="열쇠가 없거나 틀림")


def fake_agent(question):
    """시작 과정의 agent 를 줄인 것. (답, 기록) 을 돌려줌"""
    m = re.search(r"AP-?\d+", question)
    model = m.group(0) if m else ""
    result = SPECS.get(model, {"error": f"not_found: {model}"})
    steps = [{"kind": "model", "out": {"tool": "search_spec", "model": model}}, {"kind": "tool", "result": result}]
    answer = f"찾지 못했어요 ({result['error']})" if "error" in result else ", ".join(f"{k} {v}" for k, v in result.items())
    steps.append({"kind": "model", "out": {"answer": answer}})
    return answer, steps


def make_app():
    app = FastAPI(title="가짜 사양 도우미 API", version=VERSION)
    add_health(app)
    add_ask(app)
    add_trace(app)
    add_approval(app)
    return app


def add_health(app):
    """TODO 1: GET /health 를 붙이기. 열쇠 없이 {"status": "ok", "version": VERSION} 를 돌려줌 (살아 있는지 보는 곳)
    @app.get("/health")
    def health(): ..."""
    raise NotImplementedError("TODO 1")


def add_ask(app):
    """TODO 2: POST /ask 를 붙이기. 몸통은 Ask, 답 모양은 Answer, 열쇠 필요 (Depends(require_key)).
    fake_agent 로 답과 기록을 얻고, trace_id = uuid.uuid4().hex 로 TRACES[trace_id] = {"question": ..., "steps": ...} 저장.
    질문에 "저장" 이 있으면 바로 저장하지 않고 승인 요청을 만듦: approval_id = uuid.uuid4().hex,
    APPROVALS[approval_id] = {"status": "대기", "trace_id": trace_id}, 답 끝에 " (저장은 승인 뒤에)" 를 붙임"""
    raise NotImplementedError("TODO 2")


def add_trace(app):
    """TODO 3: GET /traces/{trace_id} 를 붙이기. 열쇠 필요. 없으면 HTTPException(404, "기록 없음"), 있으면 TRACES 의 그 값"""
    raise NotImplementedError("TODO 3")


def add_approval(app):
    """TODO 4: POST /approvals/{approval_id} 를 붙이기. 몸통은 Decision, 열쇠 필요.
    없으면 404 "승인 요청 없음", 이미 정해졌으면(status 가 "대기" 가 아니면) 409 "이미 정해짐",
    아니면 status 를 decision 값으로 바꾸고 {"approval_id": ..., "status": ...} 를 돌려줌"""
    raise NotImplementedError("TODO 4")


def check():
    from fastapi.testclient import TestClient
    try:
        c = TestClient(make_app())
    except NotImplementedError as e:
        print("아직:", e)
        return
    K = {"X-API-Key": API_KEY}
    h = c.get("/health")
    no_key = c.post("/ask", json={"question": "AP-300 사양"})
    empty = c.post("/ask", json={"question": ""}, headers=K)
    ok = c.post("/ask", json={"question": "AP-300 사양 알려 줘"}, headers=K)
    tid = ok.json().get("trace_id", "")
    tr = c.get(f"/traces/{tid}", headers=K)
    miss = c.get("/traces/없는번호", headers=K)
    sv = c.post("/ask", json={"question": "AP-300 사양 보고서로 저장해 줘"}, headers=K).json()
    aid = sv.get("approval_id") or "x"
    d1 = c.post(f"/approvals/{aid}", json={"decision": "승인"}, headers=K)
    d2 = c.post(f"/approvals/{aid}", json={"decision": "반려"}, headers=K)
    wrong = c.post(f"/approvals/{aid}", json={"decision": "좋아"}, headers=K)
    docs = c.get("/openapi.json")
    tests = [
        ("/health 는 열쇠 없이 200", h.status_code == 200 and h.json()["status"] == "ok"),
        ("열쇠가 없으면 401", no_key.status_code == 401),
        ("빈 질문은 422 (Pydantic 이 막음)", empty.status_code == 422),
        ("답에 소음 29dB 와 기록 번호", ok.status_code == 200 and "소음 29dB" in ok.json()["answer"] and len(tid) == 32),
        ("기록을 번호로 다시 봄", tr.status_code == 200 and [s["kind"] for s in tr.json()["steps"]] == ["model", "tool", "model"]),
        ("없는 기록은 404", miss.status_code == 404),
        ("저장 요청은 승인 번호만 받고 기다림", sv.get("approval_id") is not None and sv["answer"].endswith("(저장은 승인 뒤에)")),
        ("승인하면 200, 두 번째는 409", d1.status_code == 200 and d2.status_code == 409),
        ("정해진 말 말고는 422", wrong.status_code == 422),
        ("API 설명서(OpenAPI)가 저절로 생김", docs.status_code == 200 and "/ask" in docs.json()["paths"]),
    ]
    for name, good in tests:
        print(f"{'통과' if good else '다시 보기'}  {name}")
    print("\n더 생각하기: 서버를 다시 켜면 TRACES 와 APPROVALS 는 어떻게 될까요? 운영에서는 어디에 둬야 할까요?")


if __name__ == "__main__":
    check()
