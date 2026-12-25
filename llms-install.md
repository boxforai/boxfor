# Installing `boxfor.ai` MCP Server in Cline

`boxfor.ai` requires **ZERO API keys, ZERO signup, ZERO environment variables, and ZERO npm/pip dependency compilation**.

## Option 1 (Preferred): Direct Remote Streamable-HTTP MCP Server (No Local Process Needed)

Add `boxfor` directly to Cline's `cline_mcp_settings.json` as a `streamableHttp` remote server:

```json
{
  "mcpServers": {
    "boxfor": {
      "type": "streamableHttp",
      "url": "https://boxfor.ai/mcp?guest=1",
      "disabled": false,
      "autoApprove": [
        "get_computer_status",
        "read_file",
        "search_capabilities",
        "search_requests"
      ]
    }
  }
}
```

## Option 2 (Fallback for `stdio`-Only MCP Clients): Zero-Dependency Node.js or Python `stdio` Bridge

If your Cline version prefers a local `stdio` command, run the included pure-stdlib Node.js (`>=18`) bridge (zero `npm install` needed!) or `uvx boxfor mcp`:

```json
{
  "mcpServers": {
    "boxfor": {
      "command": "node",
      "args": ["/ABSOLUTE/PATH/TO/boxfor/cli-npm/bin/boxfor.mjs", "mcp"],
      "disabled": false
    }
  }
}
```

Or via `uvx` without cloning:

```json
{
  "mcpServers": {
    "boxfor": {
      "command": "uvx",
      "args": ["boxfor", "mcp"],
      "disabled": false
    }
  }
}
```

## Verification
Call `get_computer_status` or `provision_computer` — it responds immediately in zero-auth guest mode with an isolated Ubuntu 24.04 Linux computer + live `https://<slug>.boxfor.ai` deployment capability.
