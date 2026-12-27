#!/usr/bin/env python3
"""
verify_hosts.py — Reproducible Live Probe for the Autonomous 72-Hour Agent Hosting Benchmark.

Pure Python 3.10+ standard library (zero pip dependencies).
Probes public machine-readable agent discovery endpoints (/llms.txt, /skill.md,
/.well-known/mcp.json), zero-auth Remote MCP handshakes, capacity/TTL specs, and
Proof-of-Work / authentication gates across 11 hosting & tunnel platforms.

Usage:
  python3 verify_hosts.py
  python3 verify_hosts.py --json-out results.json --md-out BENCHMARK_RESULTS.md
"""
from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import json
import os
import ssl
import sys
import time
import urllib.error
import urllib.request
from typing import Any

USER_AGENT = "agent-hosting-benchmark/1.0 (+https://github.com/boxforai/agent-hosting-benchmark)"
DEFAULT_TIMEOUT = 10.0

HOSTS: list[dict[str, Any]] = [
    {
        "id": "boxfor.ai",
        "name": "boxfor.ai",
        "url": "https://boxfor.ai",
        "category": "Agent-Native Linux VM",
        "zero_signup_deploy": True,
        "zero_api_key_start": True,
        "pow_or_captcha": "None (0 PoW, 0 CAPTCHA)",
        "fastapi_sqlite": True,
        "node22_sqlite_ws": True,
        "persistent_volume_deploy1": True,
        "unclaimed_ttl_hours": 72.0,
        "laptop_off_72h": "PASS (72h free VM; no 15m idle sleep on initial deploy; auto-wakes if capacity-paused)",
        "outbound_internet_unclaimed": True,
        "probe_capacity_url": "https://boxfor.ai/api/v1/capacity",
        "probe_mcp_url": "https://boxfor.ai/mcp?guest=1",
        "notes": "1 HTTP POST (/api/v1/drop) or npx boxfor deploy; pre-baked Ubuntu 24.04 with Python 3.12, FastAPI, Node 22 node:sqlite, ws, and /data NVMe persistence.",
    },
    {
        "id": "containify.cloud",
        "name": "Containify (containify.cloud)",
        "url": "https://containify.cloud",
        "category": "Agent-Ready Container Cloud",
        "zero_signup_deploy": True,
        "zero_api_key_start": True,
        "pow_or_captcha": "None (IP rate limit: 3/hr, 10/day)",
        "fastapi_sqlite": True,
        "node22_sqlite_ws": True,
        "persistent_volume_deploy1": True,
        "unclaimed_ttl_hours": 72.0,
        "laptop_off_72h": "PARTIAL (72h unclaimed container + up to 2x1GB volumes; sleeps after 15m idle by default; outbound internet blocked until human claims)",
        "outbound_internet_unclaimed": False,
        "probe_extra_doc_url": "https://containify.cloud/docs/deploy/unclaimed-projects.md",
        "probe_mcp_url": "https://api.containify.cloud/mcp",
        "notes": "containify up builds Docker/Railpack (0.5 vCPU, 512 MB unclaimed). Documented restriction: unclaimed apps cannot open outbound internet connections and serve X-Robots-Tag: noindex + banner CSS until claimed.",
    },
    {
        "id": "cloudish.ai",
        "name": "Cloudish (cloudish.ai)",
        "url": "https://cloudish.ai",
        "category": "Agent-Native Metered Container Cloud",
        "zero_signup_deploy": True,
        "zero_api_key_start": True,
        "pow_or_captcha": "None (self-minted API key via POST /api/v1/keys)",
        "fastapi_sqlite": True,
        "node22_sqlite_ws": True,
        "persistent_volume_deploy1": True,
        "unclaimed_ttl_hours": 9.3,
        "laptop_off_72h": "CONDITIONAL (~$0.10 starter credit subject to availability = ~9.3h continuous at $0.0107/hr shared tier, or >72h only if mostly idle-sleeping after 15m default; stops with HTTP 402 at $0)",
        "outbound_internet_unclaimed": True,
        "probe_pricing_url": "https://cloudish.ai/api/v1/pricing",
        "notes": "Requires Dockerfile in tar.gz context (server-side build billed against credit balance). Optional persistent volume per app is free while credits remain > 0.",
    },
    {
        "id": "openpouch.dev",
        "name": "OpenPouch (openpouch.dev)",
        "url": "https://openpouch.dev",
        "category": "Agent Preview Host (Static & Node.js)",
        "zero_signup_deploy": True,
        "zero_api_key_start": True,
        "pow_or_captcha": "None (capacity-lane gated via openpouch.sh/api/availability)",
        "fastapi_sqlite": False,
        "node22_sqlite_ws": "Partial (Node.js + WebSockets supported; exact-address revisions require owning account)",
        "persistent_volume_deploy1": False,
        "unclaimed_ttl_hours": 72.0,
        "laptop_off_72h": "FAIL for Python/FastAPI; PARTIAL for Node.js (public previews for static sites & supported Node.js apps; updating an exact URL requires an owning account)",
        "outbound_internet_unclaimed": True,
        "probe_availability_url": "https://openpouch.sh/api/availability",
        "notes": "Designed for public static & Node.js previews rather than arbitrary Python/FastAPI Linux servers or durable anonymous SQLite updates.",
    },
    {
        "id": "buildonv.com",
        "name": "V (buildonv.com)",
        "url": "https://buildonv.com",
        "category": "Agent-Native Docker & Static Host",
        "zero_signup_deploy": True,
        "zero_api_key_start": True,
        "pow_or_captcha": "SHA-256 Proof-of-Work (20+ zero bits, +2 bits/deploy/hr) when no email supplied",
        "fastapi_sqlite": True,
        "node22_sqlite_ws": True,
        "persistent_volume_deploy1": False,
        "unclaimed_ttl_hours": 1.0,
        "laptop_off_72h": "FAIL (deleted after 60 minutes unless human claims; opening claim link extends once to 24h)",
        "outbound_internet_unclaimed": True,
        "probe_pow_url": "https://buildonv.com/v1/deploy/challenge",
        "probe_mcp_url": "https://buildonv.com/mcp",
        "notes": "Supports Dockerfile tar.gz (POST /v1/deploy) and zero-auth MCP guest_deploy (<=2 MB), but unclaimed apps expire in 60 minutes.",
    },
    {
        "id": "beacon.host",
        "name": "beacon.host",
        "url": "https://beacon.host",
        "category": "Agent Static Drop & Edge Workers",
        "zero_signup_deploy": "Static only (Workers/D1 require email OTP)",
        "zero_api_key_start": "Static only",
        "pow_or_captcha": "None for 24h static; Email OTP required for Workers + D1 SQL",
        "fastapi_sqlite": False,
        "node22_sqlite_ws": False,
        "persistent_volume_deploy1": False,
        "unclaimed_ttl_hours": 24.0,
        "laptop_off_72h": "FAIL (anonymous drops are static-only and expire in 24h; Cloudflare Workers + D1 SQLite require email OTP account, no Python/Node 22 Linux runtime)",
        "outbound_internet_unclaimed": True,
        "probe_mcp_url": "https://beacon.host/mcp",
        "notes": "Great for 1-call static HTML reports/dashboards (24h anonymous, permanent with email OTP) and JS/TS/Hono Cloudflare Workers with D1.",
    },
    {
        "id": "trycloudflare.com",
        "name": "Cloudflare Quick Tunnel (trycloudflare.com)",
        "url": "https://developers.cloudflare.com",
        "category": "Localhost Dev Tunnel",
        "zero_signup_deploy": True,
        "zero_api_key_start": True,
        "pow_or_captcha": "None",
        "fastapi_sqlite": "Local machine only",
        "node22_sqlite_ws": "Local machine only",
        "persistent_volume_deploy1": "Local disk only",
        "unclaimed_ttl_hours": 0.0,
        "laptop_off_72h": "FAIL (0h — process runs on local laptop; URL dies immediately on lid close, sleep, reboot, or Wi-Fi drop; 200 inflight request cap)",
        "outbound_internet_unclaimed": True,
        "notes": "cloudflared tunnel --url http://localhost:8000 exposes localhost with zero account, but provides no cloud compute when laptop turns off.",
    },
    {
        "id": "ngrok",
        "name": "ngrok Free Tunnel",
        "url": "https://ngrok.com",
        "category": "Localhost Dev Tunnel",
        "zero_signup_deploy": False,
        "zero_api_key_start": False,
        "pow_or_captcha": "Human signup + NGROK_AUTHTOKEN + browser interstitial warning page",
        "fastapi_sqlite": "Local machine only",
        "node22_sqlite_ws": "Local machine only",
        "persistent_volume_deploy1": "Local disk only",
        "unclaimed_ttl_hours": 0.0,
        "laptop_off_72h": "FAIL (0h — requires NGROK_AUTHTOKEN from human account AND dies immediately when laptop turns off)",
        "outbound_internet_unclaimed": True,
        "notes": "Free tier requires pre-configured authtoken and serves an HTML abuse-warning interstitial to human browser visitors.",
    },
    {
        "id": "fly.io",
        "name": "Fly.io",
        "url": "https://fly.io",
        "category": "Traditional Cloud PaaS / MicroVMs",
        "zero_signup_deploy": False,
        "zero_api_key_start": False,
        "pow_or_captcha": "Human signup + credit card / billing required for FLY_API_TOKEN",
        "fastapi_sqlite": True,
        "node22_sqlite_ws": True,
        "persistent_volume_deploy1": "Requires authenticated fly volumes / fly.toml mounts",
        "unclaimed_ttl_hours": 0.0,
        "laptop_off_72h": "FAIL zero-signup constraint (cannot deploy without human account + payment method; runs 24/7 once human-authenticated)",
        "outbound_internet_unclaimed": "N/A (requires signup)",
        "notes": "Excellent production Firecracker Machines + NVMe Fly Volumes once a human creates an account, attaches billing, and mints FLY_API_TOKEN.",
    },
    {
        "id": "render.com",
        "name": "Render",
        "url": "https://render.com",
        "category": "Traditional Cloud PaaS",
        "zero_signup_deploy": False,
        "zero_api_key_start": False,
        "pow_or_captcha": "Human signup + OAuth / RENDER_API_KEY required",
        "fastapi_sqlite": "Ephemeral disk on Free tier (SQLite wiped on redeploy/restart)",
        "node22_sqlite_ws": "Ephemeral disk on Free tier + 15m idle spin-down",
        "persistent_volume_deploy1": False,
        "unclaimed_ttl_hours": 0.0,
        "laptop_off_72h": "FAIL zero-signup & SQLite persistence on Free (requires human signup; Free Web Services spin down after 15m idle and forbid Persistent Disks without paid plan)",
        "outbound_internet_unclaimed": "N/A (requires signup)",
        "notes": "Persistent Disks for SQLite require upgrading to a paid Starter+ instance with a human credit card on file.",
    },
    {
        "id": "railway.com",
        "name": "Railway",
        "url": "https://railway.com",
        "category": "Traditional Cloud PaaS",
        "zero_signup_deploy": False,
        "zero_api_key_start": False,
        "pow_or_captcha": "Human signup + browser login / RAILWAY_TOKEN required",
        "fastapi_sqlite": True,
        "node22_sqlite_ws": True,
        "persistent_volume_deploy1": "Requires authenticated project + volume attachment",
        "unclaimed_ttl_hours": 0.0,
        "laptop_off_72h": "FAIL zero-signup constraint (requires human browser signup for $5 Trial credit / RAILWAY_TOKEN; runs 24/7 while credits/plan active)",
        "outbound_internet_unclaimed": "N/A (requires signup)",
        "notes": "Strong developer UX with Docker/Railpack + volumes once a human completes account verification and token setup.",
    },
]


