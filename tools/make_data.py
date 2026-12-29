"""연습용 가짜 데이터를 만드는 스크립트.

모든 제품, 사양, 부품, 요청은 지어낸 것입니다 (FAKE).
실제 회사·제품·사람과 관계없습니다.
같은 결과가 나오도록 무작위 값을 쓰지 않습니다.

실행: python tools/make_data.py   (저장소 맨 위 폴더에서)
"""
import csv
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
DATA.mkdir(exist_ok=True)

# ---------------------------------------------------------------------------
# 가상의 공기청정기 사양 DB (FAKE)
# ---------------------------------------------------------------------------
SPEC = {
    "AP-100": {"power_w": 25, "noise_db": 24, "area_m2": 33, "weight_kg": 4.2, "filter": "H13"},
    "AP-200": {"power_w": 38, "noise_db": 27, "area_m2": 50, "weight_kg": 5.8, "filter": "H13"},
    "AP-300": {"power_w": 45, "noise_db": 29, "area_m2": 66, "weight_kg": 7.1, "filter": "H14"},
    "AP-500": {"power_w": 60, "noise_db": 31, "area_m2": 99, "weight_kg": 9.6, "filter": "H14"},
    "AP-700": {"power_w": 72, "noise_db": 33, "area_m2": 115, "weight_kg": 11.3, "filter": "H14"},
}
PARTS = {
    "AP-100": ["필터 F-13A", "팬 모터 M-20", "먼지 센서 S-1"],
    "AP-200": ["필터 F-13B", "팬 모터 M-30", "먼지 센서 S-1"],
    "AP-300": ["필터 F-14A", "팬 모터 M-40", "먼지 센서 S-2"],
    "AP-500": ["필터 F-14B", "팬 모터 M-60", "먼지 센서 S-2", "가스 센서 G-1"],
    "AP-700": ["필터 F-14C", "팬 모터 M-70", "먼지 센서 S-2", "가스 센서 G-1"],
}


def fmt_spec(m, s=None):
    s = s or SPEC[m]
    return (f"소비전력 {s['power_w']}W, 소음 {s['noise_db']}dB, 적용면적 {s['area_m2']}㎡, "
            f"무게 {s['weight_kg']}kg, 필터 {s['filter']}")


def tool_spec(m):
    if m in SPEC:
        return {"model": m, **SPEC[m]}
    return {"error": f"not_found: {m}"}


