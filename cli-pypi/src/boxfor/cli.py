#!/usr/bin/env python3
"""boxfor — Zero-signup, zero-PoW Ubuntu Linux & public HTTPS deployer for AI agents.

Auditable pure-stdlib CLI (zero external dependencies).
Spec & Agent Skill: https://boxfor.ai/skill.md | https://boxfor.ai/llms.txt
"""
from __future__ import annotations

import argparse
import io
import json
import os
from pathlib import Path
import sys
import tarfile
import urllib.error
import urllib.parse
import urllib.request

DEFAULT_ENDPOINT = os.environ.get("BOXFOR_API_URL", "https://boxfor.ai").rstrip("/")
CLAIM_FILE_DEFAULT = ".boxfor-claim.json"
EXCLUDE_NAMES = {".git", "node_modules", ".venv", "venv", "__pycache__", ".pytest_cache", ".mypy_cache", ".next", ".boxfor-claim.json"}


def _pack_directory_tar_gz(root: Path) -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tf:
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in EXCLUDE_NAMES]
            rel_dir = Path(dirpath).relative_to(root)
            for fname in filenames:
                if fname in EXCLUDE_NAMES or fname == ".env" or fname.startswith(".env.") or fname.startswith(".boxfor"):
                    continue
                fpath = Path(dirpath) / fname
                if fpath.is_symlink():
                    continue
                arcname = str(rel_dir / fname) if str(rel_dir) != "." else fname
                tf.add(str(fpath), arcname=arcname)
    return buf.getvalue()


def _save_private_claim(path: Path, data: dict) -> None:
    payload = {
        "box_id": data.get("box_id"),
        "slug": data.get("slug"),
        "app_url": data.get("app_url"),
        "claim_url": data.get("claim_url"),
        "api_key": data.get("api_key"),
        "mcp_url": data.get("mcp_url"),
        "expiresAt": data.get("expiresAt"),
    }
    fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
        f.write("\n")


def _load_claim(path: Path) -> dict:
    if not path.exists():
        raise SystemExit(f"No {path} found. Pass --box-id and --token or run `boxfor deploy` first.")
    return json.loads(path.read_text(encoding="utf-8"))


def _http_json(url: str, method: str = "POST", body: bytes | None = None, headers: dict[str, str] | None = None) -> dict:
    hdrs = {"User-Agent": "boxfor-cli/1.0 (+https://boxfor.ai)"}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, data=body, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise SystemExit(f"HTTP {exc.code} from {url}: {detail}") from exc