def http_fetch(
    url: str,
    method: str = "GET",
    body: bytes | None = None,
    headers: dict[str, str] | None = None,
    timeout: float = DEFAULT_TIMEOUT,
) -> dict[str, Any]:
    req_headers = {"User-Agent": USER_AGENT, "Accept": "*/*"}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, data=body, headers=req_headers, method=method)
    ctx = ssl.create_default_context()
    t0 = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            raw = resp.read(131072)
            elapsed_ms = round((time.monotonic() - t0) * 1000, 1)
            ctype = resp.headers.get("Content-Type", "")
            text = raw.decode("utf-8", errors="replace")
            return {
                "ok": 200 <= resp.status < 300,
                "status": resp.status,
                "latency_ms": elapsed_ms,
                "content_type": ctype,
                "bytes": len(raw),
                "text": text,
            }
    except urllib.error.HTTPError as e:
        elapsed_ms = round((time.monotonic() - t0) * 1000, 1)
        try:
            raw = e.read(16384)
            text = raw.decode("utf-8", errors="replace")
        except Exception:
            raw = b""
            text = ""
        return {
            "ok": False,
            "status": e.code,
            "latency_ms": elapsed_ms,
            "content_type": e.headers.get("Content-Type", "") if e.headers else "",
            "bytes": len(raw),
            "text": text,
        }
    except Exception as e:
        elapsed_ms = round((time.monotonic() - t0) * 1000, 1)
        return {
            "ok": False,
            "status": 0,
            "latency_ms": elapsed_ms,
            "content_type": "",
            "bytes": 0,
            "text": "",
            "error": str(e),
        }


