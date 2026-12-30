/**
 * Pure Node.js stdlib POSIX ustar .tar.gz directory packer (zero external dependencies, zero subprocesses).
 */
import fs from "node:fs";
import path from "node:path";
import zlib from "node:zlib";

export const EXCLUDE_DIRS = new Set([
  ".git",
  "node_modules",
  ".venv",
  "venv",
  "__pycache__",
  ".pytest_cache",
  ".mypy_cache",
  ".next",
]);

function shouldExcludeEntry(name) {
  if (EXCLUDE_DIRS.has(name)) return true;
  if (name === ".env" || name.startsWith(".env.")) return true;
  if (name.startsWith(".boxfor")) return true;
  return false;
}

function writeOctal(buf, offset, length, value) {
  const str = Math.max(0, Math.floor(value)).toString(8).padStart(length - 1, "0");
  buf.write(str.slice(-(length - 1)), offset, length - 1, "ascii");
  buf[offset + length - 1] = 0;
}

function buildTarHeader({ name, size, mode, mtimeSec, typeflag = "0", prefix = "" }) {
  const hdr = Buffer.alloc(512, 0);
  hdr.write(name, 0, Math.min(Buffer.byteLength(name), 100), "utf8");
  writeOctal(hdr, 100, 8, mode & 0o7777);
  writeOctal(hdr, 108, 8, 0);
  writeOctal(hdr, 116, 8, 0);
  writeOctal(hdr, 124, 12, size);
  writeOctal(hdr, 136, 12, mtimeSec);
  hdr.fill(0x20, 148, 156); // 8 spaces for checksum calculation
  hdr.write(typeflag, 156, 1, "ascii");
  hdr.write("ustar\0", 257, 6, "ascii");
  hdr.write("00", 263, 2, "ascii");
  if (prefix) {
    hdr.write(prefix, 345, Math.min(Buffer.byteLength(prefix), 155), "utf8");
  }
  let sum = 0;
  for (let i = 0; i < 512; i++) sum += hdr[i];
  const chk = sum.toString(8).padStart(6, "0");
  hdr.write(chk, 148, 6, "ascii");
  hdr[154] = 0;
  hdr[155] = 0x20;
  return hdr;
}

function pad512(len) {
  const rem = len % 512;
  return rem === 0 ? 0 : 512 - rem;
}

function encodeEntryBlocks(arcname, contentBuf, stat) {
  const blocks = [];
  const mode = (stat.mode & 0o111) ? 0o755 : 0o644;
  const mtimeSec = Math.floor((stat.mtimeMs || Date.now()) / 1000);
  let name = arcname;
  let prefix = "";

  if (Buffer.byteLength(arcname) > 100) {
    const slashIdx = arcname.lastIndexOf("/");
    if (slashIdx > 0) {
      const candPrefix = arcname.slice(0, slashIdx);
      const candName = arcname.slice(slashIdx + 1);
      if (Buffer.byteLength(candPrefix) <= 155 && Buffer.byteLength(candName) <= 100) {
        prefix = candPrefix;
        name = candName;
      }
    }
    if (!prefix && Buffer.byteLength(arcname) > 100) {
      const longPathBuf = Buffer.from(arcname + "\0", "utf8");
      blocks.push(
        buildTarHeader({
          name: "././@LongLink",
          size: longPathBuf.length,
          mode: 0o644,
          mtimeSec,
          typeflag: "L",
        }),
        longPathBuf
      );
      const lpPad = pad512(longPathBuf.length);
      if (lpPad > 0) blocks.push(Buffer.alloc(lpPad, 0));
      name = arcname.slice(0, 99);
    }
  }

  blocks.push(
    buildTarHeader({
      name,
      prefix,
      size: contentBuf.length,
      mode,
      mtimeSec,
      typeflag: "0",
    })
  );
  if (contentBuf.length > 0) {
    blocks.push(contentBuf);
    const dataPad = pad512(contentBuf.length);
    if (dataPad > 0) blocks.push(Buffer.alloc(dataPad, 0));
  }
  return blocks;
}

export function packDirectoryTarGz(rootDir) {
  const absRoot = path.resolve(rootDir);
  if (!fs.existsSync(absRoot) || !fs.statSync(absRoot).isDirectory()) {
    throw new Error(`Directory not found: ${absRoot}`);
  }
  const chunks = [];

  function walk(currDir, relPrefix) {
    const entries = fs.readdirSync(currDir, { withFileTypes: true }).sort((a, b) => a.name.localeCompare(b.name));
    for (const ent of entries) {
      if (shouldExcludeEntry(ent.name)) continue;
      const fullPath = path.join(currDir, ent.name);
      const lst = fs.lstatSync(fullPath);
      if (lst.isSymbolicLink()) continue;
      const relPosix = relPrefix ? `${relPrefix}/${ent.name}` : ent.name;
      if (lst.isDirectory()) {
        walk(fullPath, relPosix);
      } else if (lst.isFile()) {
        const fileBuf = fs.readFileSync(fullPath);
        chunks.push(...encodeEntryBlocks(relPosix, fileBuf, lst));
      }
    }
  }

  walk(absRoot, "");
  chunks.push(Buffer.alloc(1024, 0));
  return zlib.gzipSync(Buffer.concat(chunks), { level: 6 });
}
