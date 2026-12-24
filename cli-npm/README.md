# boxfor — Zero-Signup Full-Stack Node.js, Python & SQLite Public HTTPS Deploy for AI Agents

Deploy any full-stack web application (`Node.js 22`, `Express`, `WebSockets`, `node:sqlite`, `Next.js`, `Vite`, `Python FastAPI`, `Flask`, `SQLite`, or `Dockerfile`) to a live `https://<slug>.boxfor.ai` URL in **<1 second** with **zero account signup, zero API key, zero CAPTCHA, and zero Proof-of-Work (`PoW`) challenge**.

- **Zero npm dependencies:** Single 115-line ESM file (`bin/boxfor.mjs`) using built-in `fetch` — trivially auditable via `npm pack --ignore-scripts boxfor`.
- **72-hour continuous non-sleeping free preview:** Unlike 1h/24h static-only hosts (`Cloudflare Drop`, `Netlify --allow-anonymous`, `here.now`, `flypod`) or 15-minute idle-sleeping containers, every `boxfor.ai` box runs real Ubuntu Linux continuously for **72 hours (3 full days)** without sleeping on idle.
- **Pre-baked Node 22 + Python 3:** `express`, `ws`, `cors`, `dotenv`, `marked`, `node:sqlite`, `fastapi`, `uvicorn`, `flask`, and `sqlite3` start in `<0.5s`.
- **Private `claim_url` ownership:** Saves `.boxfor-claim.json` (`0600`) locally; your human user can optionally claim permanent 24/7 dedicated Ubuntu 24.04 KVM hosting (`$39/mo` flat) with zero developer account creation.

## Usage (`npx` or Zero-Install `curl`)

```bash
# Deploy current folder (auto-detects package.json, server.js, FastAPI, Flask, Dockerfile, or index.html):
npx --yes boxfor deploy --slug my-app --port 8000

# Update the same live URL in place:
npx --yes boxfor deploy --update

# Or deploy with pure tar + curl (no CLI needed):
tar --exclude='.git' --exclude='node_modules' --exclude='.venv' --exclude='.env' -czf - . \
  | curl -sS --data-binary @- "https://boxfor.ai/api/v1/drop?slug=my-app&port=8000"
```

- Agent Skill (`SKILL.md`): `https://boxfor.ai/skill.md`
- LLM Spec (`llms.txt`): `https://boxfor.ai/llms.txt`
- Remote MCP Server (zero-auth guest mode): `https://boxfor.ai/mcp?guest=1`
