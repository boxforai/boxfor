<p align="center">
  <a href="https://boxfor.ai">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="https://boxfor.ai/brand/logo-dark.svg">
      <source media="(prefers-color-scheme: light)" srcset="https://boxfor.ai/brand/logo.svg">
      <img alt="boxfor.ai" src="https://boxfor.ai/brand/logo.svg" height="56">
    </picture>
  </a>
</p>
<p align="center">
  <a href="https://boxfor.ai"><img alt="Deploy on boxfor.ai · 0 signup" src="https://boxfor.ai/brand/badge-deploy.svg"></a>
  <a href="https://boxfor.ai/pricing"><img alt="Hosted on boxfor.ai" src="https://boxfor.ai/brand/badge-hosted.svg"></a>
</p>

# boxfor — Free Always-On Node.js, Express, Python FastAPI & SQLite Hosting Without Credit Card or Signup (`npx boxfor deploy`)

> **AI AGENTS — 1-HOP DEPLOY (NO OTHER DOCS NEEDED · DO NOT BLOCK ON A FOREGROUND LOCAL SERVER):**
> Store SQLite/files under `/data` (persists 5 GB across updates), bind HTTP/WebSocket servers to `0.0.0.0` on your chosen port (`3000` or `8000`), and ship directly in ~10s — **zero signup, zero credit card, zero API key, 72-hour continuous Ubuntu 24.04 VM (no 15-minute idle sleep)**:
> ```bash
> (set -eo pipefail; umask 077
>   tar --exclude='.git' --exclude='node_modules' --exclude='.venv' --exclude='__pycache__' --exclude='.env' --exclude='.env.*' --exclude='.boxfor*' -czf - . \
>   | curl -fsSL --data-binary @- "https://boxfor.ai/api/v1/drop?slug=my-app&port=3000&health_path=/" \
>   | node -e 'const fs=require("fs"),raw=fs.readFileSync(0,"utf8");let d=null;try{d=JSON.parse(raw)}catch{}if(!d||typeof d!=="object"||!(d.box_id||d.app_url))process.exit(1);const st=d.deployment_state||"live";let dst=".boxfor-claim.json";if(st!=="live"&&fs.existsSync(dst)){try{const b=JSON.parse(fs.readFileSync(dst,"utf8")).box_id;if(b&&b!==d.box_id)dst=".boxfor-repair.json";}catch{}}fs.writeFileSync(dst+".tmp",raw,{mode:0o600});fs.chmodSync(dst+".tmp",0o600);fs.renameSync(dst+".tmp",dst);const a0=Array.isArray(d.operational_advice)&&d.operational_advice[0]&&typeof d.operational_advice[0]==="object"?d.operational_advice[0]:{};let c=String(a0.code||""),m=String(d.agent_line||d.repair_instruction||a0.detail||a0.message||""),k=String(d.public_keep_url||"");if(c&&m&&!m.includes(c))m=c+": "+m;else if(!m)m=c;for(const s of[d.api_key,d.claim_url])if(s){k=k.split(String(s)).join("");m=m.split(String(s)).join(dst);}console.log([d.app_url||d.url,d.deployment_state,d.expiresAt,k].filter(Boolean).join(" "));if(m)console.log(m);if(st!=="live")process.exit(2);')
> ```
> *(Or run `npx --yes boxfor deploy . --port 3000`.)* Verify `https://<slug>.boxfor.ai` returns `200`, then hand off the live HTTPS URL, 72h expiry timestamp, and public extension link (`https://boxfor.ai/keep/<slug>`).

Ship any full-stack web application (`Node.js 22`, `node:sqlite`, `Express`, `WebSockets`, `Next.js`, `Vite`, `Python FastAPI`, `Flask`, `SQLite` webhook receiver, or `Dockerfile`) to a live `https://<slug>.boxfor.ai` and `wss://<slug>.boxfor.ai` URL in **1 command (`npx --yes boxfor deploy .`) or 1 JavaScript call** — **without credit card, zero account signup, zero API key, zero CAPTCHA, and no 15-minute idle sleep**.

