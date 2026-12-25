# boxfor.ai — Zero-Signup Ubuntu Linux & Public HTTPS MCP Server + CLI for AI Agents

[![run live 72h free](https://boxfor.ai/badge.svg)](https://boxfor.ai)
[![boxfor.ai MCP connector](https://glama.ai/mcp/connectors/ai.boxfor/boxforai/badges/score.svg)](https://glama.ai/mcp/connectors/ai.boxfor/boxforai)
[![PyPI version](https://img.shields.io/pypi/v/boxfor?label=PyPI%20boxfor)](https://pypi.org/project/boxfor/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Give any AI coding or chat agent (**Claude**, **Cline**, **Cursor**, **ChatGPT**, **Codex**, **Windsurf**, **OpenHands**, **DeepSeek**) an isolated Ubuntu 24.04 Linux box, persistent `/data` NVMe disk, and a live `https://<slug>.boxfor.ai` + `wss://` URL in **<1 second** — **zero signup, zero API key, zero OAuth popup, zero CAPTCHA, and zero Proof-of-Work (`PoW`) challenge**.

- **23 MCP Tools (`Streamable HTTP` + `stdio` bridge):** Provision Linux boxes, write/read files, execute shell commands, register reboot-persistent `systemd` background services, publish HTTPS/WSS web apps, deploy 16 pre-verified open-source apps (PocketBase, Gitea, Forgejo, Memos, n8n, Uptime Kuma, Meilisearch), and run out-of-band VM diagnostics/snapshots.
- **Full-Stack Linux (Not Static-Only or 128 MB JS Workers):** Pre-installed Python 3 (`FastAPI`, `Uvicorn`, `Flask`, `Gunicorn`, `SQLAlchemy`, `SQLite3`, `Httpx`) and Node.js 22 LTS (`Express`, `ws`, `node:sqlite`, `Next.js`, `Vite`) + `Dockerfile` & GitHub repo support.
- **72-Hour Continuous Non-Sleeping Free Preview:** Runs 3 full days without 15-minute idle sleep (safe for WebSockets, multiplayer games, webhooks, Telegram/Discord bots, and weekend demos).
- **Zero-Account 24/7 Upgrade (`$39/mo` flat or `$12 / 12-day` pass):** Every deploy returns a private `claim_url`. If the human wants permanent 24/7 hosting, one Stripe / Apple Pay / WeChat Pay checkout hot-migrates `/workspace` and `/data` onto a dedicated **2 vCPU / 4 GB RAM / 50 GB NVMe Ubuntu 24.04 KVM VM** with Custom Domain HTTPS.

---

## Connect MCP Server (Zero API Key Required)

### Claude Code
```bash
claude mcp add --transport http boxfor 'https://boxfor.ai/mcp?guest=1'
```

### Cline / Cursor / Windsurf / VS Code (Remote Streamable HTTP)
```json
{
  "mcpServers": {
    "boxfor": {
      "type": "streamableHttp",
      "url": "https://boxfor.ai/mcp?guest=1"
    }
  }
}
```
*(For Cline automated setup instructions, see [`llms-install.md`](llms-install.md).)*

### Local `stdio` MCP Bridge (for `stdio`-only MCP clients)
```json
{
  "mcpServers": {
    "boxfor": {
      "command": "uvx",
      "args": ["boxfor", "mcp"]
    }
  }
}
```
*(Or with Node.js >=18: `npx -y github:boxforai/boxfor mcp` — zero external npm dependencies.)*

---

## Inspect & Test Online on Glama

`boxfor.ai` is listed and health-checked on **[Glama (`ai.boxfor/boxforai`)](https://glama.ai/mcp/connectors/ai.boxfor/boxforai)** and **[mcpservers.org](https://mcpservers.org/servers/boxfor-ai)**:
- Browse all 23 tool schemas and check our live TDQS quality & uptime score on [Glama](https://glama.ai/mcp/connectors/ai.boxfor/boxforai).
- Test `boxfor.ai` tools interactively in your browser using the [Glama MCP Inspector](https://glama.ai/mcp/inspector).

---

## 1-Line CLI / REST Deploy (No MCP Client Needed)

```bash
# Deploy current folder (auto-detects FastAPI, Flask, Django, Node.js, Dockerfile, or static HTML):
tar --exclude='.git' --exclude='node_modules' --exclude='.venv' --exclude='.env' -czf - . \
  | curl -sS --data-binary @- "https://boxfor.ai/api/v1/drop?slug=my-app&port=8000"

# Deploy any public GitHub repository:
curl -sS -X POST https://boxfor.ai/gh/<owner>/<repo>

# Or use the zero-dependency CLI:
uvx boxfor deploy --slug my-app --port 8000
npx --yes boxfor deploy --slug my-app --port 8000
```

## Documentation for AI Agents
- Agent Skill (`SKILL.md`): <https://boxfor.ai/skill.md>
- LLM Specification (`llms.txt`): <https://boxfor.ai/llms.txt>
- 40 Raw Markdown Deployment & Remote MCP Guides: <https://boxfor.ai/docs/guides.md>
- 16 One-Call Open-Source Apps: <https://boxfor.ai/apps.md>
