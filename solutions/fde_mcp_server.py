"""FDE 실습 2: MCP 서버를 규격대로 직접 만들기 (2026-07-28 판, stdio, 표준 라이브러리만).
실제 일에서는 공식 SDK 를 씁니다. 여기서는 오가는 글이 어떤 모양인지 보는 것이 목적입니다 (풀이).
실행: python solutions/fde_mcp_server.py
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
    """성공 답. {"jsonrpc": "2.0", "id": 요청의 id, "result": {"resultType": "complete", ...result, "_meta": INFO}}"""
    return {"jsonrpc": "2.0", "id": msg["id"], "result": {"resultType": "complete", **result, "_meta": INFO}}


def fail(msg, code, message, data=None):
    """규격 오류. {"jsonrpc": "2.0", "id": 요청의 id, "error": {"code", "message"}}. data 가 있으면 error 안에 같이"""
    return {"jsonrpc": "2.0", "id": msg["id"], "error": {"code": code, "message": message, **({"data": data} if data else {})}}


def call_spec(args):
    """도구 결과. 찾으면 {"content": [{"type": "text", "text": "AP-300 소음: 49 dB"}], "isError": False}
    모델이나 항목이 없으면 isError True 로, 있는 이름들을 알려 주기: "'AP-900' 모델이 없습니다. 있는 모델: AP-100, AP-300, AP-500"
    / "'색상' 항목이 없습니다. AP-300 에 있는 항목: CADR, 소음, 무게" """
    model, field = args.get("model"), args.get("field")
    if model not in SPECS:
        text, bad = f"'{model}' 모델이 없습니다. 있는 모델: {', '.join(SPECS)}", True
    elif field not in SPECS[model]:
        text, bad = f"'{field}' 항목이 없습니다. {model} 에 있는 항목: {', '.join(SPECS[model])}", True
    else:
        text, bad = f"{model} {field}: {SPECS[model][field]}", False
    return {"content": [{"type": "text", "text": text}], "isError": bad}


def handle(msg):
    """요청 하나를 받아 답 하나를. id 가 없는 알림이면 None. 순서대로
    1) _meta 의 V + "protocolVersion" 이 VERSION 이 아니면 fail(-32022, "Unsupported protocol version", {"supported": [VERSION], "requested": 온 값})
    2) server/discover -> reply 에 {"supportedVersions": [VERSION], "capabilities": {"tools": {}}, ...CACHE}
    3) tools/list -> {"tools": TOOLS, ...CACHE}   4) tools/call -> 이름이 맞으면 call_spec, 아니면 fail(-32602, "Unknown tool: 이름")
    5) 그 밖의 method -> fail(-32601, "Method not found")"""
    if "id" not in msg:
        return None
    params = msg.get("params", {})
    asked = params.get("_meta", {}).get(V + "protocolVersion")
    if asked != VERSION:
        return fail(msg, -32022, "Unsupported protocol version", {"supported": [VERSION], "requested": asked})
    if msg["method"] == "server/discover":
        return reply(msg, {"supportedVersions": [VERSION], "capabilities": {"tools": {}}, **CACHE})
    if msg["method"] == "tools/list":
        return reply(msg, {"tools": TOOLS, **CACHE})
    if msg["method"] == "tools/call":
        if params.get("name") != TOOLS[0]["name"]:
            return fail(msg, -32602, f"Unknown tool: {params.get('name')}")
        return reply(msg, call_spec(params.get("arguments", {})))
    return fail(msg, -32601, "Method not found")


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


if __name__ == "__main__":
    if "--serve" in sys.argv:
        serve()
    else:  # 자기 자신을 서버로 띄워 네 번 물어봄
        asks = [ask(1, "server/discover"), ask(2, "tools/list"),
                ask(3, "tools/call", name="spec_get_value", arguments={"model": "AP-300", "field": "소음"}),
                ask(4, "tools/call", name="spec_get_value", arguments={"model": "AP-900", "field": "소음"})]
        r = subprocess.run([sys.executable, __file__, "--serve"], input="\n".join(json.dumps(a) for a in asks) + "\n",
                           capture_output=True, text=True, encoding="utf-8", timeout=20)
        for a, line in zip(asks, r.stdout.splitlines()):
            res = json.loads(line)["result"]
            brief = res.get("supportedVersions") or [t["name"] for t in res.get("tools", [])] or res["content"][0]["text"]
            print(f"{a['method']:<16} -> {brief}{'  (isError)' if res.get('isError') else ''}")
