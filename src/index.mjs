/**
 * boxfor — Zero-signup Ubuntu 24.04 Linux VM, cloud expose() & public HTTPS SDK for Node.js & AI agents.
 * Pure Node.js >=18 stdlib (zero external npm dependencies).
 */
import fs from "node:fs";
import path from "node:path";
import { BoxforComputeClient } from "./client.mjs";
import { packDirectoryTarGz } from "./tar.mjs";
import { SERVER_VERSION } from "./tools.mjs";

export const DEFAULT_ENDPOINT = (process.env.BOXFOR_API_URL || "https://boxfor.ai").replace(/\/+$/, "");
export const CLAIM_FILE_DEFAULT = ".boxfor-claim.json";
export const SECRET_KEYS = new Set(["api_key", "claim_url", "keep_url", "token", "mcp_url", "save_app_url", "claimUrl"]);

function extractUrlPath(rawUrl) {
  if (!rawUrl || typeof rawUrl !== "string") return "";
  try {
    const p = new URL(rawUrl).pathname || "";
    if (p.length > 1 && !p.startsWith("/keep/") && !p.startsWith("/wake/")) return p;
  } catch {}
  return "";
}

export function isSafePublicKeepUrl(keepUrl, data = {}) {
  if (!keepUrl || typeof keepUrl !== "string") return false;
  if (keepUrl.includes("/claim/") || keepUrl.includes("token=") || keepUrl.includes("api_key=")) return false;
  if (/bl_(?:live|test)_[A-Za-z0-9_-]+/.test(keepUrl)) return false;
  for (const k of [data.api_key, data.token, data.claim_url, data.claimUrl, data.save_app_url]) {
    if (k && typeof k === "string" && keepUrl.includes(k)) return false;
  }
  const cp = extractUrlPath(data.claim_url || data.claimUrl || data.save_app_url);
  if (cp && keepUrl.includes(cp)) return false;
  return true;
}

