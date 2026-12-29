# Agent 평가와 tracing 6주 학습

agent가 어떻게 일했는지 남기는 **tracing**과, 그 결과가 좋은지 숫자로 재는 **평가**를 6주 동안 익히는 학습 사이트입니다. 사이트 안에서 개념을 읽고, 가짜 데이터로 실습하고, 스스로 확인할 수 있습니다.

👉 **사이트: https://tommyhj217.github.io/agents_study/**

## 한 주의 순서

1. **배우기**: 레슨 5개 (개념 → 왜 중요한가 → 예시 → 흔한 실수)
2. **실습하기**: 가짜 데이터 + 시작 코드(TODO와 자체 확인) + 결과 확인 기준 + 풀이와 실제 실행 결과
3. **확인하기**: '알아야 할 것' 체크리스트, 확인 문제, 메모

## 주차 구성

| 주 | 기간 | 주제 | 실습 |
|---|---|---|---|
| 1 | 12/21 ~ 12/27 | 생각의 틀 잡기 | 실행 기록 30건 읽고 분류하기 (브라우저 실습실 `w1-lab.html`) |
| 2 | 12/28 ~ 1/3 | agent 쪼개서 평가하기 | router 24건 평가, 사양 요약 10건 코드 채점 |
| 3 | 1/4 ~ 1/10 | Tracing 표준 (OpenTelemetry GenAI 규약) | 실행 기록 → OTel span 6개 |
| 4 | 1/11 ~ 1/17 | Tracing 도구 쓰기 | span 53개 + 점수로 원인 단계 찾기 |
| 5 | 1/18 ~ 1/24 | Agent다운 평가 | 도구 호출 점수·pass^3, LLM 채점기 TPR/TNR |
| 6 | 1/25 ~ 1/31 | 회귀 평가와 정리 | 버전 확인 → 회귀 게이트 |

## 실습 하는 법 (PC)

```bash
# 저장소를 받은 뒤 맨 위 폴더에서
python practice/w2_router_eval.py      # TODO를 채우면 자체 확인이 '통과'로 바뀜
python solutions/w2_router_eval.py     # 풀이
pip install opentelemetry-sdk          # 3주에만 필요 (사내에서는 승인된 경로로)
python tools/verify.py                 # 풀이와 시작 코드 자체 확인을 한 번에 점검
```

Python 3.9 이상, 3주를 빼면 표준 라이브러리만 씁니다.

## 폴더

```
index.html, w1~w6.html   주차별 페이지 (레슨, 실습, 확인)
w1-lab.html              1주 실습실 (실패 30건 메모·분류, CSV 내려받기)
data/                    가짜 데이터 12개 (tools/make_data.py 로 다시 만들 수 있음)
practice/                시작 코드 (TODO + 자체 확인)
solutions/               풀이 코드와 1주 정답 라벨
tools/                   데이터 생성, 전체 점검
assets/                  모양과 동작 (체크·메모는 브라우저 localStorage에만 저장)
```

## 메모

- 레슨은 Anthropic, Hamel Husain·Shreya Shankar, Arize, OpenTelemetry, Langfuse, DeepEval 등의 공개 문서를 읽고 **직접 쓴 설명**입니다. 원문을 옮기거나 번역하지 않았고, 페이지마다 출처를 달았습니다.
- 데이터의 제품(가상 공기청정기 AP-100~AP-700), 사양, 요청은 모두 지어낸 것입니다. 회사 코드나 데이터는 이 저장소에 올리지 않습니다.
- 링크와 라이선스·버전 확인일: 2026-12-29 (버전 표는 2026-12-22 PyPI·npm 기준). OpenTelemetry GenAI 규약은 아직 Development 단계라 이름이 바뀔 수 있습니다.
- 4주 '선택 과제'(실제 Langfuse로 보내기)는 서버 없이 만들어 실행 확인을 하지 못했습니다.
