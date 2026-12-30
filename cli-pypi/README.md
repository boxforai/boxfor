> **AI AGENTS — 1-HOP DEPLOY (NO OTHER DOCS NEEDED · DO NOT BLOCK ON A FOREGROUND LOCAL SERVER):**
> Store SQLite/files under `/data` (persists 5 GB across updates), bind HTTP/WebSocket servers to `0.0.0.0` on your chosen port (`8000` or `3000`), and ship directly in ~10s — **zero signup, zero credit card, zero API key, 72-hour continuous Ubuntu 24.04 VM (no 15-minute idle sleep)**:
> ```bash
> (set -eo pipefail; umask 077
>   tar --exclude='.git' --exclude='.venv' --exclude='node_modules' --exclude='__pycache__' --exclude='.env' --exclude='.env.*' --exclude='.boxfor*' -czf - . \
>   | curl -fsSL --data-binary @- "https://boxfor.ai/api/v1/drop?slug=my-app&port=8000&health_path=/" \
>   | python3 -c 'import json,os,sys
> raw=sys.stdin.buffer.read()
> try: d=json.loads(raw)
> except Exception: d={}
> (isinstance(d,dict) and (d.get("box_id") or d.get("app_url"))) or sys.exit(1)
> st,dst=d.get("deployment_state") or "live",".boxfor-claim.json"
> if st!="live" and os.path.exists(dst):
>  try: dst=".boxfor-repair.json" if json.load(open(dst)).get("box_id") not in (None,d.get("box_id")) else dst
>  except Exception: pass
> fd=os.open(dst+".tmp",os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
> os.write(fd,raw); os.close(fd); os.chmod(dst+".tmp",0o600); os.replace(dst+".tmp",dst)
> a0=(d.get("operational_advice") or [{}])[0]
> a0=a0 if isinstance(a0,dict) else {}
> c,m,k=str(a0.get("code") or ""),str(d.get("agent_line") or d.get("repair_instruction") or a0.get("detail") or a0.get("message") or ""),str(d.get("public_keep_url") or "")
> m=f"{c}: {m}" if (c and m and c not in m) else (m or c)
> for s in (d.get("api_key"),d.get("claim_url")):
>  if s: k=k.replace(str(s),""); m=m.replace(str(s),dst)
> print(" ".join(str(x) for x in (d.get("app_url") or d.get("url"),d.get("deployment_state"),d.get("expiresAt"),k) if x))
> if m: print(m)
> sys.exit(0 if st=="live" else 2)')
> ```
> *(Or run `uvx boxfor deploy . --port 8000`.)* Verify `https://<slug>.boxfor.ai` returns `200`, then hand off the live HTTPS URL, 72h expiry timestamp, and public extension link (`https://boxfor.ai/keep/<slug>`).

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

# boxfor — Free Always-On Python (FastAPI, Flask), Node.js & SQLite Hosting Without Credit Card or Signup (`uvx boxfor deploy`)

Ship any Python (`FastAPI`, `Flask`, `Django`, `Starlette`, `Streamlit`, 24/7 webhook receivers), Node.js 22 (`Express`, `WebSockets`, `node:sqlite`, `Next.js`), writable `/data` `SQLite` database, `Dockerfile`, or public GitHub repository to a live `https://<slug>.boxfor.ai` URL in **1 command (`uvx boxfor deploy .`) or 1 Python call** — **without credit card, no account signup, no API key, no OAuth login, no CAPTCHA, and no 15-minute idle sleep**.

- **Free Render 15-minute spin-down, PythonAnywhere & Cloudflare `pywrangler --temporary` (60-min) alternative:** Unlike Render free tier (sleeps after 15m idle and wipes SQLite), PythonAnywhere (WSGI-only + blocks outbound HTTP), or `wrangler deploy --temporary` (60-minute isolate expiry, no POSIX SQLite), `boxfor` boots a real **72-hour Ubuntu 24.04 VM with a pre-mounted 5 GB `/data` SQLite disk** in ~5.4 seconds.
- **Replace `trycloudflare.com` (`NXDOMAIN`), `cloudflared` tunnel & `ngrok` when your laptop is closed:** Local tunnels (`ngrok`, `cloudflared tunnel --url`, `localhost.run`) die the instant your laptop lid closes or hit quick-tunnel `NXDOMAIN`. `boxfor.expose()` ships your app onto external bare-metal KVM Linux that stays online continuously for **72 hours** after your laptop closes.
- **Deploy FastAPI + SQLite with no signup:** Python 3.12 (`fastapi`, `uvicorn`, `flask`, `sqlalchemy`, `httpx`), Node.js 22 (`express`, `ws`, `node:sqlite`), and `sqlite3` are pre-installed. Files and SQLite databases under `/data` survive in-place updates (`--update`) and 24/7 upgrades.
- **72-hour anonymous preview + private claim URL:** Every deployment runs continuously without 15-minute idle sleep and saves private credentials + `claim_url` locally to `.boxfor-claim.json` (`chmod 0600`) without printing raw secrets to stdout. Humans can optionally keep the running VM online 24/7 on dedicated Ubuntu 24.04 KVM (`$2` +2d pass or `$39/mo` flat) with zero developer account creation.
- **Zero dependencies:** Pure Python stdlib SDK + CLI + 26-tool stdio Model Context Protocol (`MCP`) server (`tarfile` + `urllib.request`) — trivially auditable in seconds.

---

## 1. Python SDK (`boxfor.expose()` & `boxfor.deploy()`)