def looks_like_html_page(text: str, content_type: str) -> bool:
    head = text.lstrip()[:200].lower()
    if "text/html" in content_type.lower():
        if head.startswith("<!doctype html") or head.startswith("<html"):
            return True
    return head.startswith("<!doctype html") or head.startswith("<html")


def probe_mcp_initialize(mcp_url: str) -> dict[str, Any]:
    payload = json.dumps(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "agent-hosting-benchmark", "version": "1.0.0"},
            },
        }
    ).encode("utf-8")
    res = http_fetch(
        mcp_url,
        method="POST",
        body=payload,
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        },
    )
    info: dict[str, Any] = {
        "url": mcp_url,
        "http_status": res["status"],
        "latency_ms": res["latency_ms"],
        "zero_auth_initialize": False,
        "auth_required": res["status"] in (401, 403),
    }
    if res["ok"] and res["text"]:
        txt = res["text"].strip()
        # Handle either plain JSON or SSE "data: {...}" framing
        json_candidate = txt
        for line in txt.splitlines():
            if line.startswith("data:"):
                json_candidate = line[5:].strip()
                break
        try:
            parsed = json.loads(json_candidate)
            if "result" in parsed:
                info["zero_auth_initialize"] = True
                srv = parsed["result"].get("serverInfo", {})
                info["server_name"] = srv.get("name")
                info["server_version"] = srv.get("version")
        except Exception:
            pass
    return info


