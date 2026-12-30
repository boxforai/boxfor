#!/usr/bin/env node
/**
 * boxfor — Zero-signup, zero-PoW Ubuntu Linux & public HTTPS deployer for AI agents.
 * Pure Node.js >=18 stdlib (ZERO npm dependencies — 100% auditable in seconds).
 * Spec & Agent Skill: https://boxfor.ai/skill.md | https://boxfor.ai/llms.txt
 */
import fs from "node:fs";
import { CLAIM_FILE_DEFAULT, DEFAULT_ENDPOINT, executeDrop, sanitizePublicResult, scrubSecretText } from "../src/index.mjs";
import { runStdioServer } from "../src/mcp-server.mjs";

const DEPLOY_SUBCOMMANDS = new Set(["deploy", "expose", "ship"]);
const BOOL_FLAGS = new Set(["json", "update", "no-save-claim", "new-box", "compact", "help", "show-secrets"]);

function parseArgs(argv) {
  const out = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a.startsWith("--")) {
      const eq = a.indexOf("=");
      if (eq > 2) {
        out[a.slice(2, eq)] = a.slice(eq + 1);
      } else {
        const k = a.slice(2);
        if (BOOL_FLAGS.has(k)) {
          out[k] = true;
        } else {
          out[k] = argv[++i];
        }
      }
    } else if (a === "-h") {
      out.help = true;
    } else {
      out._.push(a);
    }
  }
  return out;
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  const sub = args._[0] || "deploy";
  if (args.help) {
    console.log(
      [
        "Usage:",
        "  npx boxfor expose [dir] [--slug name] [--port 3000] [--cmd '...'] [--update] [--json]",
        "  npx boxfor ship   [dir] [--slug name] [--port 3000] [--cmd '...'] [--update] [--json]",
        "  npx boxfor deploy [dir] [--slug name] [--port 8000] [--cmd '...'] [--github owner/repo] [--update] [--json]",
        "  npx boxfor mcp [--token bl_live_...]   # Run zero-auth stdio MCP server (26 Ubuntu Linux & HTTPS tools)",
        "  npx boxfor exec '<command>'",
        "  npx boxfor destroy",
      ].join("\n")
    );
    return;
  }

  const endpoint = (args.url || args.endpoint || DEFAULT_ENDPOINT).replace(/\/+$/, "");
  const claimFile = args["claim-file"] || CLAIM_FILE_DEFAULT;
  const fallbackDeployFile = ".boxfor-deploy.json";
  let token = args.token || process.env.BOXFOR_TOKEN || "";
  let saved = {};
  const loadPath = fs.existsSync(claimFile)
    ? claimFile
    : !args["claim-file"] && fs.existsSync(fallbackDeployFile)
      ? fallbackDeployFile
      : "";
  if (loadPath) {
    try {
      saved = JSON.parse(fs.readFileSync(loadPath, "utf8"));
    } catch {}
  }

  if (sub === "mcp") {
    await runStdioServer({ endpoint, apiKey: token || saved.api_key || "" });
    return;
  }

  if (sub === "exec") {
    const cmd = args._[1];
    const boxId = args["box-id"] || saved.box_id;
    token = token || saved.api_key;
    if (!boxId || !token || !cmd) {
      throw new Error("Usage: boxfor exec '<command>' (requires .boxfor-claim.json or --box-id & --token)");
    }
    const r = await fetch(`${endpoint}/api/v1/boxes/${boxId}/exec`, {
      method: "POST",
      headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json", "User-Agent": "boxfor-npm/1.3.6" },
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
      headers: { Authorization: `Bearer ${token}`, "User-Agent": "boxfor-npm/1.3.6" },
    });
    console.log(await r.text());
    return;
  }

  const isExplicitSub = DEPLOY_SUBCOMMANDS.has(sub);
  const dirArg = isExplicitSub ? args._[1] || "." : sub;
  const subTag = isExplicitSub ? sub : "deploy";

  const { data, savedClaimPath } = await executeDrop({
    dir: dirArg,
    slug: args.slug,
    boxId: args["box-id"],
    newBox: Boolean(args["new-box"]),
    port: args.port ? Number(args.port) : undefined,
    cmd: args.cmd,
    setup: args.setup,
    github: args.github,
    update: Boolean(args.update),
    healthPath: args["health-path"],
    revisionId: args["revision-id"],
    projectId: args["project-id"],
    source: args.source || `boxfor-npm-${subTag}`,
    compact: Boolean(args.compact),
    token: args.token,
    endpoint,
    claimFile: args["claim-file"] || undefined,
    saveClaim: !args["no-save-claim"],
  });

  const publicOut = sanitizePublicResult(data, savedClaimPath, { showSecrets: Boolean(args["show-secrets"]) });

  if (args.json) {
    console.log(JSON.stringify(publicOut, null, 2));
  } else {
    const state = publicOut.deployment_state;
    const expTxt = data.persistent
      ? "24/7 persistent"
      : publicOut.expiresAt
        ? `${publicOut.expiresAt} (${data.remaining_hours ?? data.free_hours_remaining ?? "?"}h remaining)`
        : "queued / pending";
    console.log(`Deployment state:                  ${state}${publicOut.failed_stage ? ` (failed_stage: ${publicOut.failed_stage})` : ""}`);
    console.log(`URL:                               ${publicOut.app_url || "(pending)"}`);
    if (publicOut.agent_line) {
      console.log(publicOut.agent_line);
    }
    console.log(`Box ID:                            ${publicOut.box_id || "(queued)"}`);
    console.log(`Port responding:                   ${Boolean(publicOut.port_responding)} (stack: ${publicOut.detected_stack || "unknown"})`);
    console.log(`Lifetime:                          ${expTxt}`);
    const rawQueueUrl = data.agent_waitlist_status_url || data.waitlist_status_url || data.waitlist_url || "";
    const queuePollUrl = rawQueueUrl ? scrubSecretText(String(rawQueueUrl), data) : "";
    if (state === "needs_repair" && publicOut.repair_instruction) {
      console.log(`Next action (repair required):     ${publicOut.repair_instruction}`);
    } else if ((state === "queued_waitlist" || state === "queued_for_capacity") && queuePollUrl) {
      console.log(`Next action (capacity queue):      ${queuePollUrl}`);
    } else if (publicOut.public_keep_url) {
      console.log(`Extend / keep online ($2+):        ${publicOut.public_keep_url}`);
    }
    if (publicOut.claim_file) {
      console.log(`Private credentials saved (0600):  ${publicOut.claim_file} (do NOT commit to public git)`);
    }
  }

  if (publicOut.deployment_state !== "live") {
    process.exit(2);
  }
}

main().catch((err) => {
  console.error(err.message || err);
  process.exit(1);
});
