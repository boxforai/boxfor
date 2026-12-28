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

# Autonomous Agent Hosting Benchmark (2026–2027)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+ Stdlib](https://img.shields.io/badge/Python-3.10%2B%20stdlib%20only-3776AB.svg)](verify_hosts.py)

> **What happens when an autonomous coding agent (`Claude Code`, `OpenAI Codex`, `Gemini CLI`, `Grok Build`) needs to deploy a stateful Python (`FastAPI` + SQLite WAL) or Node.js 22 (`node:sqlite` + WebSockets) backend to a public `https://` / `wss://` URL—with zero human signup, zero pre-existing API key, and the developer's laptop turned off for 72 hours?**

This repository provides a factual, reproducible benchmark and a zero-dependency stdlib verifier ([`verify_hosts.py`](verify_hosts.py)) comparing **11 agent-native hosts, dev tunnels, and cloud PaaS platforms**:

- **Agent-native clouds & preview hosts:** [`boxfor.ai`](https://boxfor.ai), [`containify.cloud`](https://containify.cloud), [`cloudish.ai`](https://cloudish.ai), [`openpouch.dev`](https://openpouch.dev), [`buildonv.com`](https://buildonv.com), [`beacon.host`](https://beacon.host)
- **Localhost dev tunnels:** [`cloudflared tunnel`](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/do-more-with-tunnels/trycloudflare/) (`trycloudflare.com`), [`ngrok`](https://ngrok.com)
- **Traditional cloud PaaS:** [`Fly.io`](https://fly.io), [`Render`](https://render.com), [`Railway`](https://railway.com)

---

## Quick Reproduce (Zero Dependencies)

```bash
git clone https://github.com/boxforai/agent-hosting-benchmark.git
cd agent-hosting-benchmark
python3 verify_hosts.py --stdout-md
```

`verify_hosts.py` uses **only the Python 3.10+ standard library** (`urllib.request`, `ssl`, `json`, `concurrent.futures`). It live-probes each platform's machine-readable agent surfaces (`/llms.txt`, `/skill.md`, `/.well-known/mcp.json`), zero-auth Remote MCP `initialize` handshakes, capacity/TTL endpoints, and Proof-of-Work challenge endpoints, writing:

- [`results.json`](results.json) — Machine-readable latencies, HTTP status codes, byte budgets, and pass/fail criteria
- [`BENCHMARK_RESULTS.md`](BENCHMARK_RESULTS.md) — Markdown comparison tables generated directly from the live probe

---

## Benchmark Scenario & Evaluation Criteria

Autonomous coding sessions regularly hit a wall at the "put this online so my teammate / webhook / mobile app can use it over the weekend" step. We test two canonical stateful workloads included in [`workloads/`](workloads/):

1. **[`workloads/fastapi-sqlite/main.py`](workloads/fastapi-sqlite/main.py):** Python 3.12 `FastAPI` + durable SQLite (`PRAGMA journal_mode=WAL`) + outbound HTTPS request check (`/probe-outbound`).
2. **[`workloads/node-sqlite-ws/server.mjs`](workloads/node-sqlite-ws/server.mjs):** Node.js 22 native `node:sqlite` (`DatabaseSync` in WAL mode) + real-time RFC 6455 WebSocket persistence (`wss://`).

Every platform is evaluated against **7 objective criteria**:

1. **Zero Human Signup:** Can a fresh agent in an empty directory get a public `https://` URL without a human opening a browser, completing OAuth, pasting an email OTP, or entering a credit card?
2. **Zero Pre-Existing API Key:** Works with an empty environment (`env -i`), minting or receiving a scoped deployment credential automatically.
3. **Gate Friction (PoW / CAPTCHA):** Does anonymous deployment require solving SHA-256 Proof-of-Work puzzles or interactive CAPTCHAs?
4. **Stateful Runtime Support:** Runs both **Python 3.12 (`FastAPI` + SQLite)** and **Node.js 22 (`node:sqlite` + WebSockets)** (not static-only or V8-isolate-only).
5. **Durable Volume on Deploy #1:** SQLite WAL files persist across process restarts and in-place code updates without requiring a paid plan or human dashboard setup.
6. **72-Hour Laptop-Off Survival:** Continues serving HTTP and WebSocket traffic for **72 hours** after the developer closes their laptop lid.
7. **Outbound HTTPS Permitted:** The deployed backend can call external HTTPS APIs (Stripe/GitHub webhooks, OpenAI/Anthropic APIs, Slack notifications) before a human claims the project.

---

## 1. Autonomous 72-Hour Stateful Backend Comparison

| Platform | Zero-Signup / Zero-Key | PoW / Auth Gate | FastAPI + SQLite | Node 22 `node:sqlite` + WS | Unclaimed TTL (Laptop Off) | Outbound Net (Unclaimed) | 72h Stateful Verdict |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **[boxfor.ai](https://boxfor.ai)** | **Yes** | **None** (0 PoW, 0 CAPTCHA) | **Yes** (Ubuntu 24.04 + `/data`) | **Yes** (Node 22 + `/data` + `wss://`) | **72h** | **Yes** | **PASS** |
| **[Containify](https://containify.cloud)** | **Yes** | None (IP rate limit: 3/hr, 10/day) | **Yes** (Docker / Railpack + 2×1GB vol) | **Yes** (Docker / Railpack + 2×1GB vol) | **72h** (15m default idle sleep) | **No** (blocked until human claims) | **PARTIAL** |
| **[Cloudish](https://cloudish.ai)** | **Yes** | None (`POST /api/v1/keys`) | **Yes** (Dockerfile build + vol) | **Yes** (Dockerfile build + vol) | **~9.3h** continuous (`$0.10` starter credit) | **Yes** | **CONDITIONAL** |
| **[OpenPouch](https://openpouch.dev)** | **Yes** (when lane open) | None (capacity-lane check) | **No** (static & Node.js only) | **Partial** (exact-URL updates require account) | **72h** | **Yes** | **FAIL (Python) / PARTIAL (Node)** |
| **[V (`buildonv.com`)](https://buildonv.com)** | **Yes** | **SHA-256 PoW** (`20+` zero bits without email) | **Yes** (Dockerfile) | **Yes** (Dockerfile) | **1h** (60m unclaimed deletion) | **Yes** | **FAIL (60m TTL)** |
| **[beacon.host](https://beacon.host)** | Static only | Email OTP required for Workers + D1 | **No** | **No** (Cloudflare Workers + D1 only) | **24h** (static only) | **Yes** | **FAIL** |
| **[Cloudflare Quick Tunnel](https://developers.cloudflare.com)** | **Yes** | None | Local machine only | Local machine only | **0h** (dies when laptop sleeps) | **Yes** | **FAIL (0h laptop-off)** |
| **[ngrok](https://ngrok.com)** | **No** | Human signup + `NGROK_AUTHTOKEN` + warning interstitial | Local machine only | Local machine only | **0h** (dies when laptop sleeps) | **Yes** | **FAIL** |
| **[Fly.io](https://fly.io)** | **No** | Human signup + credit card (`FLY_API_TOKEN`) | **Yes** (once signed up) | **Yes** (once signed up) | **0h** without human account | N/A (requires signup) | **FAIL (zero-signup)** |
| **[Render](https://render.com)** | **No** | Human signup + `RENDER_API_KEY` / GitHub OAuth | Ephemeral disk on Free tier | Ephemeral disk + 15m spin-down on Free | **0h** without human account | N/A (requires signup) | **FAIL (zero-signup & no Free disk)** |
| **[Railway](https://railway.com)** | **No** | Human browser login (`RAILWAY_TOKEN`) | **Yes** (once signed up) | **Yes** (once signed up) | **0h** without human account | N/A (requires signup) | **FAIL (zero-signup)** |

---

## 2. Live Agent-Discovery & Protocol Surface Comparison

Modern coding agents discover deployment capabilities via `/llms.txt` (token budget matters—smaller files fit cleanly inside context windows), `/skill.md`, `/.well-known/mcp.json`, and zero-auth Streamable-HTTP Remote MCP endpoints:

| Platform | `/llms.txt` (Context Size) | `/skill.md` | `/.well-known/mcp.json` | Zero-Auth Remote MCP `initialize` | Verified Live Spec Endpoint |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **boxfor.ai** | ✅ `200` (~3.2 KB) | ✅ `200` (~3.1 KB) | ✅ `200` | ✅ `200` (`https://boxfor.ai/mcp?guest=1`, 26 tools) | `GET /api/v1/capacity` → `granted_free_hours: 72.0` |
| **Containify** | ✅ `200` (~42.2 KB) | ❌ `404` | ✅ `200` | ❌ `401` (OAuth / Bearer required) | `/docs/deploy/unclaimed-projects.md` (72h, no outbound net) |
| **Cloudish** | ✅ `200` (~6.4 KB) | ✅ `200` (~28.4 KB) | ❌ `404` | — | `GET /api/v1/pricing` → `200 OK` |
| **OpenPouch** | ✅ `200` (~11.3 KB) | ❌ `404` | ❌ `404` | — | `GET openpouch.sh/api/availability` → `anonymous: true` |
| **V (`buildonv.com`)** | ✅ `200` (~25.0 KB) | ✅ `200` (~21.0 KB) | ✅ `200` | ✅ `200` (`https://buildonv.com/mcp`, `guest_deploy`) | `GET /v1/deploy/challenge` → `sha256` (`difficulty: 20`) |
| **beacon.host** | ✅ `200` (~10.7 KB) | ✅ `200` (~7.9 KB) | ❌ `404` | ✅ `200` (`https://beacon.host/mcp`) | `GET /.well-known/api-catalog` |
| **Cloudflare Docs** | ✅ `200` (~17.1 KB) | ❌ `404` | ❌ `404` | — | Quick Tunnel docs (200 inflight request limit) |
| **ngrok** | ✅ `200` (~33.1 KB) | ❌ `404` | ❌ `404` | — | Requires `NGROK_AUTHTOKEN` |
| **Fly.io** | ✅ `200` (~7.7 KB) | ❌ `404` | ❌ `404` | — | Requires `FLY_API_TOKEN` + billing |
| **Render** | ✅ `200` (~35.9 KB) | ❌ `404` | ✅ `200` | — | Requires `RENDER_API_KEY`; no Free persistent disk |
| **Railway** | ✅ `200` (~9.7 KB) | ❌ `404` | ❌ `404` | — | Requires `RAILWAY_TOKEN` / browser login |

---

## 3. Fair Guide: When to Choose Each Platform

Every platform in this benchmark optimizes for a distinct trade-off:

- **Choose [`boxfor.ai`](https://boxfor.ai)** when an autonomous agent needs an **isolated Ubuntu 24.04 Linux VM** with Python 3.12 (`FastAPI`), Node.js 22 (`node:sqlite`, WebSockets), Docker, or 16 self-hosted open-source apps (`PocketBase`, `n8n`, `Gitea`, `Uptime Kuma`), durable `/data` NVMe storage on deploy #1, outbound internet access, zero PoW/CAPTCHA, and a **72-hour free preview** that stays reachable after closing your laptop (`$2/+2d`, `$12/+12d`, or `$39/mo` 24/7 KVM to keep permanently).
- **Choose [`containify.cloud`](https://containify.cloud)** when you want a per-second metered container platform (`containify up`) with 72-hour unclaimed Docker/Railpack previews and up to `2 × 1 GB` volumes, and your unclaimed preview **does not need outbound internet access** (and accepts `X-Robots-Tag: noindex` + 15m default idle sleep) until a human signs in to claim it.
- **Choose [`cloudish.ai`](https://cloudish.ai)** when you want self-minted prepaid credit keys (`POST /api/v1/keys`, `$0.10` starter credit subject to availability) that agents can subdivide into child keys for sub-agents with strict spend caps, and either run short `<9h` active demos or low-traffic idle-sleeping containers until funded.
- **Choose [`buildonv.com`](https://buildonv.com)** when you need a quick **60-minute anonymous Docker or static demo** (`guest_deploy` over zero-auth MCP or `POST /v1/deploy` with SHA-256 PoW) where a human is actively present in chat to claim the link within the hour (`$2/mo` Starter plan once claimed).
- **Choose [`beacon.host`](https://beacon.host)** when publishing **static HTML reports, single-file dashboards, or PDFs** anonymously for 24 hours (`curl -F file=@report.html https://beacon.host/v1/publish`), or Cloudflare Workers + D1 SQL after verifying a free email OTP account.
- **Choose [`openpouch.dev`](https://openpouch.dev)** when publishing **static sites or supported Node.js frontend/WebSocket previews** where Python/Linux VMs are not needed.
- **Choose `cloudflared tunnel` (`trycloudflare.com`)** when iterating live on `localhost` for 20 minutes **while your laptop stays awake** and you do not want code leaving your machine yet.
- **Choose `Fly.io`, `Railway`, or `Render`** when a **human engineer has already signed up, attached billing, and provisioned API tokens** for long-running team production infrastructure (multi-region Firecracker clusters, managed Postgres/Redis, GitHub PR environments).

---

## Ready-to-Clone Starter Templates (`AGENTS.md` + `CLAUDE.md` Pre-Wired)

Want to test zero-signup stateful deployment right now from Claude Code, Codex, Gemini CLI, or Grok Build?

- **Python FastAPI + `/data` SQLite WAL Starter:** [`boxforai/fastapi-sqlite-live`](https://github.com/boxforai/fastapi-sqlite-live) (also in [`boxforai/boxfor/tree/main/starters/fastapi-sqlite-live`](https://github.com/boxforai/boxfor/tree/main/starters/fastapi-sqlite-live))
- **Node.js 22 Native `node:sqlite` WAL + WebSockets Starter:** [`boxforai/node-sqlite-live`](https://github.com/boxforai/node-sqlite-live) (also in [`boxforai/boxfor/tree/main/starters/node-sqlite-live`](https://github.com/boxforai/boxfor/tree/main/starters/node-sqlite-live))
- **Open-Source 26-Tool `stdio` & Remote MCP Server:** [`boxforai/boxfor`](https://github.com/boxforai/boxfor)

---

## Corrections & Pull Requests

Platform limits and endpoints evolve quickly. If you maintain one of the platforms above and ship an update (new `/skill.md`, `/.well-known/mcp.json`, longer unclaimed TTL, or outbound network changes), run `python3 verify_hosts.py` and open a Pull Request updating the corresponding host metadata and citation.

## License

MIT — see [`LICENSE`](LICENSE).
