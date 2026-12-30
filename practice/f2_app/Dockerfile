# FastAPI 과정 2주: 가짜 사양 도우미 API 를 담는 이미지 (풀이로 쓰는 좋은 예)
# 만들기: docker build -t spec-api .     켜기: docker run --rm -p 8000:8000 -e APP_API_KEY=바꿀것 spec-api
FROM python:3.13-slim

WORKDIR /code

# 1) 잘 안 바뀌는 것 먼저: 라이브러리 목록만 복사해 설치 (코드만 고치면 이 층은 캐시를 다시 씀)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 2) 자주 바뀌는 코드는 나중에
COPY app ./app

# 3) root 가 아닌 사용자로 실행
RUN useradd --uid 10001 --no-create-home appuser
USER 10001

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')"]

# 4) exec 모양(대괄호)으로: 꺼질 때 신호를 바로 받아 깔끔하게 끝남
CMD ["fastapi", "run", "app/main.py", "--port", "8000"]
