<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://boxfor.ai/brand/logo-dark.svg">
    <img alt="boxfor.ai" src="https://boxfor.ai/brand/logo.svg" height="56">
  </picture>
</p>
<p align="center">
  <a href="https://boxfor.ai"><img alt="Deploy on boxfor.ai · 0 signup" src="https://boxfor.ai/brand/badge-deploy.svg"></a>
  <a href="https://boxfor.ai/pricing"><img alt="Hosted on boxfor.ai" src="https://boxfor.ai/brand/badge-hosted.svg"></a>
</p>

# FastAPI + SQLite WAL Live Starter (`AGENTS.md` + `CLAUDE.md`)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.12](https://img.shields.io/badge/Python-3.12%20FastAPI-009688.svg)](main.py)
[![SQLite WAL](https://img.shields.io/badge/SQLite-WAL%20%2Fdata-003B57.svg)](main.py)

A minimal, production-sane **Python 3.12 `FastAPI` + durable SQLite (`WAL` mode)** starter template pre-wired with [`AGENTS.md`](AGENTS.md) and [`CLAUDE.md`](CLAUDE.md) so **Claude Code, OpenAI Codex, Gemini CLI, Grok Build, Cursor, and humans** can deploy a stateful backend to a live `https://<slug>.boxfor.ai` URL in **<1 second**—with **zero signup, zero API key, zero CAPTCHA/PoW, and 72 hours of laptop-off persistence**.

---

## 1-Command Deploy (Zero Account Required)

### From Any Terminal or Coding Agent
```bash
git clone https://github.com/boxforai/fastapi-sqlite-live.git
cd fastapi-sqlite-live
make test
make deploy      # or: npm run deploy:live
```

### Or Deploy Directly from GitHub in One `curl` Call
```bash
curl -sS -X POST https://boxfor.ai/gh/boxforai/fastapi-sqlite-live
```

### Update Your Live App Without Losing `/data/app.sqlite3`
```bash
make update      # or: npm run deploy:update
```

---

## What's Included

| File | Purpose |
| :--- | :--- |
| [`main.py`](main.py) | FastAPI app with auto `/data/app.sqlite3` NVMe mount detection (local `./data/app.sqlite3` fallback), `PRAGMA journal_mode=WAL`, interactive web UI (`/`), Swagger (`/docs`), `/health`, and CRUD REST endpoints (`/api/items`). |
| [`AGENTS.md`](AGENTS.md) | Universal instructions read automatically by **Codex, Gemini CLI, Grok Build, Cursor, Windsurf, Aider, and OpenCode** (`0.0.0.0` binding, `0600` `.boxfor-claim.json` secret hygiene, in-place updates). |
| [`CLAUDE.md`](CLAUDE.md) | Project guide read automatically by **Claude Code** (including optional 26-tool `boxfor` MCP setup). |
| [`Makefile`](Makefile) & [`package.json`](package.json) | `make deploy` / `npm run deploy:live` (with pure `curl` + `tar` fallback when Node/npx is absent) and `make update` / `npm run deploy:update`. |
| [`test_app.py`](test_app.py) | Stdlib `unittest` verifying SQLite WAL journal mode and CRUD persistence. |

---

## Prompt Any AI Coding Agent

Copy-paste into **Claude Code**, **Codex**, **Gemini CLI**, or **Grok**:

> *"Clone `https://github.com/boxforai/fastapi-sqlite-live`, customize it into a webhook & customer feedback tracker backed by SQLite WAL in `/data`, run `make test`, and deploy it live using the instructions in `AGENTS.md` so I have a working HTTPS link."*

---

## Related Starters & Benchmarks

- **Node.js 22 Native `node:sqlite` + WebSockets Starter:** [`boxforai/node-sqlite-live`](https://github.com/boxforai/node-sqlite-live)
- **Autonomous 72-Hour Agent Hosting Benchmark (11 Platforms Probed Live):** [`boxforai/agent-hosting-benchmark`](https://github.com/boxforai/agent-hosting-benchmark)
- **Open-Source `boxfor` CLI & 26-Tool MCP Server:** [`boxforai/boxfor`](https://github.com/boxforai/boxfor)

## License

MIT — see [`LICENSE`](LICENSE).
