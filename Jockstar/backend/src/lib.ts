import type { Context } from 'hono';
import type { Hub } from './hub';

export interface Env {
  DB: D1Database;
  HUB: DurableObjectNamespace<Hub>;
  PACKAGES?: R2Bucket;
  ASSETS?: R2Bucket;
  TRUSTED_KEYS?: string | { keys: TrustKey[] };
  LICENSE_SIGNING_KEY?: string;
  LICENSE_KEY_ID?: string;
  CONTENT_KEY_KEK?: string;
  DEV_BOOTSTRAP_USERNAME?: string;
}
export interface AuthUser { id: string; username: string; role: 'player' | 'developer'; sessionId: string }
export type App = { Bindings: Env; Variables: { dev: AuthUser } };
export type Ctx = Context<App>;
type Status = 400 | 401 | 403 | 404 | 409 | 410 | 413 | 415 | 429 | 501 | 503;

export class ApiError extends Error {
  constructor(readonly status: Status, readonly code: string, message: string, readonly extra: Record<string, unknown> = {}, readonly headers: Record<string, string> = {}) {
    super(message);
  }
}
export const bad = (message: string, code = 'invalid_request') => new ApiError(400, code, message);
export const notFound = (what = 'Resource') => new ApiError(404, 'not_found', `${what} was not found.`);

export const nowIso = (offsetMs = 0) => new Date(Date.now() + offsetMs).toISOString();
export const MINUTE = 60_000, DAY = 86_400_000;

// ---- validation ----
export const GAME_ID = /^[a-z0-9-]{3,40}$/;
export const ACH_ID = /^[a-z0-9_-]{1,48}$/;
export const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
export const CHANNEL = /^[a-z0-9-]{1,20}$/;
export const HEX64 = /^[0-9a-f]{64}$/;

type Obj = Record<string, any>;
export async function readJson(c: Ctx): Promise<Obj> {
  let v: unknown;
  try { v = await c.req.json(); } catch { throw bad('The body is not valid JSON.'); }
  return obj(v, 'body');
}
export function obj(v: unknown, name: string): Obj {
  if (typeof v !== 'object' || v === null || Array.isArray(v)) throw bad(`${name} must be an object.`);
  return v as Obj;
}
export function arr(v: unknown, name: string, max: number): any[] {
  if (!Array.isArray(v) || v.length > max) throw bad(`${name} must be a list with at most ${max} items.`);
  return v;
}
export function str(v: unknown, name: string, o: { min?: number; max?: number; re?: RegExp } = {}): string {
  if (typeof v !== 'string') throw bad(`${name} must be text.`);
  if (v.length < (o.min ?? 0) || v.length > (o.max ?? 200)) throw bad(`${name} must have ${o.min ?? 0} to ${o.max ?? 200} characters.`);
  if (o.re && !o.re.test(v)) throw bad(`${name} is not valid.`);
  return v;
}
export function int(v: unknown, name: string, min: number, max: number): number {
  if (typeof v !== 'number' || !Number.isInteger(v) || v < min || v > max) throw bad(`${name} must be a whole number from ${min} to ${max}.`);
  return v;
}
export function bool(v: unknown, name: string): boolean {
  if (typeof v !== 'boolean') throw bad(`${name} must be true or false.`);
  return v;
}
export function oneOf<T extends string>(v: unknown, name: string, values: readonly T[]): T {
  if (!values.includes(v as T)) throw bad(`${name} must be one of ${values.join(', ')}.`);
  return v as T;
}
export function time(v: unknown, name: string): string {
  const t = typeof v === 'string' && v.length <= 40 ? Date.parse(v) : NaN;
  if (Number.isNaN(t)) throw bad(`${name} must be an ISO-8601 time.`);
  return new Date(t).toISOString();
}
export function param(c: Ctx, name: string, re: RegExp): string {
  const v = c.req.param(name) ?? '';
  if (!re.test(v)) throw notFound();
  return v;
}

// ---- bytes and crypto ----
const enc = new TextEncoder();
export const b64 = (b: ArrayBuffer | Uint8Array) => (b instanceof Uint8Array ? b : new Uint8Array(b)).toBase64();
export const hex = (b: ArrayBuffer) => new Uint8Array(b).toHex();
export function unb64(v: unknown, name: string): Uint8Array<ArrayBuffer> {
  if (typeof v !== 'string') throw bad(`${name} must be base64 text.`);
  try { return Uint8Array.fromBase64(v); } catch { throw bad(`${name} is not valid base64.`); }
}
export const sha256hex = async (v: string | Uint8Array<ArrayBuffer>) => hex(await crypto.subtle.digest('SHA-256', typeof v === 'string' ? enc.encode(v) : v));
export const randomToken = () => crypto.getRandomValues(new Uint8Array(32)).toBase64({ alphabet: 'base64url', omitPadding: true });

