"""A3 실습용 가짜 모델 서버. 내 PC 안에서만 돌고, 인터넷이나 Azure 에는 연결하지 않습니다.

모델 서비스의 v1 주소(/openai/v1/responses)와 오류 모양을 흉내 냅니다.
질문 앞의 id 를 보고 정해진 상황을 만들어 내므로 언제 돌려도 결과가 같습니다.

따로 띄우기: python practice/a3_fake_server.py          (http://127.0.0.1:8765)
"""
import json
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

KEY = "FAKE-KEY-1"
DEPLOYMENTS = {"spec-chat"}
# 질문 id 별로 몇 번째 호출에 무엇을 돌려줄지. 목록이 끝나면 200
SCRIPT = {
    "q2": [(429, {"retry-after-ms": "120"})],
    "q3": [(429, {"retry-after-ms": "80"}), (429, {"retry-after-ms": "160"})],
    "q5": [(500, {})],
    "q8": [(429, {"retry-after-ms": "50"})] * 9,
}


class Handler(BaseHTTPRequestHandler):
    calls = {}
    lock = threading.Lock()

    def log_message(self, *a):
        pass

    def send(self, status, body, headers=None):
        raw = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(raw)))
        self.send_header("x-ratelimit-limit-tokens", "10000")
        self.send_header("x-ratelimit-remaining-tokens", "0" if status == 429 else "8200")
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(raw)

    def error(self, status, code, message, headers=None):
        self.send(status, {"error": {"code": code, "message": message}}, headers)

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("content-length", 0))) or b"{}")
        key = self.headers.get("api-key") or (self.headers.get("authorization") or "").replace("Bearer ", "")
        if key != KEY:
            return self.error(401, "401", "Access denied due to invalid subscription key or wrong API endpoint.")
        if self.path.split("?")[0] != "/openai/v1/responses":
            return self.error(404, "404", "Resource not found")
        if body.get("model") not in DEPLOYMENTS:
            return self.error(404, "DeploymentNotFound", "The API deployment for this resource does not exist.")
        text = body.get("input", "")
        if "[필터 연습]" in text:
            return self.error(400, "content_filter", "The response was filtered due to the content management policy.")
        qid = (re.match(r"(q\d+)", text) or [None, "none"])[1]
        with self.lock:
            n = self.calls[qid] = self.calls.get(qid, 0) + 1
        script = SCRIPT.get(qid, [])
        if n <= len(script):
            status, headers = script[n - 1]
            return self.error(status, str(status), "Too many requests" if status == 429 else "Server error", headers)
        self.send(200, {
            "id": f"resp_{qid}_{n}", "object": "response", "created_at": 0, "status": "completed",
            "model": body["model"], "parallel_tool_calls": True, "tool_choice": "auto", "tools": [],
            "output": [{"type": "message", "id": f"msg_{qid}", "role": "assistant", "status": "completed",
                        "content": [{"type": "output_text", "text": f"(가짜 답) {text}", "annotations": []}]}],
            "usage": {"input_tokens": 40, "output_tokens": 20, "total_tokens": 60,
                      "input_tokens_details": {"cached_tokens": 0}, "output_tokens_details": {"reasoning_tokens": 0}},
        })


def start(port=0):
    """서버를 뒤에서 띄우고 (서버, base_url) 을 돌려줌"""
    Handler.calls = {}
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}/openai/v1/"


if __name__ == "__main__":
    s, url = start(8765)
    print("가짜 서버:", url, "키:", KEY, " 끄기: Ctrl+C")
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        s.shutdown()
