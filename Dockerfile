# Official Graftcode Gateway Python 3.12 image (grft-dev/graftcode-docker-images)
# Gateway v1.5.6 single-port mode: --port 7860 serves WebSocket + /mcp + /mcpmodel + Vision + GET /status
FROM graftcode/python:latest

WORKDIR /app

# Copy plain-DTO Python Receiver and explicit MCP CORS config
COPY receiver/ /app/receiver/
COPY cors.config /app/cors.config

# Hugging Face Docker Spaces exposes port 7860 by default
ENV PORT=7860
ENV GRAFT_EXEC_MODE=microservice
ENV PYTHONPATH=/app/receiver

EXPOSE 7860

# Run Graftcode Gateway on single port 7860 (disables separate :81 httpServer so WS + /mcp + Vision share 7860)
CMD ["gg", "/app/receiver/contract_guard.py", "--port", "7860", "--httpServer=0", "--mcp=1", "--mcpBaseClass", "contract_guard.ContractGuardService", "--corsConfig", "/app/cors.config", "--verbosity", "info"]
