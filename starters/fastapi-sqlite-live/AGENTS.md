# AGENTS.md — Instructions for Codex, Gemini CLI, Grok Build, Cursor & Claude Code

This project is a **stateful Python 3.12 (`FastAPI` + SQLite WAL)** backend pre-wired for **1-command, zero-signup public HTTPS deployment** to an isolated Ubuntu 24.04 Linux VM (`https://<slug>.boxfor.ai`) that stays online for **72 hours free** even after the developer closes their laptop.

## 1. Architecture & Invariants (Keep Intact)

- **Bind `0.0.0.0:$PORT` (default `8000`):** Always listen on `0.0.0.0` (never `127.0.0.1` / `localhost`) so the edge TLS reverse proxy can reach Uvicorn.
- **Durable SQLite Storage (`/data`):** `resolve_db_path()` in `main.py` automatically writes SQLite (`PRAGMA journal_mode=WAL`) to `/data/app.sqlite3` when `/data` is mounted (production VM) and falls back to `./data/app.sqlite3` locally. Files under `/data` survive restarts and in-place code updates.
- **Pre-baked Ubuntu 24.04 Runtime:** `FastAPI`, `Uvicorn`, `Pydantic`, `SQLAlchemy`, `httpx`, and `sqlite3` are pre-installed on `boxfor.ai` VMs (`<1s` cold deploy). If you add third-party packages to `requirements.txt`, pass `--setup "pip install -r requirements.txt"`.
- **Health Check:** Keep `GET /health` returning HTTP `200` JSON (`{"ok": true, ...}`).

## 2. Local Verify Before Deploy

```bash
make test
```

## 3. Deploy Live to Public HTTPS (Zero Signup, Zero Pre-Existing API Key)

### Option A — 1-Command CLI / Make (Recommended)
```bash
make deploy
# or: npm run deploy:live
```

### Option B — Pure `curl` + `tar` (Works Anywhere Without Node/npm)
```bash
(umask 077 && tar --exclude='.git' --exclude='node_modules' --exclude='.venv' --exclude='__pycache__' --exclude='data' --exclude='.env' --exclude='.boxfor*' -czf - . \
  | curl -sS --data-binary @- "https://boxfor.ai/api/v1/drop?port=8000&health_path=/health" -o .boxfor-claim.json)
python3 -c 'import json; d=json.load(open(".boxfor-claim.json")); print(d["deployment_state"], d["app_url"], d.get("expiresAt"))'
```

## 4. Credential Hygiene & Same-Box Updates (CRITICAL)

- **`.boxfor-claim.json` (`chmod 0600`) is a secret:** It contains `api_key` and `claim_url`. It is already in `.gitignore`. **NEVER commit `.boxfor-claim.json` to git** or paste `api_key` into public commits/PRs.
- **Update the SAME live URL while keeping `/data/app.sqlite3` intact:**
  ```bash
  make update
  # or: npm run deploy:update
  ```
  Or via pure `curl`:
  ```bash
  read -r BOX SLUG KEY < <(python3 -c 'import json;d=json.load(open(".boxfor-claim.json"));print(d["box_id"],d["slug"],d["api_key"])')
  tar --exclude='.git' --exclude='.venv' --exclude='__pycache__' --exclude='data' --exclude='.env' --exclude='.boxfor*' -czf - . \
    | curl -sS -H "Authorization: Bearer $KEY" --data-binary @- "https://boxfor.ai/api/v1/drop?box_id=$BOX&slug=$SLUG&port=8000&health_path=/health" -o .boxfor-claim.json
  ```
- **Verify & Self-Repair:** Confirm `deployment_state == "live"` and probe `curl -fsS <app_url>/health` before replying to the user. If `deployment_state == "needs_repair"`, inspect `failed_stage`, `startup_log_tail`, and `repair_instruction` in `.boxfor-claim.json`, fix the code, and run `make update`.
- **Handoff to Human:** Share `app_url` (and `public_keep_url` / `claim_url` directly with the human owner in private chat so they can download backups or extend/keep the VM 24/7).
