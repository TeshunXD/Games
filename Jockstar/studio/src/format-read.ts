// Reader for .jgame, written from the contract alone. It shares no code with the writer, so a mistake in one shows up in the other.
import { createDecipheriv, createHash, timingSafeEqual } from 'node:crypto';
import { closeSync, fstatSync, openSync, readSync } from 'node:fs';
import { brotliDecompressSync } from 'node:zlib';

export interface Header { format: 1; gameId: string; buildId: string; version: string; keyId: string; noncePrefix: string; chunkSize: number; chunkCount: number; indexLen: number }
export interface Entry { path: string; size: number; sha256: string; compression: 'br' | 'none'; firstChunk: number; chunkCount: number; storedSize: number }

export class JgameError extends Error {
  constructor(public readonly code: string, message: string) { super(message); this.name = 'JgameError'; }
}
const fail = (code: string, message: string): never => { throw new JgameError(code, message); };
const isCount = (n: unknown, max = Number.MAX_SAFE_INTEGER): n is number => Number.isSafeInteger(n) && (n as number) >= 0 && (n as number) <= max;

const MAX_INDEX = 64 * 1024 * 1024;
const MAX_FILE = 512 * 1024 * 1024;

function checkPath(p: unknown): string {
  if (typeof p !== 'string' || !p || p.length > 240) return fail('unsafe_path', 'Bad path in the package index');
  const segments = p.split('/');
  if (/^[a-z]:/i.test(p) || p.includes('\\') || p.includes('\0') || p.includes(':') || segments.some(s => !s || s === '.' || s === '..')) {
    return fail('unsafe_path', `Unsafe path in the package index: ${p}`);
  }
  return p;
}

export class JgameReader {
  readonly header!: Header;
  readonly entries = new Map<string, Entry>();
  private readonly fd: number;
  private readonly aadHash: Buffer;
  private readonly prefix!: Buffer;
  private readonly offsets: number[] = [];
  private readonly lengths!: number[];

  constructor(file: string, private readonly key: Buffer) {
    this.fd = openSync(file, 'r');
    try {
      const fileSize = fstatSync(this.fd).size;
      const fixed = this.bytes(0, 12);
      if (fixed.toString('latin1', 0, 8) !== 'JGAME\u0000\u0000\u0001') fail('bad_magic', 'Not a .jgame file');
      const headerLen = fixed.readUInt32LE(8);
      if (headerLen < 2 || headerLen > 65536) fail('bad_header', 'Header length is out of range');
      const headerBytes = this.bytes(12, headerLen);
      this.aadHash = createHash('sha256').update(fixed).update(headerBytes).digest();
      let h: Header;
      try { h = JSON.parse(headerBytes.toString('utf8')); } catch { return fail('bad_header', 'Header is not JSON'); }
      if (h?.format !== 1) fail('bad_header', 'Unknown package format');
      for (const k of ['gameId', 'buildId', 'version', 'keyId', 'noncePrefix'] as const) if (typeof h[k] !== 'string') fail('bad_header', `Header field ${k} is missing`);
      if (!isCount(h.chunkSize, 8388608) || h.chunkSize < 1 || !isCount(h.chunkCount) || !isCount(h.indexLen, MAX_INDEX) || h.indexLen < 17) fail('bad_header', 'Header sizes are out of range');
      this.prefix = Buffer.from(h.noncePrefix, 'base64');
      if (this.prefix.length !== 4 || key.length !== 32) fail('bad_header', 'Bad nonce prefix or key length');
      this.header = h;

      const indexAt = 12 + headerLen;
      const compressed = this.open(0, indexAt, h.indexLen - 16);
      let index: { files: Entry[]; chunks: number[] };
      try { index = JSON.parse(brotliDecompressSync(compressed, { maxOutputLength: MAX_INDEX }).toString('utf8')); } catch { return fail('bad_index', 'Index is not valid'); }
      if (!Array.isArray(index?.files) || !Array.isArray(index?.chunks) || index.chunks.length !== h.chunkCount) fail('bad_index', 'Chunk count does not match the header');
      let at = indexAt + h.indexLen;
      for (const len of index.chunks) {
        if (!isCount(len, h.chunkSize) || len < 1) fail('bad_index', 'Bad chunk length');
        this.offsets.push(at);
        at += len + 16;
      }
      if (at !== fileSize) fail('bad_size', 'Package length does not match its index');
      this.lengths = index.chunks;
      let next = 0;
      const names = new Set<string>();
      for (const e of index.files) {
        checkPath(e?.path);
        if (names.has(e.path.toLowerCase())) fail('unsafe_path', `Duplicate path: ${e.path}`);
        names.add(e.path.toLowerCase());
        if (!isCount(e.size, MAX_FILE) || !isCount(e.storedSize) || !isCount(e.chunkCount) || e.firstChunk !== next || next + e.chunkCount > index.chunks.length
          || !/^[0-9a-f]{64}$/.test(e.sha256) || (e.compression !== 'br' && e.compression !== 'none')) fail('bad_index', `Bad index entry: ${e.path}`);
        let sum = 0;
        for (let i = 0; i < e.chunkCount; i++) sum += index.chunks[next + i];
        if (sum !== e.storedSize) fail('bad_index', `Chunk sizes do not add up: ${e.path}`);
        next += e.chunkCount;
        this.entries.set(e.path, e);
      }
      if (next !== index.chunks.length) fail('bad_index', 'The package has unused chunks');
      if (!this.entries.has('index.html')) fail('bad_index', 'The package has no index.html');
    } catch (e) {
      closeSync(this.fd);
      throw e;
    }
  }

