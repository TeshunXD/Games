import { readFile } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { createInterface } from 'node:readline';
import { Writable } from 'node:stream';
import { fileURLToPath } from 'node:url';
import { parseArgs } from 'node:util';
import { Api } from './api.ts';
import { buildGame, listBuilds, loadBuild, verifyBuild } from './build.ts';
import { loadGame } from './games.ts';
import { publishBuild, publishNews } from './publish.ts';
import { inspectSb3 } from './sb3.ts';
import { defaultKeyDir, findRepoRoot, generateKeys, loadTrust } from './sign.ts';

const HELP = `Jockstar Studio command line

  keygen [--dir <folder>] [--passphrase]        make signing keys and trust.json (default ~/.jockstar/keys)
  inspect <project.sb3>                          check a project and list its extensions
  build <game folder> --version 1.0.0 [--notes "text"]
  verify <package.jgame> [--key <build.json>] [--release <release.json>]
  publish <game folder> [--build <id>] [--channel stable] [--at <time>] [--package-url <url>] --server <url> --user <name>
  rollback <game folder> --build <id> [--channel stable] --server <url> --user <name>
  news add --title <text> [--game <id>] [--kind news|patch] [--summary <text>] [--body <text> | --body-file <file>] [--art <url>] [--at <time>] --server <url> --user <name>
  studio                                         open the dashboard

Passwords come from JOCKSTAR_PASSWORD or a prompt. A key passphrase comes from JOCKSTAR_KEY_PASSPHRASE or a prompt.`;

const { values: v, positionals: [command, ...args] } = parseArgs({
  allowPositionals: true,
  options: Object.fromEntries(['dir', 'version', 'notes', 'key', 'release', 'build', 'channel', 'at', 'package-url', 'server', 'user', 'title', 'game', 'kind', 'summary', 'body', 'body-file', 'art']
    .map(k => [k, { type: 'string' as const }]).concat([['passphrase', { type: 'boolean' as const }], ['help', { type: 'boolean' as const }]] as any)) as Record<string, { type: 'string' }>,
});
const opt = v as Record<string, string | undefined>;

function askHidden(label: string): Promise<string> {
  if (!process.stdin.isTTY) return Promise.reject(new Error(`${label} is needed. Set it in the environment.`));
  process.stdout.write(`${label}: `);
  const rl = createInterface({ input: process.stdin, output: new Writable({ write: (_c, _e, cb) => cb() }), terminal: true });
  return new Promise(done => rl.question('', a => { rl.close(); process.stdout.write('\n'); done(a); }));
}
const need = (name: string, value = opt[name]): string => { if (!value) throw new Error(`--${name} is missing`); return value; };
const target = () => { if (!args[0]) throw new Error('Name a file or folder'); return args[0]; };
async function connect(): Promise<Api> {
  const api = new Api(need('server')), user = need('user');
  await api.login(user, process.env.JOCKSTAR_PASSWORD ?? await askHidden('Password'));
  if (!api.session!.user.isDeveloper) throw new Error(`${user} is not a developer on ${api.base}`);
  return api;
}
async function unlockKeys() {
  const pem = join(defaultKeyDir(), 'release.key.pem');
  if (!process.env.JOCKSTAR_KEY_PASSPHRASE && existsSync(pem) && (await readFile(pem, 'utf8')).includes('ENCRYPTED')) process.env.JOCKSTAR_KEY_PASSPHRASE = await askHidden('Key passphrase');
}

