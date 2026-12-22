import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { mkdtemp, readFile, rm, stat, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { after, before, test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { deflateRawSync, crc32 } from 'node:zlib';
import { JgameError, JgameReader } from '../src/format-read.ts';
import { writeJgame, hashPackage, type InputFile } from '../src/format-write.ts';
import { blankGame } from '../src/games.ts';
import { unsafePathReason } from '../src/paths.ts';
import { inspectSb3 } from '../src/sb3.ts';
import { generateKeys, loadSigner, loadTrust, newKeyPair, signEnvelope, verifyEnvelope } from '../src/sign.ts';
import { readZip, ZIP_LIMITS } from '../src/zip.ts';

let dir: string;
before(async () => { dir = await mkdtemp(join(tmpdir(), 'jockstar-test-')); process.env.JOCKSTAR_BUILDS = join(dir, 'builds'); });
after(() => rm(dir, { recursive: true, force: true }));

type ZipEntry = { name: string; data: Buffer; size?: number; mode?: number };
function makeZip(entries: ZipEntry[]): Buffer {
  const local: Buffer[] = [], central: Buffer[] = [];
  let at = 0;
  for (const e of entries) {
    const name = Buffer.from(e.name), packed = deflateRawSync(e.data), size = e.size ?? e.data.length;
    const l = Buffer.alloc(30), c = Buffer.alloc(46);
    l.writeUInt32LE(0x04034b50); l.writeUInt16LE(8, 8); l.writeUInt32LE(crc32(e.data), 14); l.writeUInt32LE(packed.length, 18); l.writeUInt32LE(size, 22); l.writeUInt16LE(name.length, 26);
    c.writeUInt32LE(0x02014b50); c.writeUInt16LE(8, 10); c.writeUInt32LE(crc32(e.data), 16); c.writeUInt32LE(packed.length, 20); c.writeUInt32LE(size, 24); c.writeUInt16LE(name.length, 28);
    c.writeUInt32LE(((e.mode ?? 0) << 16) >>> 0, 38); c.writeUInt32LE(at, 42);
    local.push(l, name, packed); central.push(c, name);
    at += 30 + name.length + packed.length;
  }
  const dirBytes = Buffer.concat(central), end = Buffer.alloc(22);
  end.writeUInt32LE(0x06054b50); end.writeUInt16LE(entries.length, 8); end.writeUInt16LE(entries.length, 10); end.writeUInt32LE(dirBytes.length, 12); end.writeUInt32LE(at, 16);
  return Buffer.concat([...local, dirBytes, end]);
}

const svg = Buffer.from('<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20"><rect width="20" height="20" fill="#ffb72b"/><!-- MARKER_ASSET_BYTES --></svg>');
const md5 = createHash('md5').update(svg).digest('hex');
function sb3(change: (json: any) => void = () => {}, extra: ZipEntry[] = []): Buffer {
  const json = {
    targets: [{ isStage: true, name: 'Stage', variables: { a: ['MARKER_VARIABLE', 0] }, lists: {}, broadcasts: {}, blocks: {}, comments: { c: { blockId: null, x: 0, y: 0, width: 1, height: 1, minimized: false, text: 'x\n{"framerate":60,"interpolation":true,"width":640,"height":360,"runtimeOptions":{"maxClones":Infinity}} // _twconfig_' }, d: { blockId: null, x: 0, y: 0, width: 1, height: 1, minimized: false, text: 'MARKER_COMMENT' } }, currentCostume: 0, costumes: [{ name: 'b', dataFormat: 'svg', assetId: md5, md5ext: `${md5}.svg`, rotationCenterX: 10, rotationCenterY: 10 }], sounds: [], volume: 100, layerOrder: 0, tempo: 60, videoTransparency: 50, videoState: 'off', textToSpeechLanguage: null }],
    monitors: [], extensions: [] as string[], meta: { semver: '3.0.0', vm: '0.2.0', agent: 'MARKER_AGENT' },
  };
  change(json);
  return makeZip([{ name: 'project.json', data: Buffer.from(JSON.stringify(json)) }, { name: `${md5}.svg`, data: svg }, ...extra]);
}

const inputs: InputFile[] = [
  { path: 'index.html', data: Buffer.from('<!doctype html>MARKER_PAGE') },
  { path: 'assets/project.json', data: Buffer.from('{"targets":[]}') },
  { path: 'big.png', data: Buffer.from(Array.from({ length: 9000 }, (_, i) => (i * 7919) >> 3 & 255)) },
  { path: 'empty.txt', data: Buffer.alloc(0) },
];
const ids = { gameId: 'test-game', buildId: '00000000-0000-4000-8000-000000000001', version: '1.0.0', keyId: 'k1', chunkSize: 2048 };
async function sample(name: string) {
  const file = join(dir, name);
  return { file, ...(await writeJgame(file, inputs, ids)) };
}
const code = (want: string) => (e: unknown) => e instanceof JgameError && e.code === want;
function readAll(file: string, key: Buffer) { const r = new JgameReader(file, key); try { return r.verifyAll(); } finally { r.close(); } }

test('package round trip, including streamed and empty files', async () => {
  const source = join(dir, 'source.txt');
  await writeFile(source, 'streamed '.repeat(5000));
  const file = join(dir, 'round.jgame');
  const { contentKey, ...info } = await writeJgame(file, [...inputs, { path: 'docs/source.txt', data: source }], ids);
  assert.deepEqual(info, await hashPackage(file));
  assert.equal(info.size, (await stat(file)).size);
  const r = new JgameReader(file, contentKey);
  for (const f of inputs) assert.deepEqual(r.read(f.path), f.data);
  assert.equal(r.read('docs/source.txt').toString(), 'streamed '.repeat(5000));
  assert.equal(r.entries.get('big.png')!.chunkCount, 5);
  r.close();
});

test('the committed cross-language fixtures verify', async () => {
  const at = (n: string) => fileURLToPath(new URL(`./fixtures/${n}`, import.meta.url));
  const load = async (n: string) => JSON.parse(await readFile(at(n), 'utf8'));
  const [key, release, license, trust] = await Promise.all(['small.key.json', 'small.release.json', 'small.license.json', 'trust.json'].map(load));
  const payload = verifyEnvelope(release, trust, 'release');
  const { sha256, size, blocks } = await hashPackage(at('small.jgame'));
  assert.deepEqual([sha256, size, blocks], [payload.package.sha256, payload.package.size, payload.package.blocks]);
  assert.equal(readAll(at('small.jgame'), Buffer.from(key.contentKey, 'base64')).files, key.files.length);
  assert.equal(verifyEnvelope(license, trust, 'license').contentKeySha256, key.contentKeySha256);
});

test('changes to header, index, chunks, order and length are rejected', async () => {
  const { file, contentKey } = await sample('tamper.jgame');
  const good = await readFile(file);
  const headerLen = good.readUInt32LE(8), header = JSON.parse(good.toString('utf8', 12, 12 + headerLen));
  const body = 12 + headerLen + header.indexLen;
  const attempt = async (bytes: Buffer) => { const f = join(dir, 'changed.jgame'); await writeFile(f, bytes); return () => readAll(f, contentKey); };
  const flip = (at: number) => { const b = Buffer.from(good); b[at] ^= 1; return b; };

  assert.throws(await attempt(Buffer.from(good.toString('latin1').replace('"version":"1.0.0"', '"version":"1.0.1"'), 'latin1')), code('auth_failed'));
  assert.throws(await attempt(flip(0)), code('bad_magic'));
  assert.throws(await attempt(flip(12 + headerLen)), code('auth_failed'));
  assert.throws(await attempt(flip(body + 3)), code('auth_failed'));
  assert.throws(await attempt(flip(good.length - 1)), code('auth_failed'));
  // big.png fills chunks 2 to 5; two full chunks trade places
  const r = new JgameReader(file, contentKey);
  const at = body + [...r.entries.values()].slice(0, 2).reduce((n, e) => n + e.storedSize + 16, 0);
  r.close();
  const a = good.subarray(at, at + 2064), b = good.subarray(at + 2064, at + 4128);
  assert.throws(await attempt(Buffer.concat([good.subarray(0, at), b, a, good.subarray(at + 4128)])), code('auth_failed'));
  assert.throws(await attempt(good.subarray(0, good.length - 40)), code('bad_size'));
  assert.throws(await attempt(good.subarray(0, 60)), code('truncated'));
  assert.throws(await attempt(Buffer.concat([good, Buffer.alloc(1)])), code('bad_size'));
  assert.throws(() => new JgameReader(file, Buffer.alloc(32)), code('auth_failed'));
});

test('signatures: wrong key, wrong usage, wrong type and changed payloads are rejected', () => {
  const a = newKeyPair('a', ['release']), b = newKeyPair('a', ['release']), lic = newKeyPair('lic', ['license']);
  const trust = { keys: [a.trust, lic.trust] };
  const good = signEnvelope({ type: 'release', version: '1.0.0' }, a.signer);
  assert.equal(verifyEnvelope(good, trust, 'release').version, '1.0.0');
  assert.throws(() => verifyEnvelope(signEnvelope({ type: 'release' }, b.signer), trust, 'release'));
  assert.throws(() => verifyEnvelope(good, trust, 'license'));
  assert.throws(() => verifyEnvelope(signEnvelope({ type: 'release' }, lic.signer), trust, 'license'), /Expected a signed license/);
  assert.throws(() => verifyEnvelope({ ...good, payload: Buffer.from('{"type":"release","version":"9.9.9"}').toString('base64') }, trust, 'release'));
  assert.throws(() => verifyEnvelope({ ...good, keyId: 'other' }, trust, 'release'));
});

test('keys: private files are 0600, encrypted with a passphrase and never overwritten', async () => {
  const keys = join(dir, 'keys');
  await generateKeys(keys, 'secret phrase');
  await assert.rejects(generateKeys(keys), /never overwritten/);
  if (process.platform !== 'win32') assert.equal((await stat(join(keys, 'release.key.pem'))).mode & 0o777, 0o600);
  await assert.rejects(loadSigner('release', keys, ''), /passphrase/);
  await assert.rejects(loadSigner('release', keys, 'wrong'));
  const env = signEnvelope({ type: 'release' }, await loadSigner('release', keys, 'secret phrase'));
  assert.ok(verifyEnvelope(env, await loadTrust(keys), 'release'));
});

test('unsafe paths are rejected by the writer, the reader rules and the zip reader', async () => {
  for (const p of ['../a', '/a', 'a\\b', 'C:/a', 'a//b', './a', 'a/..', 'con', 'aux.txt', 'a.', 'a\0b', '']) {
    assert.ok(unsafePathReason(p), p);
    await assert.rejects(writeJgame(join(dir, 'x.jgame'), [...inputs, { path: p, data: Buffer.alloc(1) }], ids));
    if (p) assert.throws(() => readZip(makeZip([{ name: p, data: Buffer.from('x') }])));
  }
  await assert.rejects(writeJgame(join(dir, 'x.jgame'), [...inputs, { path: 'INDEX.html', data: Buffer.alloc(1) }], ids), /Duplicate/);
  assert.throws(() => readZip(makeZip([{ name: 'link', data: Buffer.from('/etc/passwd'), mode: 0xa1ff }])), /link/);
});

test('zip bombs and damaged archives are stopped', () => {
  const zeros = Buffer.alloc(9 << 20);
  assert.throws(() => readZip(makeZip([{ name: 'a', data: zeros }])), /ratio/);
  assert.throws(() => readZip(makeZip([{ name: 'a', data: zeros, size: 100 }])), /declared size/);
  assert.throws(() => readZip(makeZip([{ name: 'a', data: Buffer.alloc(100), size: 3 * 2 ** 30 }])), /too large/);
  const many = Array.from({ length: 5 }, (_, i) => ({ name: `f${i}`, data: Buffer.alloc(100) }));
  assert.throws(() => readZip(makeZip(many), { ...ZIP_LIMITS, entries: 4 }), /too many/);
  assert.throws(() => readZip(makeZip(many), { ...ZIP_LIMITS, total: 450 }), /too large/);
  assert.throws(() => readZip(Buffer.from('not a zip at all, really')), /Not a zip/);
});

test('inspection finds missing assets, bad extensions and reads twconfig', () => {
  const ok = inspectSb3(sb3());
  assert.ok(ok.report.ok);
  assert.deepEqual(ok.report.stage, { width: 640, height: 360, framerate: 60 });
  assert.equal(ok.report.twconfig!.runtimeOptions!.maxClones, 'Infinity');
  assert.match(inspectSb3(sb3(j => { j.targets[0].costumes[0].assetId = 'a'.repeat(32); j.targets[0].costumes[0].md5ext = `${'a'.repeat(32)}.svg`; })).report.errors.join(), /missing the file/);
  assert.match(inspectSb3(sb3(j => { j.extensions = ['translate']; })).report.errors.join(), /translate/);
  const custom = sb3(j => { j.extensions = ['custom']; j.extensionURLs = { custom: 'data:text/javascript,1' }; });
  assert.equal(inspectSb3(custom).report.ok, false);
  assert.equal(inspectSb3(custom, ['custom']).report.ok, true);
  assert.match(inspectSb3(sb3(() => {}, [{ name: 'notes.txt', data: Buffer.from('x') }])).report.warnings.join(), /unused/);
  assert.throws(() => inspectSb3(makeZip([{ name: 'project.json', data: Buffer.from('{}') }])), /Scratch 3/);
});

test('full build: no plaintext in the package, comments stripped, twconfig applied, verification passes', async () => {
  const { buildGame, loadBuild, verifyBuild } = await import('../src/build.ts');
  const gameDir = join(dir, 'game');
  await (await import('node:fs/promises')).mkdir(gameDir);
  await writeFile(join(gameDir, 'p.sb3'), sb3(j => { j.extensions = ['jockstar']; }));
  const key = newKeyPair('r', ['release']), trust = { keys: [key.trust] };
  const game = { dir: gameDir, data: { ...blankGame('test-game', 'Test Game'), project: 'p.sb3', achievements: [{ id: 'one', name: 'One', description: '', icon: '', iconLocked: '', hidden: false, maxProgress: 3 }] } };
  const { record } = await buildGame(game, { version: '1.2.3', signer: key.signer, trust });
  const { packageFile, release } = await loadBuild('test-game', record.buildId);
  const { payload } = await verifyBuild(packageFile, Buffer.from(record.contentKey, 'base64'), release, trust);
  assert.deepEqual([payload.runtime.stageWidth, payload.runtime.framerate, payload.runtime.interpolation], [640, 60, true]);

  const raw = (await readFile(packageFile)).toString('latin1');
  for (const s of ['project.json', 'PK\x03\x04', 'MARKER_ASSET_BYTES', 'MARKER_VARIABLE', '<svg', 'index.html', 'Scaffolding', record.contentKey]) assert.ok(!raw.includes(s), `found ${JSON.stringify(s)} in the package`);

  const r = new JgameReader(packageFile, Buffer.from(record.contentKey, 'base64'));
  const project = r.read('assets/project.json').toString(), page = r.read('index.html').toString();
  assert.ok(project.includes('MARKER_VARIABLE') && !/MARKER_COMMENT|MARKER_AGENT|_twconfig_/.test(project));
  assert.match(page, /setFramerate\(60\)/);
  assert.match(page, /setInterpolation\(true\)/);
  assert.match(page, /maxClones: Infinity/);
  assert.match(page, /if \(true\) \{\s*scaffolding\.start/);
  assert.ok(!/wss?:|fullscreen-button'|green-flag-button/.test(page.slice(page.indexOf('<body'))));
  assert.equal(JSON.parse(r.read('jockstar/config.json').toString()).achievements[0].maxProgress, 3);
  r.close();
});
