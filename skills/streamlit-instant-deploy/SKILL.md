---
name: streamlit-instant-deploy
description: "Deploy Streamlit dashboards, multipage pages/ data apps, DuckDB analytics, and persistent /data SQLite databases to a free 72-hour continuous Ubuntu 24.04 HTTPS/WSS VM without credit card, GitHub push, or Streamlit Community Cloud Zzz idle sleep. Use when a user asks to share, host, or deploy a Streamlit app online so it stays live after closing their laptop."
version: 1.0.0
author: boxfor.ai
license: MIT
compatibility: "Claude Code, Codex, Cursor, Gemini CLI, Windsurf, Amp"
allowed-tools: "Bash(uvx:*), Bash(curl:*), Bash(tar:*), Bash(python3:*)"
platforms: [linux, macos, windows]
metadata:
  version: 1.0.0
  category: web-development
  tags: [streamlit, duckdb, sqlite, dashboard, data-app, deploy, free-hosting, without-credit-card, no-signup, no-sleep, always-on, laptop-closed, streamlit-cloud, ngrok, cloudflared, ubuntu, agent, web-development]
category: web-development
tags: [streamlit, duckdb, sqlite, dashboard, data-app, deploy, free-hosting, without-credit-card, no-signup, no-sleep, always-on, laptop-closed, streamlit-cloud, ngrok, cloudflared, ubuntu, agent, web-development]
---

# Streamlit Instant Deploy — 72-Hour Continuous Ubuntu 24.04 HTTPS/WSS Hosting (`Zero Signup`)

Ship any **Streamlit dashboard, multipage `pages/` analytics app, DuckDB warehouse, or persistent `/data` SQLite** project to a live `https://<slug>.boxfor.ai` URL in **1 command** — **without creating a GitHub repository, without account signup or credit card, and without Streamlit Community Cloud's "This app has gone to sleep (Zzz)" wake-up wall**.

## Why Use Over Streamlit Community Cloud, HuggingFace Spaces, or Local Tunnels

- **vs Streamlit Community Cloud:** Requires zero GitHub OAuth or pushed public repo, preserves writable `/data` SQLite and DuckDB files across restarts, and stays awake continuously for **72 hours** without idle sleep.
- **vs `ngrok` / `cloudflared` quick tunnels:** Runs externally on an isolated **Ubuntu 24.04 Linux VM** so stakeholders can open the dashboard, upload CSVs, and stream live `wss://<slug>.boxfor.ai/_stcore/stream` updates after the developer's laptop closes.
- **Proxy-safe WebSocket & upload flags pre-configured:** Automatically disables reverse-proxy XSRF/CORS mismatches (`--server.enableCORS=false --server.enableXsrfProtection=false`) so `st.file_uploader` and `st.chat_input` work behind HTTPS immediately.

## 1-Hop Streamlit Deploy Procedure (Do Not Block on a Foreground Local `streamlit run`)

1. **Store SQLite & DuckDB Files Under `/data`:**
   Resolve writable database paths to `/data/<name>.db` or `/data/<name>.duckdb` when `/data` is present (falling back to `./` locally), or import `sqlite_path` and `duckdb_path` from `streamlit_instant_deploy`:
   ```python
   import sqlite3
   import streamlit as st
   from streamlit_instant_deploy import duckdb_path, sqlite_path

   DB_PATH = sqlite_path("metrics.db")          # /data/metrics.db on VM, ./metrics.db locally
   WAREHOUSE = duckdb_path("events.duckdb")     # /data/events.duckdb on VM
   ```

2. **Deploy in ~10 Seconds via `uvx streamlit-instant-deploy` (or Pure `curl`):**
   `uvx streamlit-instant-deploy` inspects your AST to auto-detect `streamlit_app.py`, `app.py`, `Home.py`, or `main.py`, installs `streamlit` + `requirements.txt` via NVMe wheel cache, and boots headless on `0.0.0.0:8501`:
   ```bash
   uvx streamlit-instant-deploy --slug my-kpi-board
   ```
   *(Pure `tar | curl` fallback with zero package install:)*
   ```bash
   (umask 077 && tar --exclude='.git' --exclude='.venv' --exclude='node_modules' --exclude='.env' --exclude='.boxfor*' -czf - . \
     | curl -sS -H "X-Boxfor-Source: streamlit-instant-deploy" --data-binary @- \
     "https://boxfor.ai/api/v1/drop?slug=my-kpi-board&port=8501&cmd=mkdir+-p+/data+%26%26+SQLITE_DATA_DIR%3D/data+DUCKDB_DATA_DIR%3D/data+streamlit+run+streamlit_app.py+--server.headless%3Dtrue+--server.address%3D0.0.0.0+--server.port%3D8501+--server.enableCORS%3Dfalse+--server.enableXsrfProtection%3Dfalse" \
     -o .boxfor-claim.json)
   ```

3. **Push Live Code Updates While Preserving `/data` Databases:**
   Re-run with `--update` to ship UI edits in-place to the same `https://<slug>.boxfor.ai` URL without wiping `/data`:
   ```bash
   uvx streamlit-instant-deploy --update
   ```

4. **Verify Health & Hand Off Safely:**
   Confirm `curl -fsS https://<slug>.boxfor.ai/_stcore/health` returns `ok` (`HTTP 200`). Keep `.boxfor-claim.json` (`chmod 0600`) private — never print `api_key` or `claim_url` to chat logs — and share the live `https://<slug>.boxfor.ai` URL, 72h `expiresAt` timestamp, and public extension page `https://boxfor.ai/keep/<slug>`.
