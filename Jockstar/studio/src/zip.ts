import { crc32, inflateRawSync } from 'node:zlib';
import { unsafePathReason } from './paths.ts';

export const ZIP_LIMITS = { archive: 512 << 20, entries: 20000, file: 256 << 20, total: 1024 << 20, ratio: 300, ratioFloor: 8 << 20 };
export type ZipLimits = typeof ZIP_LIMITS;

export class ZipError extends Error {}

/** Reads a zip into memory. Every size is checked before anything is inflated, and inflation stops at the declared size. */
export function readZip(zip: Buffer, limits: ZipLimits = ZIP_LIMITS): Map<string, Buffer> {
  const bad = (m: string): never => { throw new ZipError(m); };
  if (zip.length > limits.archive) bad('The archive is too large');
  let end = -1;
  for (let i = zip.length - 22; i >= Math.max(0, zip.length - 22 - 65535); i--) if (zip.readUInt32LE(i) === 0x06054b50) { end = i; break; }
  if (end < 0) bad('Not a zip archive');
  const count = zip.readUInt16LE(end + 10);
  let at = zip.readUInt32LE(end + 16);
  if (count === 0xffff || at === 0xffffffff) bad('Zip64 archives are not supported');
  if (count > limits.entries) bad(`The archive has too many files (${count})`);

  const entries: { name: string; method: number; crc: number; packed: number; size: number; offset: number }[] = [];
  const names = new Set<string>();
  let total = 0;
  for (let i = 0; i < count; i++) {
    if (at + 46 > zip.length || zip.readUInt32LE(at) !== 0x02014b50) bad('The zip directory is damaged');
    const flags = zip.readUInt16LE(at + 8), nameLen = zip.readUInt16LE(at + 28);
    const e = {
      name: zip.toString('utf8', at + 46, at + 46 + nameLen), method: zip.readUInt16LE(at + 10), crc: zip.readUInt32LE(at + 16),
      packed: zip.readUInt32LE(at + 20), size: zip.readUInt32LE(at + 24), offset: zip.readUInt32LE(at + 42),
    };
    const mode = zip.readUInt32LE(at + 38) >>> 16;
    at += 46 + nameLen + zip.readUInt16LE(at + 30) + zip.readUInt16LE(at + 32);
    if (e.name.endsWith('/') && e.size === 0) continue;
    const reason = unsafePathReason(e.name);
    if (reason) bad(`Unsafe path in the archive: ${JSON.stringify(e.name)} (${reason})`);
    if ((mode & 0xf000) === 0xa000) bad(`The archive holds a link: ${e.name}`);
    if (names.has(e.name.toLowerCase())) bad(`Duplicate file in the archive: ${e.name}`);
    names.add(e.name.toLowerCase());
    if (flags & 1) bad('Encrypted archives are not supported');
    if (e.method !== 0 && e.method !== 8) bad(`Unsupported compression in ${e.name}`);
    if (e.size > limits.file) bad(`${e.name} is too large when unpacked`);
    if (e.size > limits.ratioFloor && e.size / Math.max(1, e.packed) > limits.ratio) bad(`${e.name} has a suspicious compression ratio`);
    total += e.size;
    if (total > limits.total) bad('The archive is too large when unpacked');
    entries.push(e);
  }

  const files = new Map<string, Buffer>();
  for (const e of entries) {
    if (e.offset + 30 > zip.length || zip.readUInt32LE(e.offset) !== 0x04034b50) bad(`Damaged entry: ${e.name}`);
    const start = e.offset + 30 + zip.readUInt16LE(e.offset + 26) + zip.readUInt16LE(e.offset + 28);
    if (start + e.packed > zip.length) bad(`Damaged entry: ${e.name}`);
    const raw = zip.subarray(start, start + e.packed);
    let data: Buffer;
    try { data = e.method === 0 ? Buffer.from(raw) : inflateRawSync(raw, { maxOutputLength: Math.max(1, e.size) }); } catch { return bad(`${e.name} does not match its declared size`); }
    if (data.length !== e.size || crc32(data) !== e.crc) bad(`Checksum mismatch in ${e.name}`);
    files.set(e.name, data);
  }
  return files;
}