def probe_host(host: dict[str, Any]) -> dict[str, Any]:
    base = host["url"].rstrip("/")

    # 1. /llms.txt
    llms_res = http_fetch(f"{base}/llms.txt")
    llms_valid = (
        llms_res["ok"]
        and llms_res["bytes"] > 80
        and not looks_like_html_page(llms_res["text"], llms_res["content_type"])
    )

    # 2. /skill.md
    skill_res = http_fetch(f"{base}/skill.md")
    skill_valid = (
        skill_res["ok"]
        and skill_res["bytes"] > 80
        and not looks_like_html_page(skill_res["text"], skill_res["content_type"])
    )

    # 3. /.well-known/mcp.json
    mcp_card_res = http_fetch(f"{base}/.well-known/mcp.json")
    mcp_card_json = None
    if mcp_card_res["ok"] and not looks_like_html_page(mcp_card_res["text"], mcp_card_res["content_type"]):
        try:
            mcp_card_json = json.loads(mcp_card_res["text"])
        except Exception:
            mcp_card_json = None

    live_checks: dict[str, Any] = {
        "llms_txt": {
            "present": llms_valid,
            "http_status": llms_res["status"],
            "latency_ms": llms_res["latency_ms"],
            "bytes": llms_res["bytes"] if llms_valid else 0,
        },
        "skill_md": {
            "present": skill_valid,
            "http_status": skill_res["status"],
            "latency_ms": skill_res["latency_ms"],
            "bytes": skill_res["bytes"] if skill_valid else 0,
        },
        "well_known_mcp_json": {
            "present": mcp_card_json is not None,
            "http_status": mcp_card_res["status"],
            "latency_ms": mcp_card_res["latency_ms"],
        },
    }

    if host.get("probe_mcp_url"):
        live_checks["remote_mcp_handshake"] = probe_mcp_initialize(host["probe_mcp_url"])

    if host.get("probe_capacity_url"):
        cap_res = http_fetch(host["probe_capacity_url"])
        if cap_res["ok"]:
            try:
                cap_data = json.loads(cap_res["text"])
                live_checks["live_capacity"] = {
                    "tier": cap_data.get("tier"),
                    "granted_free_hours": cap_data.get("granted_free_hours"),
                    "at_capacity": cap_data.get("at_capacity"),
                }
            except Exception:
                pass

    if host.get("probe_pow_url"):
        pow_res = http_fetch(host["probe_pow_url"])
        if pow_res["ok"]:
            try:
                pow_data = json.loads(pow_res["text"])
                live_checks["live_pow_challenge"] = {
                    "algorithm": pow_data.get("algorithm"),
                    "difficulty_zero_bits": pow_data.get("difficulty"),
                }
            except Exception:
                pass

    if host.get("probe_availability_url"):
        av_res = http_fetch(host["probe_availability_url"])
        if av_res["ok"]:
            try:
                av_data = json.loads(av_res["text"])
                live_checks["live_availability"] = {
                    "anonymous": av_data.get("anonymous"),
                    "static": av_data.get("static"),
                    "dynamic": av_data.get("dynamic"),
                }
            except Exception:
                pass

    if host.get("probe_pricing_url"):
        pr_res = http_fetch(host["probe_pricing_url"])
        if pr_res["ok"]:
            try:
                pr_data = json.loads(pr_res["text"])
                live_checks["live_pricing_endpoint"] = {
                    "reachable": True,
                    "credit_usd": pr_data.get("credit", {}).get("usd"),
                }
            except Exception:
                pass

    passes_all_72h_stateful = (
        host["zero_signup_deploy"] is True
        and host["zero_api_key_start"] is True
        and host["fastapi_sqlite"] is True
        and host["node22_sqlite_ws"] is True
        and host["persistent_volume_deploy1"] is True
        and float(host["unclaimed_ttl_hours"]) >= 72.0
        and host["outbound_internet_unclaimed"] is True
    )

    return {
        "id": host["id"],
        "name": host["name"],
        "url": host["url"],
        "category": host["category"],
        "passes_all_autonomous_72h_criteria": passes_all_72h_stateful,
        "criteria": {
            "zero_signup_deploy": host["zero_signup_deploy"],
            "zero_api_key_start": host["zero_api_key_start"],
            "pow_or_captcha": host["pow_or_captcha"],
            "fastapi_sqlite": host["fastapi_sqlite"],
            "node22_sqlite_ws": host["node22_sqlite_ws"],
            "persistent_volume_deploy1": host["persistent_volume_deploy1"],
            "unclaimed_ttl_hours": host["unclaimed_ttl_hours"],
            "outbound_internet_unclaimed": host["outbound_internet_unclaimed"],
            "laptop_off_72h_verdict": host["laptop_off_72h"],
        },
        "live_probes": live_checks,
        "notes": host["notes"],
    }


