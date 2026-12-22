import { Hono } from 'hono';
import { confirmPassword, displayName, USERNAME } from './auth';
import { liveBuilds } from './games';
import { applyMode, OFFLINE, type Presence } from './hub';
import {
  ACH_ID, ApiError, arr, audit, bad, DAY, GAME_ID, hub, int, maybeUser, MINUTE, needUser, notFound, notify, nowIso, obj, oneOf, param,
  rateLimit, readJson, sha256hex, str, time, unb64, UUID, HEX64, type App, type Ctx, type Env,
} from './lib';

export interface UserRow {
  id: string; username: string; display_name: string; role: string; status_text: string | null; avatar: string; background: string;
  accent_color: string; frame: string; featured_game_id: string | null; favorite_achievement: string | null; showcase_order: string;
  privacy_profile: Level; privacy_activity: Level; privacy_friends: Level; privacy_achievements: Level; presence_mode: string;
}
type Level = 'public' | 'friends' | 'private';
type Relation = 'self' | 'friend' | 'none';

export const summary = (u: Pick<UserRow, 'id' | 'username' | 'display_name' | 'avatar' | 'accent_color'>) =>
  ({ id: u.id, username: u.username, displayName: u.display_name, avatar: u.avatar, accentColor: u.accent_color });

const allows = (level: Level, rel: Relation) => rel === 'self' || level === 'public' || (level === 'friends' && rel === 'friend');

/** Level n costs 100*n xp on top of level n-1, so level n starts at 50*n*(n+1). A new account is level 0. */
export function levelFor(xp: number) {
  const level = Math.floor((Math.sqrt(1 + xp / 12.5) - 1) / 2);
  return { level, xp, xpForNext: 50 * (level + 1) * (level + 2) };
}

async function profile(env: Env, u: UserRow, rel: Relation) {
  const db = env.DB;
  const [counts, unlocked, live, states] = await Promise.all([
    db.prepare(`SELECT (SELECT COUNT(*) FROM entitlements WHERE user_id = ?1) AS games, (SELECT COALESCE(SUM(seconds), 0) FROM playtime WHERE user_id = ?1) AS seconds,
      (SELECT COUNT(*) FROM friendships WHERE user_a = ?1 OR user_b = ?1) AS friends`).bind(u.id).first<{ games: number; seconds: number; friends: number }>(),
    db.prepare('SELECT game_id, id FROM user_achievements WHERE user_id = ? AND unlocked_at IS NOT NULL').bind(u.id).all<{ game_id: string; id: string }>(),
    liveBuilds(db, 'stable'),
    hub(env).states([u.id]) as Promise<Record<string, Presence>>,
  ]);
  const have = new Set(unlocked.results.map(a => `${a.game_id}/${a.id}`));
  const completed = [...live.values()].filter(b => b.achievements.length > 0 && b.achievements.every(a => have.has(`${b.gameId}/${a.id}`))).length;
  const xp = levelFor(have.size * 25 + completed * 100 + Math.floor(counts!.seconds / 360));

  const open = allows(u.privacy_profile, rel), ach = open && allows(u.privacy_achievements, rel);
  const activity = open && allows(u.privacy_activity, rel), friends = open && allows(u.privacy_friends, rel);
  const badges = [
    u.role === 'developer' && { id: 'developer', name: 'Jockstar Developer' },
    ach && have.size > 0 && { id: 'first-unlock', name: 'First Unlock' },
    ach && completed > 0 && { id: 'completionist', name: 'Completionist' },
    activity && counts!.seconds >= 36_000 && { id: 'ten-hours', name: '10 Hours Played' },
  ].filter(b => b !== false);
  // Hidden numbers are left out instead of null, because clients read them into non-nullable integers.
  return {
    ...summary(u),
    statusText: open ? u.status_text : null, background: open ? u.background : null, frame: open ? u.frame : null,
    ...(open ? xp : {}),
    featuredGameId: open ? u.featured_game_id : null,
    favoriteAchievement: ach && u.favorite_achievement ? JSON.parse(u.favorite_achievement) : null,
    showcaseOrder: open ? JSON.parse(u.showcase_order) : null,
    badges: open ? badges : null,
    stats: open ? {
      ...(activity ? { gamesOwned: counts!.games, playSeconds: counts!.seconds } : {}),
      ...(ach ? { gamesCompleted: completed, achievements: have.size } : {}),
      ...(friends ? { friends: counts!.friends } : {}),
    } : null,
    privacy: rel === 'self' ? { profile: u.privacy_profile, activity: u.privacy_activity, friends: u.privacy_friends, achievements: u.privacy_achievements } : null,
    isDeveloper: u.role === 'developer',
    presence: activity ? applyMode(u.presence_mode, states[u.id]) : null,
  };
}
export async function selfProfile(env: Env, userId: string) {
  const u = await env.DB.prepare('SELECT * FROM users WHERE id = ?').bind(userId).first<UserRow>();
  if (!u) throw notFound('Account');
  return profile(env, u, 'self');
}
export const friendPresence = (u: UserRow, p: Presence | undefined) => u.privacy_activity === 'private' ? OFFLINE : applyMode(u.presence_mode, p);

