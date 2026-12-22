// Writes the cross-language fixtures. The signing and content keys are made here for tests only and the private parts are thrown away.
import { createHash } from 'node:crypto';
import { writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { join } from 'node:path';
import { writeJgame, type InputFile } from '../src/format-write.ts';
import { newKeyPair, signEnvelope } from '../src/sign.ts';

const dir = fileURLToPath(new URL('./fixtures/', import.meta.url));
const gameId = 'tiny-test', buildId = '3f0c2b7e-5b0d-4c55-9a51-7c1d3c0f9a10', version = '1.0.0', keyId = buildId;
const save = (name: string, value: unknown) => writeFile(join(dir, name), JSON.stringify(value, null, 2) + '\n');

// deterministic noise, so one stored file spans several chunks
const noise = Buffer.alloc(10000);
for (let i = 0, x = 12345; i < noise.length; i++) { x = (x * 1103515245 + 12345) & 0x7fffffff; noise[i] = x >> 16; }
const runtime = { stageWidth: 480, stageHeight: 360, framerate: 30, interpolation: false, turbo: false, highQualityPen: false, resizeMode: 'preserve-ratio', fullscreenDefault: false, startMode: 'auto', mouseLock: false, gamepad: false, allowNetwork: false, permissions: ['achievements', 'saves', 'profile', 'presence'] };
const achievements = [
  { id: 'first_step', name: 'First Step', description: 'Take one step.', icon: 'icons/first_step.png', iconLocked: 'icons/first_step_locked.png', hidden: false, maxProgress: 1 },
  { id: 'walker', name: 'Walker', description: 'Take 100 steps.', icon: 'icons/walker.png', iconLocked: 'icons/walker_locked.png', hidden: true, maxProgress: 100 },
];
const files: InputFile[] = [
  { path: 'index.html', data: Buffer.from('<!doctype html><meta charset="utf-8"><title>Tiny</title><script src="script.js"></script>\n') },
  { path: 'script.js', data: Buffer.from('// tiny throwaway project\n' + 'console.log("step");\n'.repeat(2000)) },
  { path: 'assets/project.json', data: Buffer.from(JSON.stringify({ targets: [{ isStage: true, name: 'Stage', variables: {}, costumes: [] }], meta: { semver: '3.0.0' } })) },
  { path: 'assets/noise.bin', data: noise },
  { path: 'assets/empty.txt', data: Buffer.alloc(0) },
  { path: 'assets/h\u00e9ros.svg', data: Buffer.from('<svg xmlns="http://www.w3.org/2000/svg" width="1" height="1"/>') },
  { path: 'jockstar/config.json', data: Buffer.from(JSON.stringify({ gameId, buildId, version, runtime, achievements })) },
];
const { contentKey, ...pkg } = await writeJgame(join(dir, 'small.jgame'), files, { gameId, buildId, version, keyId, chunkSize: 4096 });
const release = newKeyPair('test-release', ['release']), license = newKeyPair('test-license', ['license']), update = newKeyPair('test-update', ['launcher-update']);
const contentKeySha256 = createHash('sha256').update(contentKey).digest('hex');
const at = '2026-01-01T00:00:00.000Z';
await save('small.release.json', signEnvelope({ type: 'release', gameId, buildId, version, channel: 'stable', releasedAt: at, notes: 'Test fixture', package: { fileName: 'tiny-test-1.0.0.jgame', ...pkg }, runtime, achievements }, release.signer));
await save('small.license.json', signEnvelope({ type: 'license', licenseId: 'b1f7e6c1-6c61-4a36-9c0c-0d6a3e2f1a11', userId: 'test-user', deviceId: 'test-device', gameId, buildId, keyId, contentKeySha256, issuedAt: at, offlineUntil: '2026-01-31T00:00:00.000Z' }, license.signer));
await save('small.update.json', signEnvelope({ type: 'launcher-update', version: '1.0.1', channel: 'stable', releasedAt: at, notes: 'Test fixture', url: '/JockstarSetup.exe', fileName: 'JockstarSetup.exe', size: 3, sha256: createHash('sha256').update('abc').digest('hex') }, update.signer));
await save('small.key.json', { gameId, buildId, keyId, contentKey: contentKey.toString('base64'), contentKeySha256, files: files.map(f => ({ path: f.path, size: f.data.length, sha256: createHash('sha256').update(f.data).digest('hex') })) });
await save('trust.json', { keys: [release.trust, license.trust, update.trust] });
console.log('fixtures written', pkg.size, 'bytes');
