import { Hono } from 'hono';
import { gameJson, liveBuilds, NEWS, packageKey } from './games';
import {
  ACH_ID, ApiError, arr, audit, bad, bool, CHANNEL, GAME_ID, hashCode, hex, HEX64, int, isUniqueError, needUser, notFound, nowIso, obj, oneOf,
  openKey, param, randomCode, readJson, sealKey, sha256hex, str, time, unb64, UUID, verifyEnvelope, type App, type Ctx,
} from './lib';

const VERSION = /^\d+\.\d+(\.\d+){0,2}(-[0-9A-Za-z.-]{1,30})?$/;
const NO_STORAGE = new ApiError(501, 'storage_unavailable', 'This server has no file storage. Host the file elsewhere over https and send its address (packageUrl, or an https address in the art fields).');
const STORED_ASSET = /^\/v1\/assets\/[\w.-]{1,120}$/;

/** Plain http is fine only for the developer's own machine. */
function httpsUrl(v: unknown, name: string): string {
  const s = str(v, name, { max: 1000 }), url = URL.canParse(s) ? new URL(s) : null;
  if (url?.protocol !== 'https:' && !(url?.protocol === 'http:' && ['127.0.0.1', 'localhost'].includes(url.hostname))) throw bad(`${name} must be an https address.`);
  return s;
}
const artUrl = (v: unknown, name: string) => v == null || v === '' ? null : typeof v === 'string' && STORED_ASSET.test(v) ? v : httpsUrl(v, name);

export const dev = new Hono<App>();

dev.use('*', async (c, next) => {
  const u = await needUser(c);
  if (u.role !== 'developer') throw new ApiError(403, 'developer_only', 'This needs a developer account.');
  c.set('dev', u);
  await next();
});

async function needGame(c: Ctx): Promise<string> {
  const id = param(c, 'id', GAME_ID);
  if (!await c.env.DB.prepare('SELECT 1 FROM games WHERE id = ?').bind(id).first()) throw notFound('Game');
  return id;
}

// Fields that are not sent keep their present value.
dev.put('/games/:id', async c => {
  const id = param(c, 'id', GAME_ID), b = await readJson(c), db = c.env.DB, now = nowIso();
  const old = await db.prepare('SELECT * FROM games WHERE id = ?').bind(id).first<any>();
  const pick = <T>(k: string, column: string, fallback: T, read: (v: unknown) => T): T => b[k] !== undefined ? read(b[k]) : old ? old[column] : fallback;
  const json = (k: string, column: string, fallback: unknown, read: (v: unknown) => unknown) => pick(k, column, JSON.stringify(fallback), v => JSON.stringify(read(v)));
  const texts = (k: string, max: number) => (v: unknown) => arr(v, k, max).map(x => str(x, k, { min: 1, max: 40 }));
  const flag = (k: string, column: string) => pick(k, column, 1, v => Number(bool(v, k)));
  if (!old && b.title === undefined) throw bad('title is needed for a new game.');
  const row = {
    slug: pick('slug', 'slug', id, v => str(v, 'slug', { re: GAME_ID })),
    title: pick('title', 'title', '', v => str(v, 'title', { min: 1, max: 100 })),
    tagline: pick('tagline', 'tagline', '', v => str(v ?? '', 'tagline', { max: 200 })),
    description: pick('description', 'description', '', v => str(v ?? '', 'description', { max: 10_000 })),
    status: pick('status', 'status', 'comingSoon', v => oneOf(v, 'status', ['comingSoon', 'released', 'beta'])),
    release_date: pick<string | null>('releaseDate', 'release_date', null, v => v == null ? null : time(v, 'releaseDate')),
    free: flag('free', 'free'), published: flag('published', 'published'), cloud_saves: flag('cloudSaves', 'cloud_saves'),
    art: json('art', 'art', { icon: null, portrait: null, landscape: null, hero: null, logo: null }, v => {
      const a = obj(v, 'art');
      return Object.fromEntries(['icon', 'portrait', 'landscape', 'hero', 'logo'].map(k => [k, artUrl(a[k], `art.${k}`)]));
    }),
    screenshots: json('screenshots', 'screenshots', [], v => arr(v, 'screenshots', 20).map(x => artUrl(x, 'screenshots')).filter(x => x !== null)),
    genres: json('genres', 'genres', [], texts('genres', 10)),
    input: json('input', 'input', ['keyboard', 'mouse'], v => arr(v, 'input', 3).map(x => oneOf(x, 'input', ['keyboard', 'mouse', 'gamepad']))),
    requirements: json('requirements', 'requirements', { os: null, cpu: null, memory: null, storage: null }, v => {
      const r = obj(v ?? {}, 'requirements');
      return Object.fromEntries(['os', 'cpu', 'memory', 'storage'].map(k => [k, r[k] == null ? null : str(r[k], `requirements.${k}`)]));
    }),
    updated_at: now,
  };
  const all = { id, ...row, created_at: old?.created_at ?? now }, columns = Object.keys(all);
  try {
    await db.batch([
      db.prepare(`INSERT INTO games (${columns.join(', ')}) VALUES (${columns.map(() => '?').join(', ')})
        ON CONFLICT (id) DO UPDATE SET ${Object.keys(row).map(k => `${k} = excluded.${k}`).join(', ')}`).bind(...Object.values(all)),
      audit(db, c.var.dev.id, old ? 'game.update' : 'game.create', id, { fields: Object.keys(b).slice(0, 30) }),
    ]);
  } catch (e) {
    if (isUniqueError(e)) throw new ApiError(409, 'slug_taken', 'Another game uses this slug.');
    throw e;
  }
  return c.json({ ...gameJson(all, (await liveBuilds(db, 'stable')).get(id)), published: !!all.published });
});

