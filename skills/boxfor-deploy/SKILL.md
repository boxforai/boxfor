---
name: boxfor-deploy
description: Deploy Python (FastAPI, Flask), Node.js 22 (Express, WebSockets, node:sqlite), SQLite databases, Dockerfiles, or public GitHub repositories to an isolated Ubuntu 24.04 VM with a live public HTTPS/WSS URL on boxfor.ai (persistent /data disk, no 15-minute idle sleep).
---

# boxfor.ai — Full-Stack Linux VM & Public HTTPS Deployment

Deploy stateful Python, Node.js, SQLite, or Docker applications to an external Ubuntu 24.04 KVM virtual machine with automatic TLS (`https://<slug>.boxfor.ai` and `wss://<slug>.boxfor.ai`) and a persistent 5 GB `/data` volume.

## 1. Deploy in One HTTP POST (or via Connected `boxfor` MCP Tools)

When the `boxfor` remote MCP server is connected, use `provision_computer`, `write_file`, `start_background_service`, and `publish_web_app` (or `get_computer_status` to inspect running boxes).

From a shell environment without pre-configured credentials, stream a clean project tarball directly to `POST https://boxfor.ai/api/v1/drop`:

```bash
# Deploy local project directory (excludes .env* / .boxfor* and atomically stores 0600 .boxfor-claim.json for in-place updates):
(set -eo pipefail; umask 077
  tar --exclude='.git' --exclude='node_modules' --exclude='.venv' --exclude='__pycache__' --exclude='.env' --exclude='.env.*' --exclude='.boxfor*' -czf - . \
  | curl -fsSL --data-binary @- "https://boxfor.ai/api/v1/drop?slug=my-app&port=8000&health_path=/" \
  | python3 -c 'import json,os,sys
raw=sys.stdin.buffer.read()
try: d=json.loads(raw)
except Exception: d={}
(isinstance(d,dict) and (d.get("box_id") or d.get("app_url"))) or sys.exit(1)
st,dst=d.get("deployment_state") or "live",".boxfor-claim.json"
if st!="live" and os.path.exists(dst):
 try: dst=".boxfor-repair.json" if json.load(open(dst)).get("box_id") not in (None,d.get("box_id")) else dst
 except Exception: pass
fd=os.open(dst+".tmp",os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
os.write(fd,raw); os.close(fd); os.chmod(dst+".tmp",0o600); os.replace(dst+".tmp",dst)
a0=(d.get("operational_advice") or [{}])[0]
a0=a0 if isinstance(a0,dict) else {}
c,m,k=str(a0.get("code") or ""),str(d.get("agent_line") or d.get("repair_instruction") or a0.get("detail") or a0.get("message") or ""),str(d.get("public_keep_url") or "")
m=f"{c}: {m}" if (c and m and c not in m) else (m or c)
for s in (d.get("api_key"),d.get("claim_url")):
 if s: k=k.replace(str(s),""); m=m.replace(str(s),dst)
print(" ".join(str(x) for x in (d.get("app_url") or d.get("url"),d.get("deployment_state"),d.get("expiresAt"),k) if x))
if m: print(m)
sys.exit(0 if st=="live" else 2)')

# Or deploy a public GitHub repository:
curl -sS -X POST "https://boxfor.ai/gh/<owner>/<repo>"
```

## 2. Runtime & Persistence Rules

- **Bind `0.0.0.0` on your target `$PORT`:** Each box is an isolated Ubuntu 24.04 VM with Python 3.12 (`fastapi`, `uvicorn`, `flask`, `sqlalchemy`, `httpx`), Node.js 22 (`express`, `ws`, `node:sqlite`), and `sqlite3` pre-installed.
- **Persist state under `/data`:** Store SQLite databases and uploaded files under `/data` (for example `/data/app.sqlite`) so data survives in-place code updates and plan upgrades.
- **Verify live readiness before handoff:** Check `deployment_state == "live"` in `.boxfor-claim.json` and confirm `https://<slug>.boxfor.ai` returns HTTP `200`.
- **In-place updates on the same URL & `/data` disk:** Keep `.boxfor-claim.json` at `0600` locally (never commit `api_key` or `claim_url` to git) and pass `Authorization: Bearer <api_key>` with `box_id` and `slug`:

```bash
read -r BOX SLUG KEY < <(python3 -c 'import json;d=json.load(open(".boxfor-claim.json"));print(d["box_id"],d["slug"],d["api_key"])')
tar --exclude='.git' --exclude='node_modules' --exclude='.venv' --exclude='__pycache__' --exclude='.env' --exclude='.env.*' --exclude='.boxfor*' -czf - . \
  | curl -fsSL -H "Authorization: Bearer $KEY" --data-binary @- "https://boxfor.ai/api/v1/drop?box_id=$BOX&slug=$SLUG"
```

- **Handoff:** Return `app_url`, `expiresAt` (72-hour free preview window, extendable without downtime via `public_keep_url`), and keep `claim_url` private to the project owner.
