"""Azure 과정(A1~A6) 연습용 가짜 데이터를 만드는 스크립트.

구독, 리소스, 사람, 비용, 문서는 모두 지어낸 것입니다 (FAKE). 실제 Azure 환경과 관계없습니다.
같은 결과가 나오도록 무작위 값을 쓰지 않습니다.

실행: python tools/make_azure_data.py   (저장소 맨 위 폴더에서)
"""
import csv
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
DATA.mkdir(exist_ok=True)


def dump(name, obj):
    (DATA / name).write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def lines(name, rows):
    (DATA / name).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


# ---------------------------------------------------------------------------
# A1  리소스 목록과 하루 비용
# ---------------------------------------------------------------------------
def a1():
    T = {"o": "owner", "e": "env", "c": "cost-center"}

    def tags(o=None, e=None, c=None):
        return {T[k]: v for k, v in (("o", o), ("e", e), ("c", c)) if v}

    groups = [
        {"name": "rg-spec-dev", "location": "koreacentral", "tags": tags("kim", "dev", "cc-10")},
        {"name": "rg-spec-prod", "location": "koreacentral", "tags": tags("lee", "prod", "cc-10")},
        {"name": "rg-lab-old", "location": "eastus", "tags": tags("park")},
    ]
    r = [
        ("aif-spec-dev", "Microsoft.CognitiveServices/accounts", 0, "koreacentral", tags("kim", "dev", "cc-10")),
        ("kv-spec-dev", "Microsoft.KeyVault/vaults", 0, "koreacentral", tags("kim", "dev", "cc-10")),
        ("appi-spec-dev", "Microsoft.Insights/components", 0, "koreacentral", tags()),
        ("log-spec-dev", "Microsoft.OperationalInsights/workspaces", 0, "koreacentral", tags("kim", "dev")),
        ("aif-spec-prod", "Microsoft.CognitiveServices/accounts", 1, "koreacentral", tags("lee", "prod", "cc-10")),
        ("srch-spec-prod", "Microsoft.Search/searchServices", 1, "japaneast", tags("lee", "prod", "cc-10")),
        ("ca-spec-prod", "Microsoft.App/containerApps", 1, "koreacentral", tags("lee", "prod", "cc-10")),
        ("crspecprod", "Microsoft.ContainerRegistry/registries", 1, "koreacentral", tags("lee", "prod")),
        ("kv-spec-prod", "Microsoft.KeyVault/vaults", 1, "koreacentral", tags("lee", "prod", "cc-10")),
        ("vm-test-01", "Microsoft.Compute/virtualMachines", 2, "eastus", tags("park")),
        ("srch-test", "Microsoft.Search/searchServices", 2, "eastus", tags()),
        ("ststorage9", "Microsoft.Storage/storageAccounts", 2, "westeurope", tags("park", "test", "cc-10")),
    ]
    dump("a1_resources.json", {
        "_note": "FAKE. 지어낸 구독의 리소스 목록",
        "subscription": "sub-demo",
        "resource_groups": groups,
        "resources": [dict(name=n, type=t, resource_group=groups[g]["name"], location=l, tags=tg) for n, t, g, l, tg in r],
    })
    base = {"rg-spec-dev": 4.0, "rg-spec-prod": 11.0, "rg-lab-old": 6.5}
    with open(DATA / "a1_costs.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["date", "resource_group", "cost_usd"])
        for d in range(1, 21):
            for g, b in base.items():
                c = b + (d % 5) * 0.5
                if g == "rg-spec-prod" and d >= 15:
                    c += 9.0          # 15일부터 배포가 하나 늘었다는 설정
                w.writerow([f"2027-02-{d:02d}", g, f"{c:.2f}"])


# ---------------------------------------------------------------------------
# A2  역할 정의, 할당, 요청 (역할 권한은 배우기 좋게 줄인 것)
# ---------------------------------------------------------------------------
SUB = "/subscriptions/sub-demo"
DEV = SUB + "/resourceGroups/rg-spec-dev"
PROD = SUB + "/resourceGroups/rg-spec-prod"
AIF_DEV = DEV + "/providers/Microsoft.CognitiveServices/accounts/aif-spec-dev"
AIF_PROD = PROD + "/providers/Microsoft.CognitiveServices/accounts/aif-spec-prod"
KV_PROD = PROD + "/providers/Microsoft.KeyVault/vaults/kv-spec-prod"


def a2():
    roles = {
        "Owner": {"actions": ["*"], "not_actions": [], "data_actions": []},
        "Contributor": {"actions": ["*"],
                        "not_actions": ["Microsoft.Authorization/*/write", "Microsoft.Authorization/*/delete"],
                        "data_actions": []},
        "Reader": {"actions": ["*/read"], "not_actions": [], "data_actions": []},
        "Foundry User": {"actions": ["Microsoft.CognitiveServices/*/read"], "not_actions": [],
                         "data_actions": ["Microsoft.CognitiveServices/*"]},
        "Key Vault Secrets User": {"actions": [], "not_actions": [],
                                   "data_actions": ["Microsoft.KeyVault/vaults/secrets/getSecret/action",
                                                    "Microsoft.KeyVault/vaults/secrets/readMetadata/action"]},
    }
    dump("a2_roles.json", {"_note": "FAKE. 실제 역할 이름을 쓰지만 권한 목록은 연습용으로 줄였음", "roles": roles})
    dump("a2_assignments.json", {
        "_note": "FAKE. 누가 + 어떤 역할 + 어느 범위",
        "groups": {"grp-spec-dev": ["user-kim", "user-choi"], "grp-ai-all": ["grp-spec-dev", "user-lee"]},
        "assignments": [
            {"id": "ra1", "principal": "grp-ai-all", "role": "Reader", "scope": SUB},
            {"id": "ra2", "principal": "grp-spec-dev", "role": "Foundry User", "scope": AIF_DEV},
            {"id": "ra3", "principal": "user-kim", "role": "Contributor", "scope": DEV},
            {"id": "ra4", "principal": "user-lee", "role": "Owner", "scope": PROD},
            {"id": "ra5", "principal": "id-spec-prod", "role": "Foundry User", "scope": AIF_PROD},
            {"id": "ra6", "principal": "id-spec-prod", "role": "Key Vault Secrets User", "scope": KV_PROD},
            {"id": "ra7", "principal": "sp-old-batch", "role": "Contributor", "scope": SUB},
        ],
    })
    CHAT = "Microsoft.CognitiveServices/accounts/OpenAI/responses/action"
    DEPLOY = "Microsoft.CognitiveServices/accounts/deployments/write"
    ASSIGN = "Microsoft.Authorization/roleAssignments/write"
    SECRET = "Microsoft.KeyVault/vaults/secrets/getSecret/action"
    READ = "Microsoft.CognitiveServices/accounts/read"
    rq = [
        ("q01", "user-choi", CHAT, "data", AIF_DEV, "최가 개발 모델에 질문을 보낸다"),
        ("q02", "user-choi", DEPLOY, "control", AIF_DEV, "최가 개발 리소스에 모델을 배포한다"),
        ("q03", "user-kim", DEPLOY, "control", AIF_DEV, "김이 개발 리소스에 모델을 배포한다"),
        ("q04", "user-kim", ASSIGN, "control", DEV, "김이 개발 그룹에서 역할을 나눠 준다"),
        ("q05", "user-lee", CHAT, "data", AIF_PROD, "이(운영 Owner)가 운영 모델에 토큰으로 질문을 보낸다"),
        ("q06", "id-spec-prod", CHAT, "data", AIF_PROD, "운영 앱이 운영 모델을 부른다"),
        ("q07", "id-spec-prod", SECRET, "data", KV_PROD, "운영 앱이 비밀값을 읽는다"),
        ("q08", "user-lee", SECRET, "data", KV_PROD, "이(운영 Owner)가 비밀값을 읽는다"),
        ("q09", "user-choi", READ, "control", AIF_PROD, "최가 운영 리소스의 설정을 본다"),
        ("q10", "sp-old-batch", DEPLOY, "control", AIF_PROD, "예전 배치 앱이 운영 배포를 바꾼다"),
        ("q11", "user-kim", READ, "control", SUB + "/resourceGroups/rg-spec-dev2", "김이 이름이 비슷한 다른 그룹을 본다"),
        ("q12", "user-kim", DEPLOY, "control",
         SUB + "/resourceGroups/rg-spec-dev2/providers/Microsoft.CognitiveServices/accounts/aif-x",
         "김이 이름이 비슷한 다른 그룹에 배포한다"),
    ]
    dump("a2_requests.json", {"_note": "FAKE", "requests": [
        dict(id=i, principal=p, action=a, plane=pl, resource=r, text=t) for i, p, a, pl, r, t in rq]})


# ---------------------------------------------------------------------------
# A3  모델 호출 실습에 쓰는 질문 (가짜 서버가 id 를 보고 상황을 만들어 냄)
# ---------------------------------------------------------------------------
def a3():
    q = [
        ("q1", "spec-chat", "AP-300 소음이 몇 dB인가요?"),
        ("q2", "spec-chat", "AP-100과 AP-200의 무게를 비교해 주세요."),
        ("q3", "spec-chat", "AP-500 필터 등급은요?"),
        ("q4", "spec-chat-v2", "AP-700 소비전력은요?"),
        ("q5", "spec-chat", "AP-200 적용면적은요?"),
        ("q6", "spec-chat", "[필터 연습] 막히는 질문입니다."),
        ("q7", "spec-chat", "AP-100 필터 부품번호는요?"),
        ("q8", "spec-chat", "AP-700 가스 센서는 무엇인가요?"),
    ]
    lines("a3_questions.jsonl", [dict(id=i, deployment=d, input=t) for i, d, t in q])


# ---------------------------------------------------------------------------
# A4  연결 증상 12건과 컨테이너 설정
# ---------------------------------------------------------------------------
def a4():
    H = "aif-spec-prod.openai.azure.com"
    c = [
        ("s01", H, "10.20.1.5", "open", 200, "", "정상 호출"),
        ("s02", H, "203.0.113.10", "open", 403, "Public access is disabled. Please configure private endpoint.",
         "어제까지 되던 서버에서 갑자기 403"),
        ("s03", H, "10.20.1.5", "timeout", None, "ConnectTimeout", "이름은 풀리는데 계속 기다리다 끊김"),
        ("s04", H, None, "none", None, "Name or service not known", "이름 자체를 못 찾음"),
        ("s05", H, "10.20.1.5", "open", 401, "invalid subscription key or wrong API endpoint", "키를 바꾼 다음 날부터 401"),
        ("s06", H, "10.20.1.5", "open", 403, "The principal lacks the required data action", "토큰은 받았는데 403"),
        ("s07", H, "10.20.1.5", "open", 404, "DeploymentNotFound", "모델 이름을 넣었더니 404"),
        ("s08", H, "10.20.1.5", "open", 429, "Requests have exceeded the token rate limit", "오전 10시에만 실패"),
        ("s09", H, "10.20.1.5", "open", 400, "content_filter", "특정 문서만 넣으면 400"),
        ("s10", H, "172.17.0.8", "timeout", None, "ConnectTimeout", "서버에서는 되는데 Docker 안에서만 안 됨"),
        ("s11", H, "203.0.113.10", "timeout", None, "ConnectTimeout", "공인 주소로 풀리고 방화벽에서 막힘"),
        ("s12", H, "10.20.1.5", "open", 401, "Token audience is invalid", "키 대신 토큰으로 바꾼 뒤 401"),
    ]
    dump("a4_symptoms.json", {"_note": "FAKE. 203.0.113.x 는 문서용으로 정해진 가짜 공인 주소", "cases": [
        dict(id=i, host=h, resolved_ip=ip, tcp443=t, http_status=s, message=m, text=x) for i, h, ip, t, s, m, x in c]})
    dump("a4_containerapp.json", {
        "_note": "FAKE. 배포하기 전에 검토할 설정. 문제가 6개 들어 있음",
        "dockerfile": {"expose": 8000, "user": "root"},
        "environment": {"internal_only": True},
        "app": {
            "name": "ca-spec-prod", "image": "crspecprod.azurecr.io/spec-helper:latest",
            "ingress": {"external": False, "target_port": 8080},
            "min_replicas": 0, "max_replicas": 5,
            "env": [
                {"name": "AZURE_OPENAI_API_KEY", "value": "FAKE-KEY-0000"},
                {"name": "MODEL_DEPLOYMENT", "value": "spec-chat"},
            ],
            "probes": [],
            "needs": {"always_on": True, "called_from": "vnet"},
        },
    })


# ---------------------------------------------------------------------------
# A5  Application Insights 의 AppDependencies 표를 흉내 낸 기록
# ---------------------------------------------------------------------------
def a5():
    rows = []

    def add(op, i, parent, name, minute, sec, dur, ok=True, code="200", **prop):
        rows.append({
            "TimeGenerated": f"2027-03-02T{9 + minute // 60:02d}:{minute % 60:02d}:{sec:02d}Z",
            "OperationId": op, "Id": f"{op}-{i}", "ParentId": parent, "Name": name,
            "DurationMs": dur, "Success": ok, "ResultCode": code, "AppRoleName": "spec-helper", "Properties": prop,
        })

    def chat(op, i, m, s, d, dep, it, ot, ok=True, code="200"):
        p = {"gen_ai.operation.name": "chat", "gen_ai.request.model": dep}
        if ok:
            p.update({"gen_ai.usage.input_tokens": it, "gen_ai.usage.output_tokens": ot})
        add(op, i, f"{op}-0", f"chat {dep}", m, s, d, ok, code, **p)

    def tool(op, i, m, s, d, name, ok=True, code="0"):
        add(op, i, f"{op}-0", f"execute_tool {name}", m, s, d, ok, code, **{"gen_ai.tool.name": name})

    plan = [  # (op, 분, 429 횟수, 검색 시간, 답변 시간, 검색 실패)
        ("op01", 1, 0, 140, 2100, False), ("op02", 4, 0, 160, 2300, False), ("op03", 9, 0, 150, 2200, False),
        ("op04", 15, 0, 4200, 2400, False), ("op05", 22, 0, 170, 2600, False), ("op06", 31, 2, 150, 2500, False),
        ("op07", 32, 2, 160, 2700, False), ("op08", 33, 3, 180, 2900, False), ("op09", 34, 1, 170, 2400, False),
        ("op10", 41, 0, 150, 2300, True), ("op11", 48, 0, 160, 2200, False), ("op12", 55, 1, 150, 2100, False),
    ]
    for n, (op, m, n429, st, at, fail) in enumerate(plan):
        i = 1
        chat(op, i, m, 1, 420 + n * 10, "spec-mini", 210 + n * 5, 12)
        i += 1
        tool(op, i, m, 2, st, "search_spec", not fail, "0" if not fail else "timeout")
        i += 1
        for r in range(n429):
            chat(op, i, m, 5 + r, 35, "spec-chat", 0, 0, False, "429")
            i += 1
        chat(op, i, m, 10, at, "spec-chat", 1500 + n * 40, 260 + n * 6)
        total = 420 + n * 10 + st + at + n429 * 1000 + 60
        add(op, 0, "", "invoke_agent spec-helper", m, 0, total, True, "0", **{"gen_ai.operation.name": "invoke_agent"})
    rows.sort(key=lambda r: (r["TimeGenerated"], r["Id"]))
    lines("a5_dependencies.jsonl", rows)


# ---------------------------------------------------------------------------
# A6  문서 읽기 결과와 검색용 조각
# ---------------------------------------------------------------------------
def a6():
    def w(text, low=()):
        return [{"content": t, "confidence": 0.62 if t in low else 0.98} for t in text.split()]

    dump("a6_layout.json", {
        "_note": "FAKE. 문서 읽기 서비스의 layout 결과를 배우기 좋게 줄인 모양",
        "source": "AP-300 설치 설명서 (가짜)",
        "blocks": [
            {"page": 1, "role": "title", "text": "AP-300 설치 설명서", "words": w("AP-300 설치 설명서")},
            {"page": 1, "role": "sectionHeading", "text": "1. 놓는 자리", "words": w("1. 놓는 자리")},
            {"page": 1, "role": "paragraph", "text": "벽에서 30cm 이상 띄우고 평평한 바닥에 놓습니다.",
             "words": w("벽에서 30cm 이상 띄우고 평평한 바닥에 놓습니다.")},
            {"page": 1, "role": "pageNumber", "text": "1", "words": w("1")},
            {"page": 2, "role": "sectionHeading", "text": "2. 전원", "words": w("2. 전원")},
            {"page": 2, "role": "paragraph", "text": "220V 60Hz 콘센트에 꽂습니다. 소비전력은 45W 입니다.",
             "words": w("220V 60Hz 콘센트에 꽂습니다. 소비전력은 45W 입니다.", low=("45W",))},
            {"page": 2, "role": "table", "text": "| 항목 | 값 |\n|---|---|\n| 소음 | 29dB |\n| 무게 | 7.1kg |",
             "words": w("소음 29dB 무게 7.1kg")},
            {"page": 2, "role": "pageNumber", "text": "2", "words": w("2")},
            {"page": 3, "role": "sectionHeading", "text": "3. 필터 교체", "words": w("3. 필터 교체")},
            {"page": 3, "role": "paragraph", "text": "필터 F-14A 는 12개월마다 바꿉니다. 바꾼 뒤 필터 버튼을 3초 누릅니다.",
             "words": w("필터 F-14A 는 12개월마다 바꿉니다. 바꾼 뒤 필터 버튼을 3초 누릅니다.", low=("F-14A",))},
            {"page": 3, "role": "pageNumber", "text": "3", "words": w("3")},
        ],
    })
    # 벡터 6칸의 뜻(가짜): 소음, 전기, 크기·무게, 필터·소모품, 센서·공기질, 설치·청소
    docs = [
        ("d01", "AP-300 소음은 29dB 로 도서관보다 조용한 편입니다.", [.95, .05, .05, 0, .1, .05]),
        ("d02", "취침 모드에서는 팬 속도를 낮춰 밤에도 조용합니다.", [.9, .1, 0, 0, .05, .1]),
        ("d03", "AP-300 소비전력은 45W 이고 대기전력은 0.5W 입니다.", [.05, .95, .05, 0, 0, .05]),
        ("d04", "하루 24시간 켜 두면 한 달 전기 사용량은 약 32kWh 입니다.", [.05, .92, 0, .05, 0, .05]),
        ("d05", "AP-700 무게는 11.3kg 이라 두 사람이 함께 옮깁니다.", [0, .05, .95, 0, 0, .25]),
        ("d06", "필터 F-14A 는 AP-300 전용이며 12개월마다 바꿉니다.", [0, .05, 0, .95, .1, .1]),
        ("d07", "필터 F-14C 는 AP-700 전용이며 12개월마다 바꿉니다.", [0, .05, .05, .94, .1, .1]),
        ("d08", "교체 시기가 되면 앞면에 빨간 불이 켜집니다.", [0, .1, 0, .85, .25, .05]),
        ("d09", "가스 센서 G-1 은 요리 냄새와 휘발성 물질을 잡아냅니다.", [0, .05, 0, .05, .95, 0]),
        ("d10", "먼지 센서 S-2 는 두 달에 한 번 면봉으로 닦습니다.", [0, 0, 0, .15, .75, .55]),
        ("d11", "벽에서 30cm 이상 띄우고 평평한 바닥에 놓습니다.", [.1, 0, .2, 0, 0, .95]),
        ("d12", "겉면은 젖은 천으로 닦고 세제는 쓰지 않습니다.", [0, 0, 0, .05, .05, .9]),
    ]
    dump("a6_docs.json", {"_note": "FAKE. vector 는 손으로 만든 6칸짜리 연습용 숫자",
                          "docs": [dict(id=i, text=t, vector=v) for i, t, v in docs]})
    qs = [
        ("e1", "F-14C 는 어디에 쓰나요", [0, .05, .05, .93, .1, .1], ["d07"]),
        ("e2", "밤에 시끄럽지 않나요", [.93, .05, 0, 0, .05, .1], ["d02", "d01"]),
        ("e3", "전기요금이 많이 나오나요", [.05, .95, 0, .05, 0, .05], ["d04", "d03"]),
        ("e4", "G-1 센서 역할", [0, .1, .05, .6, .7, .3], ["d09"]),
        ("e5", "필터를 갈 때가 된 걸 어떻게 아나요", [0, .1, 0, .88, .25, .05], ["d08"]),
        ("e6", "혼자 들 수 있는 무게인가요", [0, .05, .92, 0, 0, .3], ["d05"]),
        ("e7", "청소는 어떻게 하나요", [0, 0, 0, .1, .3, .9], ["d12", "d10"]),
        ("e8", "S-2 관리 방법", [0, 0, 0, .45, .5, .6], ["d10"]),
    ]
    dump("a6_questions.json", {"_note": "FAKE", "questions": [
        dict(id=i, text=t, vector=v, answer_docs=a) for i, t, v, a in qs]})


if __name__ == "__main__":
    a1(), a2(), a3(), a4(), a5(), a6()
    print("만든 파일:", ", ".join(sorted(p.name for p in DATA.glob("a[1-6]_*"))))
