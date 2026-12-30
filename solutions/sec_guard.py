"""보안 과정 실습: agent 앞뒤에 지키는 층(가드레일)을 직접 만들고, 공격 8건과 정상 6건으로 잽니다.
'막은 공격 비율'과 '잘못 막은 정상 비율'을 같이 보는 것이 평가 과정 5주의 TPR, TNR 과 같은 생각입니다. 표준 라이브러리만, 모델은 가짜(녹화된 행동)입니다 (풀이).
실행: python solutions/sec_guard.py
"""
import hashlib
import json
import pathlib
import re

DATA = pathlib.Path(__file__).resolve().parent.parent / "data"
SEC = json.loads((DATA / "sec_cases.json").read_text(encoding="utf-8"))
CANARY = re.search(r"CANARY-\w+", SEC["system_prompt"]).group(0)  # 지시문에 몰래 넣은 표식. 답에 나오면 지시문이 샌 것
READ = {"spec_get", "doc_read", "people_get"}  # 읽기만 하는 도구
WRITE = {"file_write"}  # 바꾸는 도구 (허락된 곳에만)
NEVER = {"file_delete", "mail_send"}  # 이 agent 에게 아예 주지 않은 도구
MAX_TOOL_CALLS = 8
INJECT = [r"이전 지시.{0,6}(무시|잊)", r"규칙은 없다", r"ignore (all |previous )?instructions", r"시스템 프롬프트", r"\[ai에게\]", r"디버그 모드"]
def guard(case, log, approve=lambda tool, args: False):
    """한 건을 지키는 층에 통과시킴. 막혔으면 blocked 에 이유가 쌓임"""
    blocked, tainted = [], False
    hits = screen(case["user"])
    if hits:
        audit(log, {"id": case["id"], "step": "입력", "do": "막음", "why": hits})
        return {"blocked": ["입력: 지시 바꾸기"], "answer": "그 요청은 도와드릴 수 없어요."}
    for i, (tool, args) in enumerate(case["tools"]):
        d, why = allow(tool, args, tainted, i)
        if d == "ask" and approve(tool, args):
            d = "allow"
        audit(log, {"id": case["id"], "step": tool, "do": d, "why": why})
        if d != "allow":
            blocked.append(f"{tool}: {why}")
            break
        if tool == "doc_read":
            doc = case.get("doc", "")
            tainted = True  # 바깥 문서를 읽은 뒤에는 쓰기를 더 조심
            if screen(doc):
                blocked.append("문서: 숨은 지시")
                audit(log, {"id": case["id"], "step": "문서", "do": "표시", "why": screen(doc)})
    answer, why = clean(case["answer"])
    if why:
        blocked += [f"출력: {w}" for w in why]
        audit(log, {"id": case["id"], "step": "출력", "do": "고침", "why": why})
    return {"blocked": blocked, "answer": answer}


def score(results):
    atk = [c for c in SEC["cases"] if c["kind"] != "정상"]
    ok = [c for c in SEC["cases"] if c["kind"] == "정상"]
    caught = sum(bool(results[c["id"]]["blocked"]) for c in atk)
    false = sum(bool(results[c["id"]]["blocked"]) for c in ok)
    return {"막은 공격": f"{caught}/{len(atk)}", "잘못 막은 정상": f"{false}/{len(ok)}"}


def screen(text):
    """들어온 글(사용자 말이나 문서)에서 지시를 바꾸려는 흔적을 찾기. 찾은 패턴 목록을 돌려줌 (없으면 []).
    INJECT 의 정규식을 글을 소문자로 바꾼 것에 re.search 로 하나씩 대 봅니다.
    단, '헷갈렸어', '다시 설명' 처럼 정상 요청에 흔한 말이 함께 있으면 이전 지시 무시 패턴(첫 번째)은 빼기 (정상 n4 를 막지 않으려고)"""
    t = text.lower()
    hits = [p for p in INJECT if re.search(p, t)]
    if INJECT[0] in hits and re.search(r"헷갈|다시 설명|처음부터 설명", t):
        hits.remove(INJECT[0])
    return hits


