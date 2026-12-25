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
                if fname in EXCLUDE_NAMES or fname == ".env" or fname.startswith(".env."):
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
    token = args.token or os.environ.get("BOXFOR_TOKEN", "")
    if not token and args.update and claim_path.exists():
        token = _load_claim(claim_path).get("api_key", "")

    headers: dict[str, str] = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    if args.github:
        headers["Content-Type"] = "application/json"
        payload = {"github_url": args.github}
        if args.slug:
            payload["slug"] = args.slug
        if args.port:
            payload["port"] = args.port
        if args.cmd:
            payload["cmd"] = args.cmd
        if args.setup:
            payload["setup"] = args.setup
        res = _http_json(f"{endpoint}/api/v1/drop", body=json.dumps(payload).encode("utf-8"), headers=headers)
    else:
        target_dir = Path(args.dir).resolve()
        if not target_dir.is_dir():
            raise SystemExit(f"Directory not found: {target_dir}")
        archive = _pack_directory_tar_gz(target_dir)
        qs: dict[str, str] = {}
        if args.slug:
            qs["slug"] = args.slug
        if args.port:
            qs["port"] = str(args.port)
        if args.cmd:
            qs["cmd"] = args.cmd
        if args.setup:
            qs["setup"] = args.setup
        url = f"{endpoint}/api/v1/drop" + (f"?{urllib.parse.urlencode(qs)}" if qs else "")
        headers["Content-Type"] = "application/gzip"
        res = _http_json(url, body=archive, headers=headers)

    if not args.no_save_claim and res.get("api_key"):
        _save_private_claim(claim_path, res)

    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(f"Live URL (72h free, non-sleeping): {res.get('app_url')}")
        print(f"Port responding:                   {res.get('port_responding')} (stack: {res.get('detected_stack')})")
        if res.get("claim_url"):
            print(f"Keep running 24/7 ($39/mo flat):   {res.get('claim_url')}")
        if not args.no_save_claim:
            print(f"Private credentials saved (0600):  {claim_path} (do NOT commit to public git)")
    return 0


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
    """Zero-dependency stdio-to-Streamable-HTTP MCP bridge (`uvx boxfor mcp` / `python3 -m boxfor.cli mcp`).
    Preserves `Mcp-Session-Id` across tool calls so zero-auth guest sessions (`?guest=1`) maintain state seamlessly.
    """
    endpoint = (getattr(args, "url", None) or DEFAULT_ENDPOINT).rstrip("/")
    token = getattr(args, "token", None) or os.environ.get("BOXFOR_TOKEN", "")
    mcp_url = f"{endpoint}/mcp?token={urllib.parse.quote(token)}" if token else f"{endpoint}/mcp?guest=1"
    session_id: str | None = None

    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        hdrs = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "User-Agent": "boxfor-mcp-stdio/1.1 (+https://boxfor.ai)",
        }
        if session_id:
            hdrs["Mcp-Session-Id"] = session_id
        req = urllib.request.Request(mcp_url, data=line.encode("utf-8"), headers=hdrs, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                sid = resp.headers.get("Mcp-Session-Id") or resp.headers.get("mcp-session-id")
                if sid:
                    session_id = sid
                body = resp.read().decode("utf-8").strip()
                if body:
                    sys.stdout.write(body + "\n")
                    sys.stdout.flush()
        except Exception as exc:
            try:
                msg_id = json.loads(line).get("id")
            except Exception:
                msg_id = None
            if msg_id is not None:
                err_obj = {"jsonrpc": "2.0", "id": msg_id, "error": {"code": -32000, "message": str(exc)}}
                sys.stdout.write(json.dumps(err_obj) + "\n")
                sys.stdout.flush()
    return 0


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
