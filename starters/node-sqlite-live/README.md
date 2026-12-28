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

# Node.js 22 `node:sqlite` + WebSockets Live Starter (`AGENTS.md` + `CLAUDE.md`)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Node.js >= 22.5](https://img.shields.io/badge/Node.js-22%2B%20node%3Asqlite-339933.svg)](server.mjs)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-0-brightgreen.svg)](package.json)

A **zero-dependency Node.js 22** starter using native `node:sqlite` (`DatabaseSync` in `WAL` mode) + real-time **RFC 6455 WebSockets (`wss://`)**, pre-wired with [`AGENTS.md`](AGENTS.md) and [`CLAUDE.md`](CLAUDE.md) so **Claude Code, OpenAI Codex, Gemini CLI, Grok Build, Cursor, and humans** can deploy a stateful real-time backend to `https://<slug>.boxfor.ai` in **<1 second**—with **zero signup, zero API key, zero `npm install` bloat, and 72 hours of laptop-off persistence**.

---

## 1-Command Deploy (Zero Account Required)

### From Any Terminal or Coding Agent
```bash
git clone https://github.com/boxforai/node-sqlite-live.git
cd node-sqlite-live
npm test
npm run deploy:live      # or: make deploy
```

### Or Deploy Directly from GitHub in One `curl` Call
```bash
curl -sS -X POST https://boxfor.ai/gh/boxforai/node-sqlite-live
```

### Update Your Live App Without Losing `/data/app.sqlite3`
```bash
npm run deploy:update    # or: make update
```

---

## What's Included

| File | Purpose |
| :--- | :--- |
| [`server.mjs`](server.mjs) | Pure Node 22 server: auto `/data/app.sqlite3` NVMe detection (`./data/app.sqlite3` locally), `PRAGMA journal_mode = WAL`, REST endpoints (`/health`, `/api/messages`), real-time WebSocket upgrade (`/ws`), and live browser UI (`/`). |
| [`AGENTS.md`](AGENTS.md) | Universal instructions read automatically by **Codex, Gemini CLI, Grok Build, Cursor, Windsurf, Aider, and OpenCode** (`0.0.0.0` binding, `0600` `.boxfor-claim.json` secret hygiene, in-place updates). |
| [`CLAUDE.md`](CLAUDE.md) | Project guide read automatically by **Claude Code** (including optional 26-tool `boxfor` MCP setup). |
| [`package.json`](package.json) & [`Makefile`](Makefile) | `npm run deploy:live` / `make deploy` and `npm run deploy:update` / `make update` with zero external runtime packages. |
| [`test.mjs`](test.mjs) | Built-in `node:test` suite verifying SQLite WAL journal mode and REST message persistence. |

---

## Prompt Any AI Coding Agent

Copy-paste into **Claude Code**, **Codex**, **Gemini CLI**, or **Grok**:

> *"Clone `https://github.com/boxforai/node-sqlite-live`, turn it into a real-time multiplayer planning board with WebSocket sync and SQLite WAL persistence in `/data`, run `npm test`, and deploy it live with `npm run deploy:live`."*

---

## Related Starters & Benchmarks

- **Python 3.12 `FastAPI` + `/data` SQLite WAL Starter:** [`boxforai/fastapi-sqlite-live`](https://github.com/boxforai/fastapi-sqlite-live)
- **Autonomous 72-Hour Agent Hosting Benchmark (11 Platforms Probed Live):** [`boxforai/agent-hosting-benchmark`](https://github.com/boxforai/agent-hosting-benchmark)
- **Open-Source `boxfor` CLI & 26-Tool MCP Server:** [`boxforai/boxfor`](https://github.com/boxforai/boxfor)

## License

MIT — see [`LICENSE`](LICENSE).
