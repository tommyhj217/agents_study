"""E3 실습: 작은 하네스 만들기. 권한, 도움이 되는 오류, 큰 결과 줄이기, 멈춤 조건, 이어서 하기를 넣습니다.
모델 자리에는 정해진 순서대로 행동하는 대본(script)이 들어갑니다. 진짜 모델도 파일도 쓰지 않습니다 (풀이).
실행: python solutions/e3_harness.py
"""
import json
import pathlib

DATA = pathlib.Path(__file__).resolve().parent.parent / "data"
E3 = json.loads((DATA / "e3_scenarios.json").read_text(encoding="utf-8"))
RULES = E3["rules"]
SCENES = {s["id"]: s for s in E3["scenarios"]}
LIMIT = 300  # 도구 결과를 그대로 돌려주는 최대 글자 수


class ScriptedModel:
    """대본대로 행동하는 가짜 모델. 기록(log)에 남은 자기 행동 수를 세어 다음 행동을 고르므로, 꺼졌다 켜도 이어집니다"""

    def __init__(self, script):
        self.script = script

    def next(self, log):
        n = sum(e["type"] == "model" for e in log)
        return self.script[min(n, len(self.script) - 1)]


def decide(tool, args):
    """"allow" / "ask" / "deny". 경로가 / 로 시작하거나 .. 가 들어 있으면 무조건 deny, 아니면 RULES 를 따름. 규칙에 없는 도구는 deny"""
    path = args.get("path", "")
    if path.startswith("/") or ".." in path.split("/"):
        return "deny"
    return RULES.get(tool, "deny")


def shorten(text, ref):
    """LIMIT 글자를 넘으면 앞 120자 + 안내 한 줄 + 뒤 80자. 안내: "\\n... {전체 글자 수}자 중 일부. 전체는 {ref}\\n" """
    if len(text) <= LIMIT:
        return text
    return f"{text[:120]}\n... {len(text)}자 중 일부. 전체는 {ref}\n{text[-80:]}"


def execute(call, files, approve):
    """도구를 실행하고 결과를 글로. 예외를 던지지 말고, 모델이 고칠 수 있게 알려 주기
    없는 도구 -> "오류: 'x' 도구는 없습니다. 쓸 수 있는 도구: a, b, c" (RULES 순서)
    deny -> "거부: 이 작업은 허용되지 않습니다" / ask 인데 approve(call) 가 False -> "거부: 사람이 승인하지 않았습니다"
    read_file 은 shorten 한 내용(없는 파일이면 "오류: 'x' 파일이 없습니다"), write_file 은 files 에 넣고 "저장함: x" """
    tool, args = call["tool"], call["args"]
    if tool not in RULES:
        return f"오류: '{tool}' 도구는 없습니다. 쓸 수 있는 도구: {', '.join(RULES)}"
    d = decide(tool, args)
    if d == "deny":
        return "거부: 이 작업은 허용되지 않습니다"
    if d == "ask" and not approve(call):
        return "거부: 사람이 승인하지 않았습니다"
    path = args["path"]
    if tool == "read_file":
        return shorten(files[path], path) if path in files else f"오류: '{path}' 파일이 없습니다"
    files[path] = args["text"]
    return f"저장함: {path}"


def run(model, files, approve, log, max_steps=6):
    """고리. 매번 model.next(log) 로 행동을 받아 {"type": "model", "action": 행동} 을 log 에 넣고,
    final 이면 {"stop": "done", "final": 글} 로 끝. 도구면 execute 결과를 {"type": "tool", "result": 글} 로 log 에 넣고 계속
    log 에 쌓인 model 기록이 max_steps 개인데도 안 끝났으면 {"stop": "max_steps", "final": None}"""
    while sum(e["type"] == "model" for e in log) < max_steps:
        action = model.next(log)
        log.append({"type": "model", "action": action})
        if "final" in action:
            return {"stop": "done", "final": action["final"]}
        log.append({"type": "tool", "result": execute(action, files, approve)})
    return {"stop": "max_steps", "final": None}


def play(sid, log=None, max_steps=6):
    s, files, log = SCENES[sid], dict(E3["files"]), [] if log is None else log
    return run(ScriptedModel(s["script"]), files, lambda call: s["approve"], log, max_steps), files, log


if __name__ == "__main__":
    for sid, s in SCENES.items():
        out, files, log = play(sid)
        last = [e["result"] for e in log if e["type"] == "tool"][0].replace("\n", " ")
        print(f"{sid} {s['title']}: {out['stop']}, 모델 {sum(e['type'] == 'model' for e in log)}번\n    첫 도구 결과: {last[:60]}{'...' if len(last) > 60 else ''}")
    log = []
    print("\n이어서 하기:", play("s8", log, 1)[0]["stop"], "->", play("s8", log)[0]["final"])