const IMAGE_TYPES: Record<string, string> = { png: 'image/png', jpg: 'image/jpeg', jpeg: 'image/jpeg', webp: 'image/webp', gif: 'image/gif', svg: 'image/svg+xml', ico: 'image/x-icon' };
const ASSET_LIMIT = 10 * 1024 * 1024;
dev.post('/assets', async c => {
  if (!c.env.ASSETS) throw NO_STORAGE;
  const name = str(c.req.query('name'), 'name', { min: 1, max: 200 }).toLowerCase(), type = IMAGE_TYPES[name.split('.').at(-1)!];
  if (!type || !name.includes('.')) throw new ApiError(415, 'unsupported_type', `The name must end in ${Object.keys(IMAGE_TYPES).join(', ')}.`);
  if (Number(c.req.header('content-length') ?? 0) > ASSET_LIMIT) throw new ApiError(413, 'too_large', 'An image can have at most 10 MB.');
  const bytes = new Uint8Array(await c.req.arrayBuffer());
  if (!bytes.length || bytes.length > ASSET_LIMIT) throw bad('An image must have 1 byte to 10 MB.');
  const key = `${(await sha256hex(bytes)).slice(0, 16)}-${name.replace(/[^a-z0-9.-]+/g, '-').slice(-80)}`;
  await c.env.ASSETS.put(key, bytes, { httpMetadata: { contentType: type } });
  await audit(c.env.DB, c.var.dev.id, 'asset.upload', key).run();
  return c.json({ key, url: `/v1/assets/${key}` }, 201);
});

