import { Hono } from 'hono';
import { needOwned } from './players';
import {
  ApiError, audit, b64, bad, CHANNEL, clientIp, DAY, GAME_ID, hashCode, maybeUser, needUser, notFound, nowIso, openKey, param, rateLimit,
  readJson, sha256hex, signLicense, str, UUID, type App, type Envelope,
} from './lib';

export interface LiveBuild { gameId: string; buildId: string; version: string; size: number; releasedAt: string; achievements: { id: string }[] }

/** The current build of every game on a channel. Scheduled assignments count from the moment publish_at passes. */
export async function liveBuilds(db: D1Database, channel: string): Promise<Map<string, LiveBuild>> {
  const { results } = await db.prepare(
    `SELECT h.game_id, h.build_id, b.version, b.size, b.released_at, b.achievements FROM channel_history h JOIN builds b ON b.build_id = h.build_id
     WHERE h.channel = ?1 AND h.id = (SELECT id FROM channel_history WHERE game_id = h.game_id AND channel = ?1 AND publish_at <= ?2 ORDER BY publish_at DESC, id DESC LIMIT 1)`)
    .bind(channel, nowIso()).all<any>();
  return new Map(results.map(r => [r.game_id, {
    gameId: r.game_id, buildId: r.build_id, version: r.version, size: r.size, releasedAt: r.released_at, achievements: JSON.parse(r.achievements),
  }]));
}

export function gameJson(g: any, live: LiveBuild | undefined) {
  return {
    id: g.id, slug: g.slug, title: g.title, tagline: g.tagline, description: g.description, status: g.status, releaseDate: g.release_date,
    free: !!g.free, owned: !!g.owned, art: JSON.parse(g.art), screenshots: JSON.parse(g.screenshots), genres: JSON.parse(g.genres),
    input: JSON.parse(g.input), requirements: JSON.parse(g.requirements), cloudSaves: !!g.cloud_saves,
    latest: live ? { buildId: live.buildId, version: live.version, size: live.size, releasedAt: live.releasedAt } : null,
    achievements: live?.achievements ?? [],
  };
}

export const packageKey = (gameId: string, buildId: string) => `${gameId}/${buildId}.jgame`;

export const games = new Hono<App>();

games.get('/games', async c => {
  const u = await maybeUser(c);
  const [rows, live] = await Promise.all([
    c.env.DB.prepare(`SELECT g.*, EXISTS (SELECT 1 FROM entitlements WHERE user_id = ? AND game_id = g.id) AS owned FROM games g WHERE published = 1 ORDER BY title`)
      .bind(u?.id ?? '').all<any>(),
    liveBuilds(c.env.DB, 'stable'),
  ]);
  return c.json({ items: rows.results.map(g => gameJson(g, live.get(g.id))), nextCursor: null });
});

games.get('/games/:id/releases', async c => {
  const id = param(c, 'id', GAME_ID), channel = c.req.query('channel') ?? 'stable';
  if (!CHANNEL.test(channel)) throw bad('channel is not valid.');
  // Builds newer than the current one were rolled back, so they are left out and the first item is always the current build.
  const { results } = await c.env.DB.prepare(
    `WITH past AS (SELECT build_id, publish_at, id FROM channel_history WHERE game_id = ?1 AND channel = ?2 AND publish_at <= ?3),
       cur AS (SELECT b.build_id, b.released_at FROM past JOIN builds b ON b.build_id = past.build_id ORDER BY past.publish_at DESC, past.id DESC LIMIT 1)
     SELECT b.release FROM builds b, cur
     WHERE b.build_id IN (SELECT build_id FROM past) AND (b.build_id = cur.build_id OR b.released_at < cur.released_at)
     ORDER BY b.released_at DESC LIMIT 20`).bind(id, channel, nowIso()).all<{ release: string }>();
  return c.json({ items: results.map(r => JSON.parse(r.release) as Envelope), nextCursor: null });
});

/** Finds a build that the user owns. Builds that never went live exist only for developers. */
async function ownedBuild(c: Parameters<typeof needUser>[0], u: { id: string; role: string }) {
  const gameId = param(c, 'id', GAME_ID), buildId = param(c, 'buildId', UUID).toLowerCase();
  const b = await c.env.DB.prepare(
    `SELECT size, sha256, package_url, content_key, content_key_id, EXISTS (SELECT 1 FROM channel_history WHERE build_id = b.build_id AND publish_at <= ?3) AS live
     FROM builds b WHERE build_id = ?1 AND game_id = ?2`).bind(buildId, gameId, nowIso())
    .first<{ size: number; sha256: string; package_url: string | null; content_key: string; content_key_id: string; live: number }>();
  if (!b || (!b.live && u.role !== 'developer')) throw notFound('Build');
  await needOwned(c, u.id, gameId);
  return { gameId, buildId, ...b };
}

