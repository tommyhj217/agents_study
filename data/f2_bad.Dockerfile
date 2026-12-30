FROM python:latest
COPY . /code
WORKDIR /code
ENV APP_API_KEY=real-key-1234
RUN pip install -r requirements.txt
CMD fastapi run app/main.py
