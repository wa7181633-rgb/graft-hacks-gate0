# Graft Hacks — Gate 0 Cloud-Native Spike

Cloud-native feasibility spike for **Graft Hacks (Geek Room × Graftcode, Jan 15–31, 2027)** verifying that **Graftcode Gateway** runs cleanly on a 100% free cloud stack (**GitHub Actions + Hugging Face Docker Spaces**) with zero local PC dependency.

## What This Spike Verifies
1. **Official Python Gateway Image:** Uses `graftcode/python:latest` (`grft-dev/graftcode-docker-images`, Python 3.12-slim with `gg` preinstalled).
2. **Single-Port HF Docker Space Routing (`7860`):** Launches `gg` with `--port 7860 --httpServer=0 --mcp=1`, serving WebSocket, `/mcp`, `/mcpmodel`, Vision UI, and `GET /status` over one port.
3. **Plain-DTO Contract Safety:** Keeps all Receiver methods strictly on primitives/strings to avoid `HTTP 422` package-generation failures.
4. **Explicit Invocation Auth:** Validates `GRAFT_INVOCATION_TOKEN` inside every business method (strictly separate from `GC_PROJECT_KEY`).
5. **Automated CI Receipt:** Move `ci/gate0-ci.yml` to `.github/workflows/gate0-ci.yml` in GitHub UI (one click) to run Docker build + `/status` + `/mcp` initialize smoke tests automatically on every push.

## Deploying to Hugging Face Docker Space (Zero-Competition Blue-Ocean Wedge)
Add this YAML frontmatter to `README.md` when pushing to a Hugging Face Docker Space (`sdk: docker`, `app_port: 7860`):

```yaml
---
title: Graftcode Gate 0 MCP Space
sdk: docker
app_port: 7860
---
```

Set `GRAFT_INVOCATION_TOKEN` as a Space Secret (never commit secrets).

## Pinned Reference Release
- **Graftcode Gateway `v1.5.6`** (`grft-dev/graftcode-gateway`, released 2026-12-21)
- Linux amd64 `.deb` SHA256: `275d68aac1c31af1ed6e6698cb617d9390b41a4cfda7c85bbb4e63c866c340df`