type Range = { offset: number; length: number } | 'unsatisfiable' | null;
/** Single ranges only. RFC 9110 lets a server ignore other forms and send the whole file. */
export function parseRange(header: string | undefined, size: number): Range {
  const m = /^bytes=(\d*)-(\d*)$/.exec(header?.replace(/\s/g, '') ?? '');
  if (!m || (!m[1] && !m[2])) return null;
  if (!m[1]) { const n = Math.min(Number(m[2]), size); return n ? { offset: size - n, length: n } : 'unsatisfiable'; }
  const start = Number(m[1]), end = m[2] ? Math.min(Number(m[2]), size - 1) : size - 1;
  if (m[2] && Number(m[2]) < start) return null;
  return start >= size ? 'unsatisfiable' : { offset: start, length: end - start + 1 };
}

games.get('/games/:id/builds/:buildId/package', async c => {
  const b = await ownedBuild(c, await needUser(c));
  if (b.package_url) return c.redirect(b.package_url, 302);
  const missing = new ApiError(404, 'package_missing', 'The package file is not on the server.');
  if (!c.env.PACKAGES) throw missing;
  const etag = `"${b.sha256}"`;
  const headers: Record<string, string> = { etag, 'accept-ranges': 'bytes', 'cache-control': 'private, max-age=31536000, immutable', 'content-type': 'application/octet-stream' };
  if (c.req.header('if-none-match') === etag) return c.body(null, 304, headers);
  const ifRange = c.req.header('if-range');
  const range = !ifRange || ifRange === etag ? parseRange(c.req.header('range'), b.size) : null;
  if (range === 'unsatisfiable') return c.body(null, 416, { 'content-range': `bytes */${b.size}`, 'accept-ranges': 'bytes' });
  headers['content-length'] = String(range?.length ?? b.size);
  if (range) headers['content-range'] = `bytes ${range.offset}-${range.offset + range.length - 1}/${b.size}`;
  const key = packageKey(b.gameId, b.buildId);
  if (c.req.method === 'HEAD') {
    if (!await c.env.PACKAGES.head(key)) throw missing;
    return c.body(null, range ? 206 : 200, headers);
  }
  const object = await c.env.PACKAGES.get(key, range ? { range } : {});
  if (!object) throw missing;
  return c.body(object.body, range ? 206 : 200, headers);
});

games.post('/games/:id/builds/:buildId/license', async c => {
  const u = await needUser(c);
  await rateLimit(c, 'license', u.id, 60, 600);
  const deviceId = str((await readJson(c)).deviceId, 'deviceId', { min: 1, max: 100 });
  const b = await ownedBuild(c, u), key = await openKey(c.env, b.content_key, b.buildId);
  const license = await signLicense(c.env, {
    type: 'license', licenseId: crypto.randomUUID(), userId: u.id, deviceId, gameId: b.gameId, buildId: b.buildId, keyId: b.content_key_id,
    contentKeySha256: await sha256hex(key), issuedAt: nowIso(), offlineUntil: nowIso(30 * DAY),
  });
  return c.json({ license, contentKey: b64(key) });
});

games.post('/games/:id/claim', async c => {
  const u = await needUser(c), id = param(c, 'id', GAME_ID);
  const g = await c.env.DB.prepare('SELECT free, status, published FROM games WHERE id = ?').bind(id).first<{ free: number; status: string; published: number }>();
  if (!g || (!g.published && u.role !== 'developer')) throw notFound('Game');
  if (u.role !== 'developer') {
    if (g.status === 'comingSoon') throw new ApiError(409, 'not_released', 'This game is not out yet.');
    if (!g.free) throw new ApiError(403, 'not_free', 'This game needs a code.');
  }
  await c.env.DB.prepare("INSERT INTO entitlements (user_id, game_id, source, created_at) VALUES (?, ?, 'claim', ?) ON CONFLICT DO NOTHING").bind(u.id, id, nowIso()).run();
  return c.body(null, 204);
});

