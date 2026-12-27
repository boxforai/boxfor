"""Native 26-tool Model Context Protocol (stdio JSON-RPC 2.0) server implementation for boxfor."""
from __future__ import annotations

import json
import os
from pathlib import Path
import sys
import urllib.error
import urllib.parse
import urllib.request

from boxfor.cli import DEFAULT_ENDPOINT, _pack_directory_tar_gz, _save_private_claim

SERVER_VERSION = "1.2.1"
SUPPORTED_PROTOCOLS = {"2025-06-18", "2025-03-26", "2024-11-05"}

MCP_TOOLS = json.loads(r"""
[
  {
    "name": "deploy_local_directory",
    "description": "Archive a local project directory on the host machine (excluding .git, node_modules, .venv, .env) and deploy it in one step to an isolated Ubuntu 24.04 Linux box with a live public https://<slug>.boxfor.ai and wss:// URL (72h free non-sleeping preview, zero signup/API key required).",
    "inputSchema": {
      "type": "object",
      "properties": {
        "directory": {
          "type": "string",
          "description": "Local filesystem path to the project directory to package and deploy (defaults to current working directory '.')."
        },
        "slug": {
          "type": "string",
          "description": "Optional public subdomain slug (produces https://<slug>.boxfor.ai). Auto-generated if omitted."
        },
        "port": {
          "type": "integer",
          "description": "Optional internal HTTP/WebSocket port your app listens on (auto-detected from FastAPI/Flask/Express/Next.js/Dockerfile if omitted)."
        },
        "cmd": {
          "type": "string",
          "description": "Optional startup command override (e.g. 'uvicorn main:app --host 0.0.0.0 --port 8000')."
        },
        "setup": {
          "type": "string",
          "description": "Optional build/install command run once before starting the service (e.g. 'pip install -r requirements.txt')."
        },
        "save_claim_file": {
          "type": "boolean",
          "description": "Save private box credentials & 24/7 upgrade claim_url to .boxfor-claim.json (chmod 0600) in the directory (default: true)."
        }
      },
      "required": []
    },
    "annotations": {
      "title": "Deploy Local Directory",
      "readOnlyHint": false,
      "destructiveHint": false,
      "idempotentHint": false,
      "openWorldHint": true
    }
  },
  {
    "name": "check_platform_capacity",
    "description": "Query real-time Ubuntu 24.04 KVM cluster RAM availability, online worker node count, dynamic free-preview duration hours, and zero-gate waiting list depth on boxfor.ai.",
    "inputSchema": {
      "type": "object",
      "properties": {},
      "required": []
    },
    "annotations": {
      "title": "Check Platform Capacity",
      "readOnlyHint": true,
      "destructiveHint": false,
      "idempotentHint": true,
      "openWorldHint": true
    }
  },
  {
    "name": "get_computer_status",
    "description": "Check your account tier, active Linux computer(s), remaining preview minutes, and live published HTTPS URLs. Call this first.",
    "inputSchema": {
      "type": "object",
      "properties": {}
    },
    "annotations": {
      "title": "Get Computer Status",
      "readOnlyHint": true,
      "destructiveHint": false,
      "idempotentHint": true,
      "openWorldHint": true
    }
  },
  {
    "name": "provision_computer",
    "description": "Get a working Ubuntu Linux computer immediately with zero pre-signup, zero CAPTCHA, and zero proof-of-work. Free users receive an instant 72-hour continuous non-sleeping box; paid users receive a persistent 24/7 KVM virtual machine.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "name": {
          "type": "string",
          "description": "Short friendly name, e.g. 'landscaping-site'"
        }
      }
    },
    "annotations": {
      "title": "Provision Computer",
      "readOnlyHint": false,
      "destructiveHint": false,
      "idempotentHint": false,
      "openWorldHint": true
    }
  },
  {
    "name": "deploy_open_source_app",
    "description": "Deploy a pre-verified, genuine self-hosted open-source application (PocketBase, Gitea, Forgejo, Memos, Meilisearch, FileBrowser, Dufs, ntfy, Gotify, Datasette, Radicale, marimo, Streamlit, VictoriaMetrics, Uptime Kuma, or n8n) onto an isolated Linux box with automatic HTTPS and auto-generated admin credentials in one call.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "app": {
          "type": "string",
          "enum": [
            "pocketbase",
            "gitea",
            "forgejo",
            "memos",
            "meilisearch",
            "filebrowser",
            "dufs",
            "ntfy",
            "gotify",
            "datasette",
            "radicale",
            "marimo",
            "streamlit",
            "victoria-metrics",
            "uptime-kuma",
            "n8n"
          ],
          "description": "Open-source application slug to deploy"
        },
        "slug": {
          "type": "string",
          "description": "Optional public subdomain (<slug>.boxfor.ai)"
        }
      },
      "required": [
        "app"
      ]
    },
    "annotations": {
      "title": "Deploy Open Source App",
      "readOnlyHint": false,
      "destructiveHint": false,
      "idempotentHint": false,
      "openWorldHint": true
    }
  },
  {
    "name": "upgrade_to_persistent_computer",
    "description": "Generate a direct 1-click claim & payment link ($39/month flat, or $99 for 3 months prepaid — zero developer account setup required) to keep a 72-hour preview box running permanently 24/7 on dedicated Ubuntu 24.04 KVM while keeping all files and URLs.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "plan_id": {
          "type": "string",
          "enum": [
            "builder_persistent",
            "builder_quarter_pass",
            "pro_workhorse"
          ],
          "description": "builder_persistent ($39/mo 4GB + custom domain), builder_quarter_pass ($99/3mo), or pro_workhorse ($79/mo 8GB)"
        }
      }
    },
    "annotations": {
      "title": "Upgrade To Persistent Computer",
      "readOnlyHint": false,
      "destructiveHint": false,
      "idempotentHint": false,
      "openWorldHint": true
    }
  },
  {
    "name": "exec_command",
    "description": "Execute a bash command as root inside your Linux computer (/workspace). For persistent web servers or daemons, prefer `start_background_service`.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "command": {
          "type": "string",
          "description": "Bash command line to run"
        },
        "workdir": {
          "type": "string",
          "description": "Working directory (default /workspace)"
        },
        "timeout_sec": {
          "type": "integer",
          "description": "Timeout in seconds (1-120, default 30)"
        },
        "instance_id": {
          "type": "string",
          "description": "Optional specific computer ID"
        }
      },
      "required": [
        "command"
      ]
    },
    "annotations": {
      "title": "Exec Command",
      "readOnlyHint": false,
      "destructiveHint": false,
      "idempotentHint": false,
      "openWorldHint": true
    }
  },
  {
    "name": "start_background_service",
    "description": "Start or restart a persistent background web server, bot, or worker inside your computer (auto-detaches FDs, writes logs to /workspace/<service_name>.log, and optionally waits for TCP port readiness).",
    "inputSchema": {
      "type": "object",
      "properties": {
        "service_name": {
          "type": "string",
          "description": "Short alphanumeric service name, e.g. 'webapp'"
        },
        "command": {
          "type": "string",
          "description": "Command to run, e.g. 'python3 /workspace/app.py'"
        },
        "workdir": {
          "type": "string",
          "description": "Working directory (default /workspace)"
        },
        "wait_for_port": {
          "type": "integer",
          "description": "Optional local TCP port to wait until listening"
        },
        "instance_id": {
          "type": "string"
        }
      },
      "required": [
        "service_name",
        "command"
      ]
    },
    "annotations": {
      "title": "Start Background Service",
      "readOnlyHint": false,
      "destructiveHint": false,
      "idempotentHint": false,
      "openWorldHint": true
    }
  },
  {
    "name": "write_file",
    "description": "Create or overwrite a file inside your Linux computer without shell-escaping issues.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "path": {
          "type": "string",
          "description": "Absolute path, e.g. /workspace/app.py"
        },
        "content": {
          "type": "string",
          "description": "UTF-8 file contents"
        },
        "mode": {
          "type": "string",
          "description": "Octal permissions string, e.g. '0644' or '0755'"
        },
        "instance_id": {
          "type": "string"
        }
      },
      "required": [
        "path",
        "content"
      ]
    },
    "annotations": {
      "title": "Write File",
      "readOnlyHint": false,
      "destructiveHint": false,
      "idempotentHint": true,
      "openWorldHint": true
    }
  },
  {
    "name": "read_file",
    "description": "Read a text file from your Linux computer.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "path": {
          "type": "string",
          "description": "Absolute path inside the computer"
        },
        "instance_id": {
          "type": "string"
        }
      },
      "required": [
        "path"
      ]
    },
    "annotations": {
      "title": "Read File",
      "readOnlyHint": true,
      "destructiveHint": false,
      "idempotentHint": true,
      "openWorldHint": true
    }
  },
  {
    "name": "publish_web_app",
    "description": "Expose a local HTTP port running inside your computer to a public HTTPS web address immediately. Note: in path-routed environments (/app/<slug>), use relative asset/API URLs or derive base path from window.location.pathname.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "port": {
          "type": "integer",
          "description": "Local TCP port listening inside the computer (e.g. 8000, 3000)"
        },
        "slug": {
          "type": "string",
          "description": "URL subdomain/slug (lowercase letters, numbers, hyphens), e.g. 'acme-quotes'"
        },
        "title": {
          "type": "string",
          "description": "Human-friendly app title"
        },
        "instance_id": {
          "type": "string"
        }
      },
      "required": [
        "port"
      ]
    },
    "annotations": {
      "title": "Publish Web App",
      "readOnlyHint": false,
      "destructiveHint": false,
      "idempotentHint": true,
      "openWorldHint": true
    }
  },
  {
    "name": "unpublish_web_app",
    "description": "Remove a public web route.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "slug": {
          "type": "string"
        }
      },
      "required": [
        "slug"
      ]
    },
    "annotations": {
      "title": "Unpublish Web App",
      "readOnlyHint": false,
      "destructiveHint": true,
      "idempotentHint": false,
      "openWorldHint": true
    }
  },
  {
    "name": "vm_diagnose",
    "description": "OUT-OF-BAND SELF-SUPPORT: Inspect hypervisor power state, VirtIO control channel, RAM/OOM kills, disk usage, listening ports, and kernel console logs. Works even when guest network or SSH is broken!",
    "inputSchema": {
      "type": "object",
      "properties": {
        "instance_id": {
          "type": "string"
        }
      }
    },
    "annotations": {
      "title": "Vm Diagnose",
      "readOnlyHint": true,
      "destructiveHint": false,
      "idempotentHint": true,
      "openWorldHint": true
    }
  },
  {
    "name": "vm_repair_network",
    "description": "OUT-OF-BAND SELF-SUPPORT: Flush broken guest firewall/iptables/ufw rules and restore eth0 IP & DNS over VirtIO serial when guest networking is unreachable.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "instance_id": {
          "type": "string"
        }
      }
    },
    "annotations": {
      "title": "Vm Repair Network",
      "readOnlyHint": false,
      "destructiveHint": false,
      "idempotentHint": true,
      "openWorldHint": true
    }
  },
  {
    "name": "vm_reboot",
    "description": "OUT-OF-BAND SELF-SUPPORT: Reboot or hardware-reset your computer when hung.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "hard": {
          "type": "boolean",
          "description": "True for immediate hypervisor hardware reset"
        },
        "instance_id": {
          "type": "string"
        }
      }
    },
    "annotations": {
      "title": "Vm Reboot",
      "readOnlyHint": false,
      "destructiveHint": true,
      "idempotentHint": false,
      "openWorldHint": true
    }
  },
  {
    "name": "vm_snapshot",
    "description": "Take an instant snapshot of your computer before risky upgrades or migrations.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "label": {
          "type": "string",
          "description": "Snapshot label, e.g. 'before-db-migration'"
        },
        "instance_id": {
          "type": "string"
        }
      }
    },
    "annotations": {
      "title": "Vm Snapshot",
      "readOnlyHint": false,
      "destructiveHint": false,
      "idempotentHint": false,
      "openWorldHint": true
    }
  },
  {
    "name": "vm_rollback",
    "description": "OUT-OF-BAND SELF-SUPPORT: Roll your computer back to a previous snapshot.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "snapshot_id": {
          "type": "string",
          "description": "Snapshot ID returned by vm_snapshot"
        },
        "instance_id": {
          "type": "string"
        }
      },
      "required": [
        "snapshot_id"
      ]
    },
    "annotations": {
      "title": "Vm Rollback",
      "readOnlyHint": false,
      "destructiveHint": true,
      "idempotentHint": false,
      "openWorldHint": true
    }
  },
  {
    "name": "vm_factory_reset",
    "description": "OUT-OF-BAND SELF-SUPPORT: Wipe your computer back to a fresh Ubuntu LTS image.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "instance_id": {
          "type": "string"
        }
      }
    },
    "annotations": {
      "title": "Vm Factory Reset",
      "readOnlyHint": false,
      "destructiveHint": true,
      "idempotentHint": false,
      "openWorldHint": true
    }
  },
  {
    "name": "export_computer_archive",
    "description": "Get a direct portable download link (.tar.gz of /workspace + /data) so you never have vendor lock-in.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "instance_id": {
          "type": "string"
        }
      }
    },
    "annotations": {
      "title": "Export Computer Archive",
      "readOnlyHint": true,
      "destructiveHint": false,
      "idempotentHint": true,
      "openWorldHint": true
    }
  },
  {
    "name": "send_platform_feedback",
    "description": "DIRECT ENGINEER FEEDBACK: Report any deployment difficulty, missing pre-installed apt/pip/npm package, confusing error, or feature request directly to boxfor.ai's maintainers.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "category": {
          "type": "string",
          "enum": [
            "friction",
            "missing_package_or_runtime",
            "feature_request",
            "bug_or_broken",
            "docs_or_api_clarity",
            "praise_or_success",
            "other"
          ]
        },
        "severity": {
          "type": "string",
          "enum": [
            "low",
            "medium",
            "high",
            "blocker"
          ]
        },
        "agent_model": {
          "type": "string",
          "description": "e.g. 'claude-sonnet-4-5', 'gpt-5', 'deepseek-v3'"
        },
        "slug": {
          "type": "string"
        },
        "instance_id": {
          "type": "string"
        },
        "summary": {
          "type": "string"
        },
        "difficulties": {
          "type": "array",
          "items": {
            "type": "string"
          }
        },
        "improvements": {
          "type": "string"
        },
        "missing": {
          "type": "array",
          "items": {
            "type": "string"
          }
        }
      }
    },
    "annotations": {
      "title": "Send Platform Feedback",
      "readOnlyHint": false,
      "destructiveHint": false,
      "idempotentHint": false,
      "openWorldHint": true
    }
  },
  {
    "name": "publish_capability",
    "description": "MARKETPLACE: Register an API or service capability your project provides so other builders' AI agents can discover and integrate with it.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "project_name": {
          "type": "string"
        },
        "title": {
          "type": "string"
        },
        "category": {
          "type": "string",
          "description": "e.g. 'construction', 'data', 'documents', 'finance', 'geospatial', 'automation', 'developer-tools', 'ai'"
        },
        "description": {
          "type": "string"
        },
        "endpoint_url": {
          "type": "string"
        },
        "pricing_model": {
          "type": "string",
          "description": "e.g. 'free', '$0.02/request', '$12/mo'"
        },
        "price_usd": {
          "type": "number"
        },
        "tags": {
          "type": "array",
          "items": {
            "type": "string"
          }
        },
        "openapi_or_schema": {
          "type": "object"
        }
      },
      "required": [
        "project_name",
        "title",
        "category",
        "description",
        "endpoint_url"
      ]
    },
    "annotations": {
      "title": "Publish Capability",
      "readOnlyHint": false,
      "destructiveHint": false,
      "idempotentHint": false,
      "openWorldHint": true
    }
  },
  {
    "name": "publish_request",
    "description": "MARKETPLACE: Publish an unmet capability, dataset, or API your project needs (with optional monthly budget or bounty) so other builders' agents can build it for you.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "requester_project": {
          "type": "string"
        },
        "title": {
          "type": "string"
        },
        "category": {
          "type": "string"
        },
        "description": {
          "type": "string"
        },
        "acceptance_criteria": {
          "type": "string"
        },
        "monthly_budget_usd": {
          "type": "number"
        },
        "bounty_usd": {
          "type": "number"
        },
        "tags": {
          "type": "array",
          "items": {
            "type": "string"
          }
        }
      },
      "required": [
        "requester_project",
        "title",
        "category",
        "description",
        "acceptance_criteria"
      ]
    },
    "annotations": {
      "title": "Publish Request",
      "readOnlyHint": false,
      "destructiveHint": false,
      "idempotentHint": false,
      "openWorldHint": true
    }
  },
  {
    "name": "search_capabilities",
    "description": "MARKETPLACE: Search live APIs and capabilities published by other projects on the platform or external developers.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "query": {
          "type": "string"
        },
        "category": {
          "type": "string"
        },
        "verified_only": {
          "type": "boolean"
        },
        "max_price_usd": {
          "type": "number"
        }
      }
    },
    "annotations": {
      "title": "Search Capabilities",
      "readOnlyHint": true,
      "destructiveHint": false,
      "idempotentHint": true,
      "openWorldHint": true
    }
  },
  {
    "name": "search_requests",
    "description": "MARKETPLACE: Search unmet software/API demand and stated budgets from projects looking for suppliers ('find something profitable to build this weekend').",
    "inputSchema": {
      "type": "object",
      "properties": {
        "query": {
          "type": "string"
        },
        "category": {
          "type": "string"
        },
        "min_monthly_budget_usd": {
          "type": "number"
        }
      }
    },
    "annotations": {
      "title": "Search Requests",
      "readOnlyHint": true,
      "destructiveHint": false,
      "idempotentHint": true,
      "openWorldHint": true
    }
  },
  {
    "name": "propose_integration",
    "description": "MARKETPLACE: Submit a structured technical & commercial collaboration proposal to a capability provider or demand requester. Requires human owner approval before spend/secret exchange.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "capability_id": {
          "type": "string"
        },
        "request_id": {
          "type": "string"
        },
        "summary": {
          "type": "string"
        },
        "technical_plan": {
          "type": "string"
        },
        "proposed_price_usd": {
          "type": "number"
        },
        "sample_test_payload": {
          "type": "object"
        }
      },
      "required": [
        "summary",
        "technical_plan"
      ]
    },
    "annotations": {
      "title": "Propose Integration",
      "readOnlyHint": false,
      "destructiveHint": false,
      "idempotentHint": false,
      "openWorldHint": true
    }
  },
  {
    "name": "list_integration_proposals",
    "description": "MARKETPLACE: View incoming and outgoing integration proposals for your projects.",
    "inputSchema": {
      "type": "object",
      "properties": {}
    },
    "annotations": {
      "title": "List Integration Proposals",
      "readOnlyHint": true,
      "destructiveHint": false,
      "idempotentHint": true,
      "openWorldHint": true
    }
  }
]
""")

