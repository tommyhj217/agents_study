"""Docker 과정 실습: Dockerfile 을 읽고 지킬 것 일곱 가지를 검사하는 작은 점검기를 만듭니다.
좋은 예(practice/f2_app/Dockerfile)와 나쁜 예(data/f2_bad.Dockerfile)를 견줍니다. Docker 가 없어도 돌아갑니다. 표준 라이브러리만 (시작 코드).
실행: python practice/f2_docker_check.py
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
GOOD = ROOT / "practice" / "f2_app"
BAD_FILE, BAD_IGNORE = ROOT / "data" / "f2_bad.Dockerfile", ROOT / "data" / "f2_bad.dockerignore"
SECRET_WORDS = ("KEY", "TOKEN", "PASSWORD", "SECRET")
def review(dockerfile, ignore):
    return rules(parse(dockerfile.read_text(encoding="utf-8")), ignore.read_text(encoding="utf-8"))


def parse(text):
    """TODO 1: Dockerfile 글을 [(명령, 나머지), ...] 로. 예: ("FROM", "python:3.13-slim")
    - 빈 줄과 # 으로 시작하는 줄은 건너뜀
    - 줄 끝이 \\ 이면 다음 줄과 이어 붙임 (한 명령이 여러 줄)
    - 명령은 대문자로. 첫 낱말이 명령, 나머지는 앞뒤 공백을 뗀 글"""
    raise NotImplementedError("TODO 1")


def rules(steps, ignore_text):
    """TODO 2: 일곱 가지를 검사해 [(이름, 통과여부, 이유), ...] 를 이 순서대로 돌려주기.
    1 "기본 이미지 판 고정": FROM 의 이미지에 ':' 가 있고 ':latest' 가 아님
    2 "캐시 순서": requirements 를 COPY 하고 pip install 하는 RUN 이, 코드 전체(COPY . 또는 COPY app)보다 먼저 나옴
    3 "작게 설치": pip install 이 있는 RUN 에 --no-cache-dir 가 있음
    4 "비밀을 이미지에 넣지 않기": ENV/ARG 중 이름에 SECRET_WORDS 낱말이 있고 '=' 뒤에 값이 있는 것이 없음
    5 "root 로 돌리지 않기": 마지막 USER 가 있고 root 나 0 이 아님
    6 "exec 모양 CMD": 마지막 CMD 가 '[' 로 시작
    이유: 통과면 "좋음", 아니면 아래 짧은 말 (그대로 쓰기)
      1 "판이 바뀌면 어제 된 빌드가 오늘 깨짐" 2 "코드만 고쳐도 설치를 처음부터 다시 함" 3 "pip 캐시가 이미지에 남아 커짐"
      4 "이미지를 받은 누구나 값을 꺼낼 수 있음" 5 "뚫리면 컨테이너 안에서 무엇이든 할 수 있음" 6 "꺼질 때 신호를 못 받아 강제로 죽음"
    그리고 7 ".dockerignore": ignore_text 의 줄에 .env 와 .git 이 모두 있음. 아니면 "비밀 파일이나 저장소 기록이 이미지로 들어감" """
    raise NotImplementedError("TODO 2")


def check():
    try:
        multi = parse("FROM python:3.13-slim\n# 주석\nRUN apt-get update && \\\n    apt-get install -y curl\n")
        good = review(GOOD / "Dockerfile", GOOD / ".dockerignore")
        bad = review(BAD_FILE, BAD_IGNORE)
    except NotImplementedError as e:
        print("아직:", e)
        return
    tests = [
        ("주석은 건너뛰고 여러 줄은 한 명령으로", multi == [("FROM", "python:3.13-slim"), ("RUN", "apt-get update && apt-get install -y curl")]),
        ("좋은 예는 일곱 가지 모두 통과", all(ok for _, ok, _ in good) and len(good) == 7),
        ("나쁜 예는 일곱 가지 모두 걸림", not any(ok for _, ok, _ in bad) and len(bad) == 7),
        ("나쁜 예에서 비밀을 찾아냄", bad[3] == ("비밀을 이미지에 넣지 않기", False, "이미지를 받은 누구나 값을 꺼낼 수 있음")),
    ]
    for name, ok in tests:
        print(f"{'통과' if ok else '다시 보기'}  {name}")
    print("\n더 생각하기: 나쁜 예에서 ENV 줄만 지우면 비밀이 사라질까요? 이미 만든 이미지와 저장소 기록은요?")


if __name__ == "__main__":
    check()
