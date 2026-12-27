# AGENTS.md — Instructions for Codex, Gemini CLI, Grok Build, Cursor & Claude Code

This project is a **zero-dependency Node.js 22 (`node:sqlite` WAL + RFC 6455 WebSockets)** backend pre-wired for **1-command, zero-signup public HTTPS & `wss://` deployment** to an isolated Ubuntu 24.04 Linux VM (`https://<slug>.boxfor.ai`) that stays online for **72 hours free** even after the developer closes their laptop.

## 1. Architecture & Invariants (Keep Intact)

- **Bind `0.0.0.0:$PORT` (default `3000`):** Always listen on `0.0.0.0` (never `127.0.0.1`) so the edge TLS & WebSocket reverse proxy can reach Node.
- **Durable Native `node:sqlite` Storage (`/data`):** `resolveDbPath()` in `server.mjs` writes SQLite (`PRAGMA journal_mode = WAL`) to `/data/app.sqlite3` when `/data` is writable (production VM) and falls back to `./data/app.sqlite3` locally. Files under `/data` survive process restarts and in-place updates.
- **Zero-Install Cold Start (`<1s`):** Built with Node 22 stdlib (`node:sqlite`, `node:http`, `node:crypto`). If you add npm dependencies to `package.json`, pass `--setup "npm install --omit=dev"` on deploy.
- **Health Check:** Keep `GET /health` returning HTTP `200` JSON (`{"ok": true, ...}`).

## 2. Local Verify Before Deploy

```bash
npm test
```

## 3. Deploy Live to Public `https://` & `wss://` (Zero Signup, Zero Pre-Existing API Key)

### Option A — 1-Command npm / Make (Recommended)
```bash
npm run deploy:live
# or: make deploy
```

### Option B — Pure `curl` + `tar`
```bash
(umask 077 && tar --exclude='.git' --exclude='node_modules' --exclude='data' --exclude='.env' --exclude='.boxfor*' -czf - . \
  | curl -sS --data-binary @- "https://boxfor.ai/api/v1/drop?port=3000&health_path=/health" -o .boxfor-claim.json)
node -e 'const d=JSON.parse(require("fs").readFileSync(".boxfor-claim.json","utf8"));console.log(d.deployment_state, d.app_url, d.expiresAt);'
```

## 4. Credential Hygiene & Same-Box Updates (CRITICAL)

- **`.boxfor-claim.json` (`chmod 0600`) is a secret:** It contains `api_key` and `claim_url`. It is already in `.gitignore`. **NEVER commit `.boxfor-claim.json` to git** or expose `api_key` in public commits/PRs.
- **Update the SAME live URL while keeping `/data/app.sqlite3` intact:**
  ```bash
  npm run deploy:update
  # or: make update
  ```
- **Verify & Self-Repair:** Confirm `deployment_state == "live"` and probe `curl -fsS <app_url>/health` before replying to the user. If `deployment_state == "needs_repair"`, inspect `failed_stage`, `startup_log_tail`, and `repair_instruction` in `.boxfor-claim.json`, fix the code, and run `npm run deploy:update`.
- **Handoff to Human:** Share `app_url` (and `public_keep_url` / `claim_url` directly with the human owner in private chat so they can download backups or keep the VM online 24/7).
