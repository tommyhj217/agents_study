"""FastAPI 과정 2주: 이미지에 담을 앱. 1주 실습 풀이(solutions/f1_api.py)와 같은 내용에 맨 끝 한 줄(app = make_app())만 더했습니다."""
import json
import os
import pathlib
import re
import uuid
from typing import Literal

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

DATA = pathlib.Path(__file__).resolve().parent  # 이미지 안에서는 app/ 폴더 옆에 둠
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
    """GET /health 를 붙이기. 열쇠 없이 {"status": "ok", "version": VERSION} 를 돌려줌 (살아 있는지 보는 곳)
    @app.get("/health")
    def health(): ..."""
    @app.get("/health")
    def health():
        return {"status": "ok", "version": VERSION}


def add_ask(app):
    """POST /ask 를 붙이기. 몸통은 Ask, 답 모양은 Answer, 열쇠 필요 (Depends(require_key)).
    fake_agent 로 답과 기록을 얻고, trace_id = uuid.uuid4().hex 로 TRACES[trace_id] = {"question": ..., "steps": ...} 저장.
    질문에 "저장" 이 있으면 바로 저장하지 않고 승인 요청을 만듦: approval_id = uuid.uuid4().hex,
    APPROVALS[approval_id] = {"status": "대기", "trace_id": trace_id}, 답 끝에 " (저장은 승인 뒤에)" 를 붙임"""
    @app.post("/ask", response_model=Answer)
    def ask(body: Ask, _: None = Depends(require_key)):
        answer, steps = fake_agent(body.question)
        tid = uuid.uuid4().hex
        TRACES[tid] = {"question": body.question, "steps": steps}
        aid = None
        if "저장" in body.question:
            aid = uuid.uuid4().hex
            APPROVALS[aid] = {"status": "대기", "trace_id": tid}
            answer += " (저장은 승인 뒤에)"
        return Answer(answer=answer, trace_id=tid, approval_id=aid)


def add_trace(app):
    """GET /traces/{trace_id} 를 붙이기. 열쇠 필요. 없으면 HTTPException(404, "기록 없음"), 있으면 TRACES 의 그 값"""
    @app.get("/traces/{trace_id}")
    def trace(trace_id: str, _: None = Depends(require_key)):
        if trace_id not in TRACES:
            raise HTTPException(status_code=404, detail="기록 없음")
        return TRACES[trace_id]


def add_approval(app):
    """POST /approvals/{approval_id} 를 붙이기. 몸통은 Decision, 열쇠 필요.
    없으면 404 "승인 요청 없음", 이미 정해졌으면(status 가 "대기" 가 아니면) 409 "이미 정해짐",
    아니면 status 를 decision 값으로 바꾸고 {"approval_id": ..., "status": ...} 를 돌려줌"""
    @app.post("/approvals/{approval_id}")
    def decide(approval_id: str, body: Decision, _: None = Depends(require_key)):
        a = APPROVALS.get(approval_id)
        if a is None:
            raise HTTPException(status_code=404, detail="승인 요청 없음")
        if a["status"] != "대기":
            raise HTTPException(status_code=409, detail="이미 정해짐")
        a["status"] = body.decision
        return {"approval_id": approval_id, "status": a["status"]}


app = make_app()  # fastapi run 이 찾는 이름
