#!/usr/bin/env node
/**
 * boxfor MCP Server — Native stdio Model Context Protocol implementation.
 * Exposes 26 tools, 2 resources, and 2 prompts for provisioning isolated Ubuntu 24.04 Linux VMs,
 * deploying local directories or 16 pre-verified open-source apps, and publishing live HTTPS/WSS URLs.
 */
import fs from "node:fs";
import readline from "node:readline";
import { BoxforComputeClient } from "./client.mjs";
import { MCP_PROMPTS, MCP_RESOURCES, MCP_TOOLS, SERVER_VERSION } from "./tools.mjs";

const SUPPORTED_PROTOCOLS = new Set(["2025-06-18", "2025-03-26", "2024-11-05"]);

const QUICKSTART_MD = `# boxfor.ai — Ubuntu 24.04 Linux VMs & Instant Public HTTPS/WSS Hosting

1. **Zero-Auth Instant Start**: Call 'deploy_local_directory' (local workspace) or 'provision_computer' + 'write_file' + 'start_background_service' + 'publish_web_app'.
2. **Bind 0.0.0.0**: Always bind web/WebSocket servers to '0.0.0.0:<port>' (never '127.0.0.1') so the Edge HTTPS/WSS proxy can reach your service.
3. **Persistent Storage**: Store SQLite databases and user uploads under '/data' (or '/workspace') — both survive 24/7 KVM upgrades cleanly.
4. **Human Ownership Handoff**: Always share BOTH 'app_url' ('https://<slug>.boxfor.ai') and the private 'claim_url' (plus 'expires_at_human') with the human user so they can download backups, set a free expiry reminder, or keep the app online 24/7.
`;

