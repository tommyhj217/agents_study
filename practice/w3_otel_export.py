"""3주 실습: 실행 기록 1건을 OpenTelemetry GenAI 규약 span으로 내보내기 (시작 코드). 데이터는 가짜(FAKE)입니다.
준비: pip install opentelemetry-sdk   (사내에서는 승인된 패키지 경로로)
실행: python practice/w3_otel_export.py
"""
import json
import pathlib

from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.trace import SpanKind, Status, StatusCode

DATA = pathlib.Path(__file__).resolve().parent.parent / "data"
BASE_NS = 1_767_225_600_000_000_000  # 기준 시각 (임의의 고정값)


def ns(ms):
    """실행 시작부터 ms -> OTel 이 쓰는 나노초 시각"""
    return BASE_NS + ms * 1_000_000


def export_run(run, tracer):
    """run(data/w3_run.json)을 span 으로 내보내기.
    TODO 1: 뿌리 span 'invoke_workflow spec-helper' (kind INTERNAL, start_time=ns(run["start_ms"]))
            속성 gen_ai.operation.name=invoke_workflow, gen_ai.agent.name, gen_ai.conversation.id
    TODO 2: steps 를 돌며 뿌리의 자식 span 만들기 (context=trace.set_span_in_context(root))
            llm  -> 이름 'chat {model}', kind CLIENT, 속성 operation=chat, gen_ai.provider.name=azure.ai.openai,
                    gen_ai.request.model, gen_ai.usage.input_tokens, gen_ai.usage.output_tokens
            tool -> 이름 'execute_tool {name}', kind INTERNAL, 속성 operation=execute_tool, gen_ai.tool.name, gen_ai.tool.call.id
            그 밖(gate) -> 이름 '{kind} {name}', 속성 myagent.step.kind
    TODO 3: error 가 있으면 error.type 속성 + set_status(Status(StatusCode.ERROR, ...))
    TODO 4: 각 span 은 end(end_time=ns(step["end_ms"])), 뿌리는 마지막에 end(end_time=ns(run["end_ms"]))
    """
    raise NotImplementedError("TODO: export_run() 을 채우세요")


def check(spans):
    by = {s.name: s for s in spans}
    root = next((s for s in spans if s.parent is None), None)
    tool_err = [s for s in spans if s.name == "execute_tool search_spec" and s.status.status_code == StatusCode.ERROR]
    tests = [
        ("span 6개", len(spans) == 6),
        ("뿌리 이름", root is not None and root.name == "invoke_workflow spec-helper"),
        ("자식 5개가 모두 뿌리 아래", root is not None and all(s.parent and s.parent.span_id == root.context.span_id
                                                    for s in spans if s is not root)),
        ("chat 은 CLIENT", by.get("chat demo-large") is not None and by["chat demo-large"].kind == SpanKind.CLIENT),
        ("토큰 속성", by.get("chat demo-large") is not None and by["chat demo-large"].attributes.get("gen_ai.usage.input_tokens") == 640),
        ("도구 오류 1건 표시", len(tool_err) == 1 and tool_err[0].attributes.get("error.type") == "not_found"),
        ("뿌리 길이 4120ms", root is not None and (root.end_time - root.start_time) == 4120 * 1_000_000),
    ]
    for name, ok in tests:
        print(f"{'통과' if ok else '다시 보기'}  {name}")


if __name__ == "__main__":
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    run = json.loads((DATA / "w3_run.json").read_text(encoding="utf-8"))
    try:
        export_run(run, provider.get_tracer("spec-helper"))
    except NotImplementedError as e:
        print("아직:", e)
    check(exporter.get_finished_spans())