// The package may arrive before or after its release. Whichever comes second is checked against the first.
dev.put('/games/:id/builds/:buildId/package', async c => {
  if (!c.env.PACKAGES) throw NO_STORAGE;
  const gameId = await needGame(c), buildId = param(c, 'buildId', UUID).toLowerCase(), key = packageKey(gameId, buildId);
  const sha256 = str(c.req.header('x-sha256')?.toLowerCase(), 'x-sha256', { re: HEX64 }), body = c.req.raw.body;
  if (!body || !Number(c.req.header('content-length'))) throw bad('The body and its Content-Length are needed.');
  const build = await c.env.DB.prepare('SELECT size, sha256 FROM builds WHERE build_id = ?').bind(buildId).first<{ size: number; sha256: string }>();
  const mismatch = new ApiError(409, 'package_mismatch', 'The package is not the one in the signed release.');
  if (build && build.sha256 !== sha256) throw mismatch;
  const before = await c.env.PACKAGES.head(key);
  if (before && build && storedSha(before) !== sha256) throw mismatch;
  let object: R2Object;
  try {
    object = await c.env.PACKAGES.put(key, body, { sha256 });
  } catch (e) {
    if (/checksum|sha-?256|digest/i.test(String(e))) throw bad('x-sha256 does not match the body.', 'hash_mismatch');
    throw e;
  }
  await audit(c.env.DB, c.var.dev.id, 'package.upload', buildId, { gameId, size: object.size, sha256 }).run();
  return c.json({ size: object.size, sha256 }, 201);
});
const storedSha = (o: R2Object) => o.checksums.sha256 ? hex(o.checksums.sha256) : null;

function readRelease(p: Record<string, any>, gameId: string) {
  if (p.gameId !== gameId) throw bad('The signed release is for another game.');
  const k = obj(p.package, 'package'), blockSize = int(k.blockSize, 'package.blockSize', 65_536, 2 ** 30), size = int(k.size, 'package.size', 1, 2 ** 40);
  const blocks = arr(k.blocks, 'package.blocks', 20_000);
  if (blocks.length !== Math.ceil(size / blockSize) || !blocks.every(b => typeof b === 'string' && HEX64.test(b))) throw bad('package.blocks does not match package.size.');
  obj(p.runtime, 'runtime');
  const seen = new Set<string>();
  const achievements = arr(p.achievements ?? [], 'achievements', 500).map(v => {
    const a = obj(v, 'achievement'), id = str(a.id, 'achievement.id', { re: ACH_ID });
    if (seen.has(id)) throw bad(`The achievement ${id} is there twice.`);
    seen.add(id);
    const image = (x: unknown) => x == null ? null : str(x, 'achievement.icon', { max: 1000 });
    return {
      id, name: str(a.name, 'achievement.name', { min: 1, max: 100 }), description: str(a.description ?? '', 'achievement.description', { max: 500 }),
      icon: image(a.icon), iconLocked: image(a.iconLocked), hidden: a.hidden === true, maxProgress: int(a.maxProgress ?? 1, 'achievement.maxProgress', 1, 2 ** 31),
    };
  });
  return {
    buildId: str(p.buildId, 'buildId', { re: UUID }).toLowerCase(), version: str(p.version, 'version', { re: VERSION }), releasedAt: time(p.releasedAt, 'releasedAt'),
    size, sha256: str(k.sha256, 'package.sha256', { re: HEX64 }), achievements,
  };
}

