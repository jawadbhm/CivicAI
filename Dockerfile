FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m civic
COPY civicai ./civicai
USER civic
ENV CIVICAI_DB=/tmp/civicai.sqlite3
EXPOSE 8000
CMD ["uvicorn","civicai.main:app","--host","0.0.0.0","--port","8000","--no-access-log"]