/** Loads another player with the relation to the viewer. A block in either direction looks like a missing account. */
async function viewUser(c: Ctx): Promise<{ user: UserRow; rel: Relation }> {
  const viewer = await maybeUser(c), name = c.req.param('username') ?? '';
  const row = USERNAME.test(name) && await c.env.DB.prepare(
    `SELECT u.*, EXISTS (SELECT 1 FROM friendships WHERE user_a = min(u.id, ?2) AND user_b = max(u.id, ?2)) AS is_friend,
       EXISTS (SELECT 1 FROM blocks WHERE (blocker_id = u.id AND blocked_id = ?2) OR (blocker_id = ?2 AND blocked_id = u.id)) AS is_blocked
     FROM users u WHERE u.username_lower = ?1`).bind(name.toLowerCase(), viewer?.id ?? '').first<UserRow & { is_friend: number; is_blocked: number }>();
  if (!row || row.is_blocked) throw notFound('Player');
  return { user: row, rel: row.id === viewer?.id ? 'self' : row.is_friend ? 'friend' : 'none' };
}

export async function needOwned(c: Ctx, userId: string, gameId: string): Promise<void> {
  const row = await c.env.DB.prepare('SELECT EXISTS (SELECT 1 FROM entitlements WHERE user_id = ? AND game_id = g.id) AS owned FROM games g WHERE g.id = ?')
    .bind(userId, gameId).first<{ owned: number }>();
  if (!row) throw notFound('Game');
  if (!row.owned) throw new ApiError(403, 'not_owned', 'This game is not in your library.');
}

export const players = new Hono<App>();

players.get('/me', async c => c.json(await selfProfile(c.env, (await needUser(c)).id)));

const AVATAR = /^avatar-0[1-8]$/, BACKGROUND = /^bg-0[1-6]$/, COLOR = /^#[0-9a-fA-F]{6}$/;
const LEVELS = ['public', 'friends', 'private'] as const;

