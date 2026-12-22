// Jockstar Studio: a local dashboard on 127.0.0.1. Only the browser that opened the printed link can use it.
import { randomBytes, randomUUID, timingSafeEqual } from 'node:crypto';
import { createWriteStream, existsSync } from 'node:fs';
import { mkdir, mkdtemp, readFile, rename, rm, writeFile } from 'node:fs/promises';
import { createServer, type IncomingMessage, type ServerResponse } from 'node:http';
import type { AddressInfo } from 'node:net';
import { homedir, tmpdir } from 'node:os';
import { dirname, extname, join, resolve } from 'node:path';
import { Transform } from 'node:stream';
import { pipeline } from 'node:stream/promises';
import { fileURLToPath } from 'node:url';
import { Api, ApiError } from '../api.ts';
import { buildGame, listBuilds, loadBuild, verifyBuild } from '../build.ts';
import { ART_SIZES, blankGame, checkGame, GAMES_ROOT, listGames, pngSize, saveGame, type ArtSlot, type Game, type GameFile } from '../games.ts';
import { ACHIEVEMENT_ID_PATTERN, ID_PATTERN } from '../paths.ts';
import { playPackage } from '../play.ts';
import { gameFilePath, publishBuild, publishNews, signLauncherUpdate, syncGame, type NewsInput } from '../publish.ts';
import { inspectSb3 } from '../sb3.ts';
import { defaultKeyDir, findRepoRoot, generateKeys, loadSigner, loadTrust } from '../sign.ts';

const PUBLIC = fileURLToPath(new URL('./public/', import.meta.url));
const STATIC: Record<string, [string, string]> = { '/': ['index.html', 'text/html; charset=utf-8'], '/app.js': ['app.js', 'text/javascript; charset=utf-8'], '/style.css': ['style.css', 'text/css; charset=utf-8'], '/logo.svg': ['logo.svg', 'image/svg+xml'] };
const IMAGES: Record<string, string> = { '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp' };
const MB = 1 << 20;

class HttpError extends Error {
  readonly status: number;
  constructor(status: number, message: string) { super(message); this.status = status; }
}
const bad = (message: string): never => { throw new HttpError(400, message); };

async function body(req: IncomingMessage, limit: number): Promise<Buffer> {
  const parts: Buffer[] = [];
  let size = 0;
  for await (const c of req) { size += c.length; if (size > limit) throw new HttpError(413, `The file is over ${Math.round(limit / MB)} MB`); parts.push(c); }
  return Buffer.concat(parts);
}
async function json(req: IncomingMessage): Promise<any> {
  if (!String(req.headers['content-type']).startsWith('application/json')) bad('Expected JSON');
  try { return JSON.parse((await body(req, 4 * MB)).toString('utf8')); } catch (e) { if (e instanceof HttpError) throw e; return bad('The request is not valid JSON'); }
}
function imageKind(data: Buffer): string {
  if (pngSize(data)) return '.png';
  if (data.length > 12 && data[0] === 0xff && data[1] === 0xd8) return '.jpg';
  if (data.toString('latin1', 0, 4) === 'RIFF' && data.toString('latin1', 8, 12) === 'WEBP') return '.webp';
  return bad('Use a PNG, JPEG or WebP image');
}