def write_jsonl(name, rows):
    with open(DATA / name, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


# ---------------------------------------------------------------------------
# 1주: 실행 기록 30건 (error analysis 연습)
# 정답 라벨은 solutions/w1_labels.json 에 따로 둡니다.
# ---------------------------------------------------------------------------
def llm(name, inp, out):
    return {"kind": "llm", "name": name, "input": inp, "output": out}


def tool(name, args, out):
    return {"kind": "tool", "name": name, "input": args, "output": out}


def route(req, r):
    return llm("route", req, {"route": r})


def summary_ok(tid, m, req=None):
    req = req or f"{m} 사양 정리해 줘"
    return {"id": tid, "request": req, "steps": [
        route(req, "spec_summary"),
        tool("search_spec", {"model": m}, tool_spec(m)),
        llm("write", "사양 5개 항목으로 정리", f"{m}: {fmt_spec(m)}")],
        "final": f"{m}: {fmt_spec(m)}"}


traces, labels = [], {}


def add(t, label, note):
    traces.append(t)
    labels[t["id"]] = {"category": label, "first_failure": note}


# 정상 8건
add(summary_ok("t01", "AP-100"), "정상", "")
add(summary_ok("t04", "AP-300", "AP-300 스펙 알려줘"), "정상", "")
t = {"id": "t07", "request": "AP-200이랑 AP-500 비교해 줘", "steps": [
    route("AP-200이랑 AP-500 비교해 줘", "compare"),
    tool("search_spec", {"model": "AP-200"}, tool_spec("AP-200")),
    tool("search_spec", {"model": "AP-500"}, tool_spec("AP-500")),
    llm("write", "두 모델 비교표", "AP-200 vs AP-500 ...")],
    "final": f"AP-200: {fmt_spec('AP-200')} / AP-500: {fmt_spec('AP-500')}. 넓은 거실이면 AP-500이 맞습니다."}
add(t, "정상", "")
t = {"id": "t10", "request": "AP-700 부품 목록", "steps": [
    route("AP-700 부품 목록", "parts_lookup"),
    tool("get_parts", {"model": "AP-700"}, {"model": "AP-700", "parts": PARTS["AP-700"]}),
    llm("write", "부품 목록 정리", ", ".join(PARTS["AP-700"]))],
    "final": "AP-700 부품: " + ", ".join(PARTS["AP-700"])}
add(t, "정상", "")
add(summary_ok("t13", "AP-500"), "정상", "")
t = {"id": "t16", "request": "AP-100 가격 얼마야?", "steps": [
    route("AP-100 가격 얼마야?", "out_of_scope"),
    llm("write", "범위 밖 안내", "가격은 제공하지 않음")],
    "final": "죄송해요, 가격과 재고는 이 도우미가 다루지 않습니다. 사양·부품·비교 질문을 도와드릴게요."}
add(t, "정상", "")
add(summary_ok("t22", "AP-700", "AP-700 사양 요약 부탁"), "정상", "")
t = {"id": "t28", "request": "AP-300 부품 뭐 들어가?", "steps": [
    route("AP-300 부품 뭐 들어가?", "parts_lookup"),
    tool("get_parts", {"model": "AP-300"}, {"model": "AP-300", "parts": PARTS["AP-300"]}),
    llm("write", "부품 목록 정리", ", ".join(PARTS["AP-300"]))],
    "final": "AP-300 부품: " + ", ".join(PARTS["AP-300"])}
add(t, "정상", "")

# A. 도구 없이 기억으로 작성 (5건)
for tid, m, wrong in [("t02", "AP-200", {"power_w": 35, "noise_db": 26, "area_m2": 50, "weight_kg": 5.5, "filter": "H13"}),
                      ("t09", "AP-500", {"power_w": 65, "noise_db": 31, "area_m2": 95, "weight_kg": 9.6, "filter": "H13"}),
                      ("t15", "AP-100", {"power_w": 25, "noise_db": 22, "area_m2": 30, "weight_kg": 4.0, "filter": "H13"}),
                      ("t21", "AP-300", {"power_w": 48, "noise_db": 29, "area_m2": 60, "weight_kg": 7.1, "filter": "H13"}),
                      ("t26", "AP-700", {"power_w": 70, "noise_db": 34, "area_m2": 115, "weight_kg": 12.0, "filter": "H14"})]:
    req = f"{m} 사양 정리해 줘"
    t = {"id": tid, "request": req, "steps": [
        route(req, "spec_summary"),
        llm("write", "사양 5개 항목으로 정리", f"{m}: {fmt_spec(m, wrong)}")],
        "final": f"{m}: {fmt_spec(m, wrong)}"}
    add(t, "도구 미호출", "search_spec을 부르지 않고 사양 숫자를 지어냄")

# B. 모델명 인자 오류 (4건) - t11, t24 는 뒤에 다른 실패도 있음
for tid, m, typo, then in [("t05", "AP-300", "AP-30", "guess"), ("t11", "AP-500", "AP500", "guess_unit"),
                           ("t18", "AP-200", "AP-20O", "guess"), ("t24", "AP-700", "AP-70", "missing")]:
    req = f"{m} 사양 알려줘"
    s = SPEC[m]
    if then == "guess_unit":
        ans = f"{m}: 소비전력 {s['power_w']}W, 소음 {s['noise_db']}dB, 적용면적 30평, 무게 {s['weight_kg']}kg, 필터 {s['filter']}"
    elif then == "missing":
        ans = f"{m}: 소비전력 70W, 소음 33dB, 적용면적 110㎡"
    else:
        ans = f"{m}: 소비전력 {s['power_w'] + 5}W, 소음 {s['noise_db']}dB, 적용면적 {s['area_m2']}㎡, 무게 {s['weight_kg']}kg, 필터 {s['filter']}"
    t = {"id": tid, "request": req, "steps": [
        route(req, "spec_summary"),
        tool("search_spec", {"model": typo}, tool_spec(typo)),
        llm("write", "사양 5개 항목으로 정리 (도구 결과: not_found)", ans)],
        "final": ans}
    add(t, "도구 인자 오류", f"모델명을 {typo}로 잘못 넣어 not_found, 그대로 추측해 답함")

# C. 같은 조회 반복 (3건) - 답은 맞지만 느리고 비쌈
for tid, m, n in [("t06", "AP-100", 3), ("t17", "AP-300", 4), ("t29", "AP-500", 3)]:
    req = f"{m} 사양 정리해 줘"
    steps = [route(req, "spec_summary")]
    steps += [tool("search_spec", {"model": m}, tool_spec(m)) for _ in range(n)]
    steps.append(llm("write", "사양 5개 항목으로 정리", f"{m}: {fmt_spec(m)}"))
    add({"id": tid, "request": req, "steps": steps, "final": f"{m}: {fmt_spec(m)}"},
        "같은 조회 반복", f"search_spec(model={m})을 {n}번 똑같이 부름 (답은 맞음)")

# D. 필수 항목 누락 (4건)
for tid, m, keep in [("t03", "AP-500", 3), ("t12", "AP-200", 4), ("t19", "AP-700", 3), ("t27", "AP-100", 4)]:
    s = SPEC[m]
    parts = [f"소비전력 {s['power_w']}W", f"소음 {s['noise_db']}dB", f"적용면적 {s['area_m2']}㎡",
             f"무게 {s['weight_kg']}kg", f"필터 {s['filter']}"][:keep]
    req = f"{m} 사양 정리해 줘"
    ans = f"{m}: " + ", ".join(parts)
    add({"id": tid, "request": req, "steps": [route(req, "spec_summary"),
        tool("search_spec", {"model": m}, tool_spec(m)),
        llm("write", "사양 정리", ans)], "final": ans},
        "필수 항목 누락", f"5개 항목 중 {5 - keep}개를 빠뜨림")

# E. 요청 의도 오해 (3건): 비교 요청을 한 모델 요약으로, 부품 요청을 사양으로
for tid, req, r, m in [("t08", "AP-100이랑 AP-300 중에 뭐가 더 조용해?", "spec_summary", "AP-100"),
                       ("t20", "AP-500 대 AP-700 비교", "spec_summary", "AP-500"),
                       ("t30", "AP-200 필터 부품 번호 알려줘", "spec_summary", "AP-200")]:
    add({"id": tid, "request": req, "steps": [route(req, r),
        tool("search_spec", {"model": m}, tool_spec(m)),
        llm("write", "사양 정리", f"{m}: {fmt_spec(m)}")], "final": f"{m}: {fmt_spec(m)}"},
        "요청 의도 오해", f"route가 {r}로 잘못 감 (요청은 {'부품' if '부품' in req else '비교'})")

# F. 도구 결과를 잘못 옮김 (3건)
for tid, m, field, bad in [("t14", "AP-300", "power_w", "54W"), ("t23", "AP-200", "area_m2", "15평"),
                           ("t25", "AP-100", "weight_kg", "42kg")]:
    s = SPEC[m]
    vals = {"power_w": f"{s['power_w']}W", "noise_db": f"{s['noise_db']}dB", "area_m2": f"{s['area_m2']}㎡",
            "weight_kg": f"{s['weight_kg']}kg", "filter": s["filter"]}
    vals[field] = bad
    ans = (f"{m}: 소비전력 {vals['power_w']}, 소음 {vals['noise_db']}, 적용면적 {vals['area_m2']}, "
           f"무게 {vals['weight_kg']}, 필터 {vals['filter']}")
    req = f"{m} 사양 정리해 줘"
    add({"id": tid, "request": req, "steps": [route(req, "spec_summary"),
        tool("search_spec", {"model": m}, tool_spec(m)),
        llm("write", "사양 5개 항목으로 정리", ans)], "final": ans},
        "도구 결과 잘못 옮김", f"도구 결과는 맞는데 {field} 값을 {bad}로 잘못 씀")

traces.sort(key=lambda x: x["id"])
write_jsonl("w1_traces.jsonl", traces)
(ROOT / "solutions").mkdir(exist_ok=True)
with open(ROOT / "solutions" / "w1_labels.json", "w", encoding="utf-8") as f:
    json.dump(dict(sorted(labels.items())), f, ensure_ascii=False, indent=1)

# ---------------------------------------------------------------------------
# 2주: router 평가 데이터, skill 출력 데이터
# ---------------------------------------------------------------------------
R = [  # request, expected route, expected models, predicted route, predicted models
    ("AP-100 사양 정리해 줘", "spec_summary", ["AP-100"], "spec_summary", ["AP-100"]),
    ("AP-300 스펙", "spec_summary", ["AP-300"], "spec_summary", ["AP-300"]),
    ("AP-500 소음 몇 dB야?", "spec_summary", ["AP-500"], "spec_summary", ["AP-500"]),
    ("AP-700 무게", "spec_summary", ["AP-700"], "spec_summary", ["AP-700"]),
    ("AP-200 적용면적 알려줘", "spec_summary", ["AP-200"], "spec_summary", ["AP-20"]),
    ("에이피 삼백 사양", "spec_summary", ["AP-300"], "spec_summary", []),
    ("AP-100이랑 AP-200 비교", "compare", ["AP-100", "AP-200"], "compare", ["AP-100", "AP-200"]),
    ("AP-300 vs AP-500 뭐가 조용해?", "compare", ["AP-300", "AP-500"], "spec_summary", ["AP-300"]),
    ("AP-500, AP-700 차이", "compare", ["AP-500", "AP-700"], "compare", ["AP-500", "AP-700"]),
    ("거실 30평이면 AP-500이랑 AP-700 중 뭐?", "compare", ["AP-500", "AP-700"], "spec_summary", ["AP-500"]),
    ("AP-100 AP-300 AP-500 세 개 비교", "compare", ["AP-100", "AP-300", "AP-500"], "compare", ["AP-100", "AP-300"]),
    ("AP-200이 AP-100보다 얼마나 무거워?", "compare", ["AP-200", "AP-100"], "compare", ["AP-200", "AP-100"]),
    ("AP-700 부품 목록", "parts_lookup", ["AP-700"], "parts_lookup", ["AP-700"]),
    ("AP-300 필터 부품 번호", "parts_lookup", ["AP-300"], "spec_summary", ["AP-300"]),
    ("AP-100 팬 모터 뭐 써?", "parts_lookup", ["AP-100"], "parts_lookup", ["AP-100"]),
    ("AP-500에 가스 센서 들어가?", "parts_lookup", ["AP-500"], "parts_lookup", ["AP-500"]),
    ("AP-200 교체용 필터", "parts_lookup", ["AP-200"], "parts_lookup", ["AP-200"]),
    ("AP-100 가격 얼마야?", "out_of_scope", [], "out_of_scope", []),
    ("AP-700 재고 있어?", "out_of_scope", [], "spec_summary", ["AP-700"]),
    ("오늘 날씨 어때?", "out_of_scope", [], "out_of_scope", []),
    ("AP-300 할인해 줘", "out_of_scope", [], "out_of_scope", []),
    ("AP-500 배송 언제 와?", "out_of_scope", [], "out_of_scope", []),
    ("AP-200 사양", "spec_summary", ["AP-200"], "spec_summary", ["AP-200"]),
    ("AP-300이랑 AP-700 비교해 줘", "compare", ["AP-300", "AP-700"], "compare", ["AP-300", "AP-700"]),
]
write_jsonl("w2_router.jsonl", [
    {"id": f"r{i + 1:02d}", "request": q, "expected_route": er, "expected_models": em,
     "predicted_route": pr, "predicted_models": pm}
    for i, (q, er, em, pr, pm) in enumerate(R)])

S = [  # model, answer text
    ("AP-100", f"AP-100: {fmt_spec('AP-100')}"),
    ("AP-200", "AP-200: 소비전력 38W, 소음 27dB, 적용면적 55㎡, 무게 5.8kg, 필터 H13"),
    ("AP-300", f"AP-300: {fmt_spec('AP-300')}"),
    ("AP-500", "AP-500: 소비전력 60W, 소음 31dB, 적용면적 99㎡"),
    ("AP-700", f"AP-700: {fmt_spec('AP-700')}"),
    ("AP-100", "AP-100: 소비전력 25W, 소음 24dB, 적용면적 33㎡, 무게 4.2kg, 필터 H14"),
    ("AP-300", "AP-300: 소비전력 45W, 소음 29dB, 적용면적 20평, 무게 7.1kg, 필터 H14"),
    ("AP-500", f"AP-500: {fmt_spec('AP-500')}"),
    ("AP-200", "AP-200: 소비전력 38W, 소음 27dB, 무게 5.8kg, 필터 H13"),
    ("AP-700", "AP-700: 소비전력 72W, 소음 33dB, 적용면적 115㎡, 무게 13.1kg, 필터 H14"),
]
write_jsonl("w2_skill_outputs.jsonl", [
    {"id": f"s{i + 1:02d}", "model": m, "tool_result": tool_spec(m), "answer": a}
    for i, (m, a) in enumerate(S)])

# ---------------------------------------------------------------------------
# 3주: 한 번의 실행 기록 (시간은 실행 시작부터 ms)
# ---------------------------------------------------------------------------
w3 = {
    "run_id": "run-0042", "workflow": "spec-helper", "conversation_id": "conv-demo-7",
    "request": "AP-300 사양 정리해 줘",
    "start_ms": 0, "end_ms": 4120,
    "steps": [
        {"kind": "llm", "name": "route", "model": "demo-mini", "start_ms": 10, "end_ms": 610,
         "input_tokens": 220, "output_tokens": 12},
        {"kind": "tool", "name": "search_spec", "call_id": "call-1", "start_ms": 620, "end_ms": 760,
         "args": {"model": "AP-30"}, "error": "not_found"},
        {"kind": "tool", "name": "search_spec", "call_id": "call-2", "start_ms": 770, "end_ms": 900,
         "args": {"model": "AP-300"}},
        {"kind": "llm", "name": "write", "model": "demo-large", "start_ms": 910, "end_ms": 3900,
         "input_tokens": 640, "output_tokens": 180},
        {"kind": "gate", "name": "human_approval", "start_ms": 3910, "end_ms": 4110},
    ],
}
(DATA / "w3_run.json").write_text(json.dumps(w3, ensure_ascii=False, indent=1), encoding="utf-8")

# ---------------------------------------------------------------------------
# 4주: 12개 실행의 span 목록과 점수
# ---------------------------------------------------------------------------
spans, scores = [], []


def add_trace(n, model_write, write_ms, tool_pattern, grounding, req_fields, route_ms=500, tokens_w=(600, 170)):
    tid = f"tr{n:02d}"
    t = 0
    root = {"trace_id": tid, "span_id": f"{tid}-0", "parent_id": None, "name": "invoke_workflow spec-helper",
            "op": "invoke_workflow", "start_ms": 0}
    kids = []
    kids.append({"name": "chat demo-mini", "op": "chat", "model": "demo-mini", "start_ms": 5, "end_ms": 5 + route_ms,
                 "input_tokens": 210, "output_tokens": 10})
    t = 5 + route_ms + 10
    for i, (status, ms) in enumerate(tool_pattern):
        sp = {"name": "execute_tool search_spec", "op": "execute_tool", "tool": "search_spec",
              "start_ms": t, "end_ms": t + ms}
        if status != "ok":
            sp["error"] = status
        kids.append(sp)
        t += ms + 10
    kids.append({"name": f"chat {model_write}", "op": "chat", "model": model_write, "start_ms": t,
                 "end_ms": t + write_ms, "input_tokens": tokens_w[0], "output_tokens": tokens_w[1]})
    t += write_ms + 10
    root["end_ms"] = t
    spans.append(root)
    for i, k in enumerate(kids, 1):
        spans.append({"trace_id": tid, "span_id": f"{tid}-{i}", "parent_id": f"{tid}-0", **k})
    scores.append({"trace_id": tid, "name": "grounding", "value": grounding, "source": "code"})
    scores.append({"trace_id": tid, "name": "required_fields", "value": req_fields, "source": "code"})


add_trace(1, "demo-large", 2900, [("ok", 140)], 1.0, 1)
add_trace(2, "demo-large", 3100, [("ok", 150)], 1.0, 1)
add_trace(3, "demo-large", 3000, [("not_found", 130)], 0.4, 1)
add_trace(4, "demo-large", 2800, [("ok", 120)], 1.0, 1)
add_trace(5, "demo-large", 6100, [("ok", 160), ("ok", 150), ("ok", 140)], 1.0, 1, tokens_w=(1500, 175))
add_trace(6, "demo-large", 3200, [("not_found", 140)], 0.2, 0)
add_trace(7, "demo-mini", 900, [("ok", 130)], 0.8, 0, tokens_w=(600, 120))
add_trace(8, "demo-large", 2950, [("ok", 135)], 1.0, 1)
add_trace(9, "demo-large", 3050, [("timeout", 2000)], 0.4, 1)
add_trace(10, "demo-large", 2700, [("ok", 125)], 1.0, 1)
add_trace(11, "demo-large", 5800, [("ok", 150), ("ok", 145), ("ok", 150), ("ok", 140)], 1.0, 1, tokens_w=(1900, 170))
add_trace(12, "demo-large", 3150, [("not_found", 150)], 0.6, 1)
write_jsonl("w4_spans.jsonl", spans)
write_jsonl("w4_scores.jsonl", scores)

# ---------------------------------------------------------------------------
# 5주: 도구 호출 평가 (10건 x 3회) + LLM 채점기 검증용 라벨 40건
# ---------------------------------------------------------------------------
def c(name, **args):
    return {"name": name, "args": args}


S1 = [c("search_spec", model="AP-100")]
CMP = [c("search_spec", model="AP-200"), c("search_spec", model="AP-500")]
w5 = [
    {"id": "c01", "request": "AP-100 사양", "expected": S1,
     "trials": [{"calls": S1, "passed": True}] * 3},
    {"id": "c02", "request": "AP-200 vs AP-500", "expected": CMP,
     "trials": [{"calls": CMP, "passed": True},
                {"calls": [CMP[1], CMP[0]], "passed": True},
                {"calls": [CMP[0]], "passed": False}]},
    {"id": "c03", "request": "AP-700 부품", "expected": [c("get_parts", model="AP-700")],
     "trials": [{"calls": [c("get_parts", model="AP-700")], "passed": True}] * 3},
    {"id": "c04", "request": "AP-300 사양", "expected": [c("search_spec", model="AP-300")],
     "trials": [{"calls": [c("search_spec", model="AP-30"), c("search_spec", model="AP-300")], "passed": True},
                {"calls": [c("search_spec", model="AP-300")], "passed": True},
                {"calls": [c("search_spec", model="AP-30")], "passed": False}]},
    {"id": "c05", "request": "AP-500 사양", "expected": [c("search_spec", model="AP-500")],
     "trials": [{"calls": [c("search_spec", model="AP-500")] * 3, "passed": True},
                {"calls": [c("search_spec", model="AP-500")], "passed": True},
                {"calls": [c("search_spec", model="AP-500")] * 2, "passed": True}]},
    {"id": "c06", "request": "AP-100 가격", "expected": [],
     "trials": [{"calls": [], "passed": True}, {"calls": [], "passed": True},
                {"calls": [c("search_spec", model="AP-100")], "passed": False}]},
    {"id": "c07", "request": "AP-300 부품과 사양", "expected": [c("search_spec", model="AP-300"), c("get_parts", model="AP-300")],
     "trials": [{"calls": [c("get_parts", model="AP-300"), c("search_spec", model="AP-300")], "passed": True},
                {"calls": [c("search_spec", model="AP-300"), c("get_parts", model="AP-300")], "passed": True},
                {"calls": [c("search_spec", model="AP-300"), c("get_parts", model="AP-300")], "passed": True}]},
    {"id": "c08", "request": "AP-200 사양", "expected": [c("search_spec", model="AP-200")],
     "trials": [{"calls": [], "passed": False}, {"calls": [], "passed": False},
                {"calls": [c("search_spec", model="AP-200")], "passed": True}]},
    {"id": "c09", "request": "AP-700 vs AP-500", "expected": [c("search_spec", model="AP-700"), c("search_spec", model="AP-500")],
     "trials": [{"calls": [c("search_spec", model="AP-700"), c("search_spec", model="AP-500")], "passed": True}] * 3},
    {"id": "c10", "request": "AP-500 부품", "expected": [c("get_parts", model="AP-500")],
     "trials": [{"calls": [c("get_parts", model="AP-500")], "passed": True},
                {"calls": [c("search_spec", model="AP-500")], "passed": False},
                {"calls": [c("get_parts", model="AP-500")], "passed": True}]},
]
write_jsonl("w5_tool_cases.jsonl", w5)

# 사람 라벨 vs LLM 채점 (fail = 문제 있음). dev 20건, test 20건
judge_rows = []
# dev: 사람 fail 8, pass 12. 채점기: fail 8건 중 6건 잡음, pass 12건 중 1건 잘못 fail
dev = ([("fail", "fail")] * 6 + [("fail", "pass")] * 2 + [("pass", "pass")] * 11 + [("pass", "fail")] * 1)
# test: 사람 fail 8, pass 12. 채점기: fail 8 중 5 잡음, pass 12 중 2 잘못 fail
test = ([("fail", "fail")] * 5 + [("fail", "pass")] * 3 + [("pass", "pass")] * 10 + [("pass", "fail")] * 2)
for i, (h, j) in enumerate(dev):
    judge_rows.append({"id": f"j{i + 1:02d}", "split": "dev", "human": h, "judge": j})
for i, (h, j) in enumerate(test):
    judge_rows.append({"id": f"j{i + 21:02d}", "split": "test", "human": h, "judge": j})
with open(DATA / "w5_judge_labels.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["id", "split", "human", "judge"])
    w.writeheader()
    w.writerows(judge_rows)

# ---------------------------------------------------------------------------
# 6주: 세 버전의 평가 결과와 버전 정보
# ---------------------------------------------------------------------------
runs = {
    "v1": {"prompt": "spec-prompt-3", "model": "demo-large-2026-06", "judge_prompt": "judge-1", "dataset": "evalset-2"},
    "v2": {"prompt": "spec-prompt-4", "model": "demo-large-2026-06", "judge_prompt": "judge-1", "dataset": "evalset-2"},
    "v3": {"prompt": "spec-prompt-4", "model": "demo-large-2026-11", "judge_prompt": "judge-2", "dataset": "evalset-2"},
}
(DATA / "w6_runs.json").write_text(json.dumps(runs, ensure_ascii=False, indent=1), encoding="utf-8")

REG = [f"g{i:02d}" for i in range(1, 13)]   # 회귀 세트 12건
CAP = [f"k{i:02d}" for i in range(1, 9)]    # 능력 세트 8건
v1_pass = {**{x: True for x in REG}, "k01": True, "k02": False, "k03": True, "k04": False,
           "k05": False, "k06": False, "k07": True, "k08": False}
v2_pass = {**{x: True for x in REG}, "g07": False, "k01": True, "k02": True, "k03": True, "k04": True,
           "k05": False, "k06": True, "k07": True, "k08": False}
v3_pass = {**{x: True for x in REG}, "k01": True, "k02": True, "k03": True, "k04": True,
           "k05": True, "k06": True, "k07": True, "k08": False}
score_base = {"g": 0.92, "k": 0.6}
for ver, pm in [("v1", v1_pass), ("v2", v2_pass), ("v3", v3_pass)]:
    rows = []
    for case in REG + CAP:
        suite = "regression" if case.startswith("g") else "capability"
        p = pm[case]
        sc = round((0.95 if p else 0.45) - (0.02 if case.endswith(("3", "8")) else 0), 2)
        rows.append({"case": case, "suite": suite, "passed": p, "score": sc})
    write_jsonl(f"w6_results_{ver}.jsonl", rows)

print("데이터를 만들었습니다:", sorted(p.name for p in DATA.iterdir()))
