FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir fastapi==0.116.1 starlette==0.47.2 uvicorn==0.34.0 httpx==0.28.1 pydantic==2.10.3 asyncssh==2.25.0
COPY app.py server.py ./
ENV PYTHONUNBUFFERED=1
EXPOSE 2222 2223
USER nobody
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "2222"]