  private bytes(at: number, len: number): Buffer {
    const b = Buffer.alloc(len);
    let got = 0;
    while (got < len) {
      const n = readSync(this.fd, b, got, len - got, at + got);
      if (!n) return fail('truncated', 'The package ends early');
      got += n;
    }
    return b;
  }

  private open(counter: number, at: number, len: number): Buffer {
    const sealed = this.bytes(at, len + 16);
    const c = Buffer.alloc(8);
    c.writeUInt32BE(Math.floor(counter / 2 ** 32), 0);
    c.writeUInt32BE(counter >>> 0, 4);
    const d = createDecipheriv('aes-256-gcm', this.key, Buffer.concat([this.prefix, c]), { authTagLength: 16 });
    d.setAAD(Buffer.concat([this.aadHash, c]));
    d.setAuthTag(sealed.subarray(len));
    try { return Buffer.concat([d.update(sealed.subarray(0, len)), d.final()]); } catch { return fail('auth_failed', 'The package is damaged or was changed'); }
  }

  read(path: string): Buffer {
    const e = this.entries.get(path) ?? fail('not_found', `No such file in the package: ${path}`);
    const parts: Buffer[] = [];
    for (let i = e.firstChunk; i < e.firstChunk + e.chunkCount; i++) parts.push(this.open(i + 1, this.offsets[i], this.lengths[i]));
    let data = Buffer.concat(parts);
    if (e.compression === 'br') {
      try { data = brotliDecompressSync(data, { maxOutputLength: Math.max(1, e.size) }); } catch { return fail('bad_data', `Cannot decompress ${path}`); }
    }
    const sum = createHash('sha256').update(data).digest();
    if (data.length !== e.size || !timingSafeEqual(sum, Buffer.from(e.sha256, 'hex'))) return fail('bad_data', `Content hash mismatch: ${path}`);
    return data;
  }

  /** Reads every file, so every tag and content hash gets checked. */
  verifyAll(): { files: number; bytes: number } {
    let bytes = 0;
    for (const path of this.entries.keys()) bytes += this.read(path).length;
    return { files: this.entries.size, bytes };
  }

  close() { closeSync(this.fd); }
}
