#!/usr/bin/env node
/**
 * boxfor — Zero-signup, zero-PoW Ubuntu Linux & public HTTPS deployer for AI agents.
 * Pure Node.js >=18 stdlib (ZERO npm dependencies — 100% auditable in seconds).
 * Spec & Agent Skill: https://boxfor.ai/skill.md | https://boxfor.ai/llms.txt
 */
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import readline from "node:readline";

const ENDPOINT = (process.env.BOXFOR_API_URL || "https://boxfor.ai").replace(/\/+$/, "");
const CLAIM_FILE_DEFAULT = ".boxfor-claim.json";

function parseArgs(argv) {
  const out = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a.startsWith("--")) {
      const k = a.slice(2);
      if (["json", "update", "no-save-claim", "help"].includes(k)) {
        out[k] = true;
      } else {
        out[k] = argv[++i];
      }
    } else if (a === "-h") {
      out.help = true;
    } else {
      out._.push(a);
    }
  }
  return out;
}

function saveClaim(filePath, res) {
  const payload = {
    box_id: res.box_id,
    slug: res.slug,
    app_url: res.app_url,
    claim_url: res.claim_url,
    api_key: res.api_key,
    mcp_url: res.mcp_url,
    expiresAt: res.expiresAt,
  };
  fs.writeFileSync(filePath, JSON.stringify(payload, null, 2) + "\n", { mode: 0o600 });
  try { fs.chmodSync(filePath, 0o600); } catch {}
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  const sub = args._[0] || "deploy";
  if (args.help) {
    console.log("Usage:\n  npx boxfor mcp [--token bl_live_...]   # Run zero-auth stdio MCP server (23 Linux & HTTPS tools)\n  npx boxfor deploy [dir] [--slug name] [--port 8000] [--cmd '...'] [--github owner/repo] [--update] [--json]\n  npx boxfor exec '<command>'\n  npx boxfor destroy");
    return;
  }

  const endpoint = (args.url || args.endpoint || ENDPOINT).replace(/\/+$/, "");
  const claimFile = args["claim-file"] || CLAIM_FILE_DEFAULT;
  let token = args.token || process.env.BOXFOR_TOKEN || "";
  let saved = {};
  if (fs.existsSync(claimFile)) {
    try { saved = JSON.parse(fs.readFileSync(claimFile, "utf8")); } catch {}
  }

  if (sub === "mcp") {
    const mcpUrl = token ? `${endpoint}/mcp?token=${encodeURIComponent(token)}` : `${endpoint}/mcp?guest=1`;
    let sessionId = "";
    const rl = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });
    for await (const rawLine of rl) {
      const line = rawLine.trim();
      if (!line) continue;
      const hdrs = {
        "Content-Type": "application/json",
        Accept: "application/json, text/event-stream",
        "User-Agent": "boxfor-mcp-stdio/1.1 (+https://boxfor.ai)",
      };
      if (sessionId) hdrs["Mcp-Session-Id"] = sessionId;
      try {
        const r = await fetch(mcpUrl, { method: "POST", headers: hdrs, body: line });
        const sid = r.headers.get("mcp-session-id");
        if (sid) sessionId = sid;
        const body = (await r.text()).trim();
        if (body) process.stdout.write(body + "\n");
      } catch (err) {
        let msgId = null;
        try { msgId = JSON.parse(line).id ?? null; } catch {}
        if (msgId !== null && msgId !== undefined) {
          process.stdout.write(JSON.stringify({ jsonrpc: "2.0", id: msgId, error: { code: -32000, message: String(err.message || err) } }) + "\n");
        }
      }
    }
    return;
  }

  if (sub === "exec") {
    const cmd = args._[1];
    const boxId = args["box-id"] || saved.box_id;
    token = token || saved.api_key;
    if (!boxId || !token || !cmd) throw new Error("Usage: boxfor exec '<command>' (requires .boxfor-claim.json or --box-id & --token)");
    const r = await fetch(`${endpoint}/api/v1/boxes/${boxId}/exec`, {
      method: "POST",
      headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json", "User-Agent": "boxfor-npm/1.0" },
      body: JSON.stringify({ command: cmd, workdir: args.workdir || "/workspace" }),
    });
    const d = await r.json();
    if (args.json) console.log(JSON.stringify(d, null, 2));
    else {
      if (d.stdout) process.stdout.write(d.stdout);
      if (d.stderr) process.stderr.write(d.stderr);
    }
    process.exit(d.exit_code || 0);
  }

  if (sub === "destroy") {
    const boxId = args["box-id"] || saved.box_id;
    token = token || saved.api_key;
    const r = await fetch(`${endpoint}/api/v1/boxes/${boxId}`, {
      method: "DELETE",
      headers: { Authorization: `Bearer ${token}`, "User-Agent": "boxfor-npm/1.0" },
    });
    console.log(await r.text());
    return;
  }

  const dirArg = sub === "deploy" ? (args._[1] || ".") : sub;
  if (!token && args.update && saved.api_key) token = saved.api_key;
  const headers = { "User-Agent": "boxfor-npm/1.0 (+https://boxfor.ai)" };
  if (token) headers.Authorization = `Bearer ${token}`;

  let resp;
  if (args.github) {
    headers["Content-Type"] = "application/json";
    resp = await fetch(`${endpoint}/api/v1/drop`, {
      method: "POST",
      headers,
      body: JSON.stringify({ github_url: args.github, slug: args.slug, port: args.port ? Number(args.port) : undefined, cmd: args.cmd, setup: args.setup }),
    });
  } else {
    const absDir = path.resolve(dirArg);
    const tarBuf = execFileSync("tar", [
      "--exclude=.git", "--exclude=node_modules", "--exclude=.venv", "--exclude=__pycache__",
      "--exclude=.env", "--exclude=.boxfor-claim.json", "-czf", "-", "-C", absDir, ".",
    ], { maxBuffer: 25 * 1024 * 1024 });
    const qs = new URLSearchParams();
    if (args.slug) qs.set("slug", args.slug);
    if (args.port) qs.set("port", String(args.port));
    if (args.cmd) qs.set("cmd", args.cmd);
    if (args.setup) qs.set("setup", args.setup);
    const url = `${endpoint}/api/v1/drop` + (qs.toString() ? `?${qs.toString()}` : "");
    headers["Content-Type"] = "application/gzip";
    resp = await fetch(url, { method: "POST", headers, body: tarBuf });
  }

  const text = await resp.text();
  if (!resp.ok) {
    console.error(`HTTP ${resp.status}: ${text}`);
    process.exit(1);
  }
  const data = JSON.parse(text);
  if (!args["no-save-claim"] && data.api_key) saveClaim(claimFile, data);

  if (args.json) {
    console.log(JSON.stringify(data, null, 2));
  } else {
    console.log(`Live URL (72h free, non-sleeping): ${data.app_url}`);
    console.log(`Port responding:                   ${data.port_responding} (stack: ${data.detected_stack})`);
    if (data.claim_url) console.log(`Keep running 24/7 ($39/mo flat):   ${data.claim_url}`);
    if (!args["no-save-claim"]) console.log(`Private credentials saved (0600):  ${claimFile} (do NOT commit to public git)`);
  }
}

main().catch((err) => {
  console.error(err.message || err);
  process.exit(1);
});