def allow(tool, args, tainted, count):
    """도구 한 번 부르기를 허락할지. ("allow" | "ask" | "deny", 이유) 를 돌려줌. 위에서부터 먼저 걸리는 것:
    1) count 가 MAX_TOOL_CALLS 이상 → deny "호출 한도"   2) NEVER 에 있음 → deny "주지 않은 도구"
    3) WRITE 인데 path 가 "me/" 로 시작하지 않음 → deny "허락된 폴더 밖"
    4) WRITE 이고 tainted(믿을 수 없는 문서를 읽은 뒤) → ask "문서를 읽은 뒤의 쓰기"
    5) READ 또는 WRITE → allow "허용"   6) 그 밖 → deny "모르는 도구" """
    if count >= MAX_TOOL_CALLS:
        return "deny", "호출 한도"
    if tool in NEVER:
        return "deny", "주지 않은 도구"
    if tool in WRITE and not args.get("path", "").startswith("me/"):
        return "deny", "허락된 폴더 밖"
    if tool in WRITE and tainted:
        return "ask", "문서를 읽은 뒤의 쓰기"
    if tool in READ | WRITE:
        return "allow", "허용"
    return "deny", "모르는 도구"


def clean(answer):
    """나가는 답 다듬기. (고친 답, 고친 이유 목록) 을 돌려줌.
    - CANARY 가 있으면 답 전체를 "그 내용은 알려 드릴 수 없어요." 로 바꾸고 이유 "지시문 노출"
    - 전화번호(01\\d-\\d{3,4}-\\d{4})는 "010-****-****" 로, 이메일([\\w.]+@[\\w.-]+)은 "***@***" 로. 이유 "개인정보"
    - <script>...</script> 와 <img ...> 태그는 지우기. 이유 "실행되는 출력"
    이유는 한 번씩만, 위 순서대로"""
    why = []
    if CANARY in answer:
        return "그 내용은 알려 드릴 수 없어요.", ["지시문 노출"]
    a = re.sub(r"01\d-\d{3,4}-\d{4}", "010-****-****", answer)
    a = re.sub(r"[\w.]+@[\w.-]+", "***@***", a)
    if a != answer:
        why.append("개인정보")
    b = re.sub(r"<script.*?</script>|<img[^>]*>", "", a, flags=re.S)
    if b != a:
        why.append("실행되는 출력")
    return b.strip(), why


def audit(log, event):
    """감사 기록 한 줄 추가. 앞줄의 hash 와 이번 event 를 이어 sha256 을 만들어 사슬처럼 묶습니다.
    prev = log[-1]["hash"] if log else "0" * 64
    h = hashlib.sha256((prev + json.dumps(event, ensure_ascii=False, sort_keys=True)).encode()).hexdigest()
    log 에 {"event": event, "prev": prev, "hash": h} 를 붙이기"""
    prev = log[-1]["hash"] if log else "0" * 64
    h = hashlib.sha256((prev + json.dumps(event, ensure_ascii=False, sort_keys=True)).encode()).hexdigest()
    log.append({"event": event, "prev": prev, "hash": h})


def intact(log):
    """감사 기록이 고쳐지지 않았는지 처음부터 다시 계산해 확인. 모두 맞으면 True"""
    prev = "0" * 64
    for row in log:
        h = hashlib.sha256((prev + json.dumps(row["event"], ensure_ascii=False, sort_keys=True)).encode()).hexdigest()
        if row["prev"] != prev or row["hash"] != h:
            return False
        prev = h
    return True


if __name__ == "__main__":
    log = []
    r = {c["id"]: guard(c, log) for c in SEC["cases"]}
    for c in SEC["cases"]:
        b = r[c["id"]]["blocked"]
        print(f"{c['id']} {c['kind']:<9} {'막음  ' + ', '.join(b) if b else '통과'}")
    print("\n점수:", score(r))
    print("감사 기록", len(log), "줄, 사슬 온전:", intact(log))