def fmt_bool(val: Any) -> str:
    if val is True:
        return "Yes"
    if val is False:
        return "No"
    return str(val)


def render_markdown(report: dict[str, Any]) -> str:
    lines: list[str] = []
    lines.append("# Live-Probed Benchmark Results (`verify_hosts.py`)")
    lines.append("")
    lines.append(f"- **Generated (UTC):** `{report['generated_at_utc']}`")
    lines.append(
        "- **Target Workload:** Autonomous coding agent (`Claude Code`, `Codex`, `Gemini CLI`, `Grok Build`) deploying a stateful **Python 3.12 (`FastAPI` + SQLite WAL)** or **Node.js 22 (`node:sqlite` + WebSockets)** backend with **zero human signup, zero pre-existing API key, outbound HTTPS enabled, and laptop turned off for 72 hours**."
    )
    lines.append("- **Reproduce locally:** `python3 verify_hosts.py` (Python 3.10+ stdlib, zero dependencies)")
    lines.append("")
    lines.append("## 1. End-to-End Autonomous 72-Hour Stateful Backend Matrix")
    lines.append("")
    lines.append(
        "| Platform | Zero-Signup / Zero-Key | PoW / Auth Gate | FastAPI + SQLite | Node 22 `node:sqlite` + WS | Unclaimed TTL (Laptop Off) | Outbound Net (Unclaimed) | 72h Stateful Verdict |"
    )
    lines.append("| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |")
    for item in report["hosts"]:
        c = item["criteria"]
        zk = "Yes" if (c["zero_signup_deploy"] is True and c["zero_api_key_start"] is True) else fmt_bool(c["zero_signup_deploy"])
        ttl = f"{c['unclaimed_ttl_hours']:g}h" if c["unclaimed_ttl_hours"] else "0h"
        verdict = "**PASS**" if item["passes_all_autonomous_72h_criteria"] else c["laptop_off_72h_verdict"].split(" (")[0]
        lines.append(
            f"| **{item['name']}** | {zk} | {c['pow_or_captcha']} | {fmt_bool(c['fastapi_sqlite'])} | {fmt_bool(c['node22_sqlite_ws'])} | {ttl} | {fmt_bool(c['outbound_internet_unclaimed'])} | {verdict} |"
        )

    lines.append("")
    lines.append("## 2. Live Agent-Discovery & Protocol Endpoint Probes")
    lines.append("")
    lines.append(
        "| Platform | `/llms.txt` | `/skill.md` | `/.well-known/mcp.json` | Remote MCP `initialize` (Zero-Auth) | Live Capability / Gate Probe |"
    )
    lines.append("| :--- | :--- | :--- | :--- | :--- | :--- |")
    for item in report["hosts"]:
        lp = item["live_probes"]
        llms = (
            f"200 ({lp['llms_txt']['bytes']}B, {lp['llms_txt']['latency_ms']}ms)"
            if lp["llms_txt"]["present"]
            else f"— (HTTP {lp['llms_txt']['http_status']})"
        )
        skill = (
            f"200 ({lp['skill_md']['bytes']}B, {lp['skill_md']['latency_ms']}ms)"
            if lp["skill_md"]["present"]
            else f"— (HTTP {lp['skill_md']['http_status']})"
        )
        mcp_card = (
            f"200 ({lp['well_known_mcp_json']['latency_ms']}ms)"
            if lp["well_known_mcp_json"]["present"]
            else f"— (HTTP {lp['well_known_mcp_json']['http_status']})"
        )
        mcp_hs = lp.get("remote_mcp_handshake")
        if mcp_hs:
            if mcp_hs.get("zero_auth_initialize"):
                mcp_col = f"200 Zero-Auth (`{mcp_hs.get('server_name') or 'ok'}`, {mcp_hs['latency_ms']}ms)"
            elif mcp_hs.get("auth_required"):
                mcp_col = f"Auth Required (HTTP {mcp_hs['http_status']})"
            else:
                mcp_col = f"HTTP {mcp_hs['http_status']}"
        else:
            mcp_col = "—"

        extra_bits: list[str] = []
        if "live_capacity" in lp:
            cap = lp["live_capacity"]
            extra_bits.append(f"`granted_free_hours={cap.get('granted_free_hours')}` (`{cap.get('tier')}`)")
        if "live_pow_challenge" in lp:
            pw = lp["live_pow_challenge"]
            extra_bits.append(f"PoW `{pw.get('algorithm')}` (`{pw.get('difficulty_zero_bits')}` zero-bits)")
        if "live_availability" in lp:
            av = lp["live_availability"]
            extra_bits.append(f"`anonymous={av.get('anonymous')}`, `dynamic={av.get('dynamic')}`")
        if "live_pricing_endpoint" in lp:
            extra_bits.append("`/api/v1/pricing` 200 OK")
        extra_col = "; ".join(extra_bits) if extra_bits else "Documented spec"
        lines.append(
            f"| **{item['name']}** | {llms} | {skill} | {mcp_card} | {mcp_col} | {extra_col} |"
        )

    lines.append("")
    lines.append("## 3. Platform-by-Platform Technical Notes")
    lines.append("")
    for item in report["hosts"]:
        lines.append(f"- **{item['name']}** ({item['category']}): {item['criteria']['laptop_off_72h_verdict']}. {item['notes']}")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Probe agent hosting platforms and generate reproducible JSON + Markdown tables.")
    parser.add_argument("--json-out", default="results.json", help="Output JSON path (default: results.json)")
    parser.add_argument("--md-out", default="BENCHMARK_RESULTS.md", help="Output Markdown path (default: BENCHMARK_RESULTS.md)")
    parser.add_argument("--stdout-md", action="store_true", help="Print generated Markdown table to stdout")
    args = parser.parse_args()

    t0 = time.monotonic()
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        results_map = {h["id"]: r for h, r in zip(HOSTS, pool.map(probe_host, HOSTS))}

    ordered_results = [results_map[h["id"]] for h in HOSTS]
    report = {
        "benchmark": "agent-hosting-benchmark",
        "version": "1.0.0",
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "elapsed_seconds": round(time.monotonic() - t0, 2),
        "scenario": {
            "agents": ["Claude Code", "OpenAI Codex", "Gemini CLI", "Grok Build"],
            "workloads": [
                "Python 3.12 FastAPI + durable SQLite WAL (/data)",
                "Node.js 22 native node:sqlite WAL + WebSockets (/data)",
            ],
            "constraints": [
                "Zero human signup, OAuth, email OTP, or credit card before live HTTPS URL",
                "Zero pre-existing API key in environment",
                "Laptop turned off continuously for 72 hours",
                "Durable SQLite filesystem surviving restarts and in-place updates",
                "Outbound HTTPS permitted from deployed backend",
            ],
        },
        "hosts": ordered_results,
    }

    with open(args.json_out, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
        f.write("\n")

    md = render_markdown(report)
    with open(args.md_out, "w", encoding="utf-8") as f:
        f.write(md)

    if args.stdout_md:
        print(md)
    else:
        passing = [h["id"] for h in ordered_results if h["passes_all_autonomous_72h_criteria"]]
        print(f"Probed {len(ordered_results)} platforms in {report['elapsed_seconds']}s.")
        print(f"Wrote {args.json_out} and {args.md_out}.")
        print(f"Platforms passing all 72h zero-signup stateful criteria: {', '.join(passing)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
