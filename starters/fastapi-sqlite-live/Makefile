PORT ?= 8000
SLUG ?=

.PHONY: dev test deploy update status

dev:
	@if python3 -c "import uvicorn" 2>/dev/null; then \
		uvicorn main:app --reload --host 0.0.0.0 --port $(PORT); \
	elif command -v uv >/dev/null 2>&1; then \
		uv run --with fastapi --with "uvicorn[standard]" uvicorn main:app --reload --host 0.0.0.0 --port $(PORT); \
	else \
		echo "Install deps first: pip install -r requirements.txt (or install uv)"; exit 1; \
	fi

test:
	@if python3 -c "import fastapi" 2>/dev/null; then \
		python3 -m unittest -v test_app.py; \
	elif command -v uv >/dev/null 2>&1; then \
		uv run --with fastapi python3 -m unittest -v test_app.py; \
	else \
		echo "Install deps first: pip install -r requirements.txt (or install uv)"; exit 1; \
	fi

deploy:
	@if command -v npx >/dev/null 2>&1; then \
		npx --yes boxfor deploy . --port $(PORT) --cmd "uvicorn main:app --host 0.0.0.0 --port $(PORT)" --health-path /health $(if $(SLUG),--slug $(SLUG),); \
	else \
		umask 077 && tar --exclude='.git' --exclude='node_modules' --exclude='.venv' --exclude='__pycache__' --exclude='data' --exclude='.env' --exclude='.boxfor*' -czf - . \
		  | curl -sS --data-binary @- "https://boxfor.ai/api/v1/drop?port=$(PORT)&health_path=/health$(if $(SLUG),&slug=$(SLUG),)" -o .boxfor-claim.json && \
		python3 -c 'import json; d=json.load(open(".boxfor-claim.json")); print("State:", d.get("deployment_state"), "\nURL:  ", d.get("app_url"), "\nTTL:  ", d.get("expiresAt"), "\nClaim: saved to 0600 .boxfor-claim.json (keep out of git)")'; \
	fi

update:
	@if command -v npx >/dev/null 2>&1; then \
		npx --yes boxfor deploy . --update --port $(PORT) --cmd "uvicorn main:app --host 0.0.0.0 --port $(PORT)" --health-path /health; \
	else \
		python3 -c 'import json, subprocess; d=json.load(open(".boxfor-claim.json")); cmd=f"tar --exclude=.git --exclude=.venv --exclude=__pycache__ --exclude=data --exclude=.env --exclude=.boxfor* -czf - . | curl -sS -H \"Authorization: Bearer {d[\"api_key\"]}\" --data-binary @- \"https://boxfor.ai/api/v1/drop?box_id={d[\"box_id\"]}&slug={d[\"slug\"]}&port=$(PORT)&health_path=/health\""; print(subprocess.check_output(["bash","-c",cmd], text=True))'; \
	fi

status:
	@python3 -c 'import json; d=json.load(open(".boxfor-claim.json")); print("box_id:", d.get("box_id"), "\nslug:  ", d.get("slug"), "\nurl:   ", d.get("app_url"), "\nTTL:   ", d.get("expiresAt"))'
