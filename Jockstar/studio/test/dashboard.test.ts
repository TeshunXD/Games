import assert from 'node:assert/strict';
import { mkdtempSync, rmSync } from 'node:fs';
import { request } from 'node:http';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { after, before, test } from 'node:test';

const dir = mkdtempSync(join(tmpdir(), 'studio-dashboard-'));
Object.assign(process.env, { JOCKSTAR_GAMES: join(dir, 'games'), JOCKSTAR_KEYS: join(dir, 'keys'), JOCKSTAR_BUILDS: join(dir, 'builds') });
const { startDashboard } = await import('../src/dashboard/server.ts');
let base: URL, cookie = '', close = () => {};
const send = (method: string, path: string, headers: Record<string, string> = {}, body = '') => new Promise<{ status: number; headers: any; text: string }>((ok, fail) => {
  const r = request({ host: '127.0.0.1', port: base.port, method, path, headers }, res => { let text = ''; res.on('data', d => { text += d; }).on('end', () => ok({ status: res.statusCode!, headers: res.headers, text })); });
  r.on('error', fail).end(body);
});
const post = (path: string, value: unknown, extra = {}) => send('POST', path, { cookie, origin: base.origin, 'content-type': 'application/json', ...extra }, JSON.stringify(value));
before(async () => {
  const d = await startDashboard();
  close = d.close; base = new URL(d.url);
  cookie = (await send('GET', `${base.pathname}${base.search}`)).headers['set-cookie'][0].split(';')[0];
});
after(() => { close(); rmSync(dir, { recursive: true, force: true }); });

test('the dashboard needs its session token', async () => {
  assert.equal((await send('GET', '/')).status, 401);
  assert.equal((await send('GET', '/?token=wrong')).status, 401);
  assert.equal((await send('GET', '/api/state', { cookie: 'studio=x' })).status, 401);
  assert.equal((await send('GET', '/api/state', { cookie })).status, 200);
});
test('other hosts and origins are refused', async () => {
  assert.equal((await send('GET', '/api/state', { cookie, host: 'evil.test' })).status, 421);
  assert.equal((await send('GET', '/api/state', { cookie, host: `localhost:${base.port}` })).status, 421);
  assert.equal((await send('GET', '/api/state', { cookie, origin: 'http://evil.test' })).status, 403);
  assert.equal((await post('/api/keys', {}, { origin: 'http://evil.test' })).status, 403);
  assert.equal((await send('POST', '/api/keys', { cookie, 'content-type': 'application/json' }, '{}')).status, 403);
});
test('games are created once and file paths stay inside the game folder', async () => {
  assert.equal((await post('/api/games', { id: '../x', title: 'x' })).status, 400);
  assert.equal((await post('/api/games', { id: 'one-game', title: 'One' })).status, 200);
  assert.equal((await post('/api/games', { id: 'one-game', title: 'One' })).status, 400);
  for (const p of ['../../keys/a.png', '/etc/a.png', '..\\a.png']) assert.equal((await send('GET', `/api/games/one-game/file?path=${encodeURIComponent(p)}`, { cookie })).status, 400, p);
});
test('keys with a passphrase lock and unlock, and are never sent', async () => {
  const made = await post('/api/keys', { passphrase: 'correct horse' });
  assert.equal(JSON.parse(made.text).keys.state, 'ready');
  assert.doesNotMatch(made.text, /PRIVATE|"d"/);
  delete process.env.JOCKSTAR_KEY_PASSPHRASE;
  assert.equal(JSON.parse((await send('GET', '/api/state', { cookie })).text).keys.state, 'locked');
  assert.equal((await post('/api/unlock', { passphrase: 'wrong' })).status, 403);
  assert.equal(JSON.parse((await post('/api/unlock', { passphrase: 'correct horse' })).text).keys.state, 'ready');
  assert.equal((await post('/api/keys', {})).status, 400);
  delete process.env.JOCKSTAR_KEY_PASSPHRASE;
});