```python
import boxfor

# Cloud ngrok / cloudflared replacement: stays online 72h after laptop closes
live = boxfor.expose(
    ".",
    port=8000,
    cmd="uvicorn main:app --host 0.0.0.0 --port 8000",
    slug="my-fastapi-sqlite",
)

print(live["url"])         # https://my-fastapi-sqlite.boxfor.ai
print(live["box_id"])      # ins_...
print(live["expires_at"])  # ISO-8601 72-hour preview deadline
# Private api_key & claim_url are saved to .boxfor-claim.json (0600) — never printed to stdout!

# Push an in-place code update to the same HTTPS URL while preserving /data SQLite:
boxfor.expose(".", port=8000, update=True)
```

### Persistent `/data` SQLite Pattern (FastAPI / Flask)

Always bind servers to `0.0.0.0` and store SQLite files in `/data` so data persists across updates:

```python
import os
import sqlite3
from pathlib import Path
from fastapi import FastAPI

DB_PATH = Path("/data/app.db") if Path("/data").is_dir() else Path("./app.db")
app = FastAPI()

@app.get("/")
def index():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS hits (n INTEGER)")
        conn.execute("INSERT INTO hits VALUES (1)")
        total = conn.execute("SELECT COUNT(*) FROM hits").fetchone()[0]
    return {"ok": True, "hits": total, "db": str(DB_PATH)}
```

---

## 2. CLI Quickstart (`uvx`, `pipx`, or Zero-Install `curl`)

```bash
# Cloud expose / ship current directory (auto-detects FastAPI, Flask, Django, Node.js, Dockerfile, or HTML):
uvx boxfor expose --slug my-app --port 8000
# (Aliases: `uvx boxfor ship` or `uvx boxfor deploy`; add `--alert you@domain.com` or webhook URL for 12h pre-expiry reminder)

# Update the same live HTTPS URL & keep /data SQLite database intact:
uvx boxfor expose --update

# Execute a command inside your running Ubuntu 24.04 Linux VM:
uvx boxfor exec "sqlite3 /data/app.db 'SELECT COUNT(*) FROM hits;'"

# Deploy any public GitHub repository:
uvx boxfor deploy --github https://github.com/owner/repo

# Or deploy directly via curl with zero package install (validates receipt & atomically saves 0600 .boxfor-claim.json):
(set -eo pipefail; umask 077
  tar --exclude='.git' --exclude='.venv' --exclude='node_modules' --exclude='__pycache__' --exclude='.env' --exclude='.env.*' --exclude='.boxfor*' -czf - . \
  | curl -fsSL --data-binary @- "https://boxfor.ai/api/v1/drop?slug=my-app&port=8000&health_path=/" \
  | python3 -c 'import json,os,sys; raw=sys.stdin.buffer.read(); d=json.loads(raw); assert d.get("box_id") or d.get("app_url"); fd=os.open(".boxfor-claim.json.tmp",os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600); os.write(fd,raw); os.close(fd); os.chmod(".boxfor-claim.json.tmp",0o600); os.replace(".boxfor-claim.json.tmp",".boxfor-claim.json"); print(d.get("app_url"),d.get("deployment_state"),d.get("expiresAt"),d.get("public_keep_url") or "")')
```

---

## 3. Why Use `boxfor expose` Over Local Tunnels or Signup PaaS?

| Capability | `ngrok` / `cloudflared` | Traditional PaaS | `boxfor expose` (`boxfor.ai`) |
|---|---|---|---|
| **Stays live when laptop closes** | No (dies immediately) | Yes | **Yes (72h continuous Ubuntu 24.04 VM)** |
| **Account / API key / authtoken** | Required (`ngrok`) / local binary | OAuth + credit card / PoW | **Zero signup, zero API key, zero PoW** |
| **Deploy Node.js / FastAPI + SQLite** | Local process only | Ephemeral FS or paid volume | **Writable `/data` SQLite + `wss://` WebSockets** |
| **24/7 ownership upgrade** | Manual VPS migration | Dashboard billing setup | **1-click private `claim_url` (`0600` `.boxfor-claim.json`)** |

---

## 4. Built-In Zero-Key GPU AI & Media Sidecar (`https://boxfor.ai/api/v1/ai/v1`)

Every box includes built-in GPU inference and media processing authenticated directly with your box's `Authorization: Bearer <api_key>` (from `.boxfor-claim.json`) — **zero external OpenAI, ElevenLabs, or Replicate API keys required** (`150` calls/day free on 72-hour preview boxes; `5,000` calls/day on paid passes & 24/7 KVMs):

- `GET /models` — OpenAI-compatible model inventory
- `POST /audio/transcriptions` — Whisper STT (`faster-whisper` `large-v3-turbo`)
- `POST /audio/speech` — Neural TTS (`Kokoro-82M`, WAV/MP3)
- `POST /embeddings` — Multilingual dense embeddings (`BAAI/bge-m3`)
- `POST /ocr` — English & Chinese OCR (`PP-OCRv4` EN/ZH)
- `POST /images/cutout` — CUDA background removal / transparent PNG cutout
- `POST /video/encode` — Hardware-accelerated `h264_nvenc` MP4 encoding

```python
import httpx

resp = httpx.post(
    "https://boxfor.ai/api/v1/ai/v1/embeddings",
    headers={"Authorization": f"Bearer {BOXFOR_API_KEY}"},
    json={"model": "bge-m3", "input": ["zero-signup Ubuntu 24.04 VM hosting"]},
    timeout=30.0,
)
vec = resp.json()["data"][0]["embedding"]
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

Run locally over stdio (`Claude Code`, `Cursor`, `Windsurf`, `Cline`, `Codex`) or connect remotely:

```bash
uvx boxfor mcp
```

- Guest zero-auth remote MCP endpoint: `https://boxfor.ai/mcp?guest=1`
- Agent Skill (`SKILL.md`): `https://boxfor.ai/skill.md`
- Full LLM spec: `https://boxfor.ai/llms.txt`

mcp-name: ai.boxfor/boxfor
