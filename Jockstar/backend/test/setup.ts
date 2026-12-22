import { createHash, createPublicKey, generateKeyPairSync, randomBytes, randomUUID, sign, verify } from 'node:crypto';
import { createTestHarness } from 'wrangler';
import { afterAll, beforeAll } from 'vitest';

const pair = () => generateKeyPairSync('ec', { namedCurve: 'P-256' });
const spki = (k: ReturnType<typeof pair>) => k.publicKey.export({ format: 'der', type: 'spki' }).toString('base64');
export const releaseKey = pair(), licenseKey = pair();
export const sha = (b: Buffer | string) => createHash('sha256').update(b).digest('hex');

export function envelope(payload: object, key = releaseKey, keyId = 'rel-1') {
  const bytes = Buffer.from(JSON.stringify(payload));
  return { keyId, alg: 'ES256', payload: bytes.toString('base64'), signature: sign('sha256', bytes, { key: key.privateKey, dsaEncoding: 'ieee-p1363' }).toString('base64') };
}
export function openEnvelope(env: any, key: ReturnType<typeof pair>) {
  const bytes = Buffer.from(env.payload, 'base64');
  const good = verify('sha256', bytes, { key: createPublicKey(key.publicKey.export({ format: 'pem', type: 'spki' })), dsaEncoding: 'ieee-p1363' }, Buffer.from(env.signature, 'base64'));
  return { good, payload: JSON.parse(bytes.toString()) };
}

export interface Reply { status: number; body: any; headers: Headers }
export interface Player { id: string; username: string; authKey: string; session: any; api: (method: string, path: string, body?: unknown) => Promise<Reply> }

/** One real worker (workerd, D1, R2, Durable Object) for each test file. */
export function server(options: { storage?: boolean } = {}) {
  const harness = createTestHarness({
    root: `${import.meta.dirname}/..`,
    workers: [{
      configPath: './wrangler.jsonc', ...(options.storage === false ? { env: 'production' } : {}),
      vars: { TRUSTED_KEYS: JSON.stringify({ keys: [{ keyId: 'rel-1', usage: ['release', 'launcher-update'], spki: spki(releaseKey) }, { keyId: 'lic-1', usage: ['license'], spki: spki(licenseKey) }] }) },
      secrets: {
        LICENSE_KEY_ID: 'lic-1', LICENSE_SIGNING_KEY: licenseKey.privateKey.export({ format: 'der', type: 'pkcs8' }).toString('base64'),
        CONTENT_KEY_KEK: `k1:${randomBytes(32).toString('base64')}`, DEV_BOOTSTRAP_USERNAME: 'Studio',
      },
    }],
  });
  const s = {
    url: '', db: undefined as unknown as D1Database, scheduled: () => harness.getWorker().scheduled({ cron: '17 * * * *' }), logs: () => harness.getLogs(),
    async raw(path: string, init: RequestInit = {}) { return fetch(`${s.url}v1${path}`, { redirect: 'manual', ...init }); },
    async call(method: string, path: string, body?: unknown, token?: string): Promise<Reply> {
      const r = await s.raw(path, {
        method, body: body === undefined ? undefined : JSON.stringify(body),
        headers: { ...(body === undefined ? {} : { 'content-type': 'application/json' }), ...(token ? { authorization: `Bearer ${token}` } : {}) },
      });
      const text = await r.text();
      return { status: r.status, body: text ? JSON.parse(text) : null, headers: r.headers };
    },
    async register(username: string): Promise<Player & { recoveryCodes: string[] }> {
      const authKey = randomBytes(32).toString('base64');
      const r = await s.call('POST', '/auth/register', { username, displayName: username, authKey, deviceId: 'pc-1', deviceName: 'Test PC' });
      if (r.status !== 201) throw new Error(`register ${username}: ${r.status} ${JSON.stringify(r.body)}`);
      const p: any = { id: r.body.user.id, username, authKey, session: r.body, recoveryCodes: r.body.recoveryCodes };
      p.api = (m: string, path: string, body?: unknown) => s.call(m, path, body, p.session.accessToken);
      return p;
    },
    /** Makes a game with one published build and returns what a client needs to install it. */
    async publish(dev: Player, gameId: string, o: { url?: string; achievements?: object[]; publishAt?: string; channel?: string; releasedAt?: string } = {}) {
      const game = await dev.api('PUT', `/dev/games/${gameId}`, { title: gameId, status: 'released' });
      if (game.status !== 200) throw new Error(JSON.stringify(game.body));
      const b = build(gameId, o);
      if (!o.url) {
        const up = await s.raw(`/dev/games/${gameId}/builds/${b.buildId}/package`, { method: 'PUT', body: b.bytes, headers: { authorization: `Bearer ${dev.session.accessToken}`, 'x-sha256': sha(b.bytes) } });
        if (up.status !== 201) throw new Error(await up.text());
      }
      const made = await dev.api('POST', `/dev/games/${gameId}/builds`, { release: envelope(b.payload), contentKey: b.contentKey, packageUrl: o.url });
      if (made.status !== 201) throw new Error(JSON.stringify(made.body));
      const live = await dev.api('PUT', `/dev/games/${gameId}/channels/${o.channel ?? 'stable'}`, { buildId: b.buildId, publishAt: o.publishAt });
      if (live.status !== 200) throw new Error(JSON.stringify(live.body));
      return b;
    },
  };
  beforeAll(async () => {
    s.url = (await harness.listen()).url.href;
    await harness.getWorker().applyD1Migrations('DB');
    s.db = (await harness.getWorker().getEnv()).DB;
  });
  afterAll(() => harness.close());
  return s;
}