export interface DashboardOptions { server?: string; api?: Api; port?: number }
export async function startDashboard(opts: DashboardOptions = {}): Promise<{ url: string; close: () => void }> {
  const token = randomBytes(24).toString('base64url');
  const newsFile = join(process.env.JOCKSTAR_BUILDS ? dirname(process.env.JOCKSTAR_BUILDS) : join(homedir(), '.jockstar'), 'news.json');
  let api: Api | null = opts.api ?? null, play: { close: () => void } | null = null;
  const signedIn = (): Api => (api?.session ? api : bad('Sign in to a server first'));
  const gameOf = async (id: string): Promise<Game> => {
    if (!ID_PATTERN.test(id)) bad('Bad game ID');
    return (await listGames()).find(g => g.data.id === id) ?? bad(`There is no game called ${id}`);
  };

  type StoredNews = NewsInput & { id: string; server: string; archived: boolean };
  const readNews = async (): Promise<StoredNews[]> => (existsSync(newsFile) ? JSON.parse(await readFile(newsFile, 'utf8')) : []);
  const writeNews = async (items: StoredNews[]) => { await mkdir(dirname(newsFile), { recursive: true }); await writeFile(newsFile, JSON.stringify(items, null, 2)); };
  /** The server only lists posts that are already out, so scheduled and archived ones come from the Studio's own file. */
  async function newsList(): Promise<StoredNews[]> {
    const a = signedIn(), mine = (await readNews()).filter(n => n.server === a.base);
    const live = ((await a.call('GET', '/news')).items ?? []) as NewsInput[];
    const known = new Set(mine.map(n => n.id));
    return [...mine, ...live.filter(n => !known.has(n.id!)).map(n => ({ ...n, server: a.base, archived: false } as StoredNews))].sort((x, y) => y.publishedAt.localeCompare(x.publishedAt));
  }
  const keepNews = async (item: StoredNews) => writeNews([...(await readNews()).filter(n => !(n.id === item.id && n.server === item.server)), item]);

  async function keyState() {
    const dir = defaultKeyDir();
    if (!existsSync(join(dir, 'trust.json'))) return { dir, state: 'missing' };
    try { await loadSigner('release'); return { dir, state: 'ready', trust: await loadTrust() }; } catch (e: any) { return { dir, state: /passphrase|decrypt/i.test(e.message) ? 'locked' : 'broken', message: e.message, trust: await loadTrust() }; }
  }
  const overview = async () => ({
    server: api?.base ?? opts.server ?? 'http://127.0.0.1:8787', user: api?.session?.user ?? null, keys: await keyState(), root: GAMES_ROOT, artSizes: ART_SIZES,
    games: (await listGames()).map(g => ({ data: g.data, dir: g.dir, problems: checkGame(g.data) })),
  });

  type Handler = (c: { req: IncomingMessage; res: ServerResponse; m: string[]; q: URLSearchParams; stream: (work: (log: (l: string) => void) => Promise<unknown>) => Promise<void> }) => Promise<unknown>;
  const G = '/api/games/([a-z0-9-]+)';
  const routes: [string, RegExp, Handler][] = ([
    ['GET', '/api/state', async () => overview()],
    ['POST', '/api/login', async ({ req }) => {
      const { server, username, password } = await json(req);
      const next = new Api(String(server ?? ''));
      await next.login(String(username ?? ''), String(password ?? ''));
      if (!next.session!.user.isDeveloper) { await next.logout().catch(() => {}); throw new HttpError(403, `${username} does not have the developer role on this server`); }
      api = next;
      return overview();
    }],
    ['POST', '/api/logout', async () => { await api?.logout().catch(() => {}); api = null; return overview(); }],
    ['POST', '/api/keys', async ({ req }) => {
      const { passphrase } = await json(req), dir = resolve(defaultKeyDir());
      if (findRepoRoot(dir)) bad(`${dir} is inside a repository. Set JOCKSTAR_KEYS to a folder outside it.`);
      await generateKeys(dir, passphrase || undefined);
      if (passphrase) process.env.JOCKSTAR_KEY_PASSPHRASE = String(passphrase);
      return overview();
    }],
    ['POST', '/api/unlock', async ({ req }) => {
      const phrase = String((await json(req)).passphrase ?? '');
      try { await loadSigner('release', undefined, phrase); } catch { throw new HttpError(403, 'That passphrase does not open the signing keys'); }
      process.env.JOCKSTAR_KEY_PASSPHRASE = phrase;
      return overview();
    }],
    ['POST', '/api/games', async ({ req }) => {
      const { id, title } = await json(req);
      if (!ID_PATTERN.test(String(id))) bad('The game ID needs 3 to 40 characters: a-z, 0-9 and -');
      const dir = join(GAMES_ROOT, id);
      if (existsSync(dir)) bad(`${id} already exists`);
      await saveGame({ dir, data: blankGame(id, String(title ?? '').trim() || id) });
      return overview();
    }],
    ['PUT', G, async ({ req, m }) => {
      const game = await gameOf(m[1]), next = (await json(req)) as GameFile;
      if (next.id !== game.data.id) bad('The game ID cannot change');
      for (const p of [...Object.values(next.art), ...next.screenshots, ...next.achievements.flatMap(a => [a.icon, a.iconLocked])]) if (p) gameFilePath(game, p);
      await saveGame({ dir: game.dir, data: { ...next, project: game.data.project } });
      return overview();
    }],
    ['GET', `${G}/file`, async ({ m, q, res }) => {
      const game = await gameOf(m[1]), path = String(q.get('path')), type = IMAGES[extname(path).toLowerCase()] ?? bad('Not an image');
      const data = await readFile(gameFilePath(game, path)).catch(() => { throw new HttpError(404, `${path} is missing`); });
      res.writeHead(200, { 'content-type': type, 'cache-control': 'no-store' }).end(data);
    }],
    ['POST', `${G}/art`, async ({ req, m, q }) => {
      const game = await gameOf(m[1]), slot = String(q.get('slot')), data = await body(req, 10 * MB), ext = imageKind(data), size = pngSize(data);
      const put = async (path: string) => { const f = gameFilePath(game, path); await mkdir(dirname(f), { recursive: true }); await writeFile(f, data); return path; };
      if (slot === 'screenshot') game.data.screenshots.push(await put(`art/screenshot-${Date.now()}${ext}`));
      else if (slot.startsWith('achievement:')) {
        const [, id, which] = slot.split(':'), a = game.data.achievements.find(x => x.id === id);
        if (!a || !ACHIEVEMENT_ID_PATTERN.test(id)) return bad('Save the achievement before you add its icon');
        if (which === 'locked') a.iconLocked = await put(`art/achievements/${id}_locked${ext}`); else a.icon = await put(`art/achievements/${id}${ext}`);
      } else {
        if (!Object.hasOwn(ART_SIZES, slot)) return bad('Unknown art slot');
        const want = ART_SIZES[slot as ArtSlot];
        if (want && size && (size[0] !== want[0] || size[1] !== want[1])) bad(`This image is ${size[0]} x ${size[1]}. ${slot} art must be ${want[0]} x ${want[1]}`);
        if (want && !size) bad(`${slot} art must be a PNG`);
        game.data.art[slot as ArtSlot] = await put(`art/${slot}${ext}`);
      }
      await saveGame(game);
      return overview();
    }],
    ['POST', `${G}/project`, async ({ req, m }) => {
      const game = await gameOf(m[1]), data = await body(req, 512 * MB), { report } = inspectSb3(data, game.data.allowedExtensions);
      const file = `${game.data.slug}.sb3`;
      await writeFile(join(game.dir, `${file}.tmp`), data);
      await rename(join(game.dir, `${file}.tmp`), join(game.dir, file));
      game.data.project = file;
      await saveGame(game);
      return { report, project: file };
    }],
    ['GET', `${G}/inspect`, async ({ m }) => {
      const game = await gameOf(m[1]);
      if (!game.data.project) return { report: null };
      return { report: inspectSb3(await readFile(resolve(game.dir, game.data.project)), game.data.allowedExtensions).report, project: game.data.project };
    }],
    ['POST', `${G}/allow`, async ({ req, m }) => {
      const game = await gameOf(m[1]), { id, allowed } = await json(req);
      game.data.allowedExtensions = [...game.data.allowedExtensions.filter(x => x !== id), ...(allowed ? [String(id)] : [])];
      await saveGame(game);
      return overview();
    }],
    ['POST', `${G}/build`, async ({ req, m, stream }) => {
      const game = await gameOf(m[1]), { version, notes } = await json(req);
      await stream(async log => { const { record } = await buildGame(game, { version: String(version), notes: String(notes ?? ''), log }); return { buildId: record.buildId }; });
    }],
    ['GET', `${G}/builds`, async ({ m }) => {
      const local = await listBuilds(m[1]);
      const remote = api?.session ? await api.builds(m[1]).then(r => r.items ?? [], (e: ApiError) => { if (e.status === 404) return []; throw e; }) : [];
      const rows = new Map<string, any>();
      for (const b of local) rows.set(b.buildId, { buildId: b.buildId, version: b.version, notes: b.notes, createdAt: b.createdAt, size: b.size, local: true, uploaded: false, channels: [], scheduled: [] });
      for (const b of remote) rows.set(b.buildId, { notes: '', local: false, ...rows.get(b.buildId), buildId: b.buildId, version: b.version, size: b.size, createdAt: rows.get(b.buildId)?.createdAt ?? b.createdAt, uploaded: true, channels: b.channels, scheduled: b.scheduled });
      return { items: [...rows.values()].sort((a, b) => b.createdAt.localeCompare(a.createdAt)) };
    }],
    ['POST', `${G}/play`, async ({ req, m }) => {
      const { record, release, packageFile } = await loadBuild(m[1], String((await json(req)).buildId));
      const key = Buffer.from(record.contentKey, 'base64');
      await verifyBuild(packageFile, key, release, await loadTrust());
      play?.close();
      const p = play = await playPackage(packageFile, key);
      return { url: p.url };
    }],
    ['POST', `${G}/sync`, async ({ m, stream }) => { const game = await gameOf(m[1]), a = signedIn(); await stream(log => syncGame(a, game, log)); }],
    ['POST', `${G}/publish`, async ({ req, m, stream }) => {
      const game = await gameOf(m[1]), a = signedIn(), { buildId, channel, publishAt, packageUrl } = await json(req);
      await stream(log => publishBuild(a, game, String(buildId), { channel: channel || 'stable', publishAt: publishAt || undefined, packageUrl: packageUrl || undefined, log }));
    }],
    ['POST', `${G}/channel`, async ({ req, m }) => { const { channel, buildId } = await json(req); return signedIn().setChannel(m[1], String(channel), String(buildId)); }],
    ['POST', `${G}/codes`, async ({ req, m }) => signedIn().codes(m[1], Number((await json(req)).count))],
    ['GET', '/api/news', async () => ({ items: await newsList() })],
    ['POST', '/api/news', async ({ req }) => {
      const a = signedIn(), input = await json(req);
      const item = { id: input.id ?? randomUUID(), gameId: input.gameId || null, kind: input.kind, title: String(input.title ?? ''), summary: String(input.summary ?? ''), body: String(input.body ?? ''), art: String(input.art ?? ''), publishedAt: input.publishedAt || new Date().toISOString() };
      await publishNews(a, item);
      await keepNews({ ...item, publishedAt: new Date(item.publishedAt).toISOString(), server: a.base, archived: false });
      return { items: await newsList() };
    }],
    ['POST', '/api/news/archive', async ({ req }) => {
      const a = signedIn(), { id } = await json(req), item = (await newsList()).find(n => n.id === id) ?? bad('That post does not exist');
      await a.deleteNews(item.id).catch((e: ApiError) => { if (e.status !== 404) throw e; });
      await keepNews({ ...item, archived: true });
      return { items: await newsList() };
    }],
    ['POST', '/api/news/art', async ({ req }) => { const a = signedIn(), data = await body(req, 10 * MB); return { url: (await a.uploadAsset(`news-${Date.now()}${imageKind(data)}`, data)).url }; }],
    ['GET', '/api/asset', async ({ q, res }) => {
      const a = signedIn(), path = String(q.get('path'));
      if (!/^\/v1\/assets\/[\w.-]+$/.test(path)) bad('Not an asset');
      const r = await a.raw('GET', path.slice(3));
      res.writeHead(200, { 'content-type': IMAGES[extname(path)] ?? 'application/octet-stream', 'cache-control': 'no-store' }).end(Buffer.from(await r.arrayBuffer()));
    }],
    ['POST', '/api/launcher-update', async ({ req, q }) => {
      const a = signedIn(), get = (k: string) => String(q.get(k) ?? ''), tmp = await mkdtemp(join(tmpdir(), 'jockstar-update-')), file = join(tmp, 'JockstarSetup.exe');
      try {
        if (!/^\d+\.\d+\.\d+$/.test(get('version'))) bad('The version must look like 1.2.3');
        let first = true;
        const check = new Transform({ transform(c: Buffer, _e, cb) { if (first && c.toString('latin1', 0, 2) !== 'MZ') return cb(new HttpError(400, 'That file is not a Windows program')); first = false; cb(null, c); } });
        await pipeline(req, check, createWriteStream(file, { mode: 0o600 }));
        if (first) bad('Choose the signed installer');
        const envelope = await signLauncherUpdate(file, { version: get('version'), channel: get('channel') || 'stable', notes: get('notes'), url: get('url') });
        await a.launcherUpdate(envelope);
        return JSON.parse(Buffer.from(envelope.payload, 'base64').toString('utf8'));
      } finally { await rm(tmp, { recursive: true, force: true }); }
    }],
  ] as [string, string, Handler][]).map(([method, path, fn]) => [method, new RegExp(`^${path}$`), fn]);

  const same = (value: string) => value.length === token.length && timingSafeEqual(Buffer.from(value), Buffer.from(token));
  const server = createServer(async (req, res) => {
    const port = (server.address() as AddressInfo).port, origin = `http://127.0.0.1:${port}`, url = new URL(req.url ?? '/', origin);
    res.setHeader('content-security-policy', "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' blob:; connect-src 'self'; form-action 'none'; base-uri 'none'; frame-ancestors 'none'");
    res.setHeader('x-content-type-options', 'nosniff');
    res.setHeader('referrer-policy', 'no-referrer');
    const reply = (status: number, value: unknown) => { if (!res.headersSent) res.writeHead(status, { 'content-type': 'application/json', 'cache-control': 'no-store' }); res.end(JSON.stringify(value)); };
    try {
      if (req.headers.host !== `127.0.0.1:${port}`) throw new HttpError(421, 'Wrong host');
      if (req.headers.origin && req.headers.origin !== origin) throw new HttpError(403, 'Wrong origin');
      if (req.method !== 'GET' && req.headers.origin !== origin) throw new HttpError(403, 'Wrong origin');
      const offered = url.searchParams.get('token');
      if (url.pathname === '/' && offered && same(offered)) { res.writeHead(303, { location: '/', 'set-cookie': `studio=${token}; HttpOnly; SameSite=Strict; Path=/` }).end(); return; }
      const cookie = /(?:^|; )studio=([^;]+)/.exec(req.headers.cookie ?? '')?.[1] ?? '';
      if (!same(cookie)) throw new HttpError(401, 'Open Jockstar Studio with the link it printed in the terminal');
      const file = STATIC[url.pathname];
      if (file && req.method === 'GET') { res.writeHead(200, { 'content-type': file[1], 'cache-control': 'no-store' }).end(await readFile(join(PUBLIC, file[0]))); return; }
      for (const [method, pattern, fn] of routes) {
        const m = req.method === method ? pattern.exec(url.pathname) : null;
        if (!m) continue;
        const stream = async (work: (log: (l: string) => void) => Promise<unknown>) => {
          res.writeHead(200, { 'content-type': 'application/x-ndjson', 'cache-control': 'no-store' });
          const line = (v: unknown) => res.write(`${JSON.stringify(v)}\n`);
          try { line({ done: (await work(l => line({ log: l }))) ?? true }); } catch (e: any) { line({ error: e.message }); }
          res.end();
        };
        const result = await fn({ req, res, m, q: url.searchParams, stream });
        if (!res.writableEnded) reply(200, result ?? {});
        return;
      }
      throw new HttpError(404, 'Not found');
    } catch (e: any) {
      const status = e instanceof HttpError ? e.status : e instanceof ApiError ? (e.status === 401 ? 400 : e.status || 502) : 400;
      if (res.headersSent) res.end(); else reply(status, { error: e.message });
      req.resume();
    }
  });
  await new Promise<void>((done, fail) => server.once('error', fail).listen(opts.port ?? Number(process.env.JOCKSTAR_STUDIO_PORT ?? 0), '127.0.0.1', done));
  const link = `http://127.0.0.1:${(server.address() as AddressInfo).port}/?token=${token}`;
  console.log(`Jockstar Studio: ${link}`);
  return { url: link, close: () => { play?.close(); server.close(); server.closeAllConnections(); } };
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) await startDashboard();
