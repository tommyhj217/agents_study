"""A4 풀이: 연결 증상으로 원인 찾기, 컨테이너 설정 검토.
실행: python solutions/a4_diagnose.py
"""
import ipaddress
import json
import pathlib
from collections import Counter

DATA = pathlib.Path(__file__).resolve().parent.parent / "data"
DOCKER_NET = ipaddress.ip_network("172.17.0.0/16")
COMPANY_NETS = [ipaddress.ip_network(n) for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")]


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def is_private(ip):
    return any(ipaddress.ip_address(ip) in n for n in COMPANY_NETS)


def diagnose(c):
    ip, msg = c["resolved_ip"], c["message"].lower()
    if ip is None:
        return "dns_missing"
    if ipaddress.ip_address(ip) in DOCKER_NET:
        return "docker_overlap"
    if not is_private(ip):
        return "dns_public"
    if c["tcp443"] != "open":
        return "firewall"
    s = c["http_status"]
    if s == 401:
        return "token_scope" if "audience" in msg else "key"
    if s == 403:
        return "role"
    if s == 404:
        return "deployment"
    if s == 429:
        return "quota"
    if s == 400 and "content_filter" in msg:
        return "filter"
    return "ok"


def review(cfg):
    app, docker, out = cfg["app"], cfg["dockerfile"], []
    if app["ingress"]["target_port"] != docker["expose"]:
        out.append("port")
    if app["needs"]["called_from"] == "vnet" and not app["ingress"]["external"]:
        out.append("ingress")
    if any("KEY" in e["name"] and "value" in e for e in app["env"]):
        out.append("secret")
    if app["needs"]["always_on"] and app["min_replicas"] < 1:
        out.append("replicas")
    if app["image"].endswith(":latest"):
        out.append("tag")
    if not app["probes"]:
        out.append("probe")
    return out


TEAM = {"dns_missing": "네트워크/DNS", "dns_public": "네트워크/DNS", "firewall": "네트워크/DNS", "docker_overlap": "서버 담당",
        "key": "내가", "token_scope": "내가", "role": "역할 관리", "deployment": "내가", "quota": "역할 관리",
        "filter": "내가", "ok": "-"}

if __name__ == "__main__":
    cases = load("a4_symptoms.json")["cases"]
    for c in cases:
        d = diagnose(c)
        print(f"{c['id']} {d:<15} {TEAM[d]:<10} {c['text']}")
    print("누가 풀 일인가:", dict(Counter(TEAM[diagnose(c)] for c in cases)))
    print("컨테이너 설정에서 고칠 것:", ", ".join(review(load("a4_containerapp.json"))))