export function build(gameId: string, o: { achievements?: object[]; releasedAt?: string } = {}) {
  const bytes = randomBytes(5000), buildId = randomUUID();
  return {
    buildId, bytes, contentKey: randomBytes(32).toString('base64'),
    payload: {
      type: 'release', gameId, buildId, version: '1.0.0', channel: 'stable', releasedAt: o.releasedAt ?? new Date().toISOString(), notes: 'First',
      package: { fileName: `${gameId}.jgame`, size: bytes.length, sha256: sha(bytes), blockSize: 4194304, blocks: [sha(bytes)] },
      runtime: { stageWidth: 480, stageHeight: 360, framerate: 30 },
      achievements: o.achievements ?? [{ id: 'first', name: 'First', description: 'Do it', icon: null, iconLocked: null, hidden: false, maxProgress: 1 }],
    },
  };
}

/** A WebSocket client that keeps every message and can wait for one. */
export async function connect(s: { url: string }, p: Player) {
  const { body } = await p.api('POST', '/ws-ticket');
  const url = `${s.url.replace('http', 'ws')}v1/ws?ticket=${body.ticket}`, ws = new WebSocket(url), seen: any[] = [];
  let wake = () => {};
  ws.onmessage = e => { seen.push(JSON.parse(String(e.data))); wake(); };
  await new Promise<void>((ok, no) => { ws.onopen = () => ok(); ws.onerror = () => no(new Error('WebSocket refused')); });
  async function until<T>(find: () => T | undefined | null | false): Promise<T> {
    const end = Date.now() + 5000;
    for (;;) {
      const v = find();
      if (v) return v;
      if (Date.now() > end) throw new Error(`Timed out. Seen: ${JSON.stringify(seen)}`);
      await new Promise<void>(ok => { wake = ok; setTimeout(ok, 200); });
    }
  }
  return { ws, seen, url, next: (match: (m: any) => boolean) => until(() => seen.find(match)), 
    /** Reads the state because the local proxy keeps the TCP connection open, which delays the close event. */
    closed: () => until(() => ws.readyState >= WebSocket.CLOSING) };
}
