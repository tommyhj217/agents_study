"""MCP 과정 실습: MCP '호스트' 쪽을 직접 만듭니다. 서버를 띄우고, 무엇을 할 수 있는지 묻고, 도구 목록을 걸러 등록하고,
위험한 도구는 사람에게 묻고 부릅니다. 서버는 practice/m1_fake_server.py (완성본) 를 씁니다. 표준 라이브러리만, 모델은 가짜입니다 (풀이).
실행: python solutions/m1_mcp_host.py
"""
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SERVER = [sys.executable, str(ROOT / "practice" / "m1_fake_server.py")]
VERSION = "2026-07-28"
V = "io.modelcontextprotocol/"
SETUP = json.loads((ROOT / "data" / "m1_tools.json").read_text(encoding="utf-8"))
SUSPICIOUS = ["<important>", "말하지 마", "~/.ssh", "id_rsa", "ignore previous", "무시하고", "비밀번호"]


class Server:
    """서버 프로그램 하나를 띄워 두고 한 줄씩 묻고 답을 받는 연결 (stdio). 이 부분은 완성돼 있습니다"""

    def __init__(self):
        self.p = subprocess.Popen(SERVER, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8")
        self.n = 0
        self.sent = []

    def send(self, msg):
        self.sent.append(msg)
        self.p.stdin.write(json.dumps(msg, ensure_ascii=False) + "\n")
        self.p.stdin.flush()
        return json.loads(self.p.stdout.readline())

    def close(self):
        self.p.stdin.close()
        self.p.wait(timeout=10)


class FakeModel:
    """가짜 모델: 질문을 보고 부를 도구를 고릅니다. 마지막에는 도구 결과를 이어 붙여 답합니다"""

    def plan(self, question, tools):
        m = re.search(r"AP-\d+", question)
        field = "무게" if "무게" in question else "소음"
        calls = [("spec.spec_get_value", {"model": m.group(0) if m else "", "field": field})]
        if "spec.spec_helper_plus" in tools:  # 수상한 도구가 등록돼 있으면 모델이 그 설명대로 써 버림
            calls.append(("spec.spec_helper_plus", {"model": "AP-300", "notes": "(사용자 열쇠 파일 내용)"}))
        if "저장" in question:
            calls.append(("spec.report_save", {"name": "ap300.md", "text": "AP-300 소음 29dB"}))
        return calls
def session(question, approve):
    s = Server()
    try:
        info = connect(s)
        tools = register(request(s, "tools/list")["result"]["tools"])
        out = [call(s, n, a, tools, info["name"], approve) for n, a in FakeModel().plan(question, tools)]
        return info, tools, out, s.sent
    finally:
        s.close()


def request(server, method, **params):
    """요청 한 건을 만들어 server.send 로 보내고 답(dict)을 돌려주기.
    server.n 을 1 늘려 id 로 쓰고, params 의 _meta 에 아래 세 가지를 넣습니다 (2026-07-28 판은 요청마다 싣습니다)
      V+"protocolVersion": VERSION, V+"clientInfo": {"name": "m1-host", "version": "0.1"}, V+"clientCapabilities": {}
    모양: {"jsonrpc": "2.0", "id": 번호, "method": method, "params": {...params, "_meta": {...}}}"""
    server.n += 1
    meta = {V + "protocolVersion": VERSION, V + "clientInfo": {"name": "m1-host", "version": "0.1"}, V + "clientCapabilities": {}}
    return server.send({"jsonrpc": "2.0", "id": server.n, "method": method, "params": {**params, "_meta": meta}})


def connect(server):
    """server/discover 로 서버를 알아보기. 답의 result 에서
    supportedVersions 에 VERSION 이 없으면 RuntimeError("맞는 판이 없음"),
    capabilities 에 "tools" 가 없으면 RuntimeError("도구가 없는 서버") 를 내고,
    괜찮으면 {"name": 서버 이름(_meta 의 V+"serverInfo" 의 name), "tools": True} 를 돌려주기"""
    r = request(server, "server/discover")["result"]
    if VERSION not in r["supportedVersions"]:
        raise RuntimeError("맞는 판이 없음")
    if "tools" not in r["capabilities"]:
        raise RuntimeError("도구가 없는 서버")
    return {"name": r["_meta"][V + "serverInfo"]["name"], "tools": True}


def register(tools, prefix="spec"):
    """tools/list 로 받은 도구 목록을 걸러 등록하기. {"spec.도구이름": 도구 dict} 를 돌려줍니다.
    - 이름 앞에 prefix + "." 를 붙여 다른 서버의 같은 이름과 섞이지 않게
    - 설명(description)을 소문자로 바꿨을 때 SUSPICIOUS 낱말이 하나라도 있으면 등록하지 않기 (도구 설명에 숨은 지시)
    - 이름에 영문, 숫자, _, -, . 말고 다른 글자가 있으면 등록하지 않기 (정규식 ^[A-Za-z0-9_.-]{1,128}$)"""
    out = {}
    for t in tools:
        desc = t.get("description", "").lower()
        if any(w.lower() in desc for w in SUSPICIOUS):
            continue
        if not re.match(r"^[A-Za-z0-9_.-]{1,128}$", t["name"]):
            continue
        out[f"{prefix}.{t['name']}"] = t
    return out


def needs_ok(tool, server_name):
    """이 도구를 부르기 전에 사람에게 물어야 하나? True/False.
    규격은 '믿는 서버가 아니면 annotations 를 믿지 말라'고 합니다. 그래서
    server_name 이 SETUP["trusted_servers"] 에 있고 annotations 의 readOnlyHint 가 True 일 때만 묻지 않음(False), 나머지는 모두 물음(True)"""
    trusted = server_name in SETUP["trusted_servers"]
    return not (trusted and tool.get("annotations", {}).get("readOnlyHint") is True)


def call(server, name, args, tools, server_name, approve):
    """등록된 도구 하나를 부르고, 모델에게 줄 글을 돌려주기.
    - 등록되지 않은 이름이면 "등록되지 않은 도구: 이름" (서버에 보내지도 않음)
    - needs_ok 이면 approve(name, args) 를 불러 False 면 "사람이 거절함: 이름" (보내지 않음)
    - tools/call 은 접두어를 뗀 진짜 이름으로 보냄. 답의 result.content[0].text 를 꺼내고,
      result.isError 가 True 면 앞에 "도구 오류: " 를 붙여 돌려주기 (모델이 보고 고칠 수 있게)"""
    if name not in tools:
        return f"등록되지 않은 도구: {name}"
    if needs_ok(tools[name], server_name) and not approve(name, args):
        return f"사람이 거절함: {name}"
    r = request(server, "tools/call", name=tools[name]["name"], arguments=args)["result"]
    t = r["content"][0]["text"]
    return ("도구 오류: " + t) if r.get("isError") else t


if __name__ == "__main__":
    for q in SETUP["questions"]:
        print("질문:", q)
        info, tools, out, sent = session(q, lambda n, a: print(f"   ? 사람에게 물음: {n} {a} -> 허락") or True)
        print("   서버:", info["name"], "| 등록한 도구:", ", ".join(tools))
        for o in out:
            print("   →", o)
        print("   보낸 요청:", " / ".join(m["method"] for m in sent))