def cmd_deploy(args: argparse.Namespace) -> int:
    endpoint = (getattr(args, "url", None) or DEFAULT_ENDPOINT).rstrip("/")
    claim_path = Path(args.claim_file)
    fallback_deploy_path = Path(".boxfor-deploy.json")
    if claim_path.exists():
        saved = _load_claim(claim_path)
    elif args.claim_file == CLAIM_FILE_DEFAULT and fallback_deploy_path.exists():
        saved = _load_claim(fallback_deploy_path)
    else:
        saved = {}
    token = args.token or os.environ.get("BOXFOR_TOKEN", "")
    target_box_id = getattr(args, "box_id", None) or ""
    target_slug = args.slug or ""
    if args.update:
        if not token and saved.get("api_key"):
            token = saved["api_key"]
        if not target_box_id and saved.get("box_id"):
            target_box_id = saved["box_id"]
        if not target_slug and saved.get("slug"):
            target_slug = saved["slug"]
        if not token or (not target_box_id and not target_slug):
            sys.stderr.write(
                "Error: --update requires saved .boxfor-claim.json (or explicit --token and --box-id/--slug). "
                "Omit --update or pass --new-box for a fresh deployment.\n"
            )
            return 1

    headers: dict[str, str] = {
        "X-Boxfor-Source": getattr(args, "source", None) or "boxfor-pypi",
    }
    if getattr(args, "revision_id", None):
        headers["X-Boxfor-Revision"] = str(args.revision_id)
    if getattr(args, "project_id", None):
        headers["X-Boxfor-Project"] = str(args.project_id)
    if token:
        headers["Authorization"] = f"Bearer {token}"

    if args.github:
        headers["Content-Type"] = "application/json"
        payload: dict[str, object] = {"github_url": args.github}
        if target_slug:
            payload["slug"] = target_slug
        if target_box_id:
            payload["box_id"] = target_box_id
        if getattr(args, "new_box", False):
            payload["new_box"] = True
        if args.port:
            payload["port"] = args.port
        if args.cmd:
            payload["cmd"] = args.cmd
        if args.setup:
            payload["setup"] = args.setup
        if getattr(args, "health_path", None):
            payload["health_path"] = args.health_path
        if getattr(args, "compact", False):
            payload["compact"] = True
        res = _http_json(f"{endpoint}/api/v1/drop", body=json.dumps(payload).encode("utf-8"), headers=headers)
    else:
        target_dir = Path(args.dir).resolve()
        if not target_dir.is_dir():
            raise SystemExit(f"Directory not found: {target_dir}")
        archive = _pack_directory_tar_gz(target_dir)
        qs: dict[str, str] = {}
        if target_slug:
            qs["slug"] = target_slug
        if target_box_id:
            qs["box_id"] = target_box_id
        if getattr(args, "new_box", False):
            qs["new_box"] = "1"
        if args.port:
            qs["port"] = str(args.port)
        if args.cmd:
            qs["cmd"] = args.cmd
        if args.setup:
            qs["setup"] = args.setup
        if getattr(args, "health_path", None):
            qs["health_path"] = str(args.health_path)
        if getattr(args, "compact", False):
            qs["compact"] = "1"
        url = f"{endpoint}/api/v1/drop" + (f"?{urllib.parse.urlencode(qs)}" if qs else "")
        headers["Content-Type"] = "application/gzip"
        res = _http_json(url, body=archive, headers=headers)

    if not args.no_save_claim and res.get("api_key"):
        _save_private_claim(claim_path, res)

    if args.json:
        print(json.dumps(res, indent=2))
    else:
        state = res.get("deployment_state") or ("live" if res.get("port_responding") else "needs_repair")
        if res.get("persistent"):
            exp_txt = "24/7 persistent"
        elif res.get("expiresAt"):
            hrs = res.get("remaining_hours") if res.get("remaining_hours") is not None else res.get("free_hours_remaining")
            exp_txt = f"{res.get('expiresAt')} ({hrs if hrs is not None else '?'}h remaining)"
        else:
            exp_txt = "queued / pending"
        stage_sfx = f" (failed_stage: {res.get('failed_stage')})" if res.get("failed_stage") else ""
        print(f"Deployment state:                  {state}{stage_sfx}")
        print(f"URL:                               {res.get('app_url') or res.get('url') or '(pending)'}")
        print(f"Box ID:                            {res.get('box_id') or res.get('instance_id') or '(queued)'}")
        print(f"Port responding:                   {bool(res.get('port_responding'))} (stack: {res.get('detected_stack') or 'unknown'})")
        print(f"Lifetime:                          {exp_txt}")
        queue_poll = res.get("agent_waitlist_status_url") or res.get("waitlist_status_url") or res.get("waitlist_url")
        if state == "needs_repair" and res.get("repair_instruction"):
            print(f"Next action (repair required):     {res.get('repair_instruction')}")
        elif state in ("queued_waitlist", "queued_for_capacity") and queue_poll:
            print(f"Next action (capacity queue):      {queue_poll}")
        elif res.get("public_keep_url"):
            print(f"Extend / keep online ($2+):        {res.get('public_keep_url')}")
        if not args.no_save_claim and res.get("api_key"):
            print(f"Private credentials saved (0600):  {claim_path} (do NOT commit to public git)")
    return 2 if res.get("ok") is False else 0


def cmd_exec(args: argparse.Namespace) -> int:
    claim = _load_claim(Path(args.claim_file)) if not (args.box_id and args.token) else {}
    box_id = args.box_id or claim.get("box_id")
    token = args.token or os.environ.get("BOXFOR_TOKEN") or claim.get("api_key")
    res = _http_json(
        f"{DEFAULT_ENDPOINT}/api/v1/boxes/{box_id}/exec",
        body=json.dumps({"command": args.command, "workdir": args.workdir}).encode("utf-8"),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    )
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        if res.get("stdout"):
            sys.stdout.write(res["stdout"])
        if res.get("stderr"):
            sys.stderr.write(res["stderr"])
    return int(res.get("exit_code") or 0)


