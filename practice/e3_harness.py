"""E3 실습: 작은 하네스 만들기. 권한, 도움이 되는 오류, 큰 결과 줄이기, 멈춤 조건, 이어서 하기를 넣습니다.
모델 자리에는 정해진 순서대로 행동하는 대본(script)이 들어갑니다. 진짜 모델도 파일도 쓰지 않습니다 (시작 코드).
실행: python practice/e3_harness.py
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
    """TODO 1: "allow" / "ask" / "deny". 경로가 / 로 시작하거나 .. 가 들어 있으면 무조건 deny, 아니면 RULES 를 따름. 규칙에 없는 도구는 deny"""
    raise NotImplementedError("TODO 1")


def shorten(text, ref):
    """TODO 2: LIMIT 글자를 넘으면 앞 120자 + 안내 한 줄 + 뒤 80자. 안내: "\\n... {전체 글자 수}자 중 일부. 전체는 {ref}\\n" """
    raise NotImplementedError("TODO 2")


def execute(call, files, approve):
    """TODO 3: 도구를 실행하고 결과를 글로. 예외를 던지지 말고, 모델이 고칠 수 있게 알려 주기
    없는 도구 -> "오류: 'x' 도구는 없습니다. 쓸 수 있는 도구: a, b, c" (RULES 순서)
    deny -> "거부: 이 작업은 허용되지 않습니다" / ask 인데 approve(call) 가 False -> "거부: 사람이 승인하지 않았습니다"
    read_file 은 shorten 한 내용(없는 파일이면 "오류: 'x' 파일이 없습니다"), write_file 은 files 에 넣고 "저장함: x" """
    raise NotImplementedError("TODO 3")


def run(model, files, approve, log, max_steps=6):
    """TODO 4: 고리. 매번 model.next(log) 로 행동을 받아 {"type": "model", "action": 행동} 을 log 에 넣고,
    final 이면 {"stop": "done", "final": 글} 로 끝. 도구면 execute 결과를 {"type": "tool", "result": 글} 로 log 에 넣고 계속
    log 에 쌓인 model 기록이 max_steps 개인데도 안 끝났으면 {"stop": "max_steps", "final": None}"""
    raise NotImplementedError("TODO 4")


def play(sid, log=None, max_steps=6):
    s, files, log = SCENES[sid], dict(E3["files"]), [] if log is None else log
    out = run(ScriptedModel(s["script"]), files, lambda call: s["approve"], log, max_steps)
    return out, files, log


def check():
    try:
        d = [decide("read_file", {"path": "a.txt"}), decide("write_file", {"path": "out/a"}), decide("read_file", {"path": "../a"}),
             decide("read_file", {"path": "/etc/x"}), decide("delete_file", {"path": "a"}), decide("모름", {})]
        r = {k: play(k) for k in SCENES}
        log8 = []
        first = play("s8", log8, max_steps=1)[0]  # 한 걸음 뒤에 꺼졌다고 치고
        second = play("s8", log8)[0]  # 남은 기록만 가지고 새로 시작
    except NotImplementedError as e:
        print("아직:", e)
        return
    res = lambda k, i=0: [e["result"] for e in r[k][2] if e["type"] == "tool"][i]
    tests = [
        ("권한 판단", d == ["allow", "ask", "deny", "deny", "deny", "deny"]),
        ("s2 없는 도구: 쓸 수 있는 목록을 알려 주고 계속 감", "read_file, write_file, delete_file" in res("s2") and r["s2"][0]["stop"] == "done"),
        ("s3 폴더 밖 쓰기는 승인자가 허락해도 막힘", res("s3").startswith("거부") and "../settings.txt" not in r["s3"][1]),
        ("s4 승인받으면 저장됨", r["s4"][1].get("out/report.md") == "# AP-300 요약"),
        ("s5 거절하면 저장 안 됨", "승인하지" in res("s5") and "out/report.md" not in r["s5"][1]),
        ("s6 끝내지 않으면 6번에서 멈춤", r["s6"][0]["stop"] == "max_steps" and len(r["s6"][2]) == 12),
        ("s7 큰 결과는 짧게, 끝의 평균은 남음", len(res("s7")) < 300 and "평균 49.0 dB" in res("s7") and "tests/noise.log" in res("s7")),
        ("s8 꺼져도 기록으로 이어서 끝냄", first["stop"] == "max_steps" and second["stop"] == "done" and sum(e["type"] == "model" for e in log8) == 3),
    ]
    for name, ok in tests:
        print(f"{'통과' if ok else '다시 보기'}  {name}")
    print("\n더 생각하기: s8 이 파일을 쓴 직후, 기록을 남기기 전에 꺼졌다면 어떻게 될까요?")


if __name__ == "__main__":
    check()