dev.post('/games/:id/builds', async c => {
  const gameId = await needGame(c), b = await readJson(c), db = c.env.DB;
  const { envelope, payload } = await verifyEnvelope(c.env, b.release, 'release');
  const r = readRelease(payload, gameId), contentKey = unb64(b.contentKey, 'contentKey');
  if (contentKey.length !== 32) throw bad('contentKey must be 32 bytes.');
  const packageUrl = b.packageUrl == null ? null : httpsUrl(b.packageUrl, 'packageUrl');
  const old = await db.prepare('SELECT game_id, release, content_key FROM builds WHERE build_id = ?').bind(r.buildId).first<{ game_id: string; release: string; content_key: string }>();
  const info = { buildId: r.buildId, version: r.version, size: r.size, releasedAt: r.releasedAt };
  if (old) {
    const same = old.game_id === gameId && JSON.parse(old.release).payload === envelope.payload && crypto.subtle.timingSafeEqual(await openKey(c.env, old.content_key, r.buildId), contentKey);
    if (!same) throw new ApiError(409, 'build_exists', 'A different build with this id exists. Builds never change.');
    if (packageUrl) await db.batch([
      db.prepare('UPDATE builds SET package_url = ? WHERE build_id = ?').bind(packageUrl, r.buildId),
      audit(db, c.var.dev.id, 'build.package_url', r.buildId, { gameId }),
    ]);
    return c.json(info);
  }
  const stored = await c.env.PACKAGES?.head(packageKey(gameId, r.buildId));
  if (stored && (stored.size !== r.size || storedSha(stored) !== r.sha256)) throw new ApiError(409, 'package_mismatch', 'The uploaded package is not the one in the signed release.');
  await db.batch([
    db.prepare(`INSERT INTO builds (build_id, game_id, version, released_at, size, sha256, release, achievements, content_key_id, content_key, package_url, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`)
      .bind(r.buildId, gameId, r.version, r.releasedAt, r.size, r.sha256, JSON.stringify(envelope), JSON.stringify(r.achievements),
        b.contentKeyId == null ? r.buildId : str(b.contentKeyId, 'contentKeyId', { min: 1, max: 100 }), await sealKey(c.env, contentKey, r.buildId), packageUrl, nowIso()),
    db.prepare(`INSERT INTO game_achievements (game_id, id, max_progress) SELECT ?1, value ->> 'id', value ->> 'maxProgress' FROM json_each(?2) WHERE true
                ON CONFLICT (game_id, id) DO UPDATE SET max_progress = excluded.max_progress`).bind(gameId, JSON.stringify(r.achievements)),
    audit(db, c.var.dev.id, 'build.create', r.buildId, { gameId, version: r.version }),
  ]);
  return c.json(info, 201);
});

dev.get('/games/:id/builds', async c => {
  const gameId = await needGame(c), db = c.env.DB;
  const [builds, channels] = await db.batch<any>([
    db.prepare('SELECT build_id AS buildId, version, size, sha256, released_at AS releasedAt, created_at AS createdAt, package_url AS packageUrl FROM builds WHERE game_id = ? ORDER BY created_at DESC LIMIT 100').bind(gameId),
    db.prepare('SELECT channel, build_id, publish_at FROM channel_history WHERE game_id = ? ORDER BY publish_at, id').bind(gameId),
  ]);
  const now = nowIso(), current = new Map<string, string>(), scheduled: any[] = [];
  for (const h of channels.results) if (h.publish_at <= now) current.set(h.channel, h.build_id); else scheduled.push(h);
  return c.json({
    items: builds.results.map(b => ({
      ...b, channels: [...current].filter(([, id]) => id === b.buildId).map(([channel]) => channel),
      scheduled: scheduled.filter(h => h.build_id === b.buildId).map(h => ({ channel: h.channel, publishAt: h.publish_at })),
    })), nextCursor: null,
  });
});

dev.put('/games/:id/channels/:channel', async c => {
  const gameId = await needGame(c), channel = param(c, 'channel', CHANNEL), b = await readJson(c), db = c.env.DB, now = nowIso();
  const buildId = str(b.buildId, 'buildId', { re: UUID }).toLowerCase(), asked = b.publishAt == null ? now : time(b.publishAt, 'publishAt');
  const publishAt = asked < now ? now : asked;
  const build = await db.prepare('SELECT package_url FROM builds WHERE build_id = ? AND game_id = ?').bind(buildId, gameId).first<{ package_url: string | null }>();
  if (!build) throw notFound('Build');
  if (!build.package_url && !await c.env.PACKAGES?.head(packageKey(gameId, buildId))) throw new ApiError(409, 'package_missing', 'Upload the package before you publish the build.');
  await db.batch([
    db.prepare('DELETE FROM channel_history WHERE game_id = ? AND channel = ? AND publish_at > ?').bind(gameId, channel, now),
    db.prepare('INSERT INTO channel_history (game_id, channel, build_id, publish_at, announced) VALUES (?, ?, ?, ?, ?)').bind(gameId, channel, buildId, publishAt, Number(publishAt === now)),
    audit(db, c.var.dev.id, 'channel.assign', gameId, { channel, buildId, publishAt }),
  ]);
  return c.json({ channel, buildId, publishAt });
});

