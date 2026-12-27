/**
 * Node.js 22 Native `node:sqlite` (WAL) + Real-Time WebSockets Live Starter
 * Zero npm dependencies — starts in <50ms locally and deploys in <1s on boxfor.ai.
 */
import crypto from "node:crypto";
import fs from "node:fs";
import http from "node:http";
import path from "node:path";
import { DatabaseSync } from "node:sqlite";
import { fileURLToPath } from "node:url";

export function resolveDbPath() {
  if (process.env.SQLITE_DB_PATH) {
    fs.mkdirSync(path.dirname(process.env.SQLITE_DB_PATH), { recursive: true });
    return process.env.SQLITE_DB_PATH;
  }
  try {
    fs.accessSync("/data", fs.constants.W_OK);
    return "/data/app.sqlite3";
  } catch {
    const localDir = path.resolve("./data");
    fs.mkdirSync(localDir, { recursive: true });
    return path.join(localDir, "app.sqlite3");
  }
}

export function createApp({ dbPath = resolveDbPath() } = {}) {
  const db = new DatabaseSync(dbPath);
  db.exec(`
    PRAGMA journal_mode = WAL;
    PRAGMA synchronous = NORMAL;
    PRAGMA foreign_keys = ON;
    PRAGMA busy_timeout = 5000;
    CREATE TABLE IF NOT EXISTS messages (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      author TEXT NOT NULL DEFAULT 'anon',
      body TEXT NOT NULL,
      created_at TEXT NOT NULL
    );
  `);

  const insertMsg = db.prepare(
    "INSERT INTO messages (author, body, created_at) VALUES (?, ?, ?)"
  );
  const listMsgs = db.prepare(
    "SELECT id, author, body, created_at FROM messages ORDER BY id DESC LIMIT 100"
  );
  const countMsgs = db.prepare("SELECT COUNT(*) AS count FROM messages");
  const modeQuery = db.prepare("PRAGMA journal_mode");

  const wsClients = new Set();

  function encodeWsTextFrame(text) {
    const payload = Buffer.from(text, "utf8");
    let header;
    if (payload.length < 126) {
      header = Buffer.from([0x81, payload.length]);
    } else if (payload.length < 65536) {
      header = Buffer.alloc(4);
      header[0] = 0x81;
      header[1] = 126;
      header.writeUInt16BE(payload.length, 2);
    } else {
      header = Buffer.alloc(10);
      header[0] = 0x81;
      header[1] = 127;
      header.writeBigUInt64BE(BigInt(payload.length), 2);
    }
    return Buffer.concat([header, payload]);
  }

  function broadcast(eventObj) {
    const frame = encodeWsTextFrame(JSON.stringify(eventObj));
    for (const sock of wsClients) {
      if (!sock.destroyed) sock.write(frame);
    }
  }

  function addMessage(author, body) {
    const cleanAuthor = String(author || "anon").trim().slice(0, 60) || "anon";
    const cleanBody = String(body || "").trim().slice(0, 500);
    if (!cleanBody) return null;
    const now = new Date().toISOString();
    const res = insertMsg.run(cleanAuthor, cleanBody, now);
    const row = {
      id: Number(res.lastInsertRowid),
      author: cleanAuthor,
      body: cleanBody,
      created_at: now,
    };
    broadcast({ type: "message", item: row });
    return row;
  }

  function readJsonBody(req) {
    return new Promise((resolve, reject) => {
      const chunks = [];
      let total = 0;
      req.on("data", (c) => {
        total += c.length;
        if (total > 65536) {
          reject(new Error("Payload too large"));
          req.destroy();
          return;
        }
        chunks.push(c);
      });
      req.on("end", () => {
        try {
          resolve(chunks.length ? JSON.parse(Buffer.concat(chunks).toString("utf8")) : {});
        } catch (err) {
          reject(err);
        }
      });
      req.on("error", reject);
    });
  }

  const server = http.createServer(async (req, res) => {
    const url = new URL(req.url || "/", "http://localhost");

    if (req.method === "GET" && url.pathname === "/health") {
      const { journal_mode } = modeQuery.get();
      const { count } = countMsgs.get();
      res.writeHead(200, { "Content-Type": "application/json" });
      res.end(
        JSON.stringify({
          ok: true,
          node_version: process.version,
          db_path: dbPath,
          persistent_data_mount: dbPath.startsWith("/data/"),
          sqlite_journal_mode: journal_mode,
          messages_count: Number(count),
          ws_clients: wsClients.size,
        })
      );
      return;
    }

    if (req.method === "GET" && url.pathname === "/api/messages") {
      res.writeHead(200, { "Content-Type": "application/json" });
      res.end(JSON.stringify({ messages: listMsgs.all(), db_path: dbPath }));
      return;
    }

    if (req.method === "POST" && url.pathname === "/api/messages") {
      try {
        const body = await readJsonBody(req);
        const created = addMessage(body.author, body.body);
        if (!created) {
          res.writeHead(400, { "Content-Type": "application/json" });
          res.end(JSON.stringify({ error: "body is required" }));
          return;
        }
        res.writeHead(201, { "Content-Type": "application/json" });
        res.end(JSON.stringify(created));
      } catch (err) {
        res.writeHead(400, { "Content-Type": "application/json" });
        res.end(JSON.stringify({ error: String(err.message || err) }));
      }
      return;
    }

    if (req.method === "GET" && url.pathname === "/") {
      const { journal_mode } = modeQuery.get();
      const badge = dbPath.startsWith("/data/")
        ? "/data NVMe (durable across updates)"
        : `local (${dbPath})`;
      res.writeHead(200, { "Content-Type": "text/html; charset=utf-8" });
      res.end(`<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Node 22 node:sqlite + WebSockets Live Starter</title>
  <style>
    body { font: 15px/1.55 system-ui, -apple-system, sans-serif; max-width: 680px; margin: 40px auto; padding: 0 18px; color: #111; background: #fafafa; }
    .card { background: #fff; border: 1px solid #e5e7eb; border-radius: 12px; padding: 20px; box-shadow: 0 1px 2px rgba(0,0,0,.04); }
    code { background: #f3f4f6; padding: 2px 6px; border-radius: 5px; font-size: 13px; }
    form { display: flex; gap: 8px; margin-top: 12px; }
    input { padding: 9px 12px; border: 1px solid #d1d5db; border-radius: 8px; font-size: 14px; }
    button { padding: 9px 16px; border: 0; border-radius: 8px; background: #111827; color: #fff; font-weight: 600; cursor: pointer; }
    ul { list-style: none; padding: 0; margin: 14px 0 0; }
    li { padding: 8px 0; border-bottom: 1px solid #f3f4f6; }
  </style>
</head>
<body>
  <div class="card">
    <h1 style="margin:0 0 6px;font-size:22px;">Node 22 <code>node:sqlite</code> + WebSockets Starter</h1>
    <p style="margin:0;color:#4b5563;">DB: <code>${badge}</code> · Journal: <code>${String(journal_mode).toUpperCase()}</code> · WS: <code id="ws-state">connecting...</code> · <a href="/health">/health</a></p>
    <form id="f">
      <input id="author" placeholder="Name" value="agent" style="width:110px;" />
      <input id="body" placeholder="Broadcast & persist via WebSocket / REST..." style="flex:1;" required />
      <button type="submit">Send</button>
    </form>
    <ul id="list"></ul>
  </div>
  <script>
    const ul = document.getElementById('list');
    const wsState = document.getElementById('ws-state');
    const items = [];
    function render() {
      ul.innerHTML = items.map(m =>
        '<li><strong>' + m.author.replace(/</g,'&lt;') + ':</strong> ' +
        m.body.replace(/</g,'&lt;') +
        ' <small style="color:#6b7280">(' + m.created_at + ')</small></li>'
      ).join('') || '<li style="color:#6b7280">No messages yet — send one above!</li>';
    }
    fetch('/api/messages').then(r => r.json()).then(d => {
      items.push(...d.messages);
      render();
    });
    const proto = location.protocol === 'https:' ? 'wss:' : 'ws:';
    const ws = new WebSocket(proto + '//' + location.host + '/ws');
    ws.onopen = () => { wsState.textContent = 'connected (' + proto + ')'; };
    ws.onclose = () => { wsState.textContent = 'closed'; };
    ws.onmessage = (ev) => {
      const msg = JSON.parse(ev.data);
      if (msg.type === 'message') {
        items.unshift(msg.item);
        render();
      }
    };
    document.getElementById('f').addEventListener('submit', async (e) => {
      e.preventDefault();
      const author = document.getElementById('author').value;
      const bodyEl = document.getElementById('body');
      if (ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify({ author, body: bodyEl.value }));
      } else {
        await fetch('/api/messages', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ author, body: bodyEl.value })
        });
      }
      bodyEl.value = '';
    });
  </script>
</body>
</html>`);
      return;
    }

    res.writeHead(404, { "Content-Type": "application/json" });
    res.end(JSON.stringify({ error: "Not found" }));
  });

  server.on("upgrade", (req, socket) => {
    const key = req.headers["sec-websocket-key"];
    if (!key) {
      socket.destroy();
      return;
    }
    const accept = crypto
      .createHash("sha1")
      .update(key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11")
      .digest("base64");
    socket.write(
      "HTTP/1.1 101 Switching Protocols\r\n" +
        "Upgrade: websocket\r\n" +
        "Connection: Upgrade\r\n" +
        `Sec-WebSocket-Accept: ${accept}\r\n\r\n`
    );
    wsClients.add(socket);

    socket.on("data", (buf) => {
      if (buf.length < 2) return;
      const opcode = buf[0] & 0x0f;
      if (opcode === 0x08) {
        wsClients.delete(socket);
        socket.end();
        return;
      }
      if (opcode === 0x09) {
        // Ping -> Pong
        socket.write(Buffer.from([0x8a, 0x00]));
        return;
      }
      if (opcode !== 0x01) return;
      const masked = (buf[1] & 0x80) !== 0;
      let len = buf[1] & 0x7f;
      let offset = 2;
      if (len === 126) {
        if (buf.length < 4) return;
        len = buf.readUInt16BE(2);
        offset = 4;
      } else if (len === 127) {
        return;
      }
      const mask = masked ? buf.subarray(offset, offset + 4) : null;
      if (masked) offset += 4;
      if (buf.length < offset + len) return;
      const payload = Buffer.alloc(len);
      for (let i = 0; i < len; i++) {
        payload[i] = masked ? buf[offset + i] ^ mask[i % 4] : buf[offset + i];
      }
      const text = payload.toString("utf8");
      try {
        const parsed = JSON.parse(text);
        addMessage(parsed.author, parsed.body);
      } catch {
        addMessage("ws", text);
      }
    });

    const cleanup = () => wsClients.delete(socket);
    socket.on("close", cleanup);
    socket.on("error", cleanup);
  });

  return { server, db, dbPath };
}

const isMain = process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url);
if (isMain) {
  const port = Number(process.env.PORT || 3000);
  const { server, dbPath } = createApp();
  server.listen(port, "0.0.0.0", () => {
    console.log(`Node 22 SQLite+WS starter listening on http://0.0.0.0:${port} (DB: ${dbPath})`);
  });
}
