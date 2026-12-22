import { randomBytes } from 'node:crypto';
import { expect, test } from 'vitest';
import { connect, server } from './setup';

const s = server();
const device = { deviceId: 'pc-2', deviceName: 'Laptop' };

test('register, login, and one answer for a wrong password and an unknown user', async () => {
  const p = await s.register('Alice');
  expect(p.recoveryCodes).toHaveLength(8);
  expect(p.session.user).toMatchObject({ username: 'Alice', level: 0, xp: 0, xpForNext: 100, isDeveloper: false });
  expect((await s.call('POST', '/auth/register', { username: 'aLICE', displayName: 'x', authKey: p.authKey, ...device })).body.error.code).toBe('username_taken');

  const wrong = await s.call('POST', '/auth/login', { username: 'alice', authKey: randomBytes(32).toString('base64'), ...device });
  const unknown = await s.call('POST', '/auth/login', { username: 'nobody', authKey: p.authKey, ...device });
  expect([wrong.status, wrong.body]).toEqual([401, unknown.body]);
  expect((await s.call('POST', '/auth/login', { username: 'ALICE', authKey: p.authKey, ...device })).status).toBe(200);
  expect((await p.api('GET', '/auth/sessions')).body.items).toHaveLength(2);
  expect((await s.call('GET', '/me')).status).toBe(401);
  expect((await s.call('GET', '/me', undefined, 'x'.repeat(43))).status).toBe(401);

  const stored = JSON.stringify([(await s.db.prepare('SELECT * FROM users').all()).results, (await s.db.prepare('SELECT * FROM sessions').all()).results, (await s.db.prepare('SELECT * FROM recovery_codes').all()).results]);
  for (const secret of [p.authKey, p.session.accessToken, p.session.refreshToken, p.recoveryCodes[0]]) expect(stored).not.toContain(secret);
});

test('refresh rotates, and reuse of an old token ends the session', async () => {
  const p = await s.register('Rotator'), live = await connect(s, p);
  const first = await s.call('POST', '/auth/refresh', { refreshToken: p.session.refreshToken });
  expect(first.status).toBe(200);
  expect((await p.api('GET', '/me')).status).toBe(401);
  expect((await s.call('GET', '/me', undefined, first.body.accessToken)).status).toBe(200);
  expect((await s.call('POST', '/auth/refresh', { refreshToken: p.session.refreshToken })).body.error.code).toBe('invalid_refresh');
  expect((await s.call('GET', '/me', undefined, first.body.accessToken)).status).toBe(401);
  expect((await s.call('POST', '/auth/refresh', { refreshToken: first.body.refreshToken })).status).toBe(401);
  await live.closed();
  expect((await s.db.prepare("SELECT COUNT(*) AS n FROM audit_logs WHERE action = 'session.refresh_reuse'").first<any>()).n).toBe(1);
});

test('a recovery code works once and ends other sessions', async () => {
  const p = await s.register('Forgetful'), newAuthKey = randomBytes(32).toString('base64');
  const body = { username: 'forgetful', recoveryCode: p.recoveryCodes[3].toLowerCase(), newAuthKey, ...device };
  expect((await s.call('POST', '/auth/recover', { ...body, recoveryCode: 'AAAA-AAAA-AAAA-AAAA' })).status).toBe(401);
  expect((await s.call('POST', '/auth/recover', body)).status).toBe(200);
  expect((await p.api('GET', '/me')).status).toBe(401);
  expect((await s.call('POST', '/auth/recover', body)).status).toBe(401);
  expect((await s.call('POST', '/auth/login', { username: 'forgetful', authKey: p.authKey, ...device })).status).toBe(401);
  expect((await s.call('POST', '/auth/login', { username: 'forgetful', authKey: newAuthKey, ...device })).status).toBe(200);
});

test('password change, logout, session removal, and account deletion', async () => {
  const p = await s.register('Leaver'), newAuthKey = randomBytes(32).toString('base64');
  const other = (await s.call('POST', '/auth/login', { username: 'Leaver', authKey: p.authKey, ...device })).body;
  expect((await p.api('POST', '/auth/password', { authKey: newAuthKey, newAuthKey })).status).toBe(403);
  expect((await p.api('POST', '/auth/password', { authKey: p.authKey, newAuthKey })).status).toBe(204);
  expect((await s.call('GET', '/me', undefined, other.accessToken)).status).toBe(401);
  const again = (await s.call('POST', '/auth/login', { username: 'Leaver', authKey: newAuthKey, ...device })).body;
  const laptop = (await p.api('GET', '/auth/sessions')).body.items.find((i: any) => !i.current);
  expect((await p.api('DELETE', `/auth/sessions/${laptop.id}`)).status).toBe(204);
  expect((await s.call('GET', '/me', undefined, again.accessToken)).status).toBe(401);
  expect((await p.api('DELETE', '/me', { authKey: p.authKey })).status).toBe(403);
  expect((await p.api('DELETE', '/me', { authKey: newAuthKey })).status).toBe(204);
  expect((await p.api('GET', '/me')).status).toBe(401);
  const q = await s.register('Quitter');
  expect((await q.api('POST', '/auth/logout')).status).toBe(204);
  expect((await s.call('POST', '/auth/refresh', { refreshToken: q.session.refreshToken })).status).toBe(401);
});

test('repeated wrong passwords hit the rate limit', async () => {
  const p = await s.register('Target');
  const codes = [];
  for (let i = 0; i < 12; i++) codes.push((await s.call('POST', '/auth/login', { username: 'Target', authKey: randomBytes(32).toString('base64'), ...device })).status);
  expect(codes.slice(0, 10)).toEqual(Array(10).fill(401));
  expect(codes.slice(10)).toEqual([429, 429]);
  expect((await p.api('GET', '/me')).status).toBe(200);
});

test('the clean-up job removes what has expired', async () => {
  const p = await s.register('Expired'), q = await s.register('Current');
  await s.db.prepare("UPDATE sessions SET refresh_expires_at = '2020-01-01T00:00:00.000Z' WHERE user_id = ?").bind(p.id).run();
  await s.db.prepare("INSERT INTO messages (user_a, user_b, from_id, text, sent_at) VALUES (?1, ?2, ?1, 'old', '2020-01-01T00:00:00.000Z')").bind(p.id, q.id).run();
  await s.scheduled();
  const count = async (sql: string, id: string) => (await s.db.prepare(sql).bind(id).first<any>()).n;
  expect(await count('SELECT COUNT(*) AS n FROM sessions WHERE user_id = ?', p.id)).toBe(0);
  expect(await count('SELECT COUNT(*) AS n FROM sessions WHERE user_id = ?', q.id)).toBe(1);
  expect(await count('SELECT COUNT(*) AS n FROM messages WHERE user_a = ?', p.id)).toBe(0);
});
