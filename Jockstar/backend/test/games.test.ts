import { randomBytes } from 'node:crypto';
import { beforeAll, expect, test } from 'vitest';
import { build, envelope, licenseKey, openEnvelope, server, sha, type Player } from './setup';

const s = server();
let dev: Player, player: Player;
beforeAll(async () => { dev = await s.register('Studio'); player = await s.register('Gamer'); });

test('the developer API refuses everyone else', async () => {
  expect(dev.session.user.isDeveloper).toBe(true);
  for (const [method, path] of [['PUT', '/dev/games/sneaky'], ['POST', '/dev/games/sneaky/builds'], ['PUT', '/dev/news/x'], ['PUT', '/dev/launcher-update'], ['POST', '/dev/games/sneaky/codes'], ['GET', '/dev/games/sneaky/builds'], ['DELETE', '/dev/news/x']] as const) {
    expect((await player.api(method, path, method === 'GET' ? undefined : { title: 'x' })).status, path).toBe(403);
    expect((await s.call(method, path)).status, path).toBe(401);
  }
});

test('claim, licence, and range download', async () => {
  const b = await s.publish(dev, 'star-run'), path = `/games/star-run/builds/${b.buildId}`;
  const listed = (await player.api('GET', '/games')).body.items.find((g: any) => g.id === 'star-run');
  expect(listed).toMatchObject({ owned: false, status: 'released', latest: { buildId: b.buildId, size: 5000 }, achievements: [{ id: 'first' }] });
  expect(openEnvelope((await player.api('GET', '/games/star-run/releases')).body.items[0], (await import('./setup')).releaseKey).payload).toEqual(b.payload);

  expect((await player.api('POST', `${path}/license`, { deviceId: 'pc-1' })).body.error.code).toBe('not_owned');
  expect((await s.raw(`${path}/package`)).status).toBe(401);
  expect((await player.api('POST', '/games/star-run/claim')).status).toBe(204);
  const { body } = await player.api('POST', `${path}/license`, { deviceId: 'pc-1' });
  const license = openEnvelope(body.license, licenseKey);
  expect(license.good).toBe(true);
  expect(license.payload).toMatchObject({ type: 'license', userId: player.id, deviceId: 'pc-1', gameId: 'star-run', buildId: b.buildId, contentKeySha256: sha(Buffer.from(body.contentKey, 'base64')) });
  expect(body.contentKey).toBe(b.contentKey);
  expect(Date.parse(license.payload.offlineUntil) - Date.parse(license.payload.issuedAt)).toBeCloseTo(30 * 86_400_000, -2);
  expect((await s.db.prepare('SELECT content_key FROM builds WHERE build_id = ?').bind(b.buildId).first<any>()).content_key).not.toContain(b.contentKey);

  const get = async (headers: Record<string, string> = {}, method = 'GET') => {
    const r = await s.raw(`${path}/package`, { method, headers: { authorization: `Bearer ${player.session.accessToken}`, ...headers } });
    return { status: r.status, range: r.headers.get('content-range'), etag: r.headers.get('etag')!, length: r.headers.get('content-length'), bytes: Buffer.from(await r.arrayBuffer()) };
  };
  const full = await get();
  expect([full.status, full.bytes.equals(b.bytes)]).toEqual([200, true]);
  const middle = await get({ range: 'bytes=1000-1999', 'if-range': full.etag });
  expect([middle.status, middle.range, middle.bytes.equals(b.bytes.subarray(1000, 2000))]).toEqual([206, 'bytes 1000-1999/5000', true]);
  expect((await get({ range: 'bytes=4000-' })).bytes.equals(b.bytes.subarray(4000))).toBe(true);
  expect((await get({ range: 'bytes=-10' })).bytes.equals(b.bytes.subarray(4990))).toBe(true);
  expect((await get({ range: 'bytes=1-2', 'if-range': '"old"' })).bytes).toHaveLength(5000);
  expect(await get({ range: 'bytes=5000-' })).toMatchObject({ status: 416, range: 'bytes */5000' });
  expect((await get({ 'if-none-match': full.etag })).status).toBe(304);
  expect(await get({}, 'HEAD')).toMatchObject({ status: 200, length: '5000' });
});

test('tampered, untrusted, and mismatched releases are refused', async () => {
  await dev.api('PUT', '/dev/games/forgery', { title: 'Forgery' });
  const b = build('forgery'), good = envelope(b.payload), post = (release: unknown, extra = {}) => dev.api('POST', '/dev/games/forgery/builds', { release, contentKey: b.contentKey, ...extra });
  const changed = Buffer.from(JSON.stringify({ ...b.payload, version: '9.9.9' })).toString('base64');
  expect((await post({ ...good, payload: changed })).body.error.code).toBe('invalid_signature');
  expect((await post({ ...good, keyId: 'other' })).body.error.code).toBe('invalid_signature');
  expect((await post(envelope(b.payload, licenseKey, 'lic-1'))).body.error.code).toBe('invalid_signature');
  expect((await post(envelope({ ...b.payload, type: 'launcher-update' }))).status).toBe(400);
  expect((await post(envelope({ ...b.payload, gameId: 'star-run' }))).status).toBe(400);
  expect((await post(envelope({ ...b.payload, package: { ...b.payload.package, blocks: [] } }))).status).toBe(400);
  expect((await post(good)).status).toBe(201);
  expect((await post(good)).status).toBe(200);
  expect((await post(envelope({ ...b.payload, notes: 'changed' }))).body.error.code).toBe('build_exists');
  expect((await dev.api('PUT', '/dev/games/forgery/channels/stable', { buildId: b.buildId })).body.error.code).toBe('package_missing');
  const other = randomBytes(5000);
  const put = (body: Buffer, sha256: string) => s.raw(`/dev/games/forgery/builds/${b.buildId}/package`, { method: 'PUT', body, headers: { authorization: `Bearer ${dev.session.accessToken}`, 'x-sha256': sha256 } });
  expect((await put(other, sha(other))).status).toBe(409);
  expect((await put(other, sha(b.bytes))).status).toBe(400);
  expect((await put(b.bytes, sha(b.bytes))).status).toBe(201);
});

