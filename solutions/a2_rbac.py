"""A2 풀이: 역할 할당으로 '되는지 안 되는지' 직접 계산하기.
실행: python solutions/a2_rbac.py
"""
import fnmatch
import json
import pathlib

DATA = pathlib.Path(__file__).resolve().parent.parent / "data"


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


ROLES = load("a2_roles.json")["roles"]
_A = load("a2_assignments.json")
GROUPS, ASSIGNMENTS = _A["groups"], _A["assignments"]
REQUESTS = load("a2_requests.json")["requests"]


def in_scope(scope, resource):
    return resource == scope or resource.startswith(scope + "/")   # "/" 를 붙여야 rg-spec-dev2 가 안 걸림


def principals_of(user):
    found = {user}
    grew = True
    while grew:
        grew = False
        for g, members in GROUPS.items():
            if g not in found and found & set(members):
                found.add(g)
                grew = True
    return found


def role_allows(role, action, plane):
    d = ROLES[role]
    match = lambda pats: any(fnmatch.fnmatchcase(action.lower(), p.lower()) for p in pats)
    if plane == "data":
        return match(d["data_actions"])
    return match(d["actions"]) and not match(d["not_actions"])


def allowed_by(req):
    who = principals_of(req["principal"])
    return [a["id"] for a in ASSIGNMENTS
            if a["principal"] in who and in_scope(a["scope"], req["resource"])
            and role_allows(a["role"], req["action"], req["plane"])]


def too_wide(assignments):
    return [a["id"] for a in assignments
            if a["role"] in ("Owner", "Contributor") and "/resourceGroups/" not in a["scope"]]


if __name__ == "__main__":
    for r in REQUESTS:
        by = allowed_by(r)
        print(f"{r['id']} {'허용' if by else '거부'}  {r['text']}" + (f"  <- {', '.join(by)}" if by else ""))
    print("\n구독 전체에 걸린 큰 권한:", ", ".join(too_wide(ASSIGNMENTS)))