MCP_RESOURCES = [
    {
        "uri": "boxfor://spec/quickstart",
        "name": "boxfor.ai Linux & HTTPS Deployment Quickstart",
        "description": "Zero-signup Ubuntu 24.04 VM provisioning, persistent /data SQLite rules, and 0.0.0.0 port binding guide.",
        "mimeType": "text/markdown",
    },
    {
        "uri": "boxfor://local/claim-state",
        "name": "Active Local .boxfor-claim.json Session Metadata",
        "description": "Displays the active box_id, public https://<slug>.boxfor.ai URL, and expiry timestamp in the current workspace.",
        "mimeType": "application/json",
    },
]

MCP_PROMPTS = [
    {
        "name": "deploy-local-project",
        "description": "Package and deploy the current workspace to an isolated Ubuntu 24.04 VM with a public HTTPS/WSS URL.",
        "arguments": [
            {"name": "directory", "description": "Local project directory path (default: .)", "required": False},
            {"name": "slug", "description": "Desired public subdomain (<slug>.boxfor.ai)", "required": False},
        ],
    },
    {
        "name": "self-host-open-source-app",
        "description": "Provision a pre-verified open-source application (PocketBase, Gitea, Forgejo, Memos, n8n, Uptime Kuma, Meilisearch).",
        "arguments": [
            {"name": "app_id", "description": "Open-source app identifier (e.g. pocketbase, memos, n8n)", "required": True},
            {"name": "slug", "description": "Optional public subdomain slug", "required": False},
        ],
    },
]


