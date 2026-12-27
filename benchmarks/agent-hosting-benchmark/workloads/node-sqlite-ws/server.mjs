/**
 * Reference Workload B: Node.js 22 native node:sqlite WAL + RFC 6455 WebSocket echo/broadcast.
 * Zero external npm packages required (runs on stock Node.js >= 22.5).
 */
import crypto from "node:crypto";
import fs from "node:fs";
import http from "node:http";
import path from "node:path";
import { DatabaseSync } from "node:sqlite";

const PORT = Number(process.env.PORT || 3000);
const dataDir = (() => {
  try {
    fs.accessSync("/data", fs.constants.W_OK);
    return "/data";
  } catch {
    return path.resolve("./data");
  }
})();
fs.mkdirSync(dataDir, { recursive: true });
const dbPath = process.env.SQLITE_DB_PATH || path.join(dataDir, "benchmark-node.sqlite3");

const db = new DatabaseSync(dbPath);
db.exec("PRAGMA journal_mode = WAL; PRAGMA synchronous = NORMAL;");
db.exec("CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY AUTOINCREMENT, body TEXT NOT NULL, ts INTEGER NOT NULL);");

const insertStmt = db.prepare("INSERT INTO messages (body, ts) VALUES (?, ?)");
const countStmt = db.prepare("SELECT COUNT(*) AS count FROM messages");
const modeStmt = db.prepare("PRAGMA journal_mode");

const server = http.createServer((req, res) => {
  if (req.url === "/health") {
    const { journal_mode } = modeStmt.get();
    const { count } = countStmt.get();
    res.writeHead(200, { "Content-Type": "application/json" });
    res.end(JSON.stringify({ ok: true, runtime: process.version, dbPath, journal_mode, messages_count: count }));
    return;
  }
  res.writeHead(200, { "Content-Type": "application/json" });
  res.end(JSON.stringify({ service: "agent-hosting-benchmark-node22", ws_endpoint: "/ws", health: "/health" }));
});

server.on("upgrade", (req, socket) => {
  const key = req.headers["sec-websocket-key"];
  if (!key) {
    socket.destroy();
    return;
  }
  const accept = crypto.createHash("sha1").update(key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").digest("base64");
  socket.write(
    "HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: " + accept + "\r\n\r\n"
  );
  socket.on("data", (buf) => {
    const opcode = buf[0] & 0x0f;
    if (opcode === 0x08) {
      socket.end();
      return;
    }
    const masked = (buf[1] & 0x80) !== 0;
    let len = buf[1] & 0x7f;
    let offset = 2;
    if (len === 126) {
      len = buf.readUInt16BE(2);
      offset = 4;
    }
    const payload = Buffer.alloc(len);
    const mask = masked ? buf.subarray(offset, offset + 4) : null;
    if (masked) offset += 4;
    for (let i = 0; i < len; i++) {
      payload[i] = masked ? buf[offset + i] ^ mask[i % 4] : buf[offset + i];
    }
    const text = payload.toString("utf8");
    insertStmt.run(text, Date.now());
    const reply = Buffer.from(JSON.stringify({ persisted: true, echo: text }));
    const header = reply.length < 126 ? Buffer.from([0x81, reply.length]) : Buffer.from([0x81, 126, reply.length >> 8, reply.length & 0xff]);
    socket.write(Buffer.concat([header, reply]));
  });
});

server.listen(PORT, "0.0.0.0", () => {
  console.log(`Benchmark Node 22 SQLite+WS listening on http://0.0.0.0:${PORT} (DB: ${dbPath})`);
});
