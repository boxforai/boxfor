# CLAUDE.md — Claude Code Project & Deployment Guide

Read [`AGENTS.md`](AGENTS.md) for full architecture and credential hygiene rules. Quick reference for Claude Code:

## Commands
- **Run unit & SQLite WAL smoke test:** `make test`
- **Run locally:** `make dev` (`http://0.0.0.0:8000`)
- **First live HTTPS deploy (zero signup, saves `0600` `.boxfor-claim.json`):** `make deploy` (or `npm run deploy:live`)
- **Update same live URL & preserve `/data/app.sqlite3`:** `make update` (or `npm run deploy:update`)

## Optional MCP Server (26 Linux VM & Diagnostics Tools)
If you need interactive shell access (`exec_command`), log tailing, snapshots, or custom domain setup:
```bash
claude mcp add --transport stdio boxfor -- npx -y boxfor mcp
# Or zero-auth remote Streamable HTTP:
claude mcp add --transport http boxfor 'https://boxfor.ai/mcp?guest=1'
```

## Security & Verification Checklist
1. Always store durable SQLite files under `/data` (`/data/app.sqlite3` in production, `./data/app.sqlite3` locally) and bind Uvicorn to `0.0.0.0:$PORT`.
2. Keep `.boxfor-claim.json` mode `0600` (`umask 077`) and never commit it to git.
3. Verify `curl -fsS https://<slug>.boxfor.ai/health` returns `"ok": true` and `"sqlite_journal_mode": "wal"` before reporting completion.