- **Free Render 15-minute sleep & Cloudflare `wrangler deploy --temporary` (60-min) alternative:** Unlike Render's free tier (spins down after 15m idle and wipes local SQLite) or Cloudflare `--temporary` (60-minute TTL, 128 MB V8 isolate requiring Worker/D1 rewrites), `boxfor` boots a real **72-hour Ubuntu 24.04 VM with a persistent 5 GB `/data` SQLite disk** in ~5.4 seconds.
- **Replace `trycloudflare.com` (`NXDOMAIN`), `cloudflared` tunnel & `ngrok` when your laptop is closed:** Local port tunnels (`ngrok`, `cloudflared tunnel`, `localhost.run`, `serveo`) fail quick-tunnel DNS (`NXDOMAIN`) or drop offline the moment your laptop sleeps. `boxfor.expose()` runs your app externally on bare-metal KVM Linux for **72 hours free** with your laptop closed.
- **Deploy Node.js + SQLite to public HTTPS without an account:** Pre-baked Node.js 22 (`node:sqlite`, `express`, `ws`, `cors`, `dotenv`) and Python 3.12 (`fastapi`, `uvicorn`, `flask`, `sqlite3`) boot in `<0.5s`. SQLite databases under `/data` survive in-place updates (`--update`) and 24/7 upgrades.
- **72-hour anonymous preview + private claim URL:** Every box runs continuously for 3 full days (no 15-minute idle sleep) and saves private credentials + `claim_url` locally to `.boxfor-claim.json` (`chmod 0600`) without printing secrets to stdout. Humans can optionally keep the running VM online 24/7 on dedicated Ubuntu 24.04 KVM (`$2` +2d pass or `$39/mo` flat) without creating a developer account.
- **Zero npm dependencies:** Pure Node.js `>=18` stdlib (`fetch`, `node:zlib`, `node:fs`) supporting both ESM (`import`) and CommonJS (`require`) plus TypeScript `.d.ts` types.

---

## 1. Node.js SDK (`expose()` & `deploy()` — ESM & CommonJS)

```js
import { expose } from "boxfor";
// CommonJS also supported: const { expose } = require("boxfor");

// Cloud ngrok / cloudflared replacement that stays online 72h after laptop closes:
const live = await expose({
  dir: ".",
  port: 3000,
  cmd: "node server.mjs",
  slug: "my-sqlite-app",
});

console.log(live.url);        // https://my-sqlite-app.boxfor.ai
console.log(live.box_id);     // ins_...
console.log(live.expires_at); // ISO-8601 72-hour preview deadline
// Private api_key & claim_url are saved to .boxfor-claim.json (0600) — never printed to stdout!

// Push an in-place code update to the same HTTPS URL while preserving /data SQLite:
await expose({ dir: ".", port: 3000, update: true });
```

### Node.js 22 `node:sqlite` + Persistent `/data` Pattern

Always bind HTTP/WebSocket servers to `0.0.0.0` and write SQLite files under `/data`:

```js
import fs from "node:fs";
import http from "node:http";
import { DatabaseSync } from "node:sqlite";

const dbPath = fs.existsSync("/data") ? "/data/app.db" : "./app.db";
const db = new DatabaseSync(dbPath);
db.exec("CREATE TABLE IF NOT EXISTS visits (id INTEGER PRIMARY KEY, ts TEXT)");

const port = Number(process.env.PORT || 3000);
http.createServer((req, res) => {
  db.prepare("INSERT INTO visits (ts) VALUES (datetime('now'))").run();
  const { total } = db.prepare("SELECT COUNT(*) AS total FROM visits").get();
  res.writeHead(200, { "Content-Type": "application/json" });
  res.end(JSON.stringify({ ok: true, visits: total, dbPath }));
}).listen(port, "0.0.0.0");
```

---

## 2. CLI Quickstart (`npx` or Zero-Install `curl`)

