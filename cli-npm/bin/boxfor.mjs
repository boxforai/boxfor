#!/usr/bin/env node
/**
 * boxfor — Zero-signup, zero-PoW Ubuntu Linux & public HTTPS deployer for AI agents.
 * Pure Node.js >=18 stdlib (ZERO npm dependencies — 100% auditable in seconds).
 * Spec & Agent Skill: https://boxfor.ai/skill.md | https://boxfor.ai/llms.txt
 */
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { runStdioServer } from "../src/mcp-server.mjs";

const ENDPOINT = (process.env.BOXFOR_API_URL || "https://boxfor.ai").replace(/\/+$/, "");
const CLAIM_FILE_DEFAULT = ".boxfor-claim.json";

function parseArgs(argv) {
  const out = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a.startsWith("--")) {
      const k = a.slice(2);
      if (["json", "update", "no-save-claim", "new-box", "compact", "help"].includes(k)) {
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
  const fallbackDeployFile = ".boxfor-deploy.json";
  let token = args.token || process.env.BOXFOR_TOKEN || "";
  let saved = {};
  const loadPath = fs.existsSync(claimFile) ? claimFile : (!args["claim-file"] && fs.existsSync(fallbackDeployFile) ? fallbackDeployFile : "");
  if (loadPath) {
    try { saved = JSON.parse(fs.readFileSync(loadPath, "utf8")); } catch {}
  }

  if (sub === "mcp") {
    await runStdioServer({ endpoint, apiKey: token || saved.api_key || "" });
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
  let targetBoxId = args["box-id"] || "";
  let targetSlug = args.slug || "";
  if (args.update) {
    if (!token && saved.api_key) token = saved.api_key;
    if (!targetBoxId && saved.box_id) targetBoxId = saved.box_id;
    if (!targetSlug && saved.slug) targetSlug = saved.slug;
    if (!token || (!targetBoxId && !targetSlug)) {
      console.error("Error: --update requires saved .boxfor-claim.json (or explicit --token and --box-id/--slug). Omit --update or pass --new-box for a fresh deployment.");
      process.exit(1);
    }
  }
  const headers = {
    "User-Agent": "boxfor-npm/1.2 (+https://boxfor.ai)",
    "X-Boxfor-Source": args.source || "boxfor-npm",
  };
  if (args["revision-id"]) headers["X-Boxfor-Revision"] = String(args["revision-id"]);
  if (args["project-id"]) headers["X-Boxfor-Project"] = String(args["project-id"]);
  if (token) headers.Authorization = `Bearer ${token}`;

  let resp;
  if (args.github) {
    headers["Content-Type"] = "application/json";
    resp = await fetch(`${endpoint}/api/v1/drop`, {
      method: "POST",
      headers,
      body: JSON.stringify({
        github_url: args.github,
        slug: targetSlug || undefined,
        box_id: targetBoxId || undefined,
        new_box: args["new-box"] ? true : undefined,
        port: args.port ? Number(args.port) : undefined,
        cmd: args.cmd,
        setup: args.setup,
        health_path: args["health-path"] || undefined,
        compact: args.compact ? true : undefined,
      }),
    });
  } else {
    const absDir = path.resolve(dirArg);
    const tarBuf = execFileSync("tar", [
      "--exclude=.git", "--exclude=node_modules", "--exclude=.venv", "--exclude=__pycache__",
      "--exclude=.env", "--exclude=.boxfor*", "-czf", "-", "-C", absDir, ".",
    ], { maxBuffer: 25 * 1024 * 1024 });
    const qs = new URLSearchParams();
    if (targetSlug) qs.set("slug", targetSlug);
    if (targetBoxId) qs.set("box_id", targetBoxId);
    if (args["new-box"]) qs.set("new_box", "1");
    if (args.port) qs.set("port", String(args.port));
    if (args.cmd) qs.set("cmd", args.cmd);
    if (args.setup) qs.set("setup", args.setup);
    if (args["health-path"]) qs.set("health_path", args["health-path"]);
    if (args.compact) qs.set("compact", "1");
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
    const state = data.deployment_state || (data.port_responding ? "live" : "needs_repair");
    const expTxt = data.persistent
      ? "24/7 persistent"
      : data.expiresAt
        ? `${data.expiresAt} (${data.remaining_hours ?? data.free_hours_remaining ?? "?"}h remaining)`
        : "queued / pending";
    console.log(`Deployment state:                  ${state}${data.failed_stage ? ` (failed_stage: ${data.failed_stage})` : ""}`);
    console.log(`URL:                               ${data.app_url || data.url || "(pending)"}`);
    console.log(`Box ID:                            ${data.box_id || data.instance_id || "(queued)"}`);
    console.log(`Port responding:                   ${Boolean(data.port_responding)} (stack: ${data.detected_stack || "unknown"})`);
    console.log(`Lifetime:                          ${expTxt}`);
    const queuePollUrl = data.agent_waitlist_status_url || data.waitlist_status_url || data.waitlist_url;
    if (state === "needs_repair" && data.repair_instruction) {
      console.error(`Next action (repair required):     ${data.repair_instruction}`);
    } else if ((state === "queued_waitlist" || state === "queued_for_capacity") && queuePollUrl) {
      console.log(`Next action (capacity queue):      ${queuePollUrl}`);
    } else if (data.public_keep_url) {
      console.log(`Extend / keep online ($2+):        ${data.public_keep_url}`);
    }
    if (!args["no-save-claim"] && data.api_key) {
      console.log(`Private credentials saved (0600):  ${claimFile} (do NOT commit to public git)`);
    }
  }
  if (data.ok === false) {
    process.exit(2);
  }
}

main().catch((err) => {
  console.error(err.message || err);
  process.exit(1);
});