test('scheduled builds, rollback, and external packages', async () => {
  const one = await s.publish(dev, 'channels', { releasedAt: '2026-01-01T00:00:00.000Z' });
  const two = await s.publish(dev, 'channels', { releasedAt: '2026-02-01T00:00:00.000Z', publishAt: '2099-01-01T00:00:00.000Z', url: 'https://example.com/two.jgame' });
  await dev.api('POST', '/games/channels/claim');
  await player.api('POST', '/games/channels/claim');
  const current = async () => (await player.api('GET', '/games/channels/releases')).body.items.map((e: any) => openEnvelope(e, licenseKey).payload.buildId);
  const license = (who: Player) => who.api('POST', `/games/channels/builds/${two.buildId}/license`, { deviceId: 'pc-1' });
  expect(await current()).toEqual([one.buildId]);
  expect([(await license(player)).status, (await license(dev)).status]).toEqual([404, 200]);
  await s.db.prepare("UPDATE channel_history SET publish_at = '2026-03-01T00:00:00.000Z' WHERE build_id = ?").bind(two.buildId).run();
  await s.db.prepare("UPDATE channel_history SET publish_at = '2026-02-01T00:00:00.000Z' WHERE build_id = ?").bind(one.buildId).run();
  expect(await current()).toEqual([two.buildId, one.buildId]);
  await s.scheduled();
  expect(await s.db.prepare("SELECT target FROM audit_logs WHERE action = 'channel.live'").first('target')).toBe('channels');
  const r = await s.raw(`/games/channels/builds/${two.buildId}/package`, { headers: { authorization: `Bearer ${player.session.accessToken}` } });
  expect([r.status, r.headers.get('location')]).toEqual([302, 'https://example.com/two.jgame']);
  await dev.api('PUT', '/dev/games/channels/channels/stable', { buildId: one.buildId });
  expect(await current()).toEqual([one.buildId]);
  expect((await dev.api('GET', '/dev/games/channels/builds')).body.items.find((b: any) => b.buildId === one.buildId).channels).toEqual(['stable']);
});

test('codes work once, for one player', async () => {
  await dev.api('PUT', '/dev/games/paid', { title: 'Paid', status: 'released', free: false });
  expect((await player.api('POST', '/games/paid/claim')).body.error.code).toBe('not_free');
  const [code, spare] = (await dev.api('POST', '/dev/games/paid/codes', { count: 2 })).body.codes;
  expect((await player.api('POST', '/redeem', { code: code.toLowerCase() })).body).toEqual({ gameId: 'paid' });
  expect((await dev.api('POST', '/redeem', { code })).status).toBe(404);
  expect((await player.api('POST', '/redeem', { code: spare })).body.error.code).toBe('already_owned');
  expect((await dev.api('POST', '/redeem', { code: spare })).status).toBe(200);
});

test('news, assets, and launcher updates', async () => {
  const png = randomBytes(64);
  const up = await s.raw('/dev/assets?name=Hero Art.png', { method: 'POST', body: png, headers: { authorization: `Bearer ${dev.session.accessToken}` } });
  const { url } = await up.json() as any;
  const image = await fetch(new URL(url, s.url));
  expect([image.headers.get('content-type'), Buffer.from(await image.arrayBuffer()).equals(png)]).toEqual(['image/png', true]);
  expect((await dev.api('PUT', '/dev/games/pretty', { title: 'Pretty', art: { hero: url, icon: 'https://example.com/i.png' } })).body.art).toEqual({ icon: 'https://example.com/i.png', portrait: null, landscape: null, hero: url, logo: null });
  expect((await dev.api('PUT', '/dev/games/pretty', { art: { hero: 'http://example.com/a.png' } })).status).toBe(400);

  await dev.api('PUT', '/dev/news/now', { title: 'Now', body: 'Text' });
  await dev.api('PUT', '/dev/news/later', { title: 'Later', body: 'Text', publishAt: '2099-01-01T00:00:00Z' });
  expect((await s.call('GET', '/news')).body.items.map((n: any) => n.id)).toEqual(['now']);
  expect((await dev.api('DELETE', '/dev/news/now')).status).toBe(204);

  const update = envelope({ type: 'launcher-update', version: '1.2.0', channel: 'stable', releasedAt: new Date().toISOString(), notes: '', url: 'https://example.com/JockstarSetup.exe', fileName: 'JockstarSetup.exe', size: 10, sha256: sha('x') });
  expect((await dev.api('PUT', '/dev/launcher-update', { ...update, signature: envelope({}).signature })).status).toBe(400);
  expect((await dev.api('PUT', '/dev/launcher-update', update)).status).toBe(200);
  expect((await s.call('GET', '/launcher/update?channel=stable&version=1.1.9')).body).toEqual(update);
  for (const v of ['1.2.0', '1.10.0']) expect((await s.call('GET', `/launcher/update?channel=stable&version=${v}`)).status).toBe(204);
  expect((await s.call('GET', '/launcher/update?version=1.2.0-beta.1')).status).toBe(200);
});