const NEWS_ID = /^[a-zA-Z0-9-]{1,64}$/;
dev.put('/news/:id', async c => {
  const id = param(c, 'id', NEWS_ID), b = await readJson(c), db = c.env.DB, now = nowIso();
  const gameId = b.gameId == null ? null : str(b.gameId, 'gameId', { re: GAME_ID });
  if (gameId && !await db.prepare('SELECT 1 FROM games WHERE id = ?').bind(gameId).first()) throw notFound('Game');
  const at = b.publishAt ?? b.publishedAt;
  const old = at == null ? await db.prepare('SELECT published_at FROM news WHERE id = ?').bind(id).first<{ published_at: string }>() : null;
  const publishedAt = at == null ? old?.published_at ?? now : time(at, 'publishAt');
  const [row] = await db.batch<any>([
    db.prepare(`INSERT INTO news (id, game_id, kind, title, summary, body, art, published_at, announced) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
      ON CONFLICT (id) DO UPDATE SET game_id = excluded.game_id, kind = excluded.kind, title = excluded.title, summary = excluded.summary, body = excluded.body,
        art = excluded.art, published_at = excluded.published_at, announced = excluded.announced RETURNING ${NEWS}`)
      .bind(id, gameId, oneOf(b.kind ?? 'news', 'kind', ['news', 'patch']), str(b.title, 'title', { min: 1, max: 200 }), str(b.summary ?? '', 'summary', { max: 500 }),
        str(b.body ?? '', 'body', { max: 30_000 }), artUrl(b.art, 'art'), publishedAt, Number(publishedAt <= now)),
    audit(db, c.var.dev.id, 'news.put', id, { publishedAt }),
  ]);
  return c.json(row.results[0]);
});
dev.delete('/news/:id', async c => {
  const id = param(c, 'id', NEWS_ID), { meta } = await c.env.DB.prepare('DELETE FROM news WHERE id = ?').bind(id).run();
  if (!meta.changes) throw notFound('News');
  await audit(c.env.DB, c.var.dev.id, 'news.delete', id).run();
  return c.body(null, 204);
});

dev.put('/launcher-update', async c => {
  const { envelope, payload: p } = await verifyEnvelope(c.env, await readJson(c), 'launcher-update'), db = c.env.DB;
  const version = str(p.version, 'version', { re: VERSION }), channel = str(p.channel, 'channel', { re: CHANNEL });
  httpsUrl(p.url, 'url'); int(p.size, 'size', 1, 2 ** 40); str(p.sha256, 'sha256', { re: HEX64 }); str(p.fileName, 'fileName', { min: 1 });
  await db.batch([
    db.prepare(`INSERT INTO launcher_updates (channel, version, envelope, updated_at) VALUES (?, ?, ?, ?)
      ON CONFLICT (channel) DO UPDATE SET version = excluded.version, envelope = excluded.envelope, updated_at = excluded.updated_at`).bind(channel, version, JSON.stringify(envelope), nowIso()),
    audit(db, c.var.dev.id, 'launcher.update', channel, { version }),
  ]);
  return c.json({ channel, version });
});

/** Only hashes are stored, so this response is the one chance to read the codes. */
dev.post('/games/:id/codes', async c => {
  const gameId = await needGame(c), count = int((await readJson(c)).count, 'count', 1, 500), db = c.env.DB;
  const codes = Array.from({ length: count }, () => randomCode(4));
  await db.batch([
    db.prepare('INSERT INTO redeem_codes (code_hash, game_id, created_at) SELECT value, ?, ? FROM json_each(?)').bind(gameId, nowIso(), JSON.stringify(await Promise.all(codes.map(hashCode)))),
    audit(db, c.var.dev.id, 'codes.create', gameId, { count }),
  ]);
  return c.json({ codes }, 201);
});
