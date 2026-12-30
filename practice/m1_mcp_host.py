"""MCP 과정 실습: MCP '호스트' 쪽을 직접 만듭니다. 서버를 띄우고, 무엇을 할 수 있는지 묻고, 도구 목록을 걸러 등록하고,
위험한 도구는 사람에게 묻고 부릅니다. 서버는 practice/m1_fake_server.py (완성본) 를 씁니다. 표준 라이브러리만, 모델은 가짜입니다 (시작 코드).
실행: python practice/m1_mcp_host.py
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
    """TODO 1: 요청 한 건을 만들어 server.send 로 보내고 답(dict)을 돌려주기.
    server.n 을 1 늘려 id 로 쓰고, params 의 _meta 에 아래 세 가지를 넣습니다 (2026-07-28 판은 요청마다 싣습니다)
      V+"protocolVersion": VERSION, V+"clientInfo": {"name": "m1-host", "version": "0.1"}, V+"clientCapabilities": {}
    모양: {"jsonrpc": "2.0", "id": 번호, "method": method, "params": {...params, "_meta": {...}}}"""
    raise NotImplementedError("TODO 1")


def connect(server):
    """TODO 2: server/discover 로 서버를 알아보기. 답의 result 에서
    supportedVersions 에 VERSION 이 없으면 RuntimeError("맞는 판이 없음"),
    capabilities 에 "tools" 가 없으면 RuntimeError("도구가 없는 서버") 를 내고,
    괜찮으면 {"name": 서버 이름(_meta 의 V+"serverInfo" 의 name), "tools": True} 를 돌려주기"""
    raise NotImplementedError("TODO 2")


def register(tools, prefix="spec"):
    """TODO 3: tools/list 로 받은 도구 목록을 걸러 등록하기. {"spec.도구이름": 도구 dict} 를 돌려줍니다.
    - 이름 앞에 prefix + "." 를 붙여 다른 서버의 같은 이름과 섞이지 않게
    - 설명(description)을 소문자로 바꿨을 때 SUSPICIOUS 낱말이 하나라도 있으면 등록하지 않기 (도구 설명에 숨은 지시)
    - 이름에 영문, 숫자, _, -, . 말고 다른 글자가 있으면 등록하지 않기 (정규식 ^[A-Za-z0-9_.-]{1,128}$)"""
    raise NotImplementedError("TODO 3")


def needs_ok(tool, server_name):
    """TODO 4: 이 도구를 부르기 전에 사람에게 물어야 하나? True/False.
    규격은 '믿는 서버가 아니면 annotations 를 믿지 말라'고 합니다. 그래서
    server_name 이 SETUP["trusted_servers"] 에 있고 annotations 의 readOnlyHint 가 True 일 때만 묻지 않음(False), 나머지는 모두 물음(True)"""
    raise NotImplementedError("TODO 4")


def call(server, name, args, tools, server_name, approve):
    """TODO 5: 등록된 도구 하나를 부르고, 모델에게 줄 글을 돌려주기.
    - 등록되지 않은 이름이면 "등록되지 않은 도구: 이름" (서버에 보내지도 않음)
    - needs_ok 이면 approve(name, args) 를 불러 False 면 "사람이 거절함: 이름" (보내지 않음)
    - tools/call 은 접두어를 뗀 진짜 이름으로 보냄. 답의 result.content[0].text 를 꺼내고,
      result.isError 가 True 면 앞에 "도구 오류: " 를 붙여 돌려주기 (모델이 보고 고칠 수 있게)"""
    raise NotImplementedError("TODO 5")


def check():
    asked = []

    def yes(name, args):
        asked.append(name)
        return True
    try:
        info, tools, out, sent = session(SETUP["questions"][0], yes)
        _, _, out2, _ = session(SETUP["questions"][0], lambda n, a: False)
        _, _, out3, _ = session(SETUP["questions"][1], yes)
        old = Server()
        try:
            bad = old.send({"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {"_meta": {V + "protocolVersion": "2025-11-25"}}})
        finally:
            old.close()
    except NotImplementedError as e:
        print("아직:", e)
        return
    meta_ok = all(m["params"]["_meta"].get(V + "protocolVersion") == VERSION for m in sent)
    tests = [
        ("요청마다 판 번호를 실음", meta_ok and [m["method"] for m in sent][:2] == ["server/discover", "tools/list"]),
        ("서버 이름을 알아냄", info["name"] == "fake-spec-server"),
        ("숨은 지시가 든 도구는 등록 안 함", sorted(tools) == ["spec.report_save", "spec.spec_get_value"]),
        ("읽기 도구는 묻지 않고, 저장은 물어봄", asked == ["spec.report_save"]),
        ("사양 값을 받아 옴", out[0] == "AP-300 소음: 29dB" and "저장함" in out[1]),
        ("거절하면 저장 요청을 보내지 않음", out2[1] == "사람이 거절함: spec.report_save"),
        ("도구 오류는 표시해서 모델에게", out3[0].startswith("도구 오류: 'AP-900' 모델이 없습니다")),
        ("옛 판으로 물으면 서버가 -32022 로 거절", bad["error"]["code"] == -32022),
    ]
    for name, ok in tests:
        print(f"{'통과' if ok else '다시 보기'}  {name}")
    print("\n더 생각하기: 믿는 서버 목록에 없는 서버라면, 읽기 도구도 매번 물어야 할까요? 무엇을 잃고 무엇을 얻나요?")


if __name__ == "__main__":
    check()