export function createServer({ endpoint, apiKey } = {}) {
  const client = new BoxforComputeClient({ endpoint, apiKey });

  async function handleMessage(msg) {
    if (!msg || typeof msg !== "object") return null;
    const { id, method, params } = msg;

    // Notifications produce no response
    if (id === undefined || id === null) {
      return null;
    }

    try {
      if (method === "initialize") {
        const reqProto = params?.protocolVersion || "2024-11-05";
        const negotiated = SUPPORTED_PROTOCOLS.has(reqProto) ? reqProto : "2024-11-05";
        return {
          jsonrpc: "2.0",
          id,
          result: {
            protocolVersion: negotiated,
            capabilities: {
              tools: { listChanged: false },
              resources: { subscribe: false, listChanged: false },
              prompts: { listChanged: false },
            },
            serverInfo: {
              name: "boxfor-mcp-server",
              version: SERVER_VERSION,
            },
            instructions:
              "Use deploy_local_directory to package & publish a local folder in 1 step, or provision_computer -> write_file -> start_background_service -> publish_web_app for remote Ubuntu 24.04 Linux boxes. Always bind servers to 0.0.0.0 and share claim_url with the user.",
          },
        };
      }

      if (method === "ping") {
        return { jsonrpc: "2.0", id, result: {} };
      }

      if (method === "tools/list") {
        return { jsonrpc: "2.0", id, result: { tools: MCP_TOOLS } };
      }

      if (method === "resources/list") {
        return { jsonrpc: "2.0", id, result: { resources: MCP_RESOURCES } };
      }

      if (method === "resources/templates/list") {
        return { jsonrpc: "2.0", id, result: { resourceTemplates: [] } };
      }

      if (method === "resources/read") {
        const uri = params?.uri || "";
        if (uri === "boxfor://spec/quickstart") {
          return {
            jsonrpc: "2.0",
            id,
            result: {
              contents: [{ uri, mimeType: "text/markdown", text: QUICKSTART_MD }],
            },
          };
        }
        if (uri === "boxfor://local/claim-state") {
          let state = { active: false, note: "No .boxfor-claim.json found in current working directory." };
          if (fs.existsSync(".boxfor-claim.json")) {
            try {
              const raw = JSON.parse(fs.readFileSync(".boxfor-claim.json", "utf8"));
              state = {
                active: true,
                box_id: raw.box_id,
                slug: raw.slug,
                app_url: raw.app_url,
                expiresAt: raw.expiresAt,
                has_api_key: Boolean(raw.api_key),
              };
            } catch {}
          }
          return {
            jsonrpc: "2.0",
            id,
            result: {
              contents: [{ uri, mimeType: "application/json", text: JSON.stringify(state, null, 2) }],
            },
          };
        }
        return {
          jsonrpc: "2.0",
          id,
          error: { code: -32602, message: `Unknown resource URI: ${uri}` },
        };
      }

      if (method === "prompts/list") {
        return { jsonrpc: "2.0", id, result: { prompts: MCP_PROMPTS } };
      }

      if (method === "prompts/get") {
        const pName = params?.name || "";
        const pArgs = params?.arguments || {};
        if (pName === "deploy-local-project") {
          const dir = pArgs.directory || ".";
          const slugHint = pArgs.slug ? ` with slug "${pArgs.slug}"` : "";
          return {
            jsonrpc: "2.0",
            id,
            result: {
              description: "Deploy a local project directory to boxfor.ai",
              messages: [
                {
                  role: "user",
                  content: {
                    type: "text",
                    text: `Deploy the local directory "${dir}"${slugHint} using deploy_local_directory, verify deployment_state is "live", and report both app_url and the private claim_url (Save your app link) with its exact expiration time.`,
                  },
                },
              ],
            },
          };
        }
        if (pName === "self-host-open-source-app") {
          const appId = pArgs.app_id || "pocketbase";
          return {
            jsonrpc: "2.0",
            id,
            result: {
              description: `Self-host ${appId} on an isolated Ubuntu 24.04 box`,
              messages: [
                {
                  role: "user",
                  content: {
                    type: "text",
                    text: `Call deploy_open_source_app with app_id="${appId}"${pArgs.slug ? ` and slug="${pArgs.slug}"` : ""}, confirm the HTTPS URL responds, and share the live app_url, admin setup instructions, and private claim_url.`,
                  },
                },
              ],
            },
          };
        }
        return {
          jsonrpc: "2.0",
          id,
          error: { code: -32602, message: `Unknown prompt: ${pName}` },
        };
      }

      if (method === "tools/call") {
        const toolName = params?.name;
        const toolArgs = params?.arguments || {};
        const known = MCP_TOOLS.some((t) => t.name === toolName);
        if (!known) {
          return {
            jsonrpc: "2.0",
            id,
            error: { code: -32602, message: `Unknown tool: ${toolName}` },
          };
        }
        try {
          const out = await client.callComputeTool(toolName, toolArgs);
          if (out && Array.isArray(out.content)) {
            return { jsonrpc: "2.0", id, result: out };
          }
          return {
            jsonrpc: "2.0",
            id,
            result: {
              content: [{ type: "text", text: JSON.stringify(out, null, 2) }],
              isError: out?.ok === false,
            },
          };
        } catch (toolErr) {
          return {
            jsonrpc: "2.0",
            id,
            result: {
              content: [{ type: "text", text: JSON.stringify({ ok: false, error: String(toolErr.message || toolErr) }) }],
              isError: true,
            },
          };
        }
      }

      return {
        jsonrpc: "2.0",
        id,
        error: { code: -32601, message: `Method not found: ${method}` },
      };
    } catch (err) {
      return {
        jsonrpc: "2.0",
        id,
        error: { code: -32603, message: String(err.message || err) },
      };
    }
  }

  return { handleMessage };
}

export async function runStdioServer(opts = {}) {
  const server = createServer(opts);
  const rl = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });
  for await (const rawLine of rl) {
    const line = rawLine.trim();
    if (!line) continue;
    let parsed;
    try {
      parsed = JSON.parse(line);
    } catch {
      process.stdout.write(
        JSON.stringify({ jsonrpc: "2.0", id: null, error: { code: -32700, message: "Parse error" } }) + "\n"
      );
      continue;
    }
    if (Array.isArray(parsed)) {
      const responses = [];
      for (const item of parsed) {
        const r = await server.handleMessage(item);
        if (r) responses.push(r);
      }
      if (responses.length > 0) {
        process.stdout.write(JSON.stringify(responses) + "\n");
      }
    } else {
      const resp = await server.handleMessage(parsed);
      if (resp) {
        process.stdout.write(JSON.stringify(resp) + "\n");
      }
    }
  }
}

if (import.meta.url === `file://${process.argv[1]}`) {
  let token = process.env.BOXFOR_API_KEY || process.env.BOXFOR_TOKEN || "";
  let endpoint = process.env.BOXFOR_API_URL || "https://boxfor.ai";
  const argv = process.argv.slice(2);
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === "--token" && argv[i + 1]) token = argv[++i];
    else if ((argv[i] === "--url" || argv[i] === "--endpoint") && argv[i + 1]) endpoint = argv[++i];
  }
  runStdioServer({ endpoint, apiKey: token }).catch((err) => {
    process.stderr.write(`boxfor-mcp-server fatal: ${err.message || err}\n`);
    process.exit(1);
  });
}