/** Groups of four from an alphabet without look-alike characters, 5 bits each. */
export function randomCode(groups: number): string {
  const chars = [...crypto.getRandomValues(new Uint8Array(groups * 4))].map(b => 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'[b & 31]);
  return Array.from({ length: groups }, (_, i) => chars.slice(i * 4, i * 4 + 4).join('')).join('-');
}
export const hashCode = (code: string) => sha256hex(code.toUpperCase().replace(/[^A-Z0-9]/g, ''));

// authKey is already the result of 600000 rounds on the client, so each password guess stays expensive.
// 10000 more rounds keep the hash inside the 10 ms CPU limit of the free Workers plan.
const PBKDF2_ITERATIONS = 10_000;
async function pbkdf2(secret: Uint8Array<ArrayBuffer>, salt: Uint8Array<ArrayBuffer>, iterations: number) {
  const key = await crypto.subtle.importKey('raw', secret, 'PBKDF2', false, ['deriveBits']);
  return new Uint8Array(await crypto.subtle.deriveBits({ name: 'PBKDF2', hash: 'SHA-256', salt, iterations }, key, 256));
}
export async function hashPassword(authKey: Uint8Array<ArrayBuffer>): Promise<string> {
  const salt = crypto.getRandomValues(new Uint8Array(16));
  return `${PBKDF2_ITERATIONS}$${b64(salt)}$${b64(await pbkdf2(authKey, salt, PBKDF2_ITERATIONS))}`;
}
const NO_USER_HASH = `${PBKDF2_ITERATIONS}$${b64(new Uint8Array(16))}$${b64(new Uint8Array(32))}`;
/** Without a stored hash this does the same work and fails, so timing does not reveal which accounts exist. */
export async function checkPassword(authKey: Uint8Array<ArrayBuffer>, stored: string | undefined): Promise<boolean> {
  const [iterations, salt, hash] = (stored ?? NO_USER_HASH).split('$');
  const same = crypto.subtle.timingSafeEqual(await pbkdf2(authKey, Uint8Array.fromBase64(salt), Number(iterations)), Uint8Array.fromBase64(hash));
  return same && stored !== undefined;
}

export interface TrustKey { keyId: string; usage: string[]; spki: string }
export interface Envelope { keyId: string; alg: 'ES256'; payload: string; signature: string }
const EC = { name: 'ECDSA', namedCurve: 'P-256' }, ES256 = { name: 'ECDSA', hash: 'SHA-256' };

export async function verifyEnvelope(env: Env, value: unknown, type: 'release' | 'launcher-update'): Promise<{ envelope: Envelope; payload: Obj }> {
  const e = obj(value, 'envelope');
  const envelope: Envelope = {
    keyId: str(e.keyId, 'keyId', { min: 1 }), alg: oneOf(e.alg, 'alg', ['ES256']),
    payload: str(e.payload, 'payload', { min: 1, max: 1_500_000 }), signature: str(e.signature, 'signature'),
  };
  const untrusted = new ApiError(400, 'invalid_signature', 'The signature is not from a trusted key.');
  const store = typeof env.TRUSTED_KEYS === 'string' ? JSON.parse(env.TRUSTED_KEYS || '{"keys":[]}') : env.TRUSTED_KEYS ?? { keys: [] };
  const trusted = (store.keys as TrustKey[]).find(k => k.keyId === envelope.keyId && k.usage.includes(type));
  if (!trusted) throw untrusted;
  const bytes = unb64(envelope.payload, 'payload'), signature = unb64(envelope.signature, 'signature');
  const key = await crypto.subtle.importKey('spki', Uint8Array.fromBase64(trusted.spki), EC, false, ['verify']);
  if (signature.length !== 64 || !await crypto.subtle.verify(ES256, key, signature, bytes)) throw untrusted;
  let payload: Obj;
  try { payload = obj(JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(bytes)), 'payload'); } catch { throw bad('The signed payload is not a JSON object.'); }
  if (payload.type !== type) throw bad(`The signed payload is not of type ${type}.`);
  return { envelope, payload };
}

export async function signLicense(env: Env, payload: Obj): Promise<Envelope> {
  if (!env.LICENSE_SIGNING_KEY || !env.LICENSE_KEY_ID) throw new ApiError(503, 'not_configured', 'Licensing is not configured on this server.');
  const der = Uint8Array.fromBase64(env.LICENSE_SIGNING_KEY.replace(/-----[^-]+-----|\\n|\s/g, ''));
  const key = await crypto.subtle.importKey('pkcs8', der, EC, false, ['sign']);
  const bytes = enc.encode(JSON.stringify(payload));
  return { keyId: env.LICENSE_KEY_ID, alg: 'ES256', payload: b64(bytes), signature: b64(await crypto.subtle.sign(ES256, key, bytes)) };
}

