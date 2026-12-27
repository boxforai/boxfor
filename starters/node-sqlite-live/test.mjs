import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import test from "node:test";
import { createApp } from "./server.mjs";

test("Node 22 node:sqlite WAL + REST + WebSocket persistence", async (t) => {
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "node-sqlite-live-"));
  const dbPath = path.join(tmpDir, "test.sqlite3");
  const { server, db } = createApp({ dbPath });

  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  const { port } = server.address();
  const baseUrl = `http://127.0.0.1:${port}`;

  t.after(async () => {
    await new Promise((resolve) => server.close(resolve));
    db.close();
    fs.rmSync(tmpDir, { recursive: true, force: true });
  });

  const healthRes = await fetch(`${baseUrl}/health`);
  assert.equal(healthRes.status, 200);
  const health = await healthRes.json();
  assert.equal(health.ok, true);
  assert.equal(health.sqlite_journal_mode.toLowerCase(), "wal");

  const postRes = await fetch(`${baseUrl}/api/messages`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ author: "codex", body: "Hello durable node:sqlite!" }),
  });
  assert.equal(postRes.status, 201);

  const listRes = await fetch(`${baseUrl}/api/messages`);
  const listed = await listRes.json();
  assert.equal(listed.messages.length, 1);
  assert.equal(listed.messages[0].body, "Hello durable node:sqlite!");
});
