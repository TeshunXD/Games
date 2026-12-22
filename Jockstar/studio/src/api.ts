import { createHash, pbkdf2, randomUUID } from 'node:crypto';
import { openAsBlob } from 'node:fs';
import { hostname } from 'node:os';
import { promisify } from 'node:util';
import type { Envelope } from './sign.ts';

export class ApiError extends Error {
  constructor(public readonly status: number, public readonly code: string, message: string) { super(message); }
}
export interface Session { accessToken: string; accessExpiresAt: string; refreshToken: string; user: { id: string; username: string; displayName: string; isDeveloper: boolean } }

const derive = promisify(pbkdf2);
export const authKey = async (username: string, password: string) =>
  (await derive(password, `jockstar:v1:${username.toLowerCase()}`, 600000, 32, 'sha256')).toString('base64');

export class Api {
  readonly base: string;
  session: Session | null = null;
  readonly deviceId: string;
  private refreshing: Promise<void> | null = null;

  constructor(server: string, deviceId: string = randomUUID()) {
    const url = new URL(server);
    const local = ['localhost', '127.0.0.1', '[::1]'].includes(url.hostname);
    if (url.protocol !== 'https:' && !local) throw new Error('The server must use https');
    this.base = url.href.replace(/\/+$/, '');
    this.deviceId = deviceId;
  }

  async raw(method: string, path: string, body?: BodyInit | null, headers: Record<string, string> = {}, retried = false): Promise<Response> {
    const auth: Record<string, string> = this.session ? { authorization: `Bearer ${this.session.accessToken}` } : {};
    let res: Response;
    try { res = await fetch(`${this.base}/v1${path}`, { method, body, headers: { ...auth, ...headers } }); } catch (e: any) {
      throw new ApiError(0, 'offline', `Cannot reach ${this.base} (${e.cause?.code ?? e.message})`);
    }
    if (res.status === 401 && this.session && !retried && !path.startsWith('/auth/')) {
      await (this.refreshing ??= this.refresh().finally(() => { this.refreshing = null; }));
      return this.raw(method, path, body, headers, true);
    }
    if (!res.ok) {
      const info: any = await res.json().catch(() => null);
      throw new ApiError(res.status, info?.error?.code ?? 'http_error', info?.error?.message ?? `${method} ${path} failed with HTTP ${res.status}`);
    }
    return res;
  }

  async call<T = any>(method: string, path: string, body?: unknown): Promise<T> {
    const res = await this.raw(method, path, body === undefined ? null : JSON.stringify(body), body === undefined ? {} : { 'content-type': 'application/json' });
    const text = await res.text();
    return (text ? JSON.parse(text) : null) as T;
  }

  private async refresh() {
    const refreshToken = this.session!.refreshToken;
    this.session = null;
    this.session = await this.call<Session>('POST', '/auth/refresh', { refreshToken });
  }

  private device() { return { deviceId: this.deviceId, deviceName: `Studio on ${hostname()}`.slice(0, 60) }; }
  async login(username: string, password: string) {
    return (this.session = await this.call<Session>('POST', '/auth/login', { username, authKey: await authKey(username, password), ...this.device() }));
  }
  async register(username: string, displayName: string, password: string) {
    return (this.session = await this.call<Session & { recoveryCodes: string[] }>('POST', '/auth/register', { username, displayName, authKey: await authKey(username, password), ...this.device() }));
  }
  async logout() {
    if (this.session) await this.call('POST', '/auth/logout');
    this.session = null;
  }

  putGame(id: string, fields: object) { return this.call('PUT', `/dev/games/${id}`, fields); }
  async uploadAsset(name: string, data: Buffer): Promise<{ key: string; url: string }> {
    const type = /\.png$/i.test(name) ? 'image/png' : /\.jpe?g$/i.test(name) ? 'image/jpeg' : 'image/webp';
    return (await this.raw('POST', `/dev/assets?name=${encodeURIComponent(name)}`, new Uint8Array(data), { 'content-type': type })).json() as any;
  }
  async uploadPackage(id: string, buildId: string, file: string, sha256: string) {
    await this.raw('PUT', `/dev/games/${id}/builds/${buildId}/package`, await openAsBlob(file), { 'content-type': 'application/octet-stream', 'x-sha256': sha256 });
  }
  registerBuild(id: string, body: { release: Envelope; contentKey: string; packageUrl?: string }) { return this.call('POST', `/dev/games/${id}/builds`, body); }
  setChannel(id: string, channel: string, buildId: string, publishAt?: string) { return this.call('PUT', `/dev/games/${id}/channels/${channel}`, publishAt ? { buildId, publishAt } : { buildId }); }
  builds(id: string) { return this.call('GET', `/dev/games/${id}/builds`); }
  putNews(id: string, item: object) { return this.call('PUT', `/dev/news/${id}`, item); }
  deleteNews(id: string) { return this.call('DELETE', `/dev/news/${id}`); }
  launcherUpdate(update: Envelope) { return this.call('PUT', '/dev/launcher-update', update); }
  codes(id: string, count: number) { return this.call('POST', `/dev/games/${id}/codes`, { count }); }
}

export const sha256Hex = (data: Buffer | string) => createHash('sha256').update(data).digest('hex');
