import { randomBytes, randomUUID } from 'node:crypto';
import { beforeAll, expect, test } from 'vitest';
import { server, sha, type Player } from './setup';

const s = server();
let dev: Player, p: Player;
const achievement = (id: string, maxProgress = 1) => ({ id, name: id, description: '', icon: null, iconLocked: null, hidden: false, maxProgress });
beforeAll(async () => {
  dev = await s.register('Studio');
  p = await s.register('Saver');
  await s.publish(dev, 'cloudy', { achievements: [achievement('first'), achievement('coins', 100)] });
  await p.api('POST', '/games/cloudy/claim');
});

test('cloud saves: versions, conflict, retry, and history', async () => {
  const put = (text: string, baseVersion: number, extra = {}) => p.api('PUT', '/saves/cloudy/main', { baseVersion, data: Buffer.from(text).toString('base64'), sha256: sha(text), modifiedAt: new Date().toISOString(), deviceName: 'PC', summary: text, ...extra });
  expect((await put('one', 0)).body).toMatchObject({ slot: 'main', version: 1, size: 3, sha256: sha('one') });
  expect((await put('two', 0))).toMatchObject({ status: 409, body: { error: { code: 'save_conflict' }, current: { version: 1 } } });
  expect((await put('one', 0))).toMatchObject({ status: 200, body: { version: 1 } });
  expect((await put('bad', 1, { sha256: sha('other') })).body.error.code).toBe('hash_mismatch');

  const race = await Promise.all(['a', 'b', 'c', 'd'].map(t => put(t, 1)));
  expect(race.map(r => r.status).sort()).toEqual([200, 409, 409, 409]);
  for (let v = 2; v < 8; v++) expect((await put(`v${v + 1}`, v)).status).toBe(200);
  expect(Buffer.from((await p.api('GET', '/saves/cloudy/main')).body.data, 'base64').toString()).toBe('v8');
  expect((await p.api('GET', '/saves/cloudy/main?version=4')).body.summary).toBe('v4');
  expect((await p.api('GET', '/saves/cloudy/main?version=3')).status).toBe(404);
  expect((await p.api('GET', '/saves/cloudy')).body.items).toMatchObject([{ slot: 'main', version: 8 }]);
  expect((await dev.api('GET', '/saves/cloudy')).body.items).toEqual([]);

  const big = randomBytes(512 * 1024), save = (b: Buffer) => p.api('PUT', '/saves/cloudy/big', { baseVersion: 0, data: b.toString('base64'), sha256: sha(b), modifiedAt: new Date().toISOString(), deviceName: 'PC' });
  expect((await save(Buffer.concat([big, Buffer.from('x')]))).status).toBe(413);
  expect((await save(big)).body.size).toBe(524288);
  expect((await p.api('GET', '/saves/cloudy/big')).body.data).toBe(big.toString('base64'));
});

test('achievements merge, and play sessions count once', async () => {
  const early = '2026-01-01T00:00:00.000Z', late = '2026-02-01T00:00:00.000Z', put = (...items: object[]) => p.api('PUT', '/me/achievements', { items });
  await put({ gameId: 'cloudy', id: 'coins', progress: 60, unlockedAt: null }, { gameId: 'cloudy', id: 'first', progress: 1, unlockedAt: late }, { gameId: 'cloudy', id: 'unknown', progress: 1, unlockedAt: late });
  const merged = (await put({ gameId: 'cloudy', id: 'coins', progress: 40, unlockedAt: null }, { gameId: 'cloudy', id: 'first', progress: 0, unlockedAt: early })).body.items;
  expect(merged).toEqual([{ gameId: 'cloudy', id: 'coins', progress: 60, unlockedAt: null }, { gameId: 'cloudy', id: 'first', progress: 1, unlockedAt: early }]);

  const end = Date.now(), session = { id: randomUUID(), gameId: 'cloudy', startedAt: new Date(end - 3_600_000).toISOString(), endedAt: new Date(end).toISOString(), seconds: 999_999 };
  for (let i = 0; i < 2; i++) expect((await p.api('POST', '/me/play-sessions', session)).status).toBe(204);
  expect((await p.api('GET', '/me/playtime')).body.items).toEqual([{ gameId: 'cloudy', seconds: 3600, lastPlayedAt: session.endedAt }]);
  expect((await p.api('POST', '/me/play-sessions', { ...session, id: randomUUID(), endedAt: '2099-01-01T00:00:00Z' })).status).toBe(400);

  expect((await p.api('GET', '/me')).body).toMatchObject({ xp: 35, level: 0, stats: { gamesOwned: 1, gamesCompleted: 0, achievements: 1, playSeconds: 3600 } });
  await put({ gameId: 'cloudy', id: 'coins', progress: 100, unlockedAt: late });
  expect((await p.api('GET', '/me')).body).toMatchObject({ xp: 160, level: 1, xpForNext: 300, stats: { gamesCompleted: 1 } });
  expect((await s.call('GET', '/games/cloudy/achievement-stats')).body).toEqual({ players: 1, items: [{ id: 'coins', percent: 100 }, { id: 'first', percent: 100 }] });
});

test('profile changes and privacy', async () => {
  const me = (await p.api('PATCH', '/me', { statusText: 'Hello', accentColor: '#123456', frame: 'frame-gold', avatar: null, favoriteAchievement: { gameId: 'cloudy', id: 'first' }, privacy: { profile: 'public', activity: 'private', friends: 'private', achievements: 'friends' } })).body;
  expect(me).toMatchObject({ statusText: 'Hello', avatar: 'avatar-01', favoriteAchievement: { id: 'first' }, privacy: { activity: 'private' } });
  expect((await p.api('PATCH', '/me', { avatar: '../x' })).status).toBe(400);

  const seen = (await dev.api('GET', '/users/saver')).body;
  expect(seen).toMatchObject({ statusText: 'Hello', favoriteAchievement: null, privacy: null, presence: null, stats: {} });
  expect(seen.stats).toEqual({});
  expect((await dev.api('GET', '/users/saver/achievements')).status).toBe(403);

  const request = (await dev.api('POST', '/friends/requests', { username: 'Saver' })).body.id;
  await p.api('POST', `/friends/requests/${request}/accept`);
  expect((await dev.api('GET', '/users/saver')).body.stats).toEqual({ gamesCompleted: 1, achievements: 2 });
  expect((await dev.api('GET', '/users/saver/achievements?gameId=cloudy')).body.items).toHaveLength(2);

  await p.api('PATCH', '/me', { privacy: { profile: 'private' }, statusText: '' });
  const hidden = (await dev.api('GET', '/users/saver')).body;
  expect(hidden).toMatchObject({ username: 'Saver', statusText: null, stats: null, badges: null, showcaseOrder: null });
  expect(hidden).not.toHaveProperty('level');
  expect((await p.api('GET', '/me')).body.stats.playSeconds).toBe(3600);
});
