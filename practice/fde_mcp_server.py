"""FDE 실습 2: MCP 서버를 규격대로 직접 만들기 (2026-07-28 판, stdio, 표준 라이브러리만).
실제 일에서는 공식 SDK 를 씁니다. 여기서는 오가는 글이 어떤 모양인지 보는 것이 목적입니다 (시작 코드).
실행: python practice/fde_mcp_server.py
"""
import json
import pathlib
import subprocess
import sys

SPECS = json.loads((pathlib.Path(__file__).resolve().parent.parent / "data" / "fde_specs.json").read_text(encoding="utf-8"))
VERSION = "2026-07-28"
V = "io.modelcontextprotocol/"  # _meta 안의 정해진 앞말
INFO = {V + "serverInfo": {"name": "fake-spec-server", "version": "0.1.0"}}
CACHE = {"ttlMs": 300000, "cacheScope": "public"}
TOOLS = [{
    "name": "spec_get_value",
    "description": "공기청정기(가짜) 한 모델의 사양 값 하나를 찾습니다. 모델 이름과 항목을 알 때 쓰세요. 여러 모델 비교는 모델마다 한 번씩 부릅니다.",
    "inputSchema": {"type": "object", "required": ["model", "field"], "properties": {
        "model": {"type": "string", "description": "모델 이름. 예: AP-300"},
        "field": {"type": "string", "description": "항목 이름. 예: 소음, CADR, 무게"}}},
    "annotations": {"readOnlyHint": True},
}]


def reply(msg, result):
    """TODO 1: 성공 답. {"jsonrpc": "2.0", "id": 요청의 id, "result": {"resultType": "complete", ...result, "_meta": INFO}}"""
    raise NotImplementedError("TODO 1")


def fail(msg, code, message, data=None):
    """TODO 2: 규격 오류. {"jsonrpc": "2.0", "id": 요청의 id, "error": {"code", "message"}}. data 가 있으면 error 안에 같이"""
    raise NotImplementedError("TODO 2")


def call_spec(args):
    """TODO 3: 도구 결과. 찾으면 {"content": [{"type": "text", "text": "AP-300 소음: 49 dB"}], "isError": False}
    모델이나 항목이 없으면 isError True 로, 있는 이름들을 알려 주기: "'AP-900' 모델이 없습니다. 있는 모델: AP-100, AP-300, AP-500"
    / "'색상' 항목이 없습니다. AP-300 에 있는 항목: CADR, 소음, 무게" """
    raise NotImplementedError("TODO 3")


def handle(msg):
    """TODO 4: 요청 하나를 받아 답 하나를. id 가 없는 알림이면 None. 순서대로
    1) _meta 의 V + "protocolVersion" 이 VERSION 이 아니면 fail(-32022, "Unsupported protocol version", {"supported": [VERSION], "requested": 온 값})
    2) server/discover -> reply 에 {"supportedVersions": [VERSION], "capabilities": {"tools": {}}, ...CACHE}
    3) tools/list -> {"tools": TOOLS, ...CACHE}   4) tools/call -> 이름이 맞으면 call_spec, 아니면 fail(-32602, "Unknown tool: 이름")
    5) 그 밖의 method -> fail(-32601, "Method not found")"""
    raise NotImplementedError("TODO 4")


def serve():
    """한 줄에 요청 하나. 답 말고는 stdout 에 아무것도 쓰지 않습니다 (기록은 stderr 로)"""
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    for line in sys.stdin:
        if line.strip():
            out = handle(json.loads(line))
            if out is not None:
                print(json.dumps(out, ensure_ascii=False), flush=True)


def ask(n, method, version=VERSION, **params):
    """연습용 요청 하나를 만듦"""
    meta = {V + "protocolVersion": version, V + "clientInfo": {"name": "practice", "version": "0"}, V + "clientCapabilities": {}}
    return {"jsonrpc": "2.0", "id": n, "method": method, "params": {**params, "_meta": meta}}


def check():
    call = lambda n, **a: handle(ask(n, "tools/call", name="spec_get_value", arguments=a))
    try:
        reply({"id": 0}, {}), fail({"id": 0}, 0, ""), call_spec({})
        disc, lst = handle(ask(1, "server/discover")), handle(ask(2, "tools/list"))
        good, no_model, no_field = call(3, model="AP-300", field="소음"), call(4, model="AP-900", field="소음"), call(5, model="AP-300", field="색상")
        old = handle(ask(6, "tools/list", version="2025-11-25"))
        unknown, method = handle(ask(7, "tools/call", name="delete_all", arguments={})), handle(ask(8, "ping"))
        note = handle({"jsonrpc": "2.0", "method": "notifications/cancelled", "params": {}})
    except NotImplementedError as e:
        print("아직:", e)
        return
    text = lambda r: r["result"]["content"][0]["text"]
    tests = [
        ("discover: 지원 판과 이름을 알려 줌", disc["result"]["supportedVersions"] == [VERSION] and V + "serverInfo" in disc["result"]["_meta"]),
        ("list: 도구 1개, 캐시 시간 포함", len(lst["result"]["tools"]) == 1 and lst["result"]["ttlMs"] == 300000),
        ("모든 성공 답에 resultType", all(r["result"]["resultType"] == "complete" for r in (disc, lst, good))),
        ("call: AP-300 소음 49 dB", text(good) == "AP-300 소음: 49 dB" and good["result"]["isError"] is False),
        ("없는 모델: 도구 결과 안의 오류, 있는 이름 안내", no_model["result"]["isError"] and "AP-100, AP-300, AP-500" in text(no_model)),
        ("없는 항목도 같은 방식", no_field["result"]["isError"] and "CADR, 소음, 무게" in text(no_field)),
        ("옛 판은 -32022 와 지원 목록", old["error"]["code"] == -32022 and old["error"]["data"]["supported"] == [VERSION]),
        ("없는 도구 -32602, 없는 method -32601", (unknown["error"]["code"], method["error"]["code"]) == (-32602, -32601)),
        ("알림에는 답하지 않음", note is None),
    ]
    for name, ok in tests:
        print(f"{'통과' if ok else '다시 보기'}  {name}")
    print("\n다음: python practice/fde_mcp_server.py --serve 로 띄우면 진짜 서버로 돕니다 (한 줄에 요청 하나).")


if __name__ == "__main__":
    serve() if "--serve" in sys.argv else check()
