
FROM python:3.10-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY edgecore/ ./edgecore/

EXPOSE 8080 8001 8002 8003

CMD ["python", "-m", "edgecore.main"]