// null means "not sent", as in the client's ProfilePatch. An empty string clears a text or a reference.
players.patch('/me', async c => {
  const u = await needUser(c), b = await readJson(c), set: Record<string, unknown> = {};
  await rateLimit(c, 'profile', u.id, 60, 600);
  const has = (k: string) => b[k] !== undefined && b[k] !== null;
  if (has('displayName')) set.display_name = displayName(b.displayName);
  if (has('statusText')) set.status_text = str(b.statusText, 'statusText', { max: 140 }).trim() || null;
  if (has('avatar')) set.avatar = str(b.avatar, 'avatar', { re: AVATAR });
  if (has('background')) set.background = str(b.background, 'background', { re: BACKGROUND });
  if (has('accentColor')) set.accent_color = str(b.accentColor, 'accentColor', { re: COLOR });
  if (has('frame')) set.frame = oneOf(b.frame, 'frame', ['frame-none', 'frame-gold', 'frame-steel', 'frame-ember']);
  if (has('featuredGameId')) set.featured_game_id = b.featuredGameId === '' ? null : str(b.featuredGameId, 'featuredGameId', { re: GAME_ID });
  if (has('favoriteAchievement')) {
    const f = obj(b.favoriteAchievement, 'favoriteAchievement');
    set.favorite_achievement = !f.gameId && !f.id ? null
      : JSON.stringify({ gameId: str(f.gameId, 'favoriteAchievement.gameId', { re: GAME_ID }), id: str(f.id, 'favoriteAchievement.id', { re: ACH_ID }) });
  }
  if (has('showcaseOrder')) set.showcase_order = JSON.stringify(arr(b.showcaseOrder, 'showcaseOrder', 12).map(v => str(v, 'showcaseOrder', { re: /^[\w-]{1,40}$/ })));
  if (has('presenceMode')) set.presence_mode = oneOf(b.presenceMode, 'presenceMode', ['online', 'away', 'busy', 'invisible']);
  if (has('privacy')) {
    const p = obj(b.privacy, 'privacy');
    for (const k of ['profile', 'activity', 'friends', 'achievements'])
      if (p[k] !== undefined && p[k] !== null) set[`privacy_${k}`] = oneOf(p[k], `privacy.${k}`, LEVELS);
  }
  const keys = Object.keys(set);
  if (keys.length) {
    await c.env.DB.prepare(`UPDATE users SET ${keys.map(k => `${k} = ?`).join(', ')} WHERE id = ?`).bind(...Object.values(set), u.id).run();
    if (set.presence_mode || set.privacy_activity) await hub(c.env).publish(u.id);
  }
  return c.json(await selfProfile(c.env, u.id));
});

players.delete('/me', async c => {
  const u = await needUser(c), db = c.env.DB;
  await confirmPassword(c, u.id, (await readJson(c)).authKey);
  const friends = await db.prepare('SELECT user_b AS id FROM friendships WHERE user_a = ?1 UNION ALL SELECT user_a FROM friendships WHERE user_b = ?1').bind(u.id).all<{ id: string }>();
  await db.batch([db.prepare('DELETE FROM users WHERE id = ?').bind(u.id), audit(db, u.id, 'account.delete')]);
  await hub(c.env).kick(u.id);
  notify(c, friends.results.map(f => f.id), { t: 'friends' });
  return c.body(null, 204);
});

players.get('/users', async c => {
  const u = await needUser(c), q = (c.req.query('q') ?? '').trim().toLowerCase();
  if (q.length < 2) throw bad('Type at least 2 characters.');
  await rateLimit(c, 'search', u.id, 60, 60);
  if (!/^[a-z0-9_]{2,20}$/.test(q)) return c.json({ items: [], nextCursor: null });
  // '{' sorts after every character that a username can have, so this is an indexed prefix search.
  const { results } = await c.env.DB.prepare(
    `SELECT * FROM users u WHERE username_lower >= ?1 AND username_lower < ?1 || '{' AND id <> ?2
       AND NOT EXISTS (SELECT 1 FROM blocks WHERE (blocker_id = u.id AND blocked_id = ?2) OR (blocker_id = ?2 AND blocked_id = u.id))
     ORDER BY username_lower LIMIT 20`).bind(q, u.id).all<UserRow>();
  return c.json({ items: results.map(summary), nextCursor: null });
});

players.get('/users/:username', async c => {
  const { user, rel } = await viewUser(c);
  return c.json(await profile(c.env, user, rel));
});

// ---- achievements ----
async function achievements(c: Ctx, userId: string) {
  const gameId = c.req.query('gameId') ?? null;
  const { results } = await c.env.DB.prepare(
    'SELECT game_id AS gameId, id, progress, unlocked_at AS unlockedAt FROM user_achievements WHERE user_id = ?1 AND (?2 IS NULL OR game_id = ?2)').bind(userId, gameId).all();
  return c.json({ items: results, nextCursor: null });
}
players.get('/me/achievements', async c => achievements(c, (await needUser(c)).id));
players.get('/users/:username/achievements', async c => {
  const { user, rel } = await viewUser(c);
  if (!allows(user.privacy_profile, rel) || !allows(user.privacy_achievements, rel)) throw new ApiError(403, 'private', 'This player keeps achievements private.');
  return achievements(c, user.id);
});

