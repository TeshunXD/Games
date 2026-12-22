import { Hono } from 'hono';
import { bodyLimit } from 'hono/body-limit';
import { auth } from './auth';
import { dev } from './dev';
import { games } from './games';
import { ApiError, DAY, nowIso, type App, type Env } from './lib';
import { players } from './players';
import { social } from './social';

export { Hub } from './hub';

const VERSION = '1.0.0';
const app = new Hono<App>().basePath('/v1');

const tooLarge = () => { throw new ApiError(413, 'too_large', 'The request is too large.'); };
const small = bodyLimit({ maxSize: 64 * 1024, onError: tooLarge }), save = bodyLimit({ maxSize: 720 * 1024, onError: tooLarge }), release = bodyLimit({ maxSize: 4 * 1024 * 1024, onError: tooLarge });
app.use('*', async (c, next) => {
  const path = c.req.path;
  if (/^\/v1\/dev\/(assets|games\/[^/]+\/builds\/[^/]+\/package)$/.test(path)) return next();
  return (path.startsWith('/v1/saves/') ? save : path.startsWith('/v1/dev/') ? release : small)(c, next);
});
app.use('*', async (c, next) => {
  await next();
  // A 101 response has immutable headers.
  if (c.res.status === 101) return;
  c.res.headers.set('x-content-type-options', 'nosniff');
  if (!c.res.headers.has('cache-control')) c.res.headers.set('cache-control', 'no-store');
});

app.get('/health', c => c.json({ ok: true, time: nowIso(), version: VERSION }));
app.route('/auth', auth);
app.route('/', players);
app.route('/', games);
app.route('/', social);
app.route('/dev', dev);

app.notFound(c => c.json({ error: { code: 'not_found', message: 'There is nothing here.' } }, 404));
app.onError((e, c) => {
  if (e instanceof ApiError) return c.json({ error: { code: e.code, message: e.message }, ...e.extra }, e.status, e.headers);
  // No request data here: bodies and headers can hold tokens and keys.
  console.error(c.req.method, c.req.path, e.name, e.message);
  return c.json({ error: { code: 'internal', message: 'Something went wrong on the server.' } }, 500);
});

/** Hourly clean-up. Scheduled builds and news are already live at read time, this only records the moment. */
async function maintain(env: Env): Promise<void> {
  const db = env.DB, now = nowIso();
  await db.batch([
    db.prepare(`INSERT INTO audit_logs (at, action, target, detail) SELECT ?1, 'channel.live', game_id, json_object('channel', channel, 'buildId', build_id) FROM channel_history WHERE announced = 0 AND publish_at <= ?1`).bind(now),
    db.prepare('UPDATE channel_history SET announced = 1 WHERE announced = 0 AND publish_at <= ?').bind(now),
    db.prepare(`INSERT INTO audit_logs (at, action, target) SELECT ?1, 'news.live', id FROM news WHERE announced = 0 AND published_at <= ?1`).bind(now),
    db.prepare('UPDATE news SET announced = 1 WHERE announced = 0 AND published_at <= ?').bind(now),
  ]);
  await db.batch([
    db.prepare('DELETE FROM sessions WHERE refresh_expires_at <= ?').bind(now),
    db.prepare('DELETE FROM ws_tickets WHERE expires_at <= ?').bind(now),
    db.prepare('DELETE FROM rate_limits WHERE resets_at <= ?').bind(Math.floor(Date.now() / 1000)),
    db.prepare(`DELETE FROM save_versions WHERE created_at < ?
      AND version < (SELECT MAX(version) FROM save_versions s WHERE s.user_id = save_versions.user_id AND s.game_id = save_versions.game_id AND s.slot = save_versions.slot)`).bind(nowIso(-180 * DAY)),
    db.prepare('DELETE FROM messages WHERE sent_at < ?').bind(nowIso(-90 * DAY)),
    // Clients may report sessions up to 90 days late, so their ids stay longer than that.
    db.prepare('DELETE FROM play_sessions WHERE ended_at < ?').bind(nowIso(-120 * DAY)),
    db.prepare('DELETE FROM audit_logs WHERE at < ?').bind(nowIso(-365 * DAY)),
  ]);
}

export default {
  fetch: app.fetch,
  scheduled: (_event, env) => maintain(env),
} satisfies ExportedHandler<Env>;
