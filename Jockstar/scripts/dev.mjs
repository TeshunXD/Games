#!/usr/bin/env node
// Local Jockstar platform in one command: node scripts/dev.mjs
//   Makes development keys in .dev/, starts the API on 127.0.0.1, publishes every game in games/ and points the launcher at it.
//   --once           publish and serve only. Without it the Studio dashboard opens too
//   --no-overrides   leave launcher.json and trust.json in the Jockstar data folder alone
//   --port <n>       API port (default 8787)
// Delete .dev/ to start over with new keys and an empty database.
import { spawn, spawnSync } from 'node:child_process';
import { createHash, createPrivateKey, randomBytes, randomUUID } from 'node:crypto';
import { existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { homedir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { parseArgs } from 'node:util';

const { values: flags } = parseArgs({ options: { once: { type: 'boolean' }, 'no-overrides': { type: 'boolean' }, port: { type: 'string', default: '8787' } } });
const root = resolve(dirname(fileURLToPath(import.meta.url)), '..'), dev = join(root, '.dev'), backend = join(root, 'backend'), studio = join(root, 'studio');
const port = Number(flags.port), server = `http://127.0.0.1:${port}`, windows = process.platform === 'win32';
const log = line => console.log(`[dev] ${line}`);
const secret = { mode: 0o600 };
const readJson = (file, fallback) => (existsSync(file) ? JSON.parse(readFileSync(file, 'utf8')) : fallback);
const VERSIONS = { 'grand-seas': '0.13.0' };

let worker, stopping = false;
function stop(code = 0) {
  if (stopping) return;
  stopping = true;
  if (worker?.pid && worker.exitCode === null) {
    if (windows) spawnSync('taskkill', ['/pid', String(worker.pid), '/T', '/F']);
    else try { process.kill(-worker.pid, 'SIGTERM'); } catch { /* already gone */ }
  }
  process.exit(code);
}
process.on('SIGINT', () => stop());
process.on('SIGTERM', () => stop());

async function main() {
  for (const dir of [backend, studio]) {
    if (existsSync(join(dir, 'node_modules'))) continue;
    log(`Installing packages in ${dir}`);
    if (spawnSync('npm ci --no-audit --no-fund', { cwd: dir, shell: true, stdio: 'inherit' }).status !== 0) throw new Error(`npm ci failed in ${dir}`);
  }
  mkdirSync(dev, { recursive: true, mode: 0o700 });
  const keys = join(dev, 'keys');
  Object.assign(process.env, { JOCKSTAR_KEYS: keys, JOCKSTAR_BUILDS: join(dev, 'builds') });
  delete process.env.JOCKSTAR_KEY_PASSPHRASE;
  const { register } = await import(pathToFileURL(createRequire(join(studio, 'package.json')).resolve('tsx/esm/api')).href);
  register();
  const lib = name => import(pathToFileURL(join(studio, 'src', name)).href);
  const [{ generateKeys, loadTrust }, { Api, ApiError }, { buildGame, listBuilds }, { listGames }, { publishBuild, publishNews }] = await Promise.all(['sign.ts', 'api.ts', 'build.ts', 'games.ts', 'publish.ts'].map(lib));

  if (!existsSync(join(keys, 'trust.json'))) { await generateKeys(keys); log(`Development keys made in ${keys}`); }
  const trust = await loadTrust(keys), license = trust.keys.find(k => k.usage.includes('license'));
  const accountFile = join(dev, 'account.json');
  const account = readJson(accountFile, null) ?? { username: 'jockstar_dev', password: process.env.JOCKSTAR_DEV_PASSWORD || randomBytes(9).toString('base64url'), deviceId: randomUUID(), kek: `k1:${randomBytes(32).toString('base64')}` };
  writeFileSync(accountFile, JSON.stringify(account, null, 2), secret);
  writeFileSync(join(backend, '.dev.vars'), [
    '# Written by scripts/dev.mjs. Local development only.',
    `TRUSTED_KEYS='${JSON.stringify(trust)}'`,
    `LICENSE_KEY_ID=${license.keyId}`,
    `LICENSE_SIGNING_KEY=${createPrivateKey(readFileSync(join(keys, 'license.key.pem'))).export({ format: 'der', type: 'pkcs8' }).toString('base64')}`,
    `CONTENT_KEY_KEK=${account.kek}`,
    `DEV_BOOTSTRAP_USERNAME=${account.username}`, '',
  ].join('\n'), secret);

  const wrangler = join(backend, 'node_modules', 'wrangler', 'bin', 'wrangler.js'), state = join(dev, 'state');
  const env = { ...process.env, CI: '1', WRANGLER_SEND_METRICS: 'false', NO_COLOR: '1' };
  if (await fetch(`${server}/v1/health`).then(() => true, () => false)) throw new Error(`Port ${port} is already in use. Stop the other server or pass --port.`);
  log('Updating the local database');
  const migrated = spawnSync(process.execPath, [wrangler, 'd1', 'migrations', 'apply', 'DB', '--local', '--persist-to', state], { cwd: backend, env, encoding: 'utf8' });
  if (migrated.status !== 0) throw new Error(`Migrations failed:\n${migrated.stdout}${migrated.stderr}`);
  log(`Starting the API on ${server}`);
  worker = spawn(process.execPath, [wrangler, 'dev', '--ip', '127.0.0.1', '--port', String(port), '--persist-to', state, '--show-interactive-dev-session=false'], { cwd: backend, env, stdio: ['ignore', 'pipe', 'pipe'], detached: !windows });
  let output = '';
  for (const s of [worker.stdout, worker.stderr]) s.on('data', d => { output = (output + d).slice(-6000); if (/\[?ERROR\]?|Uncaught/.test(String(d))) process.stderr.write(d); });
  worker.on('exit', code => { if (!stopping) { console.error(`[dev] The API stopped (${code}).\n${output}`); stop(1); } });
  for (let i = 0; ; i++) {
    if ((await fetch(`${server}/v1/health`).catch(() => null))?.ok) break;
    if (i > 240) throw new Error(`The API did not start:\n${output}`);
    await new Promise(r => setTimeout(r, 250));
  }

  const api = new Api(server, account.deviceId);
  try { await api.login(account.username, account.password); } catch (e) {
    if (!(e instanceof ApiError) || ![400, 401, 404].includes(e.status)) throw e;
    const { recoveryCodes } = await api.register(account.username, 'Jockstar Dev', account.password);
    writeFileSync(accountFile, JSON.stringify({ ...account, recoveryCodes }, null, 2), secret);
    log(`Registered ${account.username}`);
  }
  if (!api.session.user.isDeveloper) throw new Error(`${account.username} is not a developer on this server. Delete ${dev} and start again.`);

  const publishedFile = join(dev, 'published.json'), published = readJson(publishedFile, {});
  for (const game of await listGames(join(root, 'games'))) {
    const { id, title, tagline, project } = game.data, hash = createHash('sha256');
    for (const f of [join(game.dir, 'game.json'), resolve(game.dir, project), join(root, 'sdk', 'jockstar-extension.js')]) hash.update(readFileSync(f));
    for (const f of readdirSync(join(game.dir, 'art'), { recursive: true }).map(String).sort()) if (/\.(png|jpe?g|webp)$/.test(f)) hash.update(f).update(readFileSync(join(game.dir, 'art', f)));
    const digest = hash.digest('hex'), last = published[id];
    if (last?.digest === digest) { log(`${title} ${last.version} is up to date`); continue; }
    const [major, minor, patch] = (VERSIONS[id] ?? '1.0.0').split('.').map(Number), version = `${major}.${minor}.${patch + (await listBuilds(id)).length}`;
    const notes = last ? 'Updated from the local project.' : `First release of ${title} on Jockstar.`;
    const { record } = await buildGame(game, { version, notes, log: l => log(`${title}: ${l}`) });
    await publishBuild(api, game, record.buildId, { log: l => log(`${title}: ${l}`) });
    const { items } = await api.call('GET', '/games'), art = items.find(g => g.id === id)?.art.landscape ?? '';
    await publishNews(api, { id: `${id}-${version.replaceAll('.', '-')}`, gameId: id, kind: last ? 'patch' : 'news', title: last ? `${title} ${version}` : `${title} is out now`, summary: last ? notes : tagline, body: last ? notes : game.data.description, art, publishedAt: new Date().toISOString() });
    published[id] = { digest, version, buildId: record.buildId };
    writeFileSync(publishedFile, JSON.stringify(published, null, 2));
  }

  if (!flags['no-overrides']) {
    const data = process.env.JOCKSTAR_DATA || join(process.env.LOCALAPPDATA || join(homedir(), '.local', 'share'), 'Jockstar');
    mkdirSync(data, { recursive: true });
    writeFileSync(join(data, 'launcher.json'), JSON.stringify({ serverUrl: server, channel: 'stable' }, null, 2) + '\n');
    writeFileSync(join(data, 'trust.json'), JSON.stringify(trust, null, 2) + '\n');
    log(`The launcher now uses this server (launcher.json and trust.json in ${data}). Delete both files to go back.`);
  }
  log(`Developer account: ${account.username}, password in ${accountFile}`);
  if (!flags.once) {
    const { startDashboard } = await lib('dashboard/server.ts');
    await startDashboard({ server, api });
  }
  console.log(`READY ${server}`);
}
main().catch(e => { console.error(`[dev] ${e.message}`); stop(1); });