// Items for unknown achievements or games that are not owned are skipped, so one bad item cannot block a client's offline queue.
players.put('/me/achievements', async c => {
  const u = await needUser(c), now = nowIso();
  await rateLimit(c, 'achievements', u.id, 120, 600);
  const items = arr((await readJson(c)).items, 'items', 500).map(v => {
    const i = obj(v, 'item'), unlocked = i.unlockedAt == null ? null : time(i.unlockedAt, 'unlockedAt');
    return {
      gameId: str(i.gameId, 'gameId', { re: GAME_ID }), id: str(i.id, 'id', { re: ACH_ID }),
      progress: int(i.progress, 'progress', 0, 2 ** 31), unlockedAt: unlocked && unlocked > now ? now : unlocked,
    };
  });
  const { results } = await c.env.DB.prepare(
    `INSERT INTO user_achievements (user_id, game_id, id, progress, unlocked_at)
     SELECT ?1, a.game_id, a.id, CASE WHEN v.value ->> 'unlockedAt' IS NULL THEN min(v.value ->> 'progress', a.max_progress) ELSE a.max_progress END, v.value ->> 'unlockedAt'
     FROM json_each(?2) v
     JOIN game_achievements a ON a.game_id = v.value ->> 'gameId' AND a.id = v.value ->> 'id'
     JOIN entitlements e ON e.game_id = a.game_id AND e.user_id = ?1
     WHERE true
     ON CONFLICT (user_id, game_id, id) DO UPDATE SET progress = max(progress, excluded.progress),
       unlocked_at = COALESCE(min(unlocked_at, excluded.unlocked_at), unlocked_at, excluded.unlocked_at)
     RETURNING game_id AS gameId, id, progress, unlocked_at AS unlockedAt`).bind(u.id, JSON.stringify(items)).all();
  return c.json({ items: results, nextCursor: null });
});

// ---- playtime ----
players.post('/me/play-sessions', async c => {
  const u = await needUser(c), b = await readJson(c);
  await rateLimit(c, 'play', u.id, 300, 600);
  const id = str(b.id, 'id', { re: UUID }).toLowerCase(), gameId = str(b.gameId, 'gameId', { re: GAME_ID });
  const startedAt = time(b.startedAt, 'startedAt'), endedAt = time(b.endedAt, 'endedAt'), wall = (Date.parse(endedAt) - Date.parse(startedAt)) / 1000;
  if (wall < 0 || endedAt > nowIso(5 * MINUTE) || startedAt < nowIso(-90 * DAY)) throw bad('The play session times are not valid.');
  const seconds = Math.min(int(b.seconds, 'seconds', 0, 2 ** 31), Math.ceil(wall), 86_400);
  await needOwned(c, u.id, gameId);
  await c.env.DB.prepare('INSERT INTO play_sessions (user_id, id, game_id, started_at, ended_at, seconds) VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT DO NOTHING')
    .bind(u.id, id, gameId, startedAt, endedAt, seconds).run();
  return c.body(null, 204);
});
players.get('/me/playtime', async c => {
  const u = await needUser(c);
  const { results } = await c.env.DB.prepare('SELECT game_id AS gameId, seconds, last_played_at AS lastPlayedAt FROM playtime WHERE user_id = ? ORDER BY last_played_at DESC').bind(u.id).all();
  return c.json({ items: results, nextCursor: null });
});

// ---- cloud saves ----
const SLOT = /^[a-zA-Z0-9_-]{1,64}$/, SAVE_LIMIT = 512 * 1024, KEEP_VERSIONS = 5, MAX_SLOTS = 20;
const SAVE_META = 'slot, version, size, sha256, modified_at AS modifiedAt, device_name AS deviceName, summary';