/** CONTENT_KEY_KEK is `id:base64[,id:base64...]`. The first entry encrypts, the others stay readable during a rotation. */
async function kek(env: Env, id?: string) {
  const entries = (env.CONTENT_KEY_KEK ?? '').split(',').map(s => s.trim().split(':')).filter(e => e.length === 2);
  const entry = id === undefined ? entries[0] : entries.find(e => e[0] === id);
  if (!entry) throw new ApiError(503, 'not_configured', 'The content key store is not configured on this server.');
  return { id: entry[0], key: await crypto.subtle.importKey('raw', Uint8Array.fromBase64(entry[1]), 'AES-GCM', false, ['encrypt', 'decrypt']) };
}
export async function sealKey(env: Env, contentKey: Uint8Array<ArrayBuffer>, buildId: string): Promise<string> {
  const { id, key } = await kek(env), iv = crypto.getRandomValues(new Uint8Array(12));
  return `${id}.${b64(iv)}.${b64(await crypto.subtle.encrypt({ name: 'AES-GCM', iv, additionalData: enc.encode(buildId) }, key, contentKey))}`;
}
export async function openKey(env: Env, sealed: string, buildId: string): Promise<Uint8Array<ArrayBuffer>> {
  const [id, iv, data] = sealed.split('.');
  const { key } = await kek(env, id);
  return new Uint8Array(await crypto.subtle.decrypt({ name: 'AES-GCM', iv: Uint8Array.fromBase64(iv), additionalData: enc.encode(buildId) }, key, Uint8Array.fromBase64(data)));
}

// ---- requests ----
export async function maybeUser(c: Ctx): Promise<AuthUser | null> {
  const header = c.req.header('authorization');
  if (!header) return null;
  const token = /^Bearer ([\w-]{20,100})$/i.exec(header)?.[1];
  const row = token && await c.env.DB.prepare(
    `SELECT u.id, u.username, u.role, s.id AS sessionId, s.last_seen_at AS seen FROM sessions s JOIN users u ON u.id = s.user_id
     WHERE s.access_hash = ? AND s.access_expires_at > ?`).bind(await sha256hex(token), nowIso()).first<AuthUser & { seen: string }>();
  if (!row) throw new ApiError(401, 'unauthorized', 'Sign in again.');
  if (row.seen < nowIso(-5 * MINUTE))
    c.executionCtx.waitUntil(c.env.DB.prepare('UPDATE sessions SET last_seen_at = ? WHERE id = ?').bind(nowIso(), row.sessionId).run());
  return { id: row.id, username: row.username, role: row.role, sessionId: row.sessionId };
}
export async function needUser(c: Ctx): Promise<AuthUser> {
  const user = await maybeUser(c);
  if (!user) throw new ApiError(401, 'unauthorized', 'Sign in first.');
  return user;
}

export const clientIp = (c: Ctx) => c.req.header('cf-connecting-ip') ?? 'local';

/** Fixed window counter. `who` is hashed, so no IP address is stored. */
export async function rateLimit(c: Ctx, action: string, who: string, max: number, windowSeconds: number): Promise<void> {
  const now = Math.floor(Date.now() / 1000);
  const row = await c.env.DB.prepare(
    `INSERT INTO rate_limits (key, count, resets_at) VALUES (?1, 1, ?2 + ?3)
     ON CONFLICT (key) DO UPDATE SET count = CASE WHEN resets_at <= ?2 THEN 1 ELSE count + 1 END,
       resets_at = CASE WHEN resets_at <= ?2 THEN ?2 + ?3 ELSE resets_at END
     RETURNING count, resets_at`).bind(`${action}:${await sha256hex(who)}`, now, windowSeconds).first<{ count: number; resets_at: number }>();
  if (row!.count > max) throw new ApiError(429, 'rate_limited', 'Too many requests. Try again later.', {}, { 'retry-after': String(row!.resets_at - now) });
}

/** Never pass tokens, keys, or codes in `detail`. */
export const audit = (db: D1Database, actorId: string | null, action: string, target: string | null = null, detail: Obj | null = null) =>
  db.prepare('INSERT INTO audit_logs (at, actor_id, action, target, detail) VALUES (?, ?, ?, ?, ?)')
    .bind(nowIso(), actorId, action, target, detail && JSON.stringify(detail));

export const hub = (env: Env) => env.HUB.get(env.HUB.idFromName('hub'));
export const notify = (c: Ctx, userIds: string[], message: Obj) => c.executionCtx.waitUntil(hub(c.env).send(userIds, message));
export const isUniqueError = (e: unknown) => e instanceof Error && /UNIQUE constraint failed/.test(e.message);
