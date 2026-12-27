# Live-Probed Benchmark Results (`verify_hosts.py`)

- **Generated (UTC):** `2026-12-27T17:03:38Z`
- **Target Workload:** Autonomous coding agent (`Claude Code`, `Codex`, `Gemini CLI`, `Grok Build`) deploying a stateful **Python 3.12 (`FastAPI` + SQLite WAL)** or **Node.js 22 (`node:sqlite` + WebSockets)** backend with **zero human signup, zero pre-existing API key, outbound HTTPS enabled, and laptop turned off for 72 hours**.
- **Reproduce locally:** `python3 verify_hosts.py` (Python 3.10+ stdlib, zero dependencies)

## 1. End-to-End Autonomous 72-Hour Stateful Backend Matrix

| Platform | Zero-Signup / Zero-Key | PoW / Auth Gate | FastAPI + SQLite | Node 22 `node:sqlite` + WS | Unclaimed TTL (Laptop Off) | Outbound Net (Unclaimed) | 72h Stateful Verdict |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **boxfor.ai** | Yes | None (0 PoW, 0 CAPTCHA) | Yes | Yes | 72h | Yes | **PASS** |
| **Containify (containify.cloud)** | Yes | None (IP rate limit: 3/hr, 10/day) | Yes | Yes | 72h | No | PARTIAL |
| **Cloudish (cloudish.ai)** | Yes | None (self-minted API key via POST /api/v1/keys) | Yes | Yes | 9.3h | Yes | CONDITIONAL |
| **OpenPouch (openpouch.dev)** | Yes | None (capacity-lane gated via openpouch.sh/api/availability) | No | Partial (Node.js + WebSockets supported; exact-address revisions require owning account) | 72h | Yes | FAIL for Python/FastAPI; PARTIAL for Node.js |
| **V (buildonv.com)** | Yes | SHA-256 Proof-of-Work (20+ zero bits, +2 bits/deploy/hr) when no email supplied | Yes | Yes | 1h | Yes | FAIL |
| **beacon.host** | Static only (Workers/D1 require email OTP) | None for 24h static; Email OTP required for Workers + D1 SQL | No | No | 24h | Yes | FAIL |
| **Cloudflare Quick Tunnel (trycloudflare.com)** | Yes | None | Local machine only | Local machine only | 0h | Yes | FAIL |
| **ngrok Free Tunnel** | No | Human signup + NGROK_AUTHTOKEN + browser interstitial warning page | Local machine only | Local machine only | 0h | Yes | FAIL |
| **Fly.io** | No | Human signup + credit card / billing required for FLY_API_TOKEN | Yes | Yes | 0h | N/A (requires signup) | FAIL zero-signup constraint |
| **Render** | No | Human signup + OAuth / RENDER_API_KEY required | Ephemeral disk on Free tier (SQLite wiped on redeploy/restart) | Ephemeral disk on Free tier + 15m idle spin-down | 0h | N/A (requires signup) | FAIL zero-signup & SQLite persistence on Free |
| **Railway** | No | Human signup + browser login / RAILWAY_TOKEN required | Yes | Yes | 0h | N/A (requires signup) | FAIL zero-signup constraint |

## 2. Live Agent-Discovery & Protocol Endpoint Probes

| Platform | `/llms.txt` | `/skill.md` | `/.well-known/mcp.json` | Remote MCP `initialize` (Zero-Auth) | Live Capability / Gate Probe |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **boxfor.ai** | 200 (3157B, 107.2ms) | 200 (3134B, 82.4ms) | 200 (113.3ms) | 200 Zero-Auth (`boxfor.ai AI Computer & Marketplace`, 114.2ms) | `granted_free_hours=72.0` (`abundant`) |
| **Containify (containify.cloud)** | 200 (42245B, 316.3ms) | — (HTTP 404) | 200 (222.2ms) | Auth Required (HTTP 401) | Documented spec |
| **Cloudish (cloudish.ai)** | 200 (6372B, 273.7ms) | 200 (28354B, 351.9ms) | — (HTTP 404) | — | `/api/v1/pricing` 200 OK |
| **OpenPouch (openpouch.dev)** | 200 (11265B, 141.2ms) | — (HTTP 404) | — (HTTP 404) | — | `anonymous=True`, `dynamic=full` |
| **V (buildonv.com)** | 200 (24962B, 452.9ms) | 200 (20983B, 446.6ms) | 200 (342.0ms) | 200 Zero-Auth (`v`, 348.1ms) | PoW `sha256` (`20` zero-bits) |
| **beacon.host** | 200 (10735B, 400.4ms) | 200 (7874B, 381.1ms) | — (HTTP 404) | 200 Zero-Auth (`beacon.host`, 272.8ms) | Documented spec |
| **Cloudflare Quick Tunnel (trycloudflare.com)** | 200 (17051B, 96.1ms) | — (HTTP 404) | — (HTTP 404) | — | Documented spec |
| **ngrok Free Tunnel** | 200 (33060B, 473.9ms) | — (HTTP 404) | — (HTTP 404) | — | Documented spec |
| **Fly.io** | 200 (7671B, 109.4ms) | — (HTTP 404) | — (HTTP 404) | — | Documented spec |
| **Render** | 200 (35940B, 387.0ms) | — (HTTP 404) | 200 (160.4ms) | — | Documented spec |
| **Railway** | 200 (9652B, 69.0ms) | — (HTTP 404) | — (HTTP 404) | — | Documented spec |