games.post('/redeem', async c => {
  const u = await needUser(c), db = c.env.DB;
  await rateLimit(c, 'redeem', u.id, 10, 600);
  await rateLimit(c, 'redeem-ip', clientIp(c), 30, 600);
  const hash = await hashCode(str((await readJson(c)).code, 'code', { max: 100 }));
  const code = await db.prepare(
    `SELECT r.game_id, EXISTS (SELECT 1 FROM entitlements WHERE user_id = ? AND game_id = r.game_id) AS owned FROM redeem_codes r WHERE code_hash = ? AND redeemed_at IS NULL`)
    .bind(u.id, hash).first<{ game_id: string; owned: number }>();
  const invalid = new ApiError(404, 'invalid_code', 'This code is not valid or was already used.');
  if (!code) throw invalid;
  if (code.owned) throw new ApiError(409, 'already_owned', 'This game is already in your library. The code was not used.');
  const [, granted] = await db.batch([
    db.prepare('UPDATE redeem_codes SET redeemed_by = ?, redeemed_at = ? WHERE code_hash = ? AND redeemed_at IS NULL').bind(u.id, nowIso(), hash),
    db.prepare("INSERT INTO entitlements (user_id, game_id, source, created_at) SELECT ?1, game_id, 'code', ?2 FROM redeem_codes WHERE code_hash = ?3 AND redeemed_by = ?1 ON CONFLICT DO NOTHING")
      .bind(u.id, nowIso(), hash),
    audit(db, u.id, 'code.redeem', code.game_id),
  ]);
  if (!granted.meta.changes) throw invalid;
  return c.json({ gameId: code.game_id });
});

games.get('/games/:id/achievement-stats', async c => {
  const id = param(c, 'id', GAME_ID), db = c.env.DB;
  const [players, items] = await db.batch<any>([
    db.prepare('SELECT COUNT(*) AS n FROM (SELECT user_id FROM playtime WHERE game_id = ?1 UNION SELECT user_id FROM user_achievements WHERE game_id = ?1)').bind(id),
    db.prepare(`SELECT a.id, (SELECT COUNT(*) FROM user_achievements WHERE game_id = a.game_id AND id = a.id AND unlocked_at IS NOT NULL) AS n
                FROM game_achievements a JOIN games g ON g.id = a.game_id AND g.published = 1 WHERE a.game_id = ?`).bind(id),
  ]);
  const total: number = players.results[0].n;
  c.header('cache-control', 'public, max-age=300');
  return c.json({ players: total, items: items.results.map(a => ({ id: a.id, percent: total ? Math.round(a.n / total * 1000) / 10 : 0 })) });
});

export const NEWS = 'id, game_id AS gameId, kind, title, summary, body, art, published_at AS publishedAt';
games.get('/news', async c => {
  const [time, id] = (c.req.query('cursor') ?? '').split('_'), size = 20;
  const { results } = await c.env.DB.prepare(
    `SELECT ${NEWS} FROM news n WHERE published_at <= ?1 AND (?2 IS NULL OR game_id = ?2)
       AND (game_id IS NULL OR EXISTS (SELECT 1 FROM games WHERE id = n.game_id AND published = 1))
       AND (?3 = '' OR published_at < ?3 OR (published_at = ?3 AND id < ?4))
     ORDER BY published_at DESC, id DESC LIMIT ?5`).bind(nowIso(), c.req.query('gameId') ?? null, time, id ?? '', size + 1).all<any>();
  const more = results.length > size, items = results.slice(0, size), last = items.at(-1);
  return c.json({ items, nextCursor: more ? `${last.publishedAt}_${last.id}` : null });
});

/** Compares dotted versions. A pre-release such as 1.2.0-beta.1 comes before 1.2.0. */
export function compareVersions(a: string, b: string): number {
  const [x, y] = [a, b].map(v => { const [core, ...pre] = v.split('+')[0].split('-'); return { core: core.split('.').map(Number), pre: pre.join('-') }; });
  for (let i = 0; i < 4; i++) { const d = (x.core[i] || 0) - (y.core[i] || 0); if (d) return d; }
  if (!x.pre || !y.pre) return Number(!x.pre) - Number(!y.pre);
  return x.pre.localeCompare(y.pre, 'en', { numeric: true });
}
games.get('/launcher/update', async c => {
  const row = await c.env.DB.prepare('SELECT version, envelope FROM launcher_updates WHERE channel = ?').bind(c.req.query('channel') ?? 'stable').first<{ version: string; envelope: string }>();
  if (!row || compareVersions(row.version, c.req.query('version') ?? '0') <= 0) return c.body(null, 204);
  return c.json(JSON.parse(row.envelope));
});

games.get('/assets/:key', async c => {
  const object = await c.env.ASSETS?.get(c.req.param('key'), { onlyIf: c.req.raw.headers });
  if (!object) throw notFound('Asset');
  const headers = {
    etag: object.httpEtag, 'cache-control': 'public, max-age=31536000, immutable', 'content-type': object.httpMetadata?.contentType ?? 'application/octet-stream',
    'content-security-policy': "default-src 'none'; style-src 'unsafe-inline'; sandbox",
  };
  return 'body' in object ? c.body(object.body, 200, headers) : c.body(null, 304, headers);
});
