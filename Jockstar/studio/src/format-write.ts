import { createCipheriv, createHash, randomBytes } from 'node:crypto';
import { createReadStream } from 'node:fs';
import { mkdtemp, open, rm, rename, mkdir, type FileHandle } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { Readable } from 'node:stream';
import { pipeline } from 'node:stream/promises';
import { promisify } from 'node:util';
import { brotliCompress, constants, createBrotliCompress } from 'node:zlib';
import { unsafePathReason } from './paths.ts';

export const MAGIC = Buffer.from('JGAME\0\0\x01', 'latin1');
export const BLOCK_SIZE = 4 * 1024 * 1024;
const TAG = 16;
const STORED = /\.(png|jpe?g|webp|gif|mp3|ogg|m4a|woff2?|zip|mp4|webm)$/i;

export interface InputFile { path: string; data: Buffer | string }
export interface WriteOptions {
  gameId: string; buildId: string; version: string; keyId: string;
  chunkSize?: number;
  onProgress?: (done: number, total: number) => void;
}
interface IndexFile { path: string; size: number; sha256: string; compression: 'br' | 'none'; firstChunk: number; chunkCount: number; storedSize: number }
export interface PackageInfo { size: number; sha256: string; blockSize: number; blocks: string[] }

const brotli = promisify(brotliCompress);
const brotliParams = (size: number) => ({ params: {
  [constants.BROTLI_PARAM_QUALITY]: size > 2_000_000 ? 9 : 11,
  [constants.BROTLI_PARAM_LGWIN]: 22,
  [constants.BROTLI_PARAM_SIZE_HINT]: Math.min(size, 0x3fffffff),
} });

function counterBytes(counter: number): Buffer {
  const b = Buffer.alloc(8);
  b.writeBigUInt64BE(BigInt(counter));
  return b;
}

class Sealer {
  private readonly headerHash: Buffer;
  constructor(private readonly key: Buffer, private readonly prefix: Buffer, prelude: Buffer) {
    this.headerHash = createHash('sha256').update(prelude).digest();
  }
  seal(counter: number, plain: Buffer): Buffer {
    const c = counterBytes(counter);
    const cipher = createCipheriv('aes-256-gcm', this.key, Buffer.concat([this.prefix, c]), { authTagLength: TAG });
    cipher.setAAD(Buffer.concat([this.headerHash, c]));
    return Buffer.concat([cipher.update(plain), cipher.final(), cipher.getAuthTag()]);
  }
}

/** Appends one input to the spool, compressed when that helps. Files on disk are streamed. */
async function spoolFile(spool: FileHandle, at: number, file: InputFile): Promise<Omit<IndexFile, 'path' | 'firstChunk' | 'chunkCount'>> {
  if (Buffer.isBuffer(file.data)) {
    const raw = file.data;
    const packed = STORED.test(file.path) || raw.length === 0 ? raw : await brotli(raw, brotliParams(raw.length));
    const useBr = packed.length < raw.length;
    const stored = useBr ? packed : raw;
    if (stored.length) await spool.write(stored, 0, stored.length, at);
    return { size: raw.length, sha256: createHash('sha256').update(raw).digest('hex'), compression: useBr ? 'br' : 'none', storedSize: stored.length };
  }
  const compress = !STORED.test(file.path);
  const hash = createHash('sha256');
  let size = 0, storedSize = 0;
  const tap = async function* (src: AsyncIterable<Buffer>) { for await (const c of src) { hash.update(c); size += c.length; yield c; } };
  const sink = async (src: AsyncIterable<Buffer>) => { for await (const c of src) { await spool.write(c, 0, c.length, at + storedSize); storedSize += c.length; } };
  if (compress) await pipeline(createReadStream(file.data), tap, createBrotliCompress(brotliParams(3_000_000)), sink);
  else await pipeline(createReadStream(file.data), tap, sink);
  return { size, sha256: hash.digest('hex'), compression: compress ? 'br' : 'none', storedSize };
}