def cmd_destroy(args: argparse.Namespace) -> int:
    claim = _load_claim(Path(args.claim_file)) if not (args.box_id and args.token) else {}
    box_id = args.box_id or claim.get("box_id")
    token = args.token or os.environ.get("BOXFOR_TOKEN") or claim.get("api_key")
    res = _http_json(
        f"{DEFAULT_ENDPOINT}/api/v1/boxes/{box_id}",
        method="DELETE",
        headers={"Authorization": f"Bearer {token}"},
    )
    print(json.dumps(res))
    return 0


def cmd_mcp(args: argparse.Namespace) -> int:
    """Run the native 26-tool stdio Model Context Protocol server (`uvx boxfor mcp`)."""
    from boxfor.mcp_server import run_stdio_server

    endpoint = (getattr(args, "url", None) or DEFAULT_ENDPOINT).rstrip("/")
    token = getattr(args, "token", None) or os.environ.get("BOXFOR_API_KEY") or os.environ.get("BOXFOR_TOKEN", "")
    return run_stdio_server(endpoint=endpoint, api_key=token)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="boxfor", description="Zero-signup 72-hour Ubuntu Linux & HTTPS deploy for AI agents (https://boxfor.ai)")
    sub = p.add_subparsers(dest="subcmd")

    d = sub.add_parser("deploy", help="Deploy current directory or GitHub repo to https://<slug>.boxfor.ai (zero signup)")
    d.add_argument("dir", nargs="?", default=".", help="Project directory to deploy (default: .)")
    d.add_argument("--slug", help="Requested subdomain slug (<slug>.boxfor.ai)")
    d.add_argument("--url", "--endpoint", dest="url", help="Override boxfor.ai API base URL")
    d.add_argument("--port", type=int, help="HTTP port your server listens on (default: auto / 8000)")
    d.add_argument("--cmd", help="Start command (auto-detected if omitted)")
    d.add_argument("--setup", help="Optional build/install command before start")
    d.add_argument("--github", help="Deploy a public GitHub repo URL or owner/repo instead of a local folder")
    d.add_argument("--update", action="store_true", help="Update existing box in-place using saved .boxfor-claim.json")
    d.add_argument("--box-id", help="Explicit target box_id for updates")
    d.add_argument("--new-box", action="store_true", help="Force provisioning a separate fresh box")
    d.add_argument("--health-path", help="Custom HTTP path to probe for readiness (default: /)")
    d.add_argument("--revision-id", help="Optional caller revision identifier")
    d.add_argument("--project-id", help="Optional caller project identifier")
    d.add_argument("--source", help="Optional client source tag")
    d.add_argument("--compact", action="store_true", help="Request compact ~500B API response")
    d.add_argument("--token", help="Explicit Bearer api_key")
    d.add_argument("--claim-file", default=CLAIM_FILE_DEFAULT, help="Private 0600 file for claim_url & api_key")
    d.add_argument("--no-save-claim", action="store_true", help="Do not write .boxfor-claim.json")
    d.add_argument("--json", action="store_true", help="Output raw JSON response")

    e = sub.add_parser("exec", help="Execute a shell command inside your running box")
    e.add_argument("command", help="Bash command to execute in /workspace")
    e.add_argument("--workdir", default="/workspace")
    e.add_argument("--box-id")
    e.add_argument("--token")
    e.add_argument("--claim-file", default=CLAIM_FILE_DEFAULT)
    e.add_argument("--json", action="store_true")

    x = sub.add_parser("destroy", help="Destroy a deployed box immediately")
    x.add_argument("--box-id")
    x.add_argument("--token")
    x.add_argument("--claim-file", default=CLAIM_FILE_DEFAULT)

    m = sub.add_parser("mcp", help="Run zero-auth stdio MCP server bridge to boxfor.ai (23 Linux & HTTPS tools)")
    m.add_argument("--token", help="Optional Bearer api_key (defaults to zero-auth guest mode)")
    m.add_argument("--url", "--endpoint", dest="url", help="Override boxfor.ai API base URL")

    args = p.parse_args(argv)
    if args.subcmd == "mcp":
        return cmd_mcp(args)
    if args.subcmd in (None, "deploy"):
        if args.subcmd is None:
            args = d.parse_args([])
        return cmd_deploy(args)
    if args.subcmd == "exec":
        return cmd_exec(args)
    if args.subcmd == "destroy":
        return cmd_destroy(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
