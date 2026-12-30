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
export const SECRET_KEYS = new Set(["api_key", "claim_url", "keep_url"]);

export function savePrivateClaim(filePath, data) {
  const payload = {
    box_id: data.box_id || data.instance_id || null,
    slug: data.slug || null,
    app_url: data.app_url || data.url || null,
    public_keep_url: data.public_keep_url || null,
    keep_url: data.keep_url || null,
    claim_url: data.claim_url || null,
    api_key: data.api_key || null,
    mcp_url: data.mcp_url || null,
    expiresAt: data.expiresAt || data.expires_at || null,
  };
  const absPath = path.resolve(filePath);
  fs.mkdirSync(path.dirname(absPath), { recursive: true });
  const prevUmask = process.umask(0o077);
  try {
    const fd = fs.openSync(absPath, "w", 0o600);
    try {
      fs.writeFileSync(fd, JSON.stringify(payload, null, 2) + "\n", "utf8");
    } finally {
      fs.closeSync(fd);
    }
    fs.chmodSync(absPath, 0o600);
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

export function sanitizePublicResult(res, savedClaimPath = null) {
  const state = res.deployment_state || (res.port_responding ? "live" : "needs_repair");
  return {
    url: res.app_url || res.url || null,
    slug: res.slug || null,
    box_id: res.box_id || res.instance_id || null,
    expires_at: res.expiresAt || res.expires_at || null,
    deployment_state: state,
    port_responding: Boolean(res.port_responding),
    detected_stack: res.detected_stack || null,
    public_keep_url: res.public_keep_url || null,
    claim_file: savedClaimPath || null,
  };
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
  if (opts.saveClaim !== false && data.api_key) {
    savedClaimPath = savePrivateClaim(claimPath, data);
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
