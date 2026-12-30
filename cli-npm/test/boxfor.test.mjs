import assert from "node:assert/strict";
import { execFile, execFileSync } from "node:child_process";
import fs from "node:fs";
import http from "node:http";
import { createRequire } from "node:module";
import os from "node:os";
import path from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";
import { promisify } from "node:util";

import { deploy, expose, packDirectoryTarGz, sanitizePublicResult, SERVER_VERSION, ship } from "../src/index.mjs";
import { createServer as createMcpServer } from "../src/mcp-server.mjs";

const execFileAsync = promisify(execFile);

const require = createRequire(import.meta.url);
const cjsBoxfor = require("../src/index.cjs");
const __dirname = path.dirname(fileURLToPath(import.meta.url));
const BIN_PATH = path.resolve(__dirname, "../bin/boxfor.mjs");

function startMockServer() {
  const requests = [];
  const server = http.createServer((req, res) => {
    const chunks = [];
    req.on("data", (c) => chunks.push(c));
    req.on("end", () => {
      const body = Buffer.concat(chunks);
      const urlObj = new URL(req.url, "http://127.0.0.1");
      requests.push({
        method: req.method,
        pathname: urlObj.pathname,
        query: Object.fromEntries(urlObj.searchParams.entries()),
        headers: req.headers,
        body,
      });
      const slug = urlObj.searchParams.get("slug") || "node-auto-slug";
      const payload = {
        ok: true,
        box_id: urlObj.searchParams.get("box_id") || "ins_node98765",
        slug,
        app_url: `https://${slug}.boxfor.ai`,
        public_keep_url: `https://boxfor.ai/keep/${slug}`,
        claim_url: "https://boxfor.ai/claim/SECRET_NODE_CLAIM_TOKEN",
        api_key: "bl_live_SECRET_NODE_API_KEY",
        mcp_url: "https://boxfor.ai/mcp?token=bl_live_SECRET_NODE_API_KEY",
        expiresAt: "2026-12-30T18:00:00Z",
        remaining_hours: 72,
        port_responding: true,
        deployment_state: "live",
        detected_stack: "nodejs",
      };
      res.writeHead(200, { "Content-Type": "application/json" });
      res.end(JSON.stringify(payload));
    });
  });

  return new Promise((resolve) => {
    server.listen(0, "127.0.0.1", () => {
      const { port } = server.address();
      resolve({
        endpoint: `http://127.0.0.1:${port}`,
        requests,
        close: () => new Promise((r) => server.close(r)),
      });
    });
  });
}

test("pure-Node packDirectoryTarGz produces valid ustar tar.gz excluding secrets", () => {
  const tmpSrc = fs.mkdtempSync(path.join(os.tmpdir(), "boxfor-tar-src-"));
  const tmpOut = fs.mkdtempSync(path.join(os.tmpdir(), "boxfor-tar-out-"));
  try {
    fs.mkdirSync(path.join(tmpSrc, "routes"), { recursive: true });
    fs.mkdirSync(path.join(tmpSrc, "node_modules", "left-pad"), { recursive: true });
    fs.writeFileSync(path.join(tmpSrc, "server.mjs"), "console.log('hi');\n");
    fs.writeFileSync(path.join(tmpSrc, "routes", "api.mjs"), "export const ok = true;\n");
    fs.writeFileSync(path.join(tmpSrc, ".env"), "SECRET=123\n");
    fs.writeFileSync(path.join(tmpSrc, ".boxfor-claim.json"), '{"api_key":"secret"}\n');
    fs.writeFileSync(path.join(tmpSrc, "node_modules", "left-pad", "index.js"), "module.exports={};\n");

    const gz = packDirectoryTarGz(tmpSrc);
    const tarPath = path.join(tmpOut, "bundle.tar.gz");
    fs.writeFileSync(tarPath, gz);
    execFileSync("tar", ["-xzf", tarPath, "-C", tmpOut]);

    assert.equal(fs.existsSync(path.join(tmpOut, "server.mjs")), true);
    assert.equal(fs.readFileSync(path.join(tmpOut, "routes", "api.mjs"), "utf8"), "export const ok = true;\n");
    assert.equal(fs.existsSync(path.join(tmpOut, ".env")), false);
    assert.equal(fs.existsSync(path.join(tmpOut, ".boxfor-claim.json")), false);
    assert.equal(fs.existsSync(path.join(tmpOut, "node_modules")), false);
  } finally {
    fs.rmSync(tmpSrc, { recursive: true, force: true });
    fs.rmSync(tmpOut, { recursive: true, force: true });
  }
});

