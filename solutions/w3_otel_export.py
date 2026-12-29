"""3주 풀이: 실행 기록 1건을 OpenTelemetry GenAI 규약 span으로 내보내기. 데이터는 가짜(FAKE)입니다.
준비: pip install opentelemetry-sdk   (사내에서는 승인된 패키지 경로로)
실행: python solutions/w3_otel_export.py
"""
import json
import pathlib

from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.trace import SpanKind, Status, StatusCode

DATA = pathlib.Path(__file__).resolve().parent.parent / "data"

# 규약 이름은 한곳에 모아 둔다 (규약이 바뀌면 여기만 고침)
OP = "gen_ai.operation.name"
PROVIDER = "gen_ai.provider.name"
REQ_MODEL = "gen_ai.request.model"
IN_TOK = "gen_ai.usage.input_tokens"
OUT_TOK = "gen_ai.usage.output_tokens"
AGENT = "gen_ai.agent.name"
CONV = "gen_ai.conversation.id"
TOOL = "gen_ai.tool.name"
TOOL_CALL = "gen_ai.tool.call.id"
ERROR_TYPE = "error.type"

BASE_NS = 1_767_225_600_000_000_000  # 기준 시각 (임의의 고정값)


def ns(ms):
    return BASE_NS + ms * 1_000_000


def export_run(run, tracer):
    # 앱 코드가 흐름을 정하는 고정 파이프라인이면 invoke_workflow, LLM이 도구 호출 흐름을 정하면 invoke_agent
    root = tracer.start_span(f"invoke_workflow {run['workflow']}", kind=SpanKind.INTERNAL,
                             start_time=ns(run["start_ms"]),
                             attributes={OP: "invoke_workflow", AGENT: run["workflow"],
                                         CONV: run["conversation_id"]})
    ctx = trace.set_span_in_context(root)
    for s in run["steps"]:
        if s["kind"] == "llm":
            name, kind = f"chat {s['model']}", SpanKind.CLIENT
            attrs = {OP: "chat", PROVIDER: "azure.ai.openai", REQ_MODEL: s["model"],
                     IN_TOK: s["input_tokens"], OUT_TOK: s["output_tokens"], "myagent.step": s["name"]}
        elif s["kind"] == "tool":
            name, kind = f"execute_tool {s['name']}", SpanKind.INTERNAL
            attrs = {OP: "execute_tool", TOOL: s["name"], TOOL_CALL: s["call_id"]}
        else:  # 규약에 없는 단계는 내 접두어로
            name, kind = f"{s['kind']} {s['name']}", SpanKind.INTERNAL
            attrs = {"myagent.step.kind": s["kind"]}
        sp = tracer.start_span(name, context=ctx, kind=kind, start_time=ns(s["start_ms"]), attributes=attrs)
        if s.get("error"):
            sp.set_attribute(ERROR_TYPE, s["error"])
            sp.set_status(Status(StatusCode.ERROR, s["error"]))
        sp.end(end_time=ns(s["end_ms"]))
    root.end(end_time=ns(run["end_ms"]))


def main():
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    tracer = provider.get_tracer("spec-helper")

    run = json.loads((DATA / "w3_run.json").read_text(encoding="utf-8"))
    export_run(run, tracer)

    spans = exporter.get_finished_spans()
    root = next(s for s in spans if s.parent is None)
    print(f"span {len(spans)}개, trace_id {root.context.trace_id:032x}")
    for s in sorted(spans, key=lambda x: x.start_time):
        depth = "  " if s.parent else ""
        ms = (s.end_time - s.start_time) / 1e6
        err = f"  [ERROR {s.attributes.get(ERROR_TYPE)}]" if s.status.status_code == StatusCode.ERROR else ""
        print(f"{depth}{s.name:<32} {s.kind.name:<8} {ms:>6.0f}ms{err}")
    total_in = sum(s.attributes.get(IN_TOK, 0) for s in spans)
    total_out = sum(s.attributes.get(OUT_TOK, 0) for s in spans)
    print(f"입력 토큰 합 {total_in}, 출력 토큰 합 {total_out}")


if __name__ == "__main__":
    main()
