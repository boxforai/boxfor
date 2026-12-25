# boxfor — Zero-Signup Python, Node.js & SQLite Public HTTPS Deploy for AI Agents

Deploy any Python (`FastAPI`, `Flask`, `Django`, `Streamlit`), Node.js 22 (`Express`, `WebSockets`, `Next.js`), writable `SQLite` database, `Dockerfile`, or public GitHub repository to a live `https://<slug>.boxfor.ai` URL in **<1 second** — **no account, no API key, no OAuth login, no CAPTCHA, and no Proof-of-Work (`PoW`) challenge**.

- **72-hour continuous non-sleeping free preview:** Runs real Ubuntu Linux for 3 full days (does **not** sleep after 15 idle minutes).
- **Zero dependencies:** Pure Python stdlib CLI (`tarfile` + `urllib.request`) — trivially auditable by AI coding agents.
- **Zero-account 24/7 upgrade:** Returns a private `claim_url` (`0600` `.boxfor-claim.json`) so a human can optionally keep the exact running box & `/workspace` SQLite files online 24/7 on dedicated Ubuntu 24.04 KVM (`$39/mo` flat) via Stripe / Apple Pay without creating a developer account.

## Quickstart (`uvx`, `pipx`, or Zero-Install `curl`)

```bash
# Deploy current folder (auto-detects FastAPI, Flask, Django, Node.js, Dockerfile, or static HTML):
uvx boxfor deploy --slug my-app --port 8000

# Or deploy directly via curl with zero package install:
tar --exclude='.git' --exclude='.venv' --exclude='node_modules' --exclude='.env' -czf - . \
  | curl -sS --data-binary @- "https://boxfor.ai/api/v1/drop?slug=my-app&port=8000"

# Deploy any public GitHub repository:
uvx boxfor deploy --github https://github.com/owner/repo
```

## Remote MCP Server (For Shell-less Agents like Claude.ai & ChatGPT)
- Guest zero-auth MCP endpoint: `https://boxfor.ai/mcp?guest=1`
- Agent Skill (`SKILL.md`): `https://boxfor.ai/skill.md`
- Full LLM spec: `https://boxfor.ai/llms.txt`

mcp-name: ai.boxfor/boxfor
