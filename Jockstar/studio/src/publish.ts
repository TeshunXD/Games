import { randomUUID } from 'node:crypto';
import { readFile, stat } from 'node:fs/promises';
import { basename, extname, relative, resolve } from 'node:path';
import type { Api } from './api.ts';
import { loadBuild, releasePayload, saveRecord, type ReleasePayload } from './build.ts';
import { hashPackage } from './format-write.ts';
import { ART_SIZES, checkGame, type ArtSlot, type Game } from './games.ts';
import { loadSigner, loadTrust, signEnvelope, verifyEnvelope, type SigningKey, type TrustStore } from './sign.ts';

export const CHANNEL_PATTERN = /^[a-z0-9-]{1,20}$/;
type Log = (line: string) => void;

/** Resolves a file inside the game folder. Art and icons never come from outside it. */
export function gameFilePath(game: Game, path: string) {
  const full = resolve(game.dir, path);
  if (relative(game.dir, full).startsWith('..')) throw new Error(`${path} is outside the game folder`);
  return full;
}

/** Uploads the store page: art, screenshots, icons and text. Returns the achievements with server URLs for the signed release. */
export async function syncGame(api: Api, game: Game, log: Log = () => {}) {
  const g = game.data, problems = checkGame(g);
  if (problems.length) throw new Error(problems.join('. '));
  const cache = new Map<string, Promise<string>>();
  const upload = (path: string): Promise<string> => {
    if (!path) return Promise.resolve('');
    let job = cache.get(path);
    if (!job) cache.set(path, job = readFile(gameFilePath(game, path)).then(async data => (await api.uploadAsset(`${g.id}-${basename(path, extname(path))}${extname(path)}`, data)).url));
    return job;
  };
  const slots = Object.keys(ART_SIZES) as ArtSlot[];
  // The game has to exist before it can own files, and stays "coming soon" until a build is live.
  const [art, screenshots, achievements] = await Promise.all([
    Promise.all(slots.map(s => upload(g.art[s]))),
    Promise.all(g.screenshots.map(upload)),
    Promise.all(g.achievements.map(async a => ({ ...a, icon: await upload(a.icon), iconLocked: await upload(a.iconLocked) }))),
  ]);
  const { project, runtime, allowedExtensions, ...store } = g;
  void project; void runtime; void allowedExtensions;
  await api.putGame(g.id, { ...store, art: Object.fromEntries(slots.map((s, i) => [s, art[i]])), screenshots, achievements });
  log(`Store page saved, ${cache.size} images uploaded`);
  return achievements;
}

export interface PublishOptions { channel?: string; publishAt?: string; packageUrl?: string; signer?: SigningKey; trust?: TrustStore; log?: Log }

export async function publishBuild(api: Api, game: Game, buildId: string, opts: PublishOptions = {}) {
  const log = opts.log ?? (() => {}), channel = opts.channel ?? 'stable';
  if (!CHANNEL_PATTERN.test(channel)) throw new Error('Channel names use a-z, 0-9 and - (20 at most)');
  if (opts.publishAt && Number.isNaN(Date.parse(opts.publishAt))) throw new Error('The publish time is not a date');
  const publishAt = opts.publishAt ? new Date(opts.publishAt).toISOString() : undefined;
  const build = await loadBuild(game.data.id, buildId);
  const trust = opts.trust ?? await loadTrust(), signer = opts.signer ?? await loadSigner('release');
  const built = verifyEnvelope<ReleasePayload>(build.release, trust, 'release');
  const pkg = await hashPackage(build.packageFile);
  if (pkg.sha256 !== built.package.sha256) throw new Error('The package changed after it was built. Build it again.');
  const achievements = await syncGame(api, game, log);
  const known = await api.builds(game.data.id).then(r => (r?.items ?? []) as { buildId: string }[], () => []);
  if (!known.some(b => b.buildId === buildId)) {
    // Signed again so the release names its channel and the uploaded icons.
    const release = signEnvelope(releasePayload(build.record, pkg, built.runtime, achievements, channel), signer);
    if (!opts.packageUrl) {
      log(`Uploading ${(pkg.size / 1e6).toFixed(1)} MB`);
      await api.uploadPackage(game.data.id, buildId, build.packageFile, pkg.sha256);
    }
    await api.registerBuild(game.data.id, { release, contentKey: build.record.contentKey, ...(opts.packageUrl ? { packageUrl: opts.packageUrl } : {}) });
  }
  await api.setChannel(game.data.id, channel, buildId, publishAt);
  build.record.published.push({ channel, server: api.base, at: new Date().toISOString(), publishAt: publishAt ?? null });
  await saveRecord(build.record);
  log(publishAt ? `${build.record.version} goes live on ${channel} at ${publishAt}` : `${build.record.version} is live on ${channel}`);
}

export interface NewsInput { id?: string; gameId: string | null; kind: 'news' | 'patch'; title: string; summary: string; body: string; art: string; publishedAt: string; [k: string]: unknown }
export async function publishNews(api: Api, item: NewsInput) {
  if (!item.title.trim()) throw new Error('The news post needs a title');
  if (Number.isNaN(Date.parse(item.publishedAt))) throw new Error('The publish time is not a date');
  const id = item.id ?? randomUUID();
  const { id: _, ...rest } = item;
  await api.putNews(id, { ...rest, publishedAt: new Date(item.publishedAt).toISOString() });
  return id;
}

export async function signLauncherUpdate(file: string, info: { version: string; channel: string; notes: string; url: string }, signer?: SigningKey) {
  const { size } = await stat(file);
  const { sha256 } = await hashPackage(file);
  return signEnvelope({ type: 'launcher-update', version: info.version, channel: info.channel, releasedAt: new Date().toISOString(), notes: info.notes, url: info.url, fileName: 'JockstarSetup.exe', size, sha256 }, signer ?? await loadSigner('launcher-update'));
}
