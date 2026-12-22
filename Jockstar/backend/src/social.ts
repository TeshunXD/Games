import { Hono } from 'hono';
import { USERNAME } from './auth';
import type { Presence } from './hub';
import {
  ApiError, bad, hub, isUniqueError, maybeUser, MINUTE, needUser, notFound, notify, nowIso, param, randomToken, rateLimit, readJson, sha256hex, str, UUID, type App,
} from './lib';
import { friendPresence, summary, type UserRow } from './players';

const RELOAD = { t: 'friends' };
const FRIENDS = 'EXISTS (SELECT 1 FROM friendships WHERE user_a = min(?1, ?2) AND user_b = max(?1, ?2))';

export const social = new Hono<App>();

social.get('/friends', async c => {
  const u = await needUser(c), db = c.env.DB;
  const [friends, requests, blocked] = await db.batch<any>([
    db.prepare(`SELECT u.* FROM friendships f JOIN users u ON u.id = f.user_b WHERE f.user_a = ?1
      UNION ALL SELECT u.* FROM friendships f JOIN users u ON u.id = f.user_a WHERE f.user_b = ?1`).bind(u.id),
    db.prepare(`SELECT r.id AS request_id, r.to_id = ?1 AS incoming, u.* FROM friend_requests r JOIN users u ON u.id = CASE WHEN r.to_id = ?1 THEN r.from_id ELSE r.to_id END
      WHERE r.from_id = ?1 OR r.to_id = ?1 ORDER BY r.created_at DESC`).bind(u.id),
    db.prepare('SELECT u.* FROM blocks b JOIN users u ON u.id = b.blocked_id WHERE b.blocker_id = ? ORDER BY u.username_lower').bind(u.id),
  ]);
  const states: Record<string, Presence> = friends.results.length ? await hub(c.env).states(friends.results.map(f => f.id)) : {};
  const request = (r: any) => ({ id: r.request_id, user: summary(r) });
  return c.json({
    friends: friends.results.map((f: UserRow) => ({ ...summary(f), presence: friendPresence(f, states[f.id]) })),
    incoming: requests.results.filter(r => r.incoming).map(request),
    outgoing: requests.results.filter(r => !r.incoming).map(request),
    blocked: blocked.results.map(summary),
  });
});

const ACCEPT = (db: D1Database, requestId: string, userId: string) => [
  db.prepare('INSERT INTO friendships (user_a, user_b, created_at) SELECT min(from_id, to_id), max(from_id, to_id), ? FROM friend_requests WHERE id = ? AND to_id = ? ON CONFLICT DO NOTHING')
    .bind(nowIso(), requestId, userId),
  db.prepare('DELETE FROM friend_requests WHERE id = ? AND to_id = ? RETURNING from_id').bind(requestId, userId),
];

social.post('/friends/requests', async c => {
  const u = await needUser(c), db = c.env.DB, username = str((await readJson(c)).username, 'username', { max: 100 });
  await rateLimit(c, 'friend-request', u.id, 30, 3600);
  const target = USERNAME.test(username) && await db.prepare('SELECT id FROM users WHERE username_lower = ?').bind(username.toLowerCase()).first<{ id: string }>();
  if (!target) throw notFound('Player');
  if (target.id === u.id) throw bad('You cannot add yourself.');
  const reverse = await db.prepare('SELECT id FROM friend_requests WHERE from_id = ? AND to_id = ?').bind(target.id, u.id).first<{ id: string }>();
  let id = crypto.randomUUID();
  if (reverse) {
    // Both players asked, so this is an acceptance.
    id = reverse.id;
    await db.batch(ACCEPT(db, id, u.id));
  } else {
    try {
      const { meta } = await db.prepare(`INSERT INTO friend_requests (id, from_id, to_id, created_at) SELECT ?3, ?1, ?2, ?4 WHERE NOT ${FRIENDS}
        AND NOT EXISTS (SELECT 1 FROM blocks WHERE (blocker_id = ?1 AND blocked_id = ?2) OR (blocker_id = ?2 AND blocked_id = ?1))`).bind(u.id, target.id, id, nowIso()).run();
      if (!meta.changes) {
        const friends = await db.prepare(`SELECT ${FRIENDS} AS yes`).bind(u.id, target.id).first<{ yes: number }>();
        throw friends!.yes ? new ApiError(409, 'already_friends', 'You are already friends.') : new ApiError(403, 'not_allowed', 'You cannot send a request to this player.');
      }
    } catch (e) {
      if (isUniqueError(e)) throw new ApiError(409, 'request_exists', 'There is already a request between you.');
      throw e;
    }
  }
  notify(c, [u.id, target.id], RELOAD);
  return c.json({ id }, 201);
});

social.post('/friends/requests/:id/accept', async c => {
  const u = await needUser(c), id = param(c, 'id', UUID);
  const [, removed] = await c.env.DB.batch<{ from_id: string }>(ACCEPT(c.env.DB, id, u.id));
  if (!removed.results[0]) throw notFound('Request');
  notify(c, [u.id, removed.results[0].from_id], RELOAD);
  return c.body(null, 204);
});
for (const [method, path, mine] of [['post', '/friends/requests/:id/decline', 'to_id'], ['delete', '/friends/requests/:id', 'from_id']] as const)
  social[method](path, async c => {
    const u = await needUser(c);
    const row = await c.env.DB.prepare(`DELETE FROM friend_requests WHERE id = ? AND ${mine} = ? RETURNING from_id, to_id`).bind(param(c, 'id', UUID), u.id).first<{ from_id: string; to_id: string }>();
    if (!row) throw notFound('Request');
    notify(c, [row.from_id, row.to_id], RELOAD);
    return c.body(null, 204);
  });