/** Writes an encrypted .jgame and returns its hashes and the fresh content key. */
export async function writeJgame(outFile: string, files: InputFile[], opts: WriteOptions): Promise<PackageInfo & { contentKey: Buffer }> {
  const chunkSize = opts.chunkSize ?? 1024 * 1024;
  if (!Number.isInteger(chunkSize) || chunkSize < 1024 || chunkSize > 8 * 1024 * 1024) throw new Error('chunkSize must be 1 KiB to 8 MiB');
  const seen = new Set<string>();
  for (const f of files) {
    const bad = unsafePathReason(f.path);
    if (bad) throw new Error(`Unsafe package path "${f.path}": ${bad}`);
    const folded = f.path.toLowerCase();
    if (seen.has(folded)) throw new Error(`Duplicate package path "${f.path}"`);
    seen.add(folded);
  }
  if (!seen.has('index.html')) throw new Error('The package has no index.html');

  const tmp = await mkdtemp(join(tmpdir(), 'jockstar-'));
  const partial = `${outFile}.partial`;
  await mkdir(dirname(outFile), { recursive: true });
  let out: FileHandle | undefined, spool: FileHandle | undefined;
  try {
    spool = await open(join(tmp, 'spool'), 'wx+', 0o600);
    const index: IndexFile[] = [];
    const chunks: number[] = [];
    let at = 0;
    for (const f of files) {
      const meta = await spoolFile(spool, at, f);
      const firstChunk = chunks.length;
      for (let left = meta.storedSize; left > 0; left -= chunkSize) chunks.push(Math.min(left, chunkSize));
      index.push({ path: f.path, ...meta, firstChunk, chunkCount: chunks.length - firstChunk });
      at += meta.storedSize;
      opts.onProgress?.(index.length, files.length);
    }
    const indexPlain = await brotli(Buffer.from(JSON.stringify({ files: index, chunks })), brotliParams(0));
    const key = randomBytes(32), prefix = randomBytes(4);
    const header = Buffer.from(JSON.stringify({
      format: 1, gameId: opts.gameId, buildId: opts.buildId, version: opts.version, keyId: opts.keyId,
      noncePrefix: prefix.toString('base64'), chunkSize, chunkCount: chunks.length, indexLen: indexPlain.length + TAG,
    }));
    const len = Buffer.alloc(4);
    len.writeUInt32LE(header.length);
    const prelude = Buffer.concat([MAGIC, len, header]);
    const sealer = new Sealer(key, prefix, prelude);
    out = await open(partial, 'w');
    await out.writeFile(prelude);
    await out.writeFile(sealer.seal(0, indexPlain));
    let pos = 0;
    for (let i = 0; i < chunks.length; i++) {
      const plain = Buffer.alloc(chunks[i]);
      const { bytesRead } = await spool.read(plain, 0, plain.length, pos);
      if (bytesRead !== plain.length) throw new Error('Spool file ended early');
      await out.writeFile(sealer.seal(i + 1, plain));
      pos += plain.length;
    }
    await out.sync();
    await out.close();
    out = undefined;
    const info = await hashPackage(partial);
    await rename(partial, outFile);
    return { ...info, contentKey: key };
  } catch (e) {
    await out?.close();
    await rm(partial, { force: true });
    throw e;
  } finally {
    await spool?.close();
    await rm(tmp, { recursive: true, force: true });
  }
}

/** Size, SHA-256 and the 4 MiB block hashes that the release payload carries. */
export async function hashPackage(file: string): Promise<PackageInfo> {
  const whole = createHash('sha256');
  const blocks: string[] = [];
  let block = createHash('sha256'), inBlock = 0, size = 0;
  for await (const data of createReadStream(file, { highWaterMark: 1 << 20 }) as Readable & AsyncIterable<Buffer>) {
    whole.update(data);
    size += data.length;
    for (let o = 0; o < data.length;) {
      const n = Math.min(BLOCK_SIZE - inBlock, data.length - o);
      block.update(data.subarray(o, o + n));
      inBlock += n; o += n;
      if (inBlock === BLOCK_SIZE) { blocks.push(block.digest('hex')); block = createHash('sha256'); inBlock = 0; }
    }
  }
  if (inBlock) blocks.push(block.digest('hex'));
  return { size, sha256: whole.digest('hex'), blockSize: BLOCK_SIZE, blocks };
}
