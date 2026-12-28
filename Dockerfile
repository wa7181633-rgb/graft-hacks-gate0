# Official Graftcode Gateway Python 3.12 image (grft-dev/graftcode-docker-images)
# Railway-safe single-port mode: dynamically expands Railway's injected $PORT (fallback 8080)
# Serves WebSocket + /mcp + /mcpmodel + Vision + GET /status on one port
FROM graftcode/python:latest

WORKDIR /app

# Copy plain-DTO Python Receiver and explicit MCP CORS config
COPY receiver/ /app/receiver/
COPY cors.config /app/cors.config

# Do NOT hardcode ENV PORT so Railway's runtime $PORT injection always wins
ENV GRAFT_EXEC_MODE=microservice
ENV PYTHONPATH=/app/receiver

EXPOSE 8080

# Shell form required so ${PORT:-8080} expands at container runtime (prevents Railway 502 Bad Gateway)
CMD ["sh", "-c", "echo \"[BOOT] Starting Graftcode Gateway on PORT=${PORT:-8080}\" && exec gg /app/receiver/contract_guard.py --port ${PORT:-8080} --httpServer=0 --mcp=1 --mcpBaseClass contract_guard.ContractGuardService --corsConfig /app/cors.config --verbosity info"]
