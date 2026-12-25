/**
 * Complete 26-tool MCP Schema & Capability Definitions for boxfor MCP Server.
 * Served directly in-process during `tools/list` (works 100% offline for schema inspection).
 */
export const SERVER_VERSION = '1.2.1';
export const MCP_TOOLS = [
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
    "description": "Generate a direct 1-click claim & payment link ($39/month flat, or $99 for 3 months prepaid \u2014 zero developer account setup required) to keep a 72-hour preview box running permanently 24/7 on dedicated Ubuntu 24.04 KVM while keeping all files and URLs.",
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
];

export const MCP_RESOURCES = [
  {
    uri: 'boxfor://spec/quickstart',
    name: 'boxfor.ai Linux & HTTPS Deployment Quickstart',
    description: 'Zero-signup Ubuntu 24.04 VM provisioning, persistent /data SQLite rules, and 0.0.0.0 port binding guide.',
    mimeType: 'text/markdown',
  },
  {
    uri: 'boxfor://local/claim-state',
    name: 'Active Local .boxfor-claim.json Session Metadata',
    description: 'Displays the active box_id, public https://<slug>.boxfor.ai URL, and expiry timestamp in the current workspace (redacts raw API key).',
    mimeType: 'application/json',
  },
];

export const MCP_PROMPTS = [
  {
    name: 'deploy-local-project',
    description: 'Package and deploy the current workspace to an isolated Ubuntu 24.04 VM with a public HTTPS/WSS URL.',
    arguments: [
      { name: 'directory', description: 'Local project directory path (default: .)', required: false },
      { name: 'slug', description: 'Desired public subdomain (<slug>.boxfor.ai)', required: false },
    ],
  },
  {
    name: 'self-host-open-source-app',
    description: 'Provision a pre-verified open-source application (PocketBase, Gitea, Forgejo, Memos, n8n, Uptime Kuma, Meilisearch) on a dedicated HTTPS URL.',
    arguments: [
      { name: 'app_id', description: 'Open-source app identifier (e.g. pocketbase, memos, n8n, uptime-kuma)', required: true },
      { name: 'slug', description: 'Optional public subdomain slug', required: false },
    ],
  },
];
