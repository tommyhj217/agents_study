"""저장소 점검: 풀이 코드를 돌리고, 시작 코드의 자체 확인이 풀이로 채웠을 때 모두 '통과'하는지 봅니다.
실행: python tools/verify.py        (3주는 opentelemetry-sdk, e5_langgraph 와 g1_approval 은 langgraph, f1_api 는 fastapi 가 있어야 돌아감. 없으면 건너뜀)
"""
import contextlib
import importlib.util
import io
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent


def has(name):
    try:
        return importlib.util.find_spec(name) is not None
    except ModuleNotFoundError:
        return False


def mod(path):
    spec = importlib.util.spec_from_file_location(path.stem + "_" + path.parent.name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def run_check(m, *args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        m.check(*args)
    out = buf.getvalue()
    bad = [l for l in out.splitlines() if l.startswith(("다시 보기", "아직"))]
    return out, bad


def main():
    fails = 0
    py = sys.executable
    for f in sorted((ROOT / "solutions").glob("*.py")):
        need = {"e5_langgraph": "langgraph", "g1_approval": "langgraph", "f1_api": "fastapi", "w3_otel_export": "opentelemetry.sdk"}.get(f.stem)
        if need and not has(need):
            print(f"SKIP 풀이 {f.name} ({need} 없음)")
            continue
        args = ["v1", "v2"] if f.stem == "w6_regression" else []
        r = subprocess.run([py, str(f), *args], capture_output=True, text=True)
        ok = r.returncode in (0, 1) and not r.stderr.strip()
        print(f"{'OK ' if ok else 'ERR'} 풀이 실행 {f.name}")
        if not ok:
            fails += 1
            print(r.stderr[-800:])

    P, S = ROOT / "practice", ROOT / "solutions"
    patches = {}
    s2 = mod(S / "w2_router_eval.py")
    patches["w2_router_eval"] = dict(route_accuracy=s2.route_accuracy, per_route=s2.per_route,
                                     param_accuracy=s2.param_accuracy,
                                     grounded=lambda r: s2.grounded(r)[0],
                                     required_fields=lambda r: s2.required_fields(r)[0])
    s1 = mod(S / "w1_count.py")
    patches["w1_count"] = dict(count=s1.count)
    s4 = mod(S / "w4_trace_report.py")
    patches["w4_trace_report"] = dict(build_traces=s4.build_traces, cost_usd=s4.cost_usd, summarize=s4.summarize)
    s5 = mod(S / "w5_tool_eval.py")
    patches["w5_tool_eval"] = dict(tool_scores=s5.tool_scores,
                                   pass_at_k=lambda ts: any(t["passed"] for t in ts),
                                   pass_hat_k=lambda ts: all(t["passed"] for t in ts))
    s5j = mod(S / "w5_judge_check.py")
    patches["w5_judge_check"] = dict(rates=s5j.rates, corrected_fail_rate=s5j.corrected_fail_rate)
    s6 = mod(S / "w6_regression.py")

    def comparable(runs, old, new):
        return [k for k in s6.MUST_MATCH if runs[old][k] != runs[new][k]]

    def regressed(a, b):
        return [c for c in a if a[c]["passed"] and not b[c]["passed"]]

    def gate(a, b):
        broken = [c for c in regressed(a, b) if a[c]["suite"] == "regression"]
        return 1 if broken or s6.rate(b, "regression") < s6.REG_MIN else 0

    patches["w6_regression"] = dict(comparable=comparable, regressed=regressed, gate=gate)

    # Azure 과정 (A1~A6): 풀이의 함수를 시작 코드에 끼워 자체 확인을 돌림
    for name, fns in {
        "a1_inventory": ("missing_tags", "out_of_region", "cost_by_group", "forecast", "alerts"),
        "a2_rbac": ("in_scope", "principals_of", "role_allows", "allowed_by", "too_wide"),
        "a3_client": ("classify", "wait_seconds", "ask", "quota_needed"),
        "a4_diagnose": ("is_private", "diagnose", "review"),
        "a5_kql": ("by_name", "tokens_by_deployment", "slowest", "alert_windows"),
        "a6_hybrid": ("to_chunks", "rrf", "recall_at"),
    }.items():
        s = mod(S / f"{name}.py")
        patches[name] = {k: getattr(s, k) for k in fns}

    # 에이전트 엔지니어링 과정(E1~E5)과 FDE 실습
    for name, fns in {
        "e1_prompt_kit": ("clean", "render", "lint", "parse", "score"),
        "e2_context": ("total", "clear_results", "compact", "fit", "pick_docs"),
        "e3_harness": ("decide", "shorten", "execute", "run"),
        "e4_loop": ("verify", "pick", "stuck", "loop"),
        "e5_graph": ("merge", "next_of", "run", "resume"),
        "fde_scope": ("hours", "blockers", "shortlist", "measure", "missed"),
        "fde_mcp_server": ("reply", "fail", "call_spec", "handle"),
        # 시작, MCP, LangGraph, 보안, FastAPI, Docker (2026-12-30 추가)
        "s0_first_agent": ("load_specs", "search_spec", "run_agent", "count"),
        "m1_mcp_host": ("request", "connect", "register", "needs_ok", "call"),
        "g1_approval": ("after_check", "build", "start", "resume"),
        "sec_guard": ("screen", "allow", "clean", "audit", "intact"),
        "f1_api": ("add_health", "add_ask", "add_trace", "add_approval"),
        "f2_docker_check": ("parse", "rules"),
    }.items():
        need = {"g1_approval": "langgraph", "f1_api": "fastapi"}.get(name)
        if need and not has(need):
            print(f"SKIP 시작 코드 {name}.py ({need} 없음)")
            continue
        s = mod(S / f"{name}.py")
        patches[name] = {k: getattr(s, k) for k in fns}

    for name, fns in patches.items():
        m = mod(P / f"{name}.py")
        for k, v in fns.items():
            setattr(m, k, v)
        out, bad = run_check(m)
        print(f"{'OK ' if not bad else 'ERR'} 시작 코드 자체 확인 {name}.py")
        if bad:
            fails += 1
            print(out)

    try:
        import opentelemetry.sdk  # noqa: F401
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import SimpleSpanProcessor
        from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
        m = mod(P / "w3_otel_export.py")
        s3 = mod(S / "w3_otel_export.py")
        exp = InMemorySpanExporter()
        prov = TracerProvider()
        prov.add_span_processor(SimpleSpanProcessor(exp))
        s3.export_run(json.loads((ROOT / "data" / "w3_run.json").read_text(encoding="utf-8")), prov.get_tracer("t"))
        out, bad = run_check(m, exp.get_finished_spans())
        print(f"{'OK ' if not bad else 'ERR'} 시작 코드 자체 확인 w3_otel_export.py")
        if bad:
            fails += 1
            print(out)
    except ImportError:
        print("SKIP 3주 (opentelemetry-sdk 없음)")
    print("\n모두 통과" if not fails else f"\n문제 {fails}건")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
