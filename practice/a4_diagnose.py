"""A4 실습: 연결 증상으로 원인 찾기, 컨테이너 설정 검토 (시작 코드).
이름 풀이(DNS) -> 443 포트 -> HTTP 상태 순서로 좁혀 가는 연습입니다.
실행: python practice/a4_diagnose.py
"""
import ipaddress
import json
import pathlib

DATA = pathlib.Path(__file__).resolve().parent.parent / "data"
DOCKER_NET = ipaddress.ip_network("172.17.0.0/16")
COMPANY_NETS = [ipaddress.ip_network(n) for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")]


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def is_private(ip):
    """TODO 1: COMPANY_NETS 안에 들면 True (ipaddress 모듈: ip_address(ip) in network)"""
    raise NotImplementedError("TODO 1")


def diagnose(c):
    """TODO 2: 아래 순서로 보고 첫 번째로 걸리는 원인을 돌려주기
    주소가 없음 -> "dns_missing" / Docker 대역 -> "docker_overlap" / 공인 주소 -> "dns_public"
    443 이 안 열림 -> "firewall"
    401: 메시지에 audience 가 있으면 "token_scope", 아니면 "key" / 403 -> "role" / 404 -> "deployment"
    429 -> "quota" / 400 이고 content_filter -> "filter" / 나머지 -> "ok"
    """
    raise NotImplementedError("TODO 2")


def review(cfg):
    """TODO 3: 고칠 것을 아래 이름으로, 이 순서대로 담기
    "port"(target_port 가 Dockerfile expose 와 다름), "ingress"(vnet 에서 부를 앱인데 external 이 False),
    "secret"(이름에 KEY 가 든 환경 변수에 값이 그대로), "replicas"(항상 떠 있어야 하는데 최소 0),
    "tag"(:latest), "probe"(상태 확인 없음)"""
    raise NotImplementedError("TODO 3")


def check():
    cases = {c["id"]: c for c in load("a4_symptoms.json")["cases"]}
    try:
        private = (is_private("10.20.1.5"), is_private("203.0.113.10"))
        got = {i: diagnose(c) for i, c in cases.items()}
        fixes = review(load("a4_containerapp.json"))
    except NotImplementedError as e:
        print("아직:", e)
        return
    tests = [
        ("10.x 는 사설, 203.x 는 공인 주소", private == (True, False)),
        ("s01 정상", got["s01"] == "ok"),
        ("s02 의 403 은 권한이 아니라 DNS 문제", got["s02"] == "dns_public"),
        ("s06 의 403 은 역할 문제", got["s06"] == "role"),
        ("s03 은 방화벽", got["s03"] == "firewall"),
        ("s10 은 Docker 대역과 겹침", got["s10"] == "docker_overlap"),
        ("s05 와 s12 의 401 은 원인이 다름", (got["s05"], got["s12"]) == ("key", "token_scope")),
        ("컨테이너에서 고칠 것 6개", fixes == ["port", "ingress", "secret", "replicas", "tag", "probe"]),
    ]
    for name, ok in tests:
        print(f"{'통과' if ok else '다시 보기'}  {name}")
    print("\n더 생각하기: s02 를 네트워크 담당에게 알릴 때 붙일 증거 두 가지는 무엇일까요?")


if __name__ == "__main__":
    check()
