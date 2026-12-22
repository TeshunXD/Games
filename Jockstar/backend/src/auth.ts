import { Hono } from 'hono';
import {
  ApiError, audit, bad, checkPassword, clientIp, DAY, hashCode, hashPassword, hub, isUniqueError, MINUTE, needUser, notFound,
  nowIso, randomCode, randomToken, rateLimit, readJson, sha256hex, str, unb64, UUID, type App, type Ctx,
} from './lib';
import { selfProfile } from './players';

export const USERNAME = /^[a-zA-Z0-9_]{3,20}$/;
const ACCESS_MS = 15 * MINUTE, REFRESH_MS = 30 * DAY;

export function displayName(v: unknown): string {
  const name = str(v, 'displayName', { max: 100 }).trim();
  if (name.length < 1 || name.length > 32 || /[\p{Cc}\p{Cf}]/u.test(name)) throw bad('displayName must have 1 to 32 visible characters.');
  return name;
}
export function authKey(v: unknown, name = 'authKey') {
  const key = unb64(v, name);
  if (key.length !== 32) throw bad(`${name} must be 32 bytes.`);
  return key;
}
const device = (b: Record<string, any>) => ({
  id: str(b.deviceId, 'deviceId', { min: 1, max: 100 }),
  name: str(b.deviceName, 'deviceName', { max: 100 }).trim() || 'Unknown device',
});
const wrongLogin = () => new ApiError(401, 'invalid_credentials', 'The username or password is not correct.');

async function newTokens() {
  const accessToken = randomToken(), refreshToken = randomToken();
  return {
    accessToken, refreshToken, accessExpiresAt: nowIso(ACCESS_MS), refreshExpiresAt: nowIso(REFRESH_MS),
    accessHash: await sha256hex(accessToken), refreshHash: await sha256hex(refreshToken),
  };
}

/** The first developer comes from the worker variable, and only while no developer exists. */
const promoteStatement = (c: Ctx, userId: string) => c.env.DB.prepare(
  `UPDATE users SET role = 'developer' WHERE id = ? AND username_lower = ? AND NOT EXISTS (SELECT 1 FROM users WHERE role = 'developer')`)
  .bind(userId, (c.env.DEV_BOOTSTRAP_USERNAME ?? '').toLowerCase());

/** `before` runs in the same transaction as the new session. A device has one session per account. */
async function openSession(c: Ctx, userId: string, d: { id: string; name: string }, action: string, before: D1PreparedStatement[] = []) {
  const t = await newTokens(), db = c.env.DB, now = nowIso();
  const results = await db.batch([
    ...before,
    db.prepare('DELETE FROM sessions WHERE user_id = ? AND device_id = ?').bind(userId, d.id),
    db.prepare(`INSERT INTO sessions (id, user_id, device_id, device_name, access_hash, access_expires_at, refresh_hash, refresh_expires_at, created_at, last_seen_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`)
      .bind(crypto.randomUUID(), userId, d.id, d.name, t.accessHash, t.accessExpiresAt, t.refreshHash, t.refreshExpiresAt, now, now),
    audit(db, userId, action, null, { device: d.name }),
    promoteStatement(c, userId),
  ]);
  if (results.at(-1)!.meta.changes) await audit(db, userId, 'developer.bootstrap').run();
  return session(c, userId, t);
}
const session = async (c: Ctx, userId: string, t: Awaited<ReturnType<typeof newTokens>>) =>
  ({ accessToken: t.accessToken, accessExpiresAt: t.accessExpiresAt, refreshToken: t.refreshToken, user: await selfProfile(c.env, userId) });

export const auth = new Hono<App>();

auth.post('/register', async c => {
  await rateLimit(c, 'register', clientIp(c), 20, 3600);
  const b = await readJson(c), d = device(b);
  const username = str(b.username, 'username', { re: USERNAME }), name = displayName(b.displayName), key = authKey(b.authKey);
  const id = crypto.randomUUID(), db = c.env.DB;
  const recoveryCodes = Array.from({ length: 8 }, () => randomCode(4));
  const codeHashes = await Promise.all(recoveryCodes.map(hashCode));
  try {
    const s = await openSession(c, id, d, 'account.register', [
      db.prepare('INSERT INTO users (id, username, username_lower, display_name, password_hash, created_at) VALUES (?, ?, ?, ?, ?, ?)')
        .bind(id, username, username.toLowerCase(), name, await hashPassword(key), nowIso()),
      db.prepare('INSERT INTO recovery_codes (user_id, code_hash) SELECT ?, value FROM json_each(?)').bind(id, JSON.stringify(codeHashes)),
    ]);
    return c.json({ ...s, recoveryCodes }, 201);
  } catch (e) {
    if (isUniqueError(e)) throw new ApiError(409, 'username_taken', 'That username is taken.');
    throw e;
  }
});

auth.post('/login', async c => {
  const b = await readJson(c), d = device(b), ip = clientIp(c);
  const username = str(b.username, 'username', { max: 100 }).toLowerCase(), key = authKey(b.authKey);
  await rateLimit(c, 'login-ip', ip, 60, 600);
  await rateLimit(c, 'login-user', `${ip} ${username}`, 10, 600);
  const user = await c.env.DB.prepare('SELECT id, password_hash FROM users WHERE username_lower = ?').bind(username).first<{ id: string; password_hash: string }>();
  const ok = await checkPassword(key, user?.password_hash);
  if (!user || !ok) {
    c.executionCtx.waitUntil(audit(c.env.DB, user?.id ?? null, 'account.login_failed').run());
    throw wrongLogin();
  }
  return c.json(await openSession(c, user.id, d, 'account.login'));
});

