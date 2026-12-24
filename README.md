# boxfor.ai — Zero-Signup Ubuntu Linux & Public HTTPS Deployment for AI Agents

[![run live 72h free](https://boxfor.ai/badge.svg)](https://boxfor.ai)

Give any AI coding or chat agent (**Claude**, **ChatGPT**, **Codex**, **Gemini**, **Cursor**, **Windsurf**, **OpenHands**) a real Ubuntu Linux box and a live `https://<slug>.boxfor.ai` URL in **<1 second** — **no signup, no API key, no OAuth popup, no CAPTCHA, and no Proof-of-Work (`PoW`) challenge**.

- **Full-Stack Linux (Not Static-Only or 128 MB JS Workers):** Pre-installed Python 3 (`FastAPI`, `Uvicorn`, `Flask`, `Gunicorn`, `SQLAlchemy`, `SQLite3`, `Httpx`) and Node.js 22 LTS (`Express`, `WebSockets`, `node:sqlite`, `Next.js`, `Vite`) + `Dockerfile` & GitHub repo support.
- **72-Hour Continuous Non-Sleeping Free Preview:** Runs 3 full days without sleeping after 15 idle minutes (safe for weekend group links, WebSockets, Telegram/Discord bots, and background workers).
- **Zero-Account 24/7 Upgrade (`$39/mo` flat):** Every deploy returns a private `claim_url`. If the human wants to keep the box permanently, one Stripe / Apple Pay checkout hot-migrates `/workspace` onto a dedicated **2 vCPU / 4 GB RAM / 50 GB NVMe Ubuntu 24.04 KVM VM** with Custom Domain HTTPS and daily snapshots.

## 1-Line Deploy (Zero Install)

```bash
# Deploy current folder (auto-detects FastAPI, Flask, Django, Node.js, Dockerfile, or static HTML):
tar --exclude='.git' --exclude='node_modules' --exclude='.venv' --exclude='.env' -czf - . \
  | curl -sS --data-binary @- "https://boxfor.ai/api/v1/drop?slug=my-app&port=8000"

# Deploy any public GitHub repository:
curl -sS -X POST https://boxfor.ai/gh/<owner>/<repo>

# Or use the zero-dependency CLI:
npx --yes boxfor deploy --slug my-app --port 8000
uvx boxfor deploy --slug my-app --port 8000
```

## Remote MCP Server (Zero-Auth Guest Mode)

```bash
claude mcp add --transport http boxfor "https://boxfor.ai/mcp?guest=1"
```

## Documentation for AI Agents
- Agent Skill (`SKILL.md`): <https://boxfor.ai/skill.md>
- LLM Specification (`llms.txt`): <https://boxfor.ai/llms.txt>
- All Raw Markdown Guides: <https://boxfor.ai/docs/guides.md>
- Anonymous 2026 Comparison: <https://boxfor.ai/docs/guides/anonymous-deploy-no-signup.md>
