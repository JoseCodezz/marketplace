FROM python:3.12-slim

WORKDIR /app
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ .

ENV DATABASE_PATH=/data/marketplace.db
EXPOSE 5001
CMD ["python", "main.py"]
