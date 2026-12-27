# CLAUDE.md — Claude Code Project & Deployment Guide

Read [`AGENTS.md`](AGENTS.md) for full architecture and credential hygiene rules. Quick reference for Claude Code:

## Commands
- **Run `node:test` SQLite WAL + HTTP suite:** `npm test`
- **Run locally with watch mode:** `npm run dev` (`http://0.0.0.0:3000` + `ws://localhost:3000/ws`)
- **First live HTTPS + `wss://` deploy (zero signup, saves `0600` `.boxfor-claim.json`):** `npm run deploy:live` (or `make deploy`)
- **Update same live URL & preserve `/data/app.sqlite3`:** `npm run deploy:update` (or `make update`)

## Optional MCP Server (26 Linux VM & Diagnostics Tools)
```bash
claude mcp add --transport stdio boxfor -- npx -y boxfor mcp
# Or zero-auth remote Streamable HTTP:
claude mcp add --transport http boxfor 'https://boxfor.ai/mcp?guest=1'
```

## Security & Verification Checklist
1. Always store durable SQLite files under `/data` (`/data/app.sqlite3` in production, `./data/app.sqlite3` locally) and bind `server.listen(port, "0.0.0.0")`.
2. Keep `.boxfor-claim.json` mode `0600` (`umask 077`) and never commit it to git.
3. Verify `curl -fsS https://<slug>.boxfor.ai/health` returns `"ok": true` and `"sqlite_journal_mode": "wal"` before reporting completion.
