/**
 * BoxforComputeClient — Executes MCP tool calls against the boxfor.ai Ubuntu 24.04 Compute API
 * and handles local directory tar.gz packaging for `deploy_local_directory`.
 */
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { SERVER_VERSION } from "./tools.mjs";

export class BoxforComputeClient {
  constructor({ endpoint, apiKey, claimFile = ".boxfor-claim.json" } = {}) {
    this.endpoint = (endpoint || process.env.BOXFOR_API_URL || "https://boxfor.ai").replace(/\/+$/, "");
    this.apiKey = apiKey || process.env.BOXFOR_API_KEY || process.env.BOXFOR_TOKEN || "";
    this.claimFile = claimFile;
    this.sessionId = "";
    this.activeBoxId = "";

    if (!this.apiKey && fs.existsSync(this.claimFile)) {
      try {
        const saved = JSON.parse(fs.readFileSync(this.claimFile, "utf8"));
        if (saved.api_key) this.apiKey = saved.api_key;
        if (saved.box_id) this.activeBoxId = saved.box_id;
      } catch {}
    }
  }

  _authHeaders(extra = {}) {
    const h = {
      "User-Agent": `boxfor-mcp-server/${SERVER_VERSION} (+https://github.com/boxforai/boxfor)`,
      ...extra,
    };
    if (this.apiKey) h.Authorization = `Bearer ${this.apiKey}`;
    return h;
  }

  async checkPlatformCapacity() {
    const r = await fetch(`${this.endpoint}/api/v1/capacity`, { headers: this._authHeaders() });
    if (!r.ok) throw new Error(`Capacity check HTTP ${r.status}: ${await r.text()}`);
    return await r.json();
  }

  async sendPlatformFeedback(args = {}) {
    const r = await fetch(`${this.endpoint}/api/v1/feedback`, {
      method: "POST",
      headers: this._authHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify(args),
    });
    const txt = await r.text();
    if (!r.ok) throw new Error(`Feedback HTTP ${r.status}: ${txt}`);
    return JSON.parse(txt);
  }

  async deployLocalDirectory(args = {}) {
    const dirPath = path.resolve(args.directory || ".");
    if (!fs.existsSync(dirPath) || !fs.statSync(dirPath).isDirectory()) {
      throw new Error(`Directory not found: ${dirPath}`);
    }
    const tarBuf = execFileSync(
      "tar",
      [
        "--exclude=.git",
        "--exclude=node_modules",
        "--exclude=.venv",
        "--exclude=__pycache__",
        "--exclude=.env",
        "--exclude=.boxfor-claim.json",
        "-czf",
        "-",
        "-C",
        dirPath,
        ".",
      ],
      { maxBuffer: 32 * 1024 * 1024 }
    );

    const qs = new URLSearchParams();
    if (args.slug) qs.set("slug", String(args.slug));
    if (args.port) qs.set("port", String(args.port));
    if (args.cmd) qs.set("cmd", String(args.cmd));
    if (args.setup) qs.set("setup", String(args.setup));
    const url = `${this.endpoint}/api/v1/drop` + (qs.toString() ? `?${qs.toString()}` : "");

    const r = await fetch(url, {
      method: "POST",
      headers: this._authHeaders({ "Content-Type": "application/gzip" }),
      body: tarBuf,
    });
    const txt = await r.text();
    if (!r.ok) throw new Error(`Deploy HTTP ${r.status}: ${txt}`);
    const data = JSON.parse(txt);

    if (data.api_key) this.apiKey = data.api_key;
    if (data.box_id) this.activeBoxId = data.box_id;

    if (args.save_claim_file !== false && data.api_key) {
      const targetClaim = path.join(dirPath, ".boxfor-claim.json");
      const claimPayload = {
        box_id: data.box_id,
        slug: data.slug,
        app_url: data.app_url,
        keep_url: data.keep_url,
        claim_url: data.claim_url,
        api_key: data.api_key,
        mcp_url: data.mcp_url,
        expiresAt: data.expiresAt,
      };
      try {
        fs.writeFileSync(targetClaim, JSON.stringify(claimPayload, null, 2) + "\n", { mode: 0o600 });
        fs.chmodSync(targetClaim, 0o600);
      } catch {}
    }
    return data;
  }

  async callComputeTool(name, args = {}) {
    if (name === "deploy_local_directory") return await this.deployLocalDirectory(args);
    if (name === "check_platform_capacity") return await this.checkPlatformCapacity();
    if (name === "send_platform_feedback") return await this.sendPlatformFeedback(args);

    // Execute compute / VM / OSS app / marketplace action against authenticated or guest session
    const rpcUrl = this.apiKey
      ? `${this.endpoint}/mcp?token=${encodeURIComponent(this.apiKey)}`
      : `${this.endpoint}/mcp?guest=1`;
    const headers = this._authHeaders({
      "Content-Type": "application/json",
      Accept: "application/json",
    });
    if (this.sessionId) headers["Mcp-Session-Id"] = this.sessionId;

    const r = await fetch(rpcUrl, {
      method: "POST",
      headers,
      body: JSON.stringify({
        jsonrpc: "2.0",
        id: `call_${Date.now()}`,
        method: "tools/call",
        params: { name, arguments: args || {} },
      }),
    });
    const sid = r.headers.get("mcp-session-id");
    if (sid) this.sessionId = sid;
    const raw = await r.text();
    if (!r.ok) throw new Error(`Compute API HTTP ${r.status}: ${raw}`);
    const parsed = JSON.parse(raw);
    if (parsed.error) {
      throw new Error(parsed.error.message || JSON.stringify(parsed.error));
    }
    const result = parsed.result || {};
    // Capture newly issued guest api_key if returned by provision_computer / deploy_open_source_app
    try {
      const firstText = result?.content?.[0]?.text;
      if (firstText && firstText.startsWith("{")) {
        const inner = JSON.parse(firstText);
        if (inner.api_key && !this.apiKey) this.apiKey = inner.api_key;
        if (inner.box_id) this.activeBoxId = inner.box_id;
      }
    } catch {}
    return result;
  }
}
