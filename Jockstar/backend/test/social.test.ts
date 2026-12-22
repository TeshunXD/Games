import { expect, test } from 'vitest';
import { connect, server, type Player } from './setup';

const s = server();
async function befriend(a: Player, b: Player) {
  const { body } = await a.api('POST', '/friends/requests', { username: b.username });
  expect((await b.api('POST', `/friends/requests/${body.id}/accept`)).status).toBe(204);
}

test('requests, duplicates, and mutual requests', async () => {
  const [a, b, c] = [await s.register('Ann'), await s.register('Bob'), await s.register('Cat')];
  const first = await a.api('POST', '/friends/requests', { username: 'bob' });
  expect(first.status).toBe(201);
  expect((await a.api('POST', '/friends/requests', { username: 'bob' })).body.error.code).toBe('request_exists');
  expect((await b.api('GET', '/friends')).body).toMatchObject({ friends: [], incoming: [{ id: first.body.id, user: { username: 'Ann' } }], outgoing: [] });
  expect((await a.api('POST', `/friends/requests/${first.body.id}/accept`)).status).toBe(404);
  expect((await c.api('POST', `/friends/requests/${first.body.id}/decline`)).status).toBe(404);
  await b.api('POST', '/friends/requests', { username: 'Ann' });
  expect((await a.api('GET', '/friends')).body).toMatchObject({ friends: [{ username: 'Bob', presence: { state: 'offline' } }], outgoing: [] });
  expect((await b.api('POST', '/friends/requests', { username: 'Ann' })).body.error.code).toBe('already_friends');
  expect((await a.api('POST', '/friends/requests', { username: 'Ann' })).status).toBe(400);
  const again = (await a.api('POST', '/friends/requests', { username: 'Cat' })).body.id;
  expect((await a.api('DELETE', `/friends/requests/${again}`)).status).toBe(204);
  expect((await a.api('DELETE', `/friends/${b.id}`)).status).toBe(204);
  expect((await b.api('GET', '/friends')).body.friends).toEqual([]);
});

test('blocks end contact in both directions', async () => {
  const [a, b] = [await s.register('Blocker'), await s.register('Pest')];
  await befriend(a, b);
  expect((await b.api('POST', `/messages/${a.id}`, { text: 'hi' })).status).toBe(201);
  expect((await a.api('PUT', `/blocks/${b.id}`)).status).toBe(204);
  expect((await b.api('POST', `/messages/${a.id}`, { text: 'hi' })).body.error.code).toBe('not_friends');
  expect((await b.api('GET', `/messages/${a.id}`)).status).toBe(403);
  for (const [who, name] of [[b, 'Blocker'], [a, 'Pest']] as const) expect((await who.api('POST', '/friends/requests', { username: name })).status).toBe(403);
  expect((await b.api('GET', '/users/blocker')).status).toBe(404);
  expect((await b.api('GET', '/users?q=blo')).body.items).toEqual([]);
  expect((await a.api('GET', '/friends')).body).toMatchObject({ friends: [], blocked: [{ username: 'Pest' }] });
  await a.api('DELETE', `/blocks/${b.id}`);
  expect((await b.api('GET', '/users?q=BLO')).body.items).toMatchObject([{ username: 'Blocker' }]);
  expect((await b.api('POST', '/friends/requests', { username: 'Blocker' })).status).toBe(201);
});

test('live messages and presence reach friends only', async () => {
  const [a, b, stranger] = [await s.register('Mia'), await s.register('Noah'), await s.register('Olga')];
  await befriend(a, b);
  const [wa, wb, ws] = [await connect(s, a), await connect(s, b), await connect(s, stranger)];
  expect((await stranger.api('POST', `/messages/${a.id}`, { text: 'hey' })).status).toBe(403);
  const sent = (await a.api('POST', `/messages/${b.id}`, { text: ' hello ' })).body;
  expect(await wb.next(m => m.t === 'message')).toEqual({ t: 'message', message: { id: sent.id, fromUserId: a.id, text: 'hello', sentAt: sent.sentAt } });

  wa.ws.send(JSON.stringify({ t: 'presence', state: 'playing', gameId: 'star-run', text: 'Level 3' }));
  await wb.next(m => m.t === 'presence' && m.userId === a.id && m.state === 'playing' && m.gameId === 'star-run' && m.text === 'Level 3');
  expect((await b.api('GET', '/friends')).body.friends[0].presence).toEqual({ state: 'playing', gameId: 'star-run', text: 'Level 3' });
  await a.api('PATCH', '/me', { presenceMode: 'invisible' });
  await wb.next(m => m.t === 'presence' && m.userId === a.id && m.state === 'offline');
  expect((await b.api('GET', '/friends')).body.friends[0].presence.state).toBe('offline');
  await a.api('PATCH', '/me', { presenceMode: 'busy' });
  wb.seen.length = 0;
  wa.ws.close();
  await wb.next(m => m.t === 'presence' && m.state === 'offline');
  expect(ws.seen).toEqual([]);

  for (let i = 0; i < 12; i++) await b.api('POST', `/messages/${a.id}`, { text: `m${i}` });
  const page = (await a.api('GET', `/messages/${b.id}`)).body;
  expect([page.items.length, page.items[0].text, page.nextCursor]).toEqual([13, 'm11', null]);
  expect((await a.api('GET', `/messages/${b.id}?cursor=${page.items[10].id}`)).body.items.map((m: any) => m.text)).toEqual(['m0', 'hello']);

  expect((await fetch(wb.url.replace('ws', 'http'))).status).toBe(400);
  await expect(new Promise((ok, no) => { const w = new WebSocket(wb.url); w.onopen = ok; w.onerror = () => no(new Error('refused')); })).rejects.toThrow('refused');
  await b.api('POST', '/auth/logout');
  await wb.closed();
});