## 3. Platform-by-Platform Technical Notes

- **boxfor.ai** (Agent-Native Linux VM): PASS (72h free VM; no 15m idle sleep on initial deploy; auto-wakes if capacity-paused). 1 HTTP POST (/api/v1/drop) or npx boxfor deploy; pre-baked Ubuntu 24.04 with Python 3.12, FastAPI, Node 22 node:sqlite, ws, and /data NVMe persistence.
- **Containify (containify.cloud)** (Agent-Ready Container Cloud): PARTIAL (72h unclaimed container + up to 2x1GB volumes; sleeps after 15m idle by default; outbound internet blocked until human claims). containify up builds Docker/Railpack (0.5 vCPU, 512 MB unclaimed). Documented restriction: unclaimed apps cannot open outbound internet connections and serve X-Robots-Tag: noindex + banner CSS until claimed.
- **Cloudish (cloudish.ai)** (Agent-Native Metered Container Cloud): CONDITIONAL (~$0.10 starter credit subject to availability = ~9.3h continuous at $0.0107/hr shared tier, or >72h only if mostly idle-sleeping after 15m default; stops with HTTP 402 at $0). Requires Dockerfile in tar.gz context (server-side build billed against credit balance). Optional persistent volume per app is free while credits remain > 0.
- **OpenPouch (openpouch.dev)** (Agent Preview Host (Static & Node.js)): FAIL for Python/FastAPI; PARTIAL for Node.js (public previews for static sites & supported Node.js apps; updating an exact URL requires an owning account). Designed for public static & Node.js previews rather than arbitrary Python/FastAPI Linux servers or durable anonymous SQLite updates.
- **V (buildonv.com)** (Agent-Native Docker & Static Host): FAIL (deleted after 60 minutes unless human claims; opening claim link extends once to 24h). Supports Dockerfile tar.gz (POST /v1/deploy) and zero-auth MCP guest_deploy (<=2 MB), but unclaimed apps expire in 60 minutes.
- **beacon.host** (Agent Static Drop & Edge Workers): FAIL (anonymous drops are static-only and expire in 24h; Cloudflare Workers + D1 SQLite require email OTP account, no Python/Node 22 Linux runtime). Great for 1-call static HTML reports/dashboards (24h anonymous, permanent with email OTP) and JS/TS/Hono Cloudflare Workers with D1.
- **Cloudflare Quick Tunnel (trycloudflare.com)** (Localhost Dev Tunnel): FAIL (0h — process runs on local laptop; URL dies immediately on lid close, sleep, reboot, or Wi-Fi drop; 200 inflight request cap). cloudflared tunnel --url http://localhost:8000 exposes localhost with zero account, but provides no cloud compute when laptop turns off.
- **ngrok Free Tunnel** (Localhost Dev Tunnel): FAIL (0h — requires NGROK_AUTHTOKEN from human account AND dies immediately when laptop turns off). Free tier requires pre-configured authtoken and serves an HTML abuse-warning interstitial to human browser visitors.
- **Fly.io** (Traditional Cloud PaaS / MicroVMs): FAIL zero-signup constraint (cannot deploy without human account + payment method; runs 24/7 once human-authenticated). Excellent production Firecracker Machines + NVMe Fly Volumes once a human creates an account, attaches billing, and mints FLY_API_TOKEN.
- **Render** (Traditional Cloud PaaS): FAIL zero-signup & SQLite persistence on Free (requires human signup; Free Web Services spin down after 15m idle and forbid Persistent Disks without paid plan). Persistent Disks for SQLite require upgrading to a paid Starter+ instance with a human credit card on file.
- **Railway** (Traditional Cloud PaaS): FAIL zero-signup constraint (requires human browser signup for $5 Trial credit / RAILWAY_TOKEN; runs 24/7 while credits/plan active). Strong developer UX with Docker/Railpack + volumes once a human completes account verification and token setup.