const commands: Record<string, () => Promise<void>> = {
  async keygen() {
    const dir = resolve(opt.dir ?? defaultKeyDir());
    const repo = findRepoRoot(dir);
    if (repo) throw new Error(`${dir} is inside the repository ${repo}. Pick a folder outside it, so private keys are never committed.`);
    const phrase = v.passphrase ? process.env.JOCKSTAR_KEY_PASSPHRASE ?? await askHidden('New passphrase') : undefined;
    const trust = await generateKeys(dir, phrase || undefined);
    console.log(`Keys written to ${dir}\nPublic part: ${join(dir, 'trust.json')}`);
    for (const k of trust.keys) console.log(`  ${k.keyId}  ${k.usage.join(', ')}`);
    console.log('Back this folder up. Without it you cannot sign updates that installed launchers accept.');
  },
  async inspect() {
    const { report: r } = inspectSb3(await readFile(target()));
    console.log(`${r.ok ? 'Ready to build' : 'Cannot be built'}: ${r.sprites} sprites, ${r.blocks} blocks, ${r.costumes} costumes, ${r.sounds} sounds, ${(r.bytes / 1e6).toFixed(1)} MB`);
    console.log(`Stage ${r.stage.width}x${r.stage.height} at ${r.stage.framerate} fps${r.twconfig ? '' : ' (no TurboWarp settings stored)'}`);
    for (const e of r.extensions) console.log(`Extension ${e.id}: ${e.status}. ${e.note}`);
    if (r.achievementIds.length) console.log(`Achievements used: ${r.achievementIds.join(', ')}`);
    for (const m of r.warnings) console.log(`Warning: ${m}`);
    for (const m of r.errors) console.log(`Error: ${m}`);
    if (!r.ok) process.exitCode = 1;
  },
  async build() {
    await unlockKeys();
    const { record, dir } = await buildGame(await loadGame(target()), { version: need('version'), notes: opt.notes, log: console.log });
    console.log(`Build ${record.buildId}\n${dir}`);
  },
  async verify() {
    const file = resolve(target()), dir = dirname(file);
    const record = JSON.parse(await readFile(opt.key ?? join(dir, 'build.json'), 'utf8'));
    const release = JSON.parse(await readFile(opt.release ?? join(dir, 'release.json'), 'utf8'));
    const r = await verifyBuild(file, Buffer.from(record.contentKey, 'base64'), release, await loadTrust());
    console.log(`Valid: ${r.payload.gameId} ${r.payload.version}, ${r.files} files, ${(r.bytes / 1e6).toFixed(1)} MB unpacked`);
  },
  async publish() {
    const game = await loadGame(target());
    const buildId = opt.build ?? (await listBuilds(game.data.id))[0]?.buildId;
    if (!buildId) throw new Error('Nothing is built yet. Run build first.');
    await unlockKeys();
    await publishBuild(await connect(), game, buildId, { channel: opt.channel, publishAt: opt.at, packageUrl: opt['package-url'], log: console.log });
  },
  async rollback() {
    const game = await loadGame(target()), channel = opt.channel ?? 'stable', buildId = need('build');
    await (await connect()).setChannel(game.data.id, channel, buildId);
    const local = await loadBuild(game.data.id, buildId).catch(() => null);
    console.log(`${channel} now serves ${local?.record.version ?? buildId}`);
  },
  async news() {
    if (args[0] !== 'add') throw new Error('Use: news add --title <text>');
    const kind = (opt.kind ?? 'news') as 'news' | 'patch';
    if (!['news', 'patch'].includes(kind)) throw new Error('--kind is news or patch');
    const item = { gameId: opt.game ?? null, kind, title: need('title'), summary: opt.summary ?? '', body: opt['body-file'] ? await readFile(opt['body-file'], 'utf8') : opt.body ?? '', art: opt.art ?? '', publishedAt: opt.at ?? new Date().toISOString() };
    console.log(`Posted ${await publishNews(await connect(), item)}`);
  },
  async studio() { await (await import('./dashboard/server.ts')).startDashboard(); },
};

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const run = command && Object.hasOwn(commands, command) ? commands[command] : undefined;
  if (!run) { console.log(HELP); process.exitCode = command && !v.help ? 1 : 0; }
  else run().catch(e => { console.error(`Error: ${e.message}`); process.exitCode = 1; });
}
