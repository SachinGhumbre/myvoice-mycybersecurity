FROM python:3.11-slim
WORKDIR /app
COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY mcp-services /app/mcp-services
COPY backend /app/backend
RUN useradd -m -u 10001 appuser && mkdir -p /app/backend/data && chown -R appuser:appuser /app/backend/data
USER appuser
WORKDIR /app/backend
ENV PORT=8080
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT}"]