auth.post('/recover', async c => {
  const b = await readJson(c), d = device(b), db = c.env.DB;
  await rateLimit(c, 'recover', clientIp(c), 10, 3600);
  const username = str(b.username, 'username', { max: 100 }).toLowerCase();
  const codeHash = await hashCode(str(b.recoveryCode, 'recoveryCode', { max: 100 }));
  const passwordHash = await hashPassword(authKey(b.newAuthKey, 'newAuthKey'));
  const used = await db.prepare('DELETE FROM recovery_codes WHERE code_hash = ? AND user_id = (SELECT id FROM users WHERE username_lower = ?) RETURNING user_id')
    .bind(codeHash, username).first<{ user_id: string }>();
  if (!used) throw new ApiError(401, 'invalid_recovery', 'The username or recovery code is not correct.');
  const s = await openSession(c, used.user_id, d, 'account.recover', [
    db.prepare('UPDATE users SET password_hash = ? WHERE id = ?').bind(passwordHash, used.user_id),
    db.prepare('DELETE FROM sessions WHERE user_id = ?').bind(used.user_id),
  ]);
  await hub(c.env).kick(used.user_id);
  return c.json(s);
});

auth.post('/refresh', async c => {
  await rateLimit(c, 'refresh', clientIp(c), 120, 600);
  const db = c.env.DB, oldHash = await sha256hex(str((await readJson(c)).refreshToken, 'refreshToken', { max: 200 }));
  const invalid = new ApiError(401, 'invalid_refresh', 'The session has ended. Sign in again.');
  const row = await db.prepare('SELECT id, user_id FROM sessions WHERE refresh_hash = ? AND refresh_expires_at > ?').bind(oldHash, nowIso()).first<{ id: string; user_id: string }>();
  if (row) {
    const t = await newTokens();
    // The insert fails for the second of two concurrent requests, which undoes its whole batch.
    const rotated = await db.batch([
      db.prepare('INSERT INTO used_refresh_tokens (token_hash, session_id) VALUES (?, ?)').bind(oldHash, row.id),
      db.prepare('UPDATE sessions SET access_hash = ?, access_expires_at = ?, refresh_hash = ?, refresh_expires_at = ?, last_seen_at = ? WHERE id = ?')
        .bind(t.accessHash, t.accessExpiresAt, t.refreshHash, t.refreshExpiresAt, nowIso(), row.id),
      promoteStatement(c, row.user_id),
    ]).then(() => true, e => { if (/constraint failed/.test(String(e))) return false; throw e; });
    if (rotated) return c.json(await session(c, row.user_id, t));
  }
  const reused = await db.prepare('DELETE FROM sessions WHERE id = (SELECT session_id FROM used_refresh_tokens WHERE token_hash = ?) RETURNING id, user_id')
    .bind(oldHash).first<{ id: string; user_id: string }>();
  if (reused) {
    await audit(db, reused.user_id, 'session.refresh_reuse', reused.id).run();
    await hub(c.env).kick(reused.user_id, { sessionId: reused.id });
  }
  throw invalid;
});

async function endSession(c: Ctx, userId: string, sessionId: string): Promise<boolean> {
  const { meta } = await c.env.DB.prepare('DELETE FROM sessions WHERE id = ? AND user_id = ?').bind(sessionId, userId).run();
  if (!meta.changes) return false;
  await audit(c.env.DB, userId, 'session.end', sessionId).run();
  await hub(c.env).kick(userId, { sessionId });
  return true;
}

auth.post('/logout', async c => {
  const u = await needUser(c);
  await endSession(c, u.id, u.sessionId);
  return c.body(null, 204);
});

/** Checks the password of the signed-in account again before a sensitive change. */
export async function confirmPassword(c: Ctx, userId: string, key: unknown) {
  await rateLimit(c, 'confirm', userId, 10, 600);
  const row = await c.env.DB.prepare('SELECT password_hash FROM users WHERE id = ?').bind(userId).first<{ password_hash: string }>();
  if (!await checkPassword(authKey(key), row?.password_hash)) throw new ApiError(403, 'invalid_credentials', 'The password is not correct.');
}

auth.post('/password', async c => {
  const u = await needUser(c), b = await readJson(c), db = c.env.DB;
  const next = authKey(b.newAuthKey, 'newAuthKey');
  await confirmPassword(c, u.id, b.authKey);
  await db.batch([
    db.prepare('UPDATE users SET password_hash = ? WHERE id = ?').bind(await hashPassword(next), u.id),
    db.prepare('DELETE FROM sessions WHERE user_id = ? AND id <> ?').bind(u.id, u.sessionId),
    audit(db, u.id, 'account.password'),
  ]);
  await hub(c.env).kick(u.id, { keep: u.sessionId });
  return c.body(null, 204);
});

auth.get('/sessions', async c => {
  const u = await needUser(c);
  const { results } = await c.env.DB.prepare(
    'SELECT id, device_name AS deviceName, created_at AS createdAt, last_seen_at AS lastSeenAt FROM sessions WHERE user_id = ? AND refresh_expires_at > ? ORDER BY last_seen_at DESC')
    .bind(u.id, nowIso()).all<{ id: string }>();
  return c.json({ items: results.map(s => ({ ...s, current: s.id === u.sessionId })), nextCursor: null });
});

auth.delete('/sessions/:id', async c => {
  const u = await needUser(c), id = c.req.param('id');
  if (!UUID.test(id) || !await endSession(c, u.id, id)) throw notFound('Session');
  return c.body(null, 204);
});
