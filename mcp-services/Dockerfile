FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ARG MCP_MODULE=mcp_audit:app
ENV MCP_MODULE=${MCP_MODULE}
ENV PORT=8101
CMD ["sh", "-c", "uvicorn ${MCP_MODULE} --host 0.0.0.0 --port ${PORT}"]
