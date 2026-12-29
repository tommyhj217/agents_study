"""A2 실습: 역할 할당으로 '되는지 안 되는지' 직접 계산하기 (시작 코드).
Azure RBAC 이 하는 판단(누가 + 역할 + 범위)을 표준 라이브러리로 만들어 봅니다.
실행: python practice/a2_rbac.py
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
    """TODO 1: resource 가 scope 자신이거나 그 아래에 있으면 True.
    주의: "/.../rg-spec-dev" 는 "/.../rg-spec-dev2" 를 포함하지 않습니다."""
    raise NotImplementedError("TODO 1")


def principals_of(user):
    """TODO 2: 사용자 자신 + 속한 그룹 + 그 그룹이 속한 그룹까지 모두 담은 set"""
    raise NotImplementedError("TODO 2")


def role_allows(role, action, plane):
    """TODO 3: plane 이 "data" 면 data_actions 만, "control" 이면 actions 에서 not_actions 를 뺀 것으로 판단.
    권한 이름의 * 는 fnmatch.fnmatchcase(action.lower(), pattern.lower()) 로 비교하면 됩니다."""
    raise NotImplementedError("TODO 3")


def allowed_by(req):
    """TODO 4: 이 요청을 허용하는 할당 id 목록 (없으면 빈 목록 = 거부)"""
    raise NotImplementedError("TODO 4")


def too_wide(assignments):
    """TODO 5: 구독 전체 범위에 걸린 Owner / Contributor 할당 id 목록"""
    raise NotImplementedError("TODO 5")


def check():
    dev = "/subscriptions/sub-demo/resourceGroups/rg-spec-dev"
    try:
        scope = (in_scope(dev, dev), in_scope(dev, dev + "/providers/x"), in_scope(dev, dev + "2"))
        who = principals_of("user-choi")
        role = (role_allows("Contributor", "Microsoft.Authorization/roleAssignments/write", "control"),
                role_allows("Reader", "Microsoft.CognitiveServices/accounts/read", "control"))
        got = {r["id"]: allowed_by(r) for r in REQUESTS}
        wide = too_wide(ASSIGNMENTS)
    except NotImplementedError as e:
        print("아직:", e)
        return
    tests = [
        ("범위: 자신과 아래만, rg-spec-dev2 는 제외", scope == (True, True, False)),
        ("최는 그룹 두 개를 거쳐 셋으로 보임", who == {"user-choi", "grp-spec-dev", "grp-ai-all"}),
        ("빼기 목록(not_actions) 적용", role == (False, True)),
        ("q01 최는 그룹 덕분에 개발 모델 호출 가능", got["q01"] == ["ra2"]),
        ("q04 Contributor 는 역할을 나눠 줄 수 없음", got["q04"] == []),
        ("q05 Owner 라도 데이터 권한이 없으면 거부", got["q05"] == []),
        ("q09 그룹 안의 그룹까지 따라가기", got["q09"] == ["ra1"]),
        ("q12 이름이 비슷한 그룹은 다른 그룹", got["q12"] == []),
        ("허용 7건, 거부 5건", sum(bool(v) for v in got.values()) == 7),
        ("너무 넓은 할당은 ra7", wide == ["ra7"]),
    ]
    for name, ok in tests:
        print(f"{'통과' if ok else '다시 보기'}  {name}")
    print("\n더 생각하기: q05 의 이(Owner)가 모델을 토큰으로 부르려면 어떤 역할을 어느 범위에 더해야 할까요?")


if __name__ == "__main__":
    check()