social.delete('/friends/:userId', async c => {
  const u = await needUser(c), other = param(c, 'userId', UUID);
  const { meta } = await c.env.DB.prepare('DELETE FROM friendships WHERE user_a = min(?1, ?2) AND user_b = max(?1, ?2)').bind(u.id, other).run();
  if (!meta.changes) throw notFound('Friend');
  notify(c, [u.id, other], RELOAD);
  return c.body(null, 204);
});

social.put('/blocks/:userId', async c => {
  const u = await needUser(c), other = param(c, 'userId', UUID), db = c.env.DB;
  if (other === u.id) throw bad('You cannot block yourself.');
  if (!await db.prepare('SELECT 1 FROM users WHERE id = ?').bind(other).first()) throw notFound('Player');
  await db.batch([
    db.prepare('INSERT INTO blocks (blocker_id, blocked_id, created_at) VALUES (?, ?, ?) ON CONFLICT DO NOTHING').bind(u.id, other, nowIso()),
    db.prepare('DELETE FROM friendships WHERE user_a = min(?1, ?2) AND user_b = max(?1, ?2)').bind(u.id, other),
    db.prepare('DELETE FROM friend_requests WHERE (from_id = ?1 AND to_id = ?2) OR (from_id = ?2 AND to_id = ?1)').bind(u.id, other),
  ]);
  notify(c, [u.id, other], RELOAD);
  return c.body(null, 204);
});
social.delete('/blocks/:userId', async c => {
  const u = await needUser(c);
  await c.env.DB.prepare('DELETE FROM blocks WHERE blocker_id = ? AND blocked_id = ?').bind(u.id, param(c, 'userId', UUID)).run();
  notify(c, [u.id], RELOAD);
  return c.body(null, 204);
});

// ---- messages ----
const notFriends = () => new ApiError(403, 'not_friends', 'You can only message friends.');
const messageJson = (m: any) => ({ id: String(m.id), fromUserId: m.from_id, text: m.text, sentAt: m.sent_at });

social.get('/messages/:userId', async c => {
  const u = await needUser(c), other = param(c, 'userId', UUID), db = c.env.DB, cursor = c.req.query('cursor'), size = 50;
  if (cursor !== undefined && !/^\d{1,15}$/.test(cursor)) throw bad('cursor is not valid.');
  const [friends, rows] = await db.batch<any>([
    db.prepare(`SELECT ${FRIENDS} AS yes`).bind(u.id, other),
    db.prepare('SELECT id, from_id, text, sent_at FROM messages WHERE user_a = min(?1, ?2) AND user_b = max(?1, ?2) AND (?3 IS NULL OR id < ?3) ORDER BY id DESC LIMIT ?4')
      .bind(u.id, other, cursor === undefined ? null : Number(cursor), size + 1),
  ]);
  if (!friends.results[0].yes) throw notFriends();
  const items = rows.results.slice(0, size).map(messageJson);
  return c.json({ items, nextCursor: rows.results.length > size ? items.at(-1)!.id : null });
});
social.post('/messages/:userId', async c => {
  const u = await needUser(c), other = param(c, 'userId', UUID);
  const text = str((await readJson(c)).text, 'text', { max: 2000 }).trim();
  if (!text) throw bad('The message is empty.');
  await rateLimit(c, 'message', u.id, 30, 30);
  const row = await c.env.DB.prepare(
    `INSERT INTO messages (user_a, user_b, from_id, text, sent_at) SELECT min(?1, ?2), max(?1, ?2), ?1, ?3, ?4 WHERE ${FRIENDS} RETURNING id, from_id, text, sent_at`)
    .bind(u.id, other, text, nowIso()).first();
  if (!row) throw notFriends();
  const message = messageJson(row);
  notify(c, [other], { t: 'message', message });
  return c.json(message, 201);
});

// ---- live connection ----
social.post('/ws-ticket', async c => {
  const u = await needUser(c), ticket = randomToken(), expiresAt = nowIso(MINUTE);
  await c.env.DB.prepare('INSERT INTO ws_tickets (ticket_hash, session_id, expires_at) VALUES (?, ?, ?)').bind(await sha256hex(ticket), u.sessionId, expiresAt).run();
  return c.json({ ticket, expiresAt }, 201);
});
social.get('/ws', async c => {
  if (c.req.header('upgrade')?.toLowerCase() !== 'websocket') throw bad('Connect with a WebSocket.');
  const ticket = c.req.query('ticket');
  let who = ticket ? null : await maybeUser(c).then(u => u && { userId: u.id, sessionId: u.sessionId });
  if (ticket) {
    const used = await c.env.DB.prepare('DELETE FROM ws_tickets WHERE ticket_hash = ? AND expires_at > ? RETURNING session_id').bind(await sha256hex(ticket), nowIso()).first<{ session_id: string }>();
    who = used && await c.env.DB.prepare('SELECT user_id AS userId, id AS sessionId FROM sessions WHERE id = ?').bind(used.session_id).first<{ userId: string; sessionId: string }>();
  }
  if (!who) throw new ApiError(401, 'unauthorized', 'Sign in first.');
  return hub(c.env).fetch(new Request(c.req.url, { headers: { upgrade: 'websocket', 'x-user-id': who.userId, 'x-session-id': who.sessionId } }));
});