export function scrubSecretText(text, data = {}) {
  if (!text || typeof text !== "string") return "";
  let out = text;
  const urlSecrets = [data.claim_url, data.claimUrl, data.save_app_url];
  if (data.mcp_url && typeof data.mcp_url === "string" && (data.mcp_url.includes("token=") || data.mcp_url.includes("api_key="))) {
    urlSecrets.push(data.mcp_url);
  }
  if (data.keep_url && data.keep_url !== data.public_keep_url && !isSafePublicKeepUrl(data.keep_url, data)) {
    urlSecrets.push(data.keep_url);
  }
  for (const u of urlSecrets) {
    if (u && typeof u === "string") {
      out = out.split(u).join(".boxfor-claim.json");
      const cp = extractUrlPath(u);
      if (cp) out = out.split(cp).join(".boxfor-claim.json");
    }
  }
  for (const k of [data.api_key, data.token]) {
    if (k && typeof k === "string") {
      out = out.split(k).join("<api_key>");
    }
  }
  out = out.replace(/https?:\/\/[^\s"'<>]+\/claim\/[^\s"'<>]+/g, ".boxfor-claim.json");
  out = out.replace(/bl_(?:live|test)_[A-Za-z0-9_-]+/g, "<api_key>");
  return out;
}

export function extractAgentLine(data = {}) {
  let raw = "";
  if (typeof data.agent_line === "string" && data.agent_line.trim()) {
    raw = data.agent_line.trim();
  } else if (Array.isArray(data.operational_advice) && data.operational_advice[0] && typeof data.operational_advice[0] === "object") {
    const a0 = data.operational_advice[0];
    raw = String(a0.detail || a0.message || "").trim();
  }
  return raw ? scrubSecretText(raw, data) : "";
}

export function savePrivateClaim(filePath, data, { isUpdate = false } = {}) {
  let absPath = path.resolve(filePath);
  const state = data.deployment_state || (data.port_responding ? "live" : "needs_repair");
  const newBoxId = data.box_id || data.instance_id || null;
  let existing = {};
  if (fs.existsSync(absPath)) {
    try {
      existing = JSON.parse(fs.readFileSync(absPath, "utf8")) || {};
    } catch {}
  }
  if (!isUpdate && state !== "live" && existing.box_id && newBoxId && existing.box_id !== newBoxId) {
    absPath = path.join(path.dirname(absPath), ".boxfor-repair.json");
    existing = {};
  }
  const sameBox = Boolean(existing.box_id && newBoxId && existing.box_id === newBoxId);
  const payload = {
    box_id: newBoxId || (sameBox ? existing.box_id : null),
    slug: data.slug || (sameBox ? existing.slug : null) || null,
    app_url: data.app_url || data.url || (sameBox ? existing.app_url : null) || null,
    public_keep_url: data.public_keep_url || (sameBox ? existing.public_keep_url : null) || null,
    keep_url: data.keep_url || (sameBox ? existing.keep_url : null) || null,
    claim_url: data.claim_url || (sameBox ? existing.claim_url : null) || null,
    api_key: data.api_key || (sameBox ? existing.api_key : null) || null,
    mcp_url: data.mcp_url || (sameBox ? existing.mcp_url : null) || null,
    expiresAt: data.expiresAt || data.expires_at || (sameBox ? existing.expiresAt : null) || null,
  };
  fs.mkdirSync(path.dirname(absPath), { recursive: true });
  const tmpPath = `${absPath}.tmp`;
  const prevUmask = process.umask(0o077);
  try {
    const fd = fs.openSync(tmpPath, "w", 0o600);
    try {
      fs.writeFileSync(fd, JSON.stringify(payload, null, 2) + "\n", "utf8");
    } finally {
      fs.closeSync(fd);
    }
    fs.chmodSync(tmpPath, 0o600);
    fs.renameSync(tmpPath, absPath);
  } finally {
    process.umask(prevUmask);
  }
  return absPath;
}

export function resolveClaimPath({ dir = ".", claimFile, github } = {}) {
  if (claimFile) return path.resolve(claimFile);
  if (github) return path.resolve(CLAIM_FILE_DEFAULT);
  if (!dir || dir === ".") return path.resolve(CLAIM_FILE_DEFAULT);
  return path.join(path.resolve(dir), CLAIM_FILE_DEFAULT);
}

export function sanitizePublicResult(res, savedClaimPath = null, { showSecrets = false } = {}) {
  const state = res.deployment_state || (res.port_responding ? "live" : "needs_repair");
  const liveUrl = res.app_url || res.url || null;
  const exp = res.expiresAt || res.expires_at || null;
  const out = {
    ok: state === "live",
    url: liveUrl,
    app_url: liveUrl,
    slug: res.slug || null,
    box_id: res.box_id || res.instance_id || null,
    deployment_state: state,
    port_responding: Boolean(res.port_responding),
    detected_stack: res.detected_stack || null,
    expires_at: exp,
    expiresAt: exp,
    public_keep_url: isSafePublicKeepUrl(res.public_keep_url, res) ? res.public_keep_url : null,
    claim_file: savedClaimPath || null,
  };
  if (res.failed_stage) {
    out.failed_stage = String(res.failed_stage);
  }
  if (res.repair_instruction) {
    out.repair_instruction = scrubSecretText(String(res.repair_instruction), res);
  }
  const agentLine = extractAgentLine(res);
  if (agentLine) {
    out.agent_line = agentLine;
  }
  if (showSecrets) {
    out.api_key = res.api_key || null;
    out.claim_url = res.claim_url || null;
  }
  return out;
}

function normalizeOptions(dirOrOptions = {}, maybeOptions = {}) {
  if (typeof dirOrOptions === "string") {
    return { ...maybeOptions, dir: dirOrOptions };
  }
  if (typeof dirOrOptions === "number" && Number.isFinite(dirOrOptions)) {
    return { ...maybeOptions, port: dirOrOptions };
  }
  if (typeof dirOrOptions === "function") {
    return { ...maybeOptions };
  }
  return { ...(dirOrOptions || {}) };
}

export async function executeDrop(rawOpts = {}) {
  const opts = normalizeOptions(rawOpts);
  const dir = opts.dir || opts.path || ".";
  const endpoint = (opts.endpoint || opts.url || process.env.BOXFOR_API_URL || DEFAULT_ENDPOINT).replace(/\/+$/, "");
  const claimPath = resolveClaimPath({ dir, claimFile: opts.claimFile, github: opts.github });
  const fallbackDeployPath = path.join(path.dirname(claimPath), ".boxfor-deploy.json");

  let saved = {};
  const loadPath = fs.existsSync(claimPath)
    ? claimPath
    : !opts.claimFile && fs.existsSync(fallbackDeployPath)
      ? fallbackDeployPath
      : "";
  if (loadPath) {
    try {
      saved = JSON.parse(fs.readFileSync(loadPath, "utf8"));
    } catch {}
  }

  let token = opts.token || process.env.BOXFOR_TOKEN || "";
  let targetBoxId = opts.boxId || opts.box_id || "";
  let targetSlug = opts.slug || "";

  if (opts.update) {
    if (!token && saved.api_key) token = saved.api_key;
    if (!targetBoxId && saved.box_id) targetBoxId = saved.box_id;
    if (!targetSlug && saved.slug) targetSlug = saved.slug;
    if (!token || (!targetBoxId && !targetSlug)) {
      throw new Error(
        "--update requires saved .boxfor-claim.json (or explicit token and boxId/slug). Omit --update or pass newBox for a fresh deployment."
      );
    }
  }

  const headers = {
    "User-Agent": `boxfor-npm/${SERVER_VERSION} (+https://boxfor.ai)`,
    "X-Boxfor-Source": opts.source || "boxfor-npm",
  };
  if (opts.revisionId) headers["X-Boxfor-Revision"] = String(opts.revisionId);
  if (opts.projectId) headers["X-Boxfor-Project"] = String(opts.projectId);
  if (token) headers.Authorization = `Bearer ${token}`;

  let resp;
  if (opts.github) {
    headers["Content-Type"] = "application/json";
    resp = await fetch(`${endpoint}/api/v1/drop`, {
      method: "POST",
      headers,
      body: JSON.stringify({
        github_url: opts.github,
        slug: targetSlug || undefined,
        box_id: targetBoxId || undefined,
        new_box: opts.newBox ? true : undefined,
        port: opts.port ? Number(opts.port) : undefined,
        cmd: opts.cmd || undefined,
        setup: opts.setup || undefined,
        health_path: opts.healthPath || undefined,
        compact: opts.compact ? true : undefined,
      }),
    });
  } else {
    const tarBuf = packDirectoryTarGz(dir);
    const qs = new URLSearchParams();
    if (targetSlug) qs.set("slug", String(targetSlug));
    if (targetBoxId) qs.set("box_id", String(targetBoxId));
    if (opts.newBox) qs.set("new_box", "1");
    if (opts.port) qs.set("port", String(opts.port));
    if (opts.cmd) qs.set("cmd", String(opts.cmd));
    if (opts.setup) qs.set("setup", String(opts.setup));
    if (opts.healthPath) qs.set("health_path", String(opts.healthPath));
    if (opts.compact) qs.set("compact", "1");
    const url = `${endpoint}/api/v1/drop` + (qs.toString() ? `?${qs.toString()}` : "");
    headers["Content-Type"] = "application/gzip";
    resp = await fetch(url, { method: "POST", headers, body: tarBuf });
  }

  const text = await resp.text();
  if (!resp.ok) {
    throw new Error(`HTTP ${resp.status}: ${text}`);
  }
  const data = JSON.parse(text);
  let savedClaimPath = null;
  if (opts.saveClaim !== false && (data.api_key || data.claim_url || data.box_id || data.instance_id)) {
    savedClaimPath = savePrivateClaim(claimPath, data, { isUpdate: Boolean(opts.update) });
  }
  return { data, savedClaimPath };
}

/**
 * Cloud ngrok / cloudflared tunnel replacement for Node.js, Python & full-stack apps.
 * Stays online for 72 hours after your laptop closes on Ubuntu 24.04 with writable /data SQLite & zero signup.
 * Saves private credentials to .boxfor-claim.json (chmod 0600) and returns clean secret-free metadata.
 */
export async function expose(dirOrOptions = {}, maybeOptions = {}) {
  const opts = normalizeOptions(dirOrOptions, maybeOptions);
  const { data, savedClaimPath } = await executeDrop({
    ...opts,
    source: opts.source || "boxfor-js-expose",
  });
  return sanitizePublicResult(data, savedClaimPath);
}

/**
 * Deploy a local project directory or public GitHub repository to https://<slug>.boxfor.ai.
 */
export async function deploy(dirOrOptions = {}, maybeOptions = {}) {
  const opts = normalizeOptions(dirOrOptions, maybeOptions);
  const { data, savedClaimPath } = await executeDrop({
    ...opts,
    source: opts.source || "boxfor-js-sdk",
  });
  return sanitizePublicResult(data, savedClaimPath);
}

export const ship = expose;
export { BoxforComputeClient, packDirectoryTarGz, SERVER_VERSION };
export default { expose, deploy, ship, BoxforComputeClient, packDirectoryTarGz, SERVER_VERSION };