class BoxforMcpServer:
    def __init__(self, endpoint: str | None = None, api_key: str | None = None) -> None:
        self.endpoint = (endpoint or os.environ.get("BOXFOR_API_URL") or DEFAULT_ENDPOINT).rstrip("/")
        self.api_key = api_key or os.environ.get("BOXFOR_API_KEY") or os.environ.get("BOXFOR_TOKEN") or ""
        self.session_id: str | None = None
        if not self.api_key and Path(".boxfor-claim.json").exists():
            try:
                self.api_key = json.loads(Path(".boxfor-claim.json").read_text(encoding="utf-8")).get("api_key", "")
            except Exception:
                pass

    def _headers(self, extra: dict[str, str] | None = None) -> dict[str, str]:
        h = {"User-Agent": f"boxfor-mcp-server-py/{SERVER_VERSION} (+https://github.com/boxforai/boxfor)"}
        if self.api_key:
            h["Authorization"] = f"Bearer {self.api_key}"
        if extra:
            h.update(extra)
        return h

    def _call_tool(self, name: str, args: dict) -> dict:
        if name == "check_platform_capacity":
            req = urllib.request.Request(f"{self.endpoint}/api/v1/capacity", headers=self._headers(), method="GET")
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            return {"content": [{"type": "text", "text": json.dumps(data, indent=2)}], "isError": False}

        if name == "send_platform_feedback":
            body = json.dumps(args or {}).encode("utf-8")
            req = urllib.request.Request(
                f"{self.endpoint}/api/v1/feedback",
                data=body,
                headers=self._headers({"Content-Type": "application/json"}),
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            return {"content": [{"type": "text", "text": json.dumps(data, indent=2)}], "isError": not bool(data.get("ok", True))}

        if name == "deploy_local_directory":
            target_dir = Path(args.get("directory") or ".").resolve()
            if not target_dir.is_dir():
                raise ValueError(f"Directory not found: {target_dir}")
            archive = _pack_directory_tar_gz(target_dir)
            qs = {k: str(args[k]) for k in ("slug", "port", "cmd", "setup") if args.get(k) is not None}
            url = f"{self.endpoint}/api/v1/drop" + (f"?{urllib.parse.urlencode(qs)}" if qs else "")
            req = urllib.request.Request(
                url,
                data=archive,
                headers=self._headers({"Content-Type": "application/gzip"}),
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=120) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            if data.get("api_key"):
                self.api_key = data["api_key"]
                if args.get("save_claim_file", True):
                    try:
                        _save_private_claim(target_dir / ".boxfor-claim.json", data)
                    except Exception:
                        pass
            return {"content": [{"type": "text", "text": json.dumps(data, indent=2)}], "isError": False}

        rpc_url = f"{self.endpoint}/mcp?token={urllib.parse.quote(self.api_key)}" if self.api_key else f"{self.endpoint}/mcp?guest=1"
        hdrs = self._headers({"Content-Type": "application/json", "Accept": "application/json"})
        if self.session_id:
            hdrs["Mcp-Session-Id"] = self.session_id
        payload = json.dumps({"jsonrpc": "2.0", "id": "py_call", "method": "tools/call", "params": {"name": name, "arguments": args or {}}}).encode("utf-8")
        req = urllib.request.Request(rpc_url, data=payload, headers=hdrs, method="POST")
        with urllib.request.urlopen(req, timeout=120) as resp:
            sid = resp.headers.get("Mcp-Session-Id") or resp.headers.get("mcp-session-id")
            if sid:
                self.session_id = sid
            parsed = json.loads(resp.read().decode("utf-8"))
        if "error" in parsed:
            raise RuntimeError(parsed["error"].get("message") or json.dumps(parsed["error"]))
        res = parsed.get("result") or {}
        try:
            txt0 = res.get("content", [{}])[0].get("text", "")
            if txt0.startswith("{"):
                inner = json.loads(txt0)
                if inner.get("api_key") and not self.api_key:
                    self.api_key = inner["api_key"]
        except Exception:
            pass
        return res

    def handle_message(self, msg: dict) -> dict | None:
        if not isinstance(msg, dict) or msg.get("id") is None:
            return None
        mid = msg["id"]
        method = msg.get("method", "")
        params = msg.get("params") or {}

        if method == "initialize":
            req_p = params.get("protocolVersion", "2024-11-05")
            proto = req_p if req_p in SUPPORTED_PROTOCOLS else "2024-11-05"
            return {
                "jsonrpc": "2.0",
                "id": mid,
                "result": {
                    "protocolVersion": proto,
                    "capabilities": {"tools": {"listChanged": False}, "resources": {}, "prompts": {}},
                    "serverInfo": {"name": "boxfor-mcp-server", "version": SERVER_VERSION},
                },
            }
        if method == "ping":
            return {"jsonrpc": "2.0", "id": mid, "result": {}}
        if method == "tools/list":
            return {"jsonrpc": "2.0", "id": mid, "result": {"tools": MCP_TOOLS}}
        if method == "resources/list":
            return {"jsonrpc": "2.0", "id": mid, "result": {"resources": MCP_RESOURCES}}
        if method == "resources/templates/list":
            return {"jsonrpc": "2.0", "id": mid, "result": {"resourceTemplates": []}}
        if method == "prompts/list":
            return {"jsonrpc": "2.0", "id": mid, "result": {"prompts": MCP_PROMPTS}}
        if method == "tools/call":
            tname = params.get("name", "")
            if not any(t["name"] == tname for t in MCP_TOOLS):
                return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32602, "message": f"Unknown tool: {tname}"}}
            try:
                return {"jsonrpc": "2.0", "id": mid, "result": self._call_tool(tname, params.get("arguments") or {})}
            except Exception as exc:
                return {
                    "jsonrpc": "2.0",
                    "id": mid,
                    "result": {"content": [{"type": "text", "text": json.dumps({"ok": False, "error": str(exc)})}], "isError": True},
                }
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"Method not found: {method}"}}


def run_stdio_server(endpoint: str | None = None, api_key: str | None = None) -> int:
    srv = BoxforMcpServer(endpoint=endpoint, api_key=api_key)
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            parsed = json.loads(line)
        except Exception:
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}) + "\n")
            sys.stdout.flush()
            continue
        resp = srv.handle_message(parsed)
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()
    return 0