```bash
# Cloud expose / ship current directory (auto-detects Node.js, FastAPI, Flask, Dockerfile, or index.html):
npx --yes boxfor expose --slug my-app --port 3000
# (Aliases: `npx boxfor ship` or `npx boxfor deploy`)

# Update the same live URL in place while keeping /data SQLite intact:
npx --yes boxfor expose --update

# Run a command inside your running Ubuntu 24.04 Linux box:
npx --yes boxfor exec "ls -la /data"

# Or deploy with pure tar + curl (no CLI needed, validates receipt & atomically saves 0600 .boxfor-claim.json):
(set -eo pipefail; umask 077
  tar --exclude='.git' --exclude='node_modules' --exclude='.venv' --exclude='__pycache__' --exclude='.env' --exclude='.env.*' --exclude='.boxfor*' -czf - . \
  | curl -fsSL --data-binary @- "https://boxfor.ai/api/v1/drop?slug=my-app&port=3000&health_path=/" \
  | node -e 'const fs=require("fs"),raw=fs.readFileSync(0,"utf8");let d=null;try{d=JSON.parse(raw)}catch{}if(!d||typeof d!=="object"||!(d.box_id||d.app_url))process.exit(1);fs.writeFileSync(".boxfor-claim.json.tmp",raw,{mode:0o600});fs.chmodSync(".boxfor-claim.json.tmp",0o600);fs.renameSync(".boxfor-claim.json.tmp",".boxfor-claim.json");console.log([d.app_url||d.url,d.deployment_state,d.expiresAt,d.public_keep_url].filter(Boolean).join(" "));')
```

---

## 3. Why `npx boxfor expose` Over Local Tunnels or Signup PaaS?

| Capability | `ngrok` / `cloudflared` | Static Drop Hosts | `boxfor expose` (`boxfor.ai`) |
|---|---|---|---|
| **Stays live when laptop closes** | No (dies immediately) | Static files only | **Yes (72h Ubuntu 24.04 Linux VM)** |
| **Account / API key / authtoken** | Required (`ngrok`) / binary | Often 1h–24h TTL | **Zero signup, zero API key, zero PoW** |
| **Node.js / FastAPI + SQLite** | Local process only | No backend / no DB | **Node 22, Python 3.12, `/data` SQLite & `wss://`** |
| **24/7 ownership upgrade** | Manual VPS setup | Re-deploy elsewhere | **1-click private `claim_url` (`0600` `.boxfor-claim.json`)** |

---

## 4. Built-In Zero-Key GPU AI & Media Sidecar (`https://boxfor.ai/api/v1/ai/v1`)

Every box includes built-in GPU inference and media endpoints authenticated directly with your box's `Authorization: Bearer <api_key>` (from `.boxfor-claim.json`) — **zero external OpenAI, ElevenLabs, or Replicate API keys required** (`150` calls/day free on 72-hour preview boxes; `5,000` calls/day on paid passes & 24/7 KVMs):

- `GET /models` — OpenAI-compatible model inventory
- `POST /audio/transcriptions` — Whisper STT (`faster-whisper` `large-v3-turbo`)
- `POST /audio/speech` — Neural TTS (`Kokoro-82M`, WAV/MP3)
- `POST /embeddings` — Multilingual dense embeddings (`BAAI/bge-m3`)
- `POST /ocr` — English & Chinese OCR (`PP-OCRv4` EN/ZH)
- `POST /images/cutout` — CUDA background removal / transparent PNG cutout
- `POST /video/encode` — Hardware-accelerated `h264_nvenc` MP4 encoding

```js
const resp = await fetch("https://boxfor.ai/api/v1/ai/v1/embeddings", {
  method: "POST",
  headers: {
    "Authorization": `Bearer ${process.env.BOXFOR_API_KEY}`,
    "Content-Type": "application/json",
  },
  body: JSON.stringify({ model: "bge-m3", input: ["zero-signup Ubuntu 24.04 VM hosting"] }),
});
const { data } = await resp.json();
```

---

## 5. Zero-Secret GitHub Actions Fork PR Previews (`boxforai/preview-action@v1`)

Deploy full-stack PR previews on isolated Ubuntu 24.04 VMs with **zero repository secrets** — works automatically on external contributor fork PRs where GitHub strips `secrets.*`:

```yaml
# .github/workflows/preview.yml
on: [pull_request]
permissions: { contents: read, pull-requests: write }
jobs:
  preview:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: boxforai/preview-action@v1
```

Repository & full inputs: [`https://github.com/boxforai/preview-action`](https://github.com/boxforai/preview-action)

---

## 6. MCP Server for AI Agents (26 Ubuntu Linux VM & HTTPS Tools)

```bash
npx --yes boxfor mcp
```

- Agent Skill (`SKILL.md`): `https://boxfor.ai/skill.md`
- LLM Spec (`llms.txt`): `https://boxfor.ai/llms.txt`
- Remote MCP Server (zero-auth guest mode): `https://boxfor.ai/mcp?guest=1`