players.get('/saves/:gameId', async c => {
  const u = await needUser(c), gameId = param(c, 'gameId', GAME_ID);
  const { results } = await c.env.DB.prepare(
    `SELECT ${SAVE_META} FROM save_versions s WHERE user_id = ?1 AND game_id = ?2
       AND version = (SELECT MAX(version) FROM save_versions WHERE user_id = ?1 AND game_id = ?2 AND slot = s.slot) ORDER BY slot`).bind(u.id, gameId).all();
  return c.json({ items: results, nextCursor: null });
});
players.get('/saves/:gameId/:slot', async c => {
  const u = await needUser(c), gameId = param(c, 'gameId', GAME_ID), slot = param(c, 'slot', SLOT), v = c.req.query('version');
  if (v !== undefined && !/^\d{1,9}$/.test(v)) throw bad('version must be a number.');
  const row = await c.env.DB.prepare(
    `SELECT ${SAVE_META}, data FROM save_versions WHERE user_id = ?1 AND game_id = ?2 AND slot = ?3 AND (?4 IS NULL OR version = ?4) ORDER BY version DESC LIMIT 1`)
    .bind(u.id, gameId, slot, v === undefined ? null : Number(v)).first();
  if (!row) throw notFound('Save');
  return c.json(row);
});
players.put('/saves/:gameId/:slot', async c => {
  const u = await needUser(c), gameId = param(c, 'gameId', GAME_ID), slot = param(c, 'slot', SLOT), b = await readJson(c), db = c.env.DB;
  await rateLimit(c, 'save', u.id, 120, 600);
  const base = int(b.baseVersion ?? 0, 'baseVersion', 0, 2 ** 31), bytes = unb64(b.data, 'data');
  if (bytes.length > SAVE_LIMIT) throw new ApiError(413, 'save_too_large', 'A save can have at most 512 KiB.');
  const sha = str(b.sha256, 'sha256', { re: HEX64 });
  if (await sha256hex(bytes) !== sha) throw bad('sha256 does not match the data.', 'hash_mismatch');
  const game = await db.prepare('SELECT cloud_saves FROM games WHERE id = ?').bind(gameId).first<{ cloud_saves: number }>();
  if (game && !game.cloud_saves) throw new ApiError(403, 'cloud_saves_disabled', 'This game has no cloud saves.');
  await needOwned(c, u.id, gameId);
  const [inserted] = await db.batch<any>([
    // The version check and the insert are one statement, so two devices cannot both succeed.
    db.prepare(
      `INSERT INTO save_versions (user_id, game_id, slot, version, size, sha256, modified_at, device_name, summary, created_at, data)
       SELECT ?1, ?2, ?3, ?4 + 1, ?5, ?6, ?7, ?8, ?9, ?10, ?11
       WHERE ?4 = COALESCE((SELECT MAX(version) FROM save_versions WHERE user_id = ?1 AND game_id = ?2 AND slot = ?3), 0)
         AND (?4 > 0 OR (SELECT COUNT(DISTINCT slot) FROM save_versions WHERE user_id = ?1 AND game_id = ?2) < ${MAX_SLOTS})
       RETURNING ${SAVE_META}`)
      .bind(u.id, gameId, slot, base, bytes.length, sha, time(b.modifiedAt, 'modifiedAt'), str(b.deviceName, 'deviceName', { max: 100 }),
        b.summary == null ? null : str(b.summary, 'summary', { max: 200 }), nowIso(), b.data),
    db.prepare(`DELETE FROM save_versions WHERE user_id = ?1 AND game_id = ?2 AND slot = ?3
      AND version <= (SELECT MAX(version) FROM save_versions WHERE user_id = ?1 AND game_id = ?2 AND slot = ?3) - ${KEEP_VERSIONS}`).bind(u.id, gameId, slot),
  ]);
  if (inserted.results[0]) return c.json(inserted.results[0]);
  const current = await db.prepare(`SELECT ${SAVE_META} FROM save_versions WHERE user_id = ? AND game_id = ? AND slot = ? ORDER BY version DESC LIMIT 1`)
    .bind(u.id, gameId, slot).first<{ sha256: string }>();
  if (!current && base === 0) throw new ApiError(409, 'too_many_slots', `A game can have at most ${MAX_SLOTS} cloud save slots.`);
  // The same bytes again are a retry after a lost response, not a conflict.
  if (current?.sha256 === sha) return c.json(current);
  throw new ApiError(409, 'save_conflict', 'A newer save is in the cloud.', { current });
});
