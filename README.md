# Graft Hacks — Gate 0 Cloud-Native Spike (Migration Assurance Lab)

100% `$0` cloud-native architecture for **Graft Hacks (Geek Room × Graftcode, Jan 15–31, 2027)**, co-designed and audited across **Gemini**, **DeepSeek (`deepseek-v4.1-flash-max`)**, and **ChatGPT (CTO Review)**.

## Locked $0 Split Architecture
- **Backend (Railway Free Docker):** Runs official `graftcode/python:latest` (`gg` v1.5.6 single-port mode: `--port 7860 --httpServer=0 --mcp=1`) hosting `receiver/contract_guard.py` (WebSocket + native `/mcp` + `/mcpmodel` + Vision + `GET /status`).
- **Frontend Showcase (Hugging Face Static Space — $0 Free):** [`Waleed01992/graftcode-gate0`](https://huggingface.co/spaces/Waleed01992/graftcode-gate0) — interactive browser tester for `/status`, native `/mcp` discovery, and monolith-vs-microservice fixture replay (zero secrets baked into frontend bundle).
- **Winning Strategy (`B + A`):** **Polyglot Replay & Chaos Lab** (primary judge-facing product) + **MCP Contract Sentinel** (CI breaking-change & HTTP-422 guard), ready to snap onto any vertical problem statement released on **Jan 15, 2027**.

## Gate 0 Acceptance Checklist (Before Jan 15)
1. **Gate 1 (Clean-room CI):** Move `ci/gate0-ci.yml` to `.github/workflows/gate0-ci.yml` in GitHub UI; verify Docker build + `/status` + `/mcp` + generated `@graft/...` install from `https://grft.dev/`.
2. **Gate 2 (Browser CORS & Explicit Auth):** Verify `https://waleed01992-graftcode-gate0.hf.space` → Railway `https://` / `wss://` CORS preflight (`MCP-Protocol-Version`, `Mcp-Session-Id`) and Receiver-side `GRAFT_INVOCATION_TOKEN` validation (separate from `GC_PROJECT_KEY`; passed via method parameter, never hardcoded in frontend).
3. **Gate 3 (Monolith ↔ Microservice Parity):** Replay `fixtures/gate0_fixtures.json` in both execution modes and verify identical DTO + error contracts plus cold-start recovery.

## Pinned Reference Release
- **Graftcode Gateway `v1.5.6`** (`grft-dev/graftcode-gateway`, released 2026-12-21)
- Linux amd64 `.deb` SHA256: `275d68aac1c31af1ed6e6698cb617d9390b41a4cfda7c85bbb4e63c866c340df`