test("ESM and CJS expose() save 0600 .boxfor-claim.json and hide secrets", async () => {
  assert.equal(SERVER_VERSION, "1.3.6");
  assert.equal(ship, expose);
  const mock = await startMockServer();
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "boxfor-expose-"));
  try {
    fs.writeFileSync(path.join(tmpDir, "server.mjs"), "import 'node:sqlite';\n");
    const claimPath = path.join(tmpDir, ".boxfor-claim.json");
    // Pre-create with 0644 to verify chmod 0600 enforcement
    fs.writeFileSync(claimPath, "{}", { mode: 0o644 });
    fs.chmodSync(claimPath, 0o644);

    const res = await expose({
      dir: tmpDir,
      port: 3000,
      cmd: "node server.mjs",
      slug: "esm-demo",
      endpoint: mock.endpoint,
    });

    assert.equal(res.url, "https://esm-demo.boxfor.ai");
    assert.equal(res.slug, "esm-demo");
    assert.equal(res.box_id, "ins_node98765");
    assert.equal(res.expires_at, "2026-12-30T18:00:00Z");
    assert.equal("api_key" in res, false);
    assert.equal("claim_url" in res, false);

    const mode = fs.statSync(claimPath).mode & 0o777;
    assert.equal(mode, 0o600);
    const saved = JSON.parse(fs.readFileSync(claimPath, "utf8"));
    assert.equal(saved.api_key, "bl_live_SECRET_NODE_API_KEY");
    assert.equal(saved.claim_url, "https://boxfor.ai/claim/SECRET_NODE_CLAIM_TOKEN");

    // Verify CommonJS require() export + in-place update
    const cjsRes = await cjsBoxfor.expose({
      dir: tmpDir,
      port: 3000,
      update: true,
      endpoint: mock.endpoint,
    });
    assert.equal(cjsRes.url, "https://esm-demo.boxfor.ai");
    const lastReq = mock.requests[mock.requests.length - 1];
    assert.equal(lastReq.headers.authorization, "Bearer bl_live_SECRET_NODE_API_KEY");
    assert.equal(lastReq.query.box_id, "ins_node98765");
  } finally {
    await mock.close();
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }
});

test("CLI boxfor expose and ship commands work and redact secrets from stdout", async () => {
  const mock = await startMockServer();
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "boxfor-cli-"));
  try {
    fs.writeFileSync(path.join(tmpDir, "index.html"), "<h1>Hello</h1>\n");
    const claimFile = path.join(tmpDir, ".boxfor-claim.json");

    const { stdout: out } = await execFileAsync(
      process.execPath,
      [BIN_PATH, "expose", tmpDir, "--slug", "cli-node", "--port", "3000", "--url", mock.endpoint, "--claim-file", claimFile],
      { encoding: "utf8" }
    );
    assert.match(out, /https:\/\/cli-node\.boxfor\.ai/);
    assert.doesNotMatch(out, /SECRET_NODE_API_KEY/);
    assert.doesNotMatch(out, /SECRET_NODE_CLAIM_TOKEN/);
    assert.equal(fs.statSync(claimFile).mode & 0o777, 0o600);

    const { stdout: jsonOut } = await execFileAsync(
      process.execPath,
      [BIN_PATH, "ship", tmpDir, "--slug", "cli-ship", "--url", mock.endpoint, "--claim-file", claimFile, "--json"],
      { encoding: "utf8" }
    );
    const parsed = JSON.parse(jsonOut);
    assert.equal(parsed.app_url, "https://cli-ship.boxfor.ai");
    assert.equal("api_key" in parsed, false);
    assert.equal("claim_url" in parsed, false);

    const mcp = createMcpServer({ endpoint: mock.endpoint });
    const initResp = await mcp.handleMessage({ jsonrpc: "2.0", id: 1, method: "initialize", params: {} });
    assert.equal(initResp.result.serverInfo.version, "1.3.6");

    // Numeric port shorthand expose(3000, ...)
    const numPortRes = await expose(3000, { dir: tmpDir, slug: "num-port", endpoint: mock.endpoint });
    assert.equal(numPortRes.url, "https://num-port.boxfor.ai");
    assert.equal(mock.requests[mock.requests.length - 1].query.port, "3000");

    // Allowlist & repair_instruction / agent_line scrubbing check
    const scrubbed = sanitizePublicResult(
      {
        ok: false,
        deployment_state: "needs_repair",
        box_id: "ins_rep_1",
        slug: "rep-demo",
        app_url: "https://rep-demo.boxfor.ai",
        public_keep_url: "https://boxfor.ai/keep/rep-demo",
        api_key: "bl_live_SECRET_MARKER",
        token: "bl_live_SECRET_MARKER",
        claim_url: "https://boxfor.ai/claim/PRIVATE_CLAIM_MARKER",
        save_app_url: "https://boxfor.ai/claim/PRIVATE_CLAIM_MARKER",
        mcp_url: "https://boxfor.ai/mcp?token=bl_live_SECRET_MARKER",
        message_for_user: "Leak bl_live_SECRET_MARKER and https://boxfor.ai/claim/PRIVATE_CLAIM_MARKER",
        failed_stage: "entrypoint",
        repair_instruction: "Fix cmd and redeploy using bl_live_SECRET_MARKER",
        agent_line: "Check https://boxfor.ai/claim/PRIVATE_CLAIM_MARKER",
      },
      claimFile
    );
    const dumped = JSON.stringify(scrubbed);
    assert.equal(scrubbed.ok, false);
    assert.equal(scrubbed.failed_stage, "entrypoint");
    assert.match(scrubbed.repair_instruction, /Fix cmd and redeploy/);
    assert.doesNotMatch(dumped, /SECRET_MARKER/);
    assert.doesNotMatch(dumped, /PRIVATE_CLAIM_MARKER/);
    assert.equal("token" in scrubbed, false);
    assert.equal("mcp_url" in scrubbed, false);
    assert.equal("message_for_user" in scrubbed, false);
  } finally {
    await mock.close();
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }
});
