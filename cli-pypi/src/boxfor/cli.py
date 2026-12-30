#!/usr/bin/env python3
"""boxfor — Zero-signup, zero-PoW Ubuntu Linux & public HTTPS deployer for AI agents.

Auditable pure-stdlib CLI and Python SDK (zero external dependencies).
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
EXCLUDE_NAMES = {
    ".git",
    "node_modules",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".next",
    ".boxfor-claim.json",
}
SECRET_KEYS = {"api_key", "claim_url", "keep_url"}


def _pack_directory_tar_gz(root: Path) -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tf:
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = sorted(d for d in dirnames if d not in EXCLUDE_NAMES)
            rel_dir = Path(dirpath).relative_to(root)
            for fname in sorted(filenames):
                if (
                    fname in EXCLUDE_NAMES
                    or fname == ".env"
                    or fname.startswith(".env.")
                    or fname.startswith(".boxfor")
                ):
                    continue
                fpath = Path(dirpath) / fname
                if fpath.is_symlink():
                    continue
                arcname = (rel_dir / fname).as_posix() if str(rel_dir) != "." else fname
                tf.add(str(fpath), arcname=arcname)
    return buf.getvalue()


def _save_private_claim(path: Path, data: dict) -> None:
    payload = {
        "box_id": data.get("box_id") or data.get("instance_id"),
        "slug": data.get("slug"),
        "app_url": data.get("app_url") or data.get("url"),
        "public_keep_url": data.get("public_keep_url"),
        "keep_url": data.get("keep_url"),
        "claim_url": data.get("claim_url"),
        "api_key": data.get("api_key"),
        "mcp_url": data.get("mcp_url"),
        "expiresAt": data.get("expiresAt") or data.get("expires_at"),
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    old_umask = os.umask(0o077)
    try:
        fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
            f.write("\n")
        os.chmod(str(path), 0o600)
    finally:
        os.umask(old_umask)


def _load_claim(path: Path) -> dict:
    if not path.exists():
        raise FileNotFoundError(f"No {path} found. Pass --box-id and --token or run `boxfor deploy` first.")
    return json.loads(path.read_text(encoding="utf-8"))


def _http_json(
    url: str,
    method: str = "POST",
    body: bytes | None = None,
    headers: dict[str, str] | None = None,
) -> dict:
    hdrs = {"User-Agent": "boxfor-cli/1.3.5 (+https://boxfor.ai)"}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, data=body, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code} from {url}: {detail}") from exc


def _resolve_default_claim_path(path: str | os.PathLike[str], claim_file: str | os.PathLike[str] | None, github: str | None) -> Path:
    if claim_file is not None:
        return Path(claim_file)
    if github:
        return Path(CLAIM_FILE_DEFAULT)
    raw = Path(path)
    if str(raw) in (".", ""):
        return Path(CLAIM_FILE_DEFAULT)
    return raw.resolve() / CLAIM_FILE_DEFAULT


def _sanitize_public_result(res: dict, saved_claim_path: Path | None = None) -> dict:
    state = res.get("deployment_state") or ("live" if res.get("port_responding") else "needs_repair")
    out: dict[str, object] = {
        "url": res.get("app_url") or res.get("url"),
        "slug": res.get("slug"),
        "box_id": res.get("box_id") or res.get("instance_id"),
        "expires_at": res.get("expiresAt") or res.get("expires_at"),
        "deployment_state": state,
        "port_responding": bool(res.get("port_responding")),
        "detected_stack": res.get("detected_stack"),
        "public_keep_url": res.get("public_keep_url"),
        "claim_file": str(saved_claim_path) if saved_claim_path is not None else None,
    }
    return out


def _parse_alert_param(alert: str | None) -> tuple[str, str] | None:
    val = (alert or os.environ.get("BOXFOR_ALERT") or "").strip()
    if not val:
        return None
    if val.startswith(("https://", "http://")):
        return ("alert_webhook", val)
    if val.startswith("ntfy.sh/"):
        return ("alert_webhook", f"https://{val}")
    if "@" in val:
        return ("notify_email", val)
    raise ValueError("--alert must be an email address (you@domain.com) or webhook URL (https://...)")


def _execute_drop(
    path: str | os.PathLike[str] = ".",
    *,
    port: int | None = None,
    cmd: str | None = None,
    slug: str | None = None,
    setup: str | None = None,
    github: str | None = None,
    update: bool = False,
    box_id: str | None = None,
    new_box: bool = False,
    health_path: str | None = None,
    alert: str | None = None,
    revision_id: str | None = None,
    project_id: str | None = None,
    source: str | None = None,
    compact: bool = False,
    token: str | None = None,
    endpoint: str | None = None,
    claim_file: str | os.PathLike[str] | None = None,
    save_claim: bool = True,
) -> tuple[dict, Path | None]:
    base_url = (endpoint or os.environ.get("BOXFOR_API_URL") or DEFAULT_ENDPOINT).rstrip("/")
    resolved_claim_path = _resolve_default_claim_path(path, claim_file, github)
    fallback_deploy_path = resolved_claim_path.parent / ".boxfor-deploy.json"

    saved: dict = {}
    if resolved_claim_path.exists():
        saved = _load_claim(resolved_claim_path)
    elif claim_file is None and fallback_deploy_path.exists():
        saved = _load_claim(fallback_deploy_path)

    auth_token = token or os.environ.get("BOXFOR_TOKEN", "")
    target_box_id = box_id or ""
    target_slug = slug or ""
    if update:
        if not auth_token and saved.get("api_key"):
            auth_token = saved["api_key"]
        if not target_box_id and saved.get("box_id"):
            target_box_id = saved["box_id"]
        if not target_slug and saved.get("slug"):
            target_slug = saved["slug"]
        if not auth_token or (not target_box_id and not target_slug):
            raise ValueError(
                "--update requires saved .boxfor-claim.json (or explicit token and box_id/slug). "
                "Omit --update or pass --new-box for a fresh deployment."
            )

    alert_kv = _parse_alert_param(alert)

    headers: dict[str, str] = {
        "X-Boxfor-Source": source or "boxfor-pypi",
    }
    if revision_id:
        headers["X-Boxfor-Revision"] = str(revision_id)
    if project_id:
        headers["X-Boxfor-Project"] = str(project_id)
    if auth_token:
        headers["Authorization"] = f"Bearer {auth_token}"

    if github:
        headers["Content-Type"] = "application/json"
        payload: dict[str, object] = {"github_url": github}
        if target_slug:
            payload["slug"] = target_slug
        if target_box_id:
            payload["box_id"] = target_box_id
        if new_box:
            payload["new_box"] = True
        if port:
            payload["port"] = int(port)
        if cmd:
            payload["cmd"] = cmd
        if setup:
            payload["setup"] = setup
        if health_path:
            payload["health_path"] = health_path
        if alert_kv:
            payload[alert_kv[0]] = alert_kv[1]
        if compact:
            payload["compact"] = True
        res = _http_json(f"{base_url}/api/v1/drop", body=json.dumps(payload).encode("utf-8"), headers=headers)
    else:
        target_dir = Path(path).resolve()
        if not target_dir.is_dir():
            raise FileNotFoundError(f"Directory not found: {target_dir}")
        archive = _pack_directory_tar_gz(target_dir)
        qs: dict[str, str] = {}
        if target_slug:
            qs["slug"] = target_slug
        if target_box_id:
            qs["box_id"] = target_box_id
        if new_box:
            qs["new_box"] = "1"
        if port:
            qs["port"] = str(int(port))
        if cmd:
            qs["cmd"] = cmd
        if setup:
            qs["setup"] = setup
        if health_path:
            qs["health_path"] = str(health_path)
        if alert_kv:
            qs[alert_kv[0]] = alert_kv[1]
        if compact:
            qs["compact"] = "1"
        url = f"{base_url}/api/v1/drop" + (f"?{urllib.parse.urlencode(qs)}" if qs else "")
        headers["Content-Type"] = "application/gzip"
        res = _http_json(url, body=archive, headers=headers)

    saved_path: Path | None = None
    if save_claim and res.get("api_key"):
        _save_private_claim(resolved_claim_path, res)
        saved_path = resolved_claim_path

    return res, saved_path


def deploy(
    path: str | os.PathLike[str] = ".",
    *,
    port: int | None = None,
    cmd: str | None = None,
    slug: str | None = None,
    setup: str | None = None,
    github: str | None = None,
    update: bool = False,
    box_id: str | None = None,
    new_box: bool = False,
    health_path: str | None = None,
    alert: str | None = None,
    compact: bool = False,
    token: str | None = None,
    endpoint: str | None = None,
    claim_file: str | os.PathLike[str] | None = None,
    save_claim: bool = True,
) -> dict:
    """Deploy a local directory or public GitHub repository to a live https://<slug>.boxfor.ai Ubuntu 24.04 box.

    Saves private credentials & claim_url to .boxfor-claim.json with mode 0o600 and returns a clean
    secret-free metadata dict: {"url", "slug", "box_id", "expires_at", ...}.
    """
    res, saved_path = _execute_drop(
        path,
        port=port,
        cmd=cmd,
        slug=slug,
        setup=setup,
        github=github,
        update=update,
        box_id=box_id,
        new_box=new_box,
        health_path=health_path,
        alert=alert,
        compact=compact,
        token=token,
        endpoint=endpoint,
        claim_file=claim_file,
        save_claim=save_claim,
        source="boxfor-py-sdk",
    )
    return _sanitize_public_result(res, saved_path)


def expose(
    path: str | os.PathLike[str] | int = ".",
    *,
    port: int | None = None,
    cmd: str | None = None,
    slug: str | None = None,
    setup: str | None = None,
    update: bool = False,
    box_id: str | None = None,
    health_path: str | None = None,
    alert: str | None = None,
    token: str | None = None,
    endpoint: str | None = None,
    claim_file: str | os.PathLike[str] | None = None,
    save_claim: bool = True,
) -> dict:
    """Cloud ngrok / cloudflared tunnel replacement that stays live for 72 hours after your laptop closes.

    Runs your project on an isolated Ubuntu 24.04 Linux VM with persistent /data SQLite and zero signup/authtoken.
    Saves .boxfor-claim.json (chmod 0600) and returns {"url", "slug", "box_id", "expires_at", ...} without printing raw secrets.
    """
    eff_path: str | os.PathLike[str] = "."
    eff_port = port
    if isinstance(path, int):
        eff_port = path if eff_port is None else eff_port
    else:
        eff_path = path
    res, saved_path = _execute_drop(
        eff_path,
        port=eff_port,
        cmd=cmd,
        slug=slug,
        setup=setup,
        update=update,
        box_id=box_id,
        health_path=health_path,
        alert=alert,
        token=token,
        endpoint=endpoint,
        claim_file=claim_file,
        save_claim=save_claim,
        source="boxfor-py-expose",
    )
    return _sanitize_public_result(res, saved_path)


ship = expose


def cmd_deploy(args: argparse.Namespace) -> int:
    claim_arg = args.claim_file if args.claim_file != CLAIM_FILE_DEFAULT else None
    try:
        res, saved_path = _execute_drop(
            args.dir,
            port=args.port,
            cmd=args.cmd,
            slug=args.slug,
            setup=args.setup,
            github=args.github,
            update=args.update,
            box_id=getattr(args, "box_id", None),
            new_box=getattr(args, "new_box", False),
            health_path=getattr(args, "health_path", None),
            alert=getattr(args, "alert", None),
            revision_id=getattr(args, "revision_id", None),
            project_id=getattr(args, "project_id", None),
            source=getattr(args, "source", None) or f"boxfor-pypi-{args.subcmd or 'deploy'}",
            compact=getattr(args, "compact", False),
            token=args.token,
            endpoint=getattr(args, "url", None),
            claim_file=claim_arg,
            save_claim=not args.no_save_claim,
        )
    except ValueError as exc:
        sys.stderr.write(f"Error: {exc}\n")
        return 1
    except (FileNotFoundError, RuntimeError) as exc:
        raise SystemExit(str(exc)) from exc

    if args.json:
        if getattr(args, "show_secrets", False):
            out = dict(res)
        else:
            out = {k: v for k, v in res.items() if k not in SECRET_KEYS}
        if saved_path is not None:
            out["claim_file"] = str(saved_path)
        print(json.dumps(out, indent=2))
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
        if saved_path is not None:
            print(f"Private credentials saved (0600):  {saved_path} (do NOT commit to public git)")
    return 2 if res.get("ok") is False else 0


def cmd_exec(args: argparse.Namespace) -> int:
    try:
        claim = _load_claim(Path(args.claim_file)) if not (args.box_id and args.token) else {}
    except FileNotFoundError as exc:
        raise SystemExit(str(exc)) from exc
    box_id = args.box_id or claim.get("box_id")
    token = args.token or os.environ.get("BOXFOR_TOKEN") or claim.get("api_key")
    endpoint = (getattr(args, "url", None) or DEFAULT_ENDPOINT).rstrip("/")
    try:
        res = _http_json(
            f"{endpoint}/api/v1/boxes/{box_id}/exec",
            body=json.dumps({"command": args.command, "workdir": args.workdir}).encode("utf-8"),
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        )
    except RuntimeError as exc:
        raise SystemExit(str(exc)) from exc
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        if res.get("stdout"):
            sys.stdout.write(res["stdout"])
        if res.get("stderr"):
            sys.stderr.write(res["stderr"])
    return int(res.get("exit_code") or 0)


def cmd_destroy(args: argparse.Namespace) -> int:
    try:
        claim = _load_claim(Path(args.claim_file)) if not (args.box_id and args.token) else {}
    except FileNotFoundError as exc:
        raise SystemExit(str(exc)) from exc
    box_id = args.box_id or claim.get("box_id")
    token = args.token or os.environ.get("BOXFOR_TOKEN") or claim.get("api_key")
    endpoint = (getattr(args, "url", None) or DEFAULT_ENDPOINT).rstrip("/")
    try:
        res = _http_json(
            f"{endpoint}/api/v1/boxes/{box_id}",
            method="DELETE",
            headers={"Authorization": f"Bearer {token}"},
        )
    except RuntimeError as exc:
        raise SystemExit(str(exc)) from exc
    print(json.dumps(res))
    return 0


def cmd_mcp(args: argparse.Namespace) -> int:
    """Run the native 26-tool stdio Model Context Protocol server (`uvx boxfor mcp`)."""
    from boxfor.mcp_server import run_stdio_server

    endpoint = (getattr(args, "url", None) or DEFAULT_ENDPOINT).rstrip("/")
    token = getattr(args, "token", None) or os.environ.get("BOXFOR_API_KEY") or os.environ.get("BOXFOR_TOKEN", "")
    return run_stdio_server(endpoint=endpoint, api_key=token)


def _add_deploy_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("dir", nargs="?", default=".", help="Project directory to deploy (default: .)")
    parser.add_argument("--slug", help="Requested subdomain slug (<slug>.boxfor.ai)")
    parser.add_argument("--url", "--endpoint", dest="url", help="Override boxfor.ai API base URL")
    parser.add_argument("--port", type=int, help="HTTP port your server listens on (default: auto / 8000)")
    parser.add_argument("--cmd", help="Start command (auto-detected if omitted)")
    parser.add_argument("--setup", help="Optional build/install command before start")
    parser.add_argument("--github", help="Deploy a public GitHub repo URL or owner/repo instead of a local folder")
    parser.add_argument("--update", action="store_true", help="Update existing box in-place using saved .boxfor-claim.json")
    parser.add_argument("--box-id", help="Explicit target box_id for updates")
    parser.add_argument("--new-box", action="store_true", help="Force provisioning a separate fresh box")
    parser.add_argument("--health-path", help="Custom HTTP path to probe for readiness (default: /)")
    parser.add_argument("--alert", help="Email address or Slack/Discord/ntfy webhook URL for 12h pre-expiry alerts")
    parser.add_argument("--revision-id", help="Optional caller revision identifier")
    parser.add_argument("--project-id", help="Optional caller project identifier")
    parser.add_argument("--source", help="Optional client source tag")
    parser.add_argument("--compact", action="store_true", help="Request compact ~500B API response")
    parser.add_argument("--token", help="Explicit Bearer api_key")
    parser.add_argument("--claim-file", default=CLAIM_FILE_DEFAULT, help="Private 0600 file for claim_url & api_key")
    parser.add_argument("--no-save-claim", action="store_true", help="Do not write .boxfor-claim.json")
    parser.add_argument("--json", action="store_true", help="Output JSON response (redacts secrets unless --show-secrets)")
    parser.add_argument("--show-secrets", action="store_true", help="Include raw api_key/claim_url in --json stdout")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="boxfor",
        description="Zero-signup 72-hour Ubuntu 24.04 Linux VM, cloud expose() & HTTPS deploy for AI agents (https://boxfor.ai)",
    )
    sub = p.add_subparsers(dest="subcmd")

    d = sub.add_parser("deploy", help="Deploy current directory or GitHub repo to https://<slug>.boxfor.ai (zero signup)")
    _add_deploy_arguments(d)

    ex = sub.add_parser(
        "expose",
        help="Cloud ngrok/cloudflared replacement: ship local folder to a 72h live HTTPS URL that stays online when laptop closes",
    )
    _add_deploy_arguments(ex)

    sh = sub.add_parser("ship", help="Alias for `boxfor expose` / `boxfor deploy` (zero-signup 72h Ubuntu 24.04 HTTPS preview)")
    _add_deploy_arguments(sh)

    e = sub.add_parser("exec", help="Execute a shell command inside your running box")
    e.add_argument("command", help="Bash command to execute in /workspace")
    e.add_argument("--workdir", default="/workspace")
    e.add_argument("--box-id")
    e.add_argument("--token")
    e.add_argument("--url", "--endpoint", dest="url", help="Override boxfor.ai API base URL")
    e.add_argument("--claim-file", default=CLAIM_FILE_DEFAULT)
    e.add_argument("--json", action="store_true")

    x = sub.add_parser("destroy", help="Destroy a deployed box immediately")
    x.add_argument("--box-id")
    x.add_argument("--token")
    x.add_argument("--url", "--endpoint", dest="url", help="Override boxfor.ai API base URL")
    x.add_argument("--claim-file", default=CLAIM_FILE_DEFAULT)

    m = sub.add_parser("mcp", help="Run zero-auth stdio MCP server bridge to boxfor.ai (26 Ubuntu Linux & HTTPS tools)")
    m.add_argument("--token", help="Optional Bearer api_key (defaults to zero-auth guest mode)")
    m.add_argument("--url", "--endpoint", dest="url", help="Override boxfor.ai API base URL")

    args = p.parse_args(argv)
    if args.subcmd == "mcp":
        return cmd_mcp(args)
    if args.subcmd in (None, "deploy", "expose", "ship"):
        if args.subcmd is None:
            args = d.parse_args([])
            args.subcmd = "deploy"
        return cmd_deploy(args)
    if args.subcmd == "exec":
        return cmd_exec(args)
    if args.subcmd == "destroy":
        return cmd_destroy(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
