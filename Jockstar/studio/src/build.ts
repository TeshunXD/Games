import { randomUUID } from 'node:crypto';
import { existsSync } from 'node:fs';
import { mkdir, readdir, readFile, rename, rm, writeFile } from 'node:fs/promises';
import { createRequire } from 'node:module';
import { homedir } from 'node:os';
import { join, resolve } from 'node:path';
import { writeJgame, hashPackage, type InputFile, type PackageInfo } from './format-write.ts';
import { JgameReader } from './format-read.ts';
import { checkGame, type Achievement, type Game } from './games.ts';
import { VERSION_PATTERN } from './paths.ts';
import { inspectSb3, type Project, type Report } from './sb3.ts';
import { loadSigner, loadTrust, signEnvelope, verifyEnvelope, type Envelope, type SigningKey, type TrustStore } from './sign.ts';
import { readZip, ZIP_LIMITS } from './zip.ts';

const require = createRequire(import.meta.url);
const SDK_FILE = new URL('../../sdk/jockstar-extension.js', import.meta.url);

export interface Runtime {
  stageWidth: number; stageHeight: number; framerate: number; interpolation: boolean; turbo: boolean; highQualityPen: boolean;
  resizeMode: 'preserve-ratio' | 'integer' | 'stretch'; fullscreenDefault: boolean; startMode: 'auto' | 'flag'; mouseLock: boolean; gamepad: boolean;
  allowNetwork: false; permissions: string[];
}
export interface ReleasePayload {
  type: 'release'; gameId: string; buildId: string; version: string; channel: string; releasedAt: string; notes: string;
  package: PackageInfo & { fileName: string }; runtime: Runtime; achievements: Achievement[]; [k: string]: unknown;
}
/** build.json next to the package. It holds the content key, so it stays outside the repository and is never uploaded as a file. */
export interface BuildRecord {
  gameId: string; buildId: string; version: string; notes: string; createdAt: string; keyId: string; contentKey: string;
  size: number; report: Report; published: { channel: string; server: string; at: string; publishAt: string | null }[];
}

export const buildsRoot = () => process.env.JOCKSTAR_BUILDS || join(homedir(), '.jockstar', 'builds');
export const buildDir = (gameId: string, buildId: string) => join(buildsRoot(), gameId, buildId);

export function runtimeFor(game: Game, project: Project): Runtime {
  const tw = project.report.twconfig ?? {}, o = game.data.runtime;
  return {
    stageWidth: tw.width ?? 480, stageHeight: tw.height ?? 360, framerate: tw.framerate ?? 30,
    interpolation: !!tw.interpolation, turbo: !!tw.turbo, highQualityPen: !!tw.hq,
    resizeMode: o.resizeMode ?? 'preserve-ratio', fullscreenDefault: o.fullscreenDefault ?? false, startMode: o.startMode ?? 'auto',
    mouseLock: o.mouseLock ?? false, gamepad: o.gamepad ?? false, allowNetwork: false,
    permissions: project.report.usesJockstar ? ['achievements', 'saves', 'profile', 'presence'] : [],
  };
}

const scriptUrl = (code: string) => `data:text/javascript;base64,${Buffer.from(code, 'utf8').toString('base64')}`;

/** Every extension ends up as a data: URL, so the packaged game never loads code from the network. */
async function inlineExtensions(project: Project) {
  const urls: Record<string, string> = {};
  for (const e of project.report.extensions) {
    if (e.id === 'jockstar') urls[e.id] = scriptUrl(await readFile(SDK_FILE, 'utf8'));
    else if (e.url?.startsWith('data:')) urls[e.id] = e.url;
    else if (e.url) {
      const res = await fetch(e.url, { signal: AbortSignal.timeout(20000) });
      if (!res.ok) throw new Error(`Could not download extension "${e.id}" (HTTP ${res.status})`);
      urls[e.id] = scriptUrl(`(function(Scratch){${await res.text()}\n})(Scratch);`);
    }
  }
  return urls;
}

/** Runs the TurboWarp Packager (zip target) and returns the files of the playable page. */
export async function packageProject(game: Game, project: Project, runtime: Runtime): Promise<InputFile[]> {
  const Packager = require('@turbowarp/packager'), JSZip = require('@turbowarp/jszip');
  const json = structuredClone(project.json);
  const urls = await inlineExtensions(project);
  if (Object.keys(urls).length) json.extensionURLs = urls;
  // The options below carry everything _twconfig_ sets, so the comment goes too. Only the gamepad mapping comment is read at run time.
  for (const t of json.targets) {
    t.comments = Object.fromEntries(Object.entries<any>(t.comments ?? {}).filter(([, c]) => runtime.gamepad && String(c.text).includes('_gamepad_')));
    for (const b of Object.values<any>(t.blocks)) if (b && !Array.isArray(b)) delete b.comment;
  }
  json.meta = { semver: json.meta.semver };
  const sb3 = new JSZip();
  sb3.file('project.json', JSON.stringify(json));
  for (const [name, data] of project.assets) sb3.file(name, data);
  const loaded = await Packager.loadProject(await sb3.generateAsync({ type: 'nodebuffer', compression: 'STORE' }));

  const p = new Packager.Packager();
  p.project = loaded;
  const o = p.options, ro = project.report.twconfig?.runtimeOptions ?? {};
  o.target = 'zip';
  o.stageWidth = runtime.stageWidth; o.stageHeight = runtime.stageHeight; o.framerate = runtime.framerate;
  o.interpolation = runtime.interpolation; o.turbo = runtime.turbo; o.highQualityPen = runtime.highQualityPen;
  if (ro.maxClones !== undefined) o.maxClones = ro.maxClones === 'Infinity' ? Infinity : Number(ro.maxClones);
  if (ro.fencing !== undefined) o.fencing = ro.fencing;
  if (ro.miscLimits !== undefined) o.miscLimits = ro.miscLimits;
  o.resizeMode = runtime.resizeMode === 'integer' ? 'preserve-ratio' : runtime.resizeMode;
  o.autoplay = runtime.startMode === 'auto';
  o.chunks.gamepad = runtime.gamepad;
  o.chunks.pointerlock = runtime.mouseLock;
  o.cloudVariables.mode = project.report.cloudVariables.length ? 'local' : '';
  o.projectId = game.data.id;
  o.appearance.background = '#000000'; o.appearance.foreground = '#F2F4F7'; o.appearance.accent = '#FFB72B';
  o.app.windowTitle = game.data.title; o.app.packageName = game.data.id;
  o.custom.css = '.progress-bar-outer{border:0!important;height:3px!important;background:#222831}.progress-bar-inner{background:#FFB72B!important}';
  const result = await p.package();
  const zip = readZip(Buffer.from(result.data), { ...ZIP_LIMITS, ratio: Infinity });
  return [...zip].map(([path, data]) => ({ path, data }));
}

export function releasePayload(rec: Pick<BuildRecord, 'gameId' | 'buildId' | 'version' | 'notes'>, pkg: PackageInfo, runtime: Runtime, achievements: Achievement[], channel: string): ReleasePayload {
  return { type: 'release', gameId: rec.gameId, buildId: rec.buildId, version: rec.version, channel, releasedAt: new Date().toISOString(), notes: rec.notes,
    package: { fileName: `${rec.gameId}-${rec.version}.jgame`, ...pkg }, runtime, achievements };
}

export async function verifyBuild(packageFile: string, contentKey: Buffer, release: Envelope, trust: TrustStore) {
  const payload = verifyEnvelope<ReleasePayload>(release, trust, 'release');
  const pkg = await hashPackage(packageFile);
  if (pkg.sha256 !== payload.package.sha256 || pkg.size !== payload.package.size || pkg.blocks.join() !== payload.package.blocks.join()) throw new Error('The package does not match its signed release');
  const reader = new JgameReader(packageFile, contentKey);
  try {
    const h = reader.header;
    if (h.gameId !== payload.gameId || h.buildId !== payload.buildId || h.version !== payload.version) throw new Error('The package header does not match its signed release');
    return { payload, ...reader.verifyAll() };
  } finally { reader.close(); }
}

export interface BuildOptions { version: string; notes?: string; channel?: string; signer?: SigningKey; trust?: TrustStore; log?: (line: string) => void }

export async function buildGame(game: Game, opts: BuildOptions): Promise<{ record: BuildRecord; dir: string }> {
  const log = opts.log ?? (() => {});
  if (!VERSION_PATTERN.test(opts.version)) throw new Error('The version must look like 1.2.3');
  const problems = checkGame(game.data);
  if (problems.length) throw new Error(problems.join('. '));
  if (!game.data.project) throw new Error('The game has no project file yet');
  const signer = opts.signer ?? await loadSigner('release'), trust = opts.trust ?? await loadTrust();

  log('Checking the project');
  const project = inspectSb3(await readFile(resolve(game.dir, game.data.project)), game.data.allowedExtensions);
  for (const w of project.report.warnings) log(`Warning: ${w}`);
  if (!project.report.ok) throw new Error(`The project cannot be built:\n- ${project.report.errors.join('\n- ')}`);
  const known = new Set(game.data.achievements.map(a => a.id));
  const unknown = project.report.achievementIds.filter(id => !known.has(id));
  if (unknown.length) throw new Error(`The project uses achievements that game.json does not define: ${unknown.join(', ')}`);

  const buildId = randomUUID(), runtime = runtimeFor(game, project);
  log(`Packaging ${runtime.stageWidth}x${runtime.stageHeight} at ${runtime.framerate} fps`);
  const files = await packageProject(game, project, runtime);
  files.push({ path: 'jockstar/config.json', data: Buffer.from(JSON.stringify({
    gameId: game.data.id, buildId, version: opts.version, title: game.data.title, runtime,
    achievements: game.data.achievements.map(({ id, name, maxProgress }) => ({ id, name, maxProgress })),
  })) });

  const dir = buildDir(game.data.id, buildId), staging = `${dir}.partial`;
  await mkdir(staging, { recursive: true, mode: 0o700 });
  try {
    log(`Encrypting ${files.length} files`);
    const file = join(staging, 'package.jgame'), keyId = buildId;
    const { contentKey, ...pkg } = await writeJgame(file, files, { gameId: game.data.id, buildId, version: opts.version, keyId });
    const record: BuildRecord = { gameId: game.data.id, buildId, version: opts.version, notes: opts.notes ?? '', createdAt: new Date().toISOString(), keyId, contentKey: contentKey.toString('base64'), size: pkg.size, report: project.report, published: [] };
    const release = signEnvelope(releasePayload(record, pkg, runtime, game.data.achievements, opts.channel ?? 'stable'), signer);
    log('Verifying');
    await verifyBuild(file, contentKey, release, trust);
    await writeFile(join(staging, 'release.json'), JSON.stringify(release, null, 2));
    await writeFile(join(staging, 'build.json'), JSON.stringify(record, null, 2), { mode: 0o600 });
    await rename(staging, dir);
    log(`Built ${game.data.title} ${opts.version}: ${(pkg.size / 1e6).toFixed(1)} MB, ${files.length} files`);
    return { record, dir };
  } catch (e) {
    await rm(staging, { recursive: true, force: true });
    throw e;
  }
}

export async function loadBuild(gameId: string, buildId: string): Promise<{ record: BuildRecord; release: Envelope; dir: string; packageFile: string }> {
  const dir = buildDir(gameId, buildId);
  const [record, release] = await Promise.all(['build.json', 'release.json'].map(async f => JSON.parse(await readFile(join(dir, f), 'utf8'))));
  return { record, release, dir, packageFile: join(dir, 'package.jgame') };
}

export async function saveRecord(record: BuildRecord) {
  await writeFile(join(buildDir(record.gameId, record.buildId), 'build.json'), JSON.stringify(record, null, 2), { mode: 0o600 });
}

/** Newest first. */
export async function listBuilds(gameId: string): Promise<BuildRecord[]> {
  const root = join(buildsRoot(), gameId);
  if (!existsSync(root)) return [];
  const out: BuildRecord[] = [];
  for (const d of await readdir(root)) {
    const f = join(root, d, 'build.json');
    if (existsSync(f)) out.push(JSON.parse(await readFile(f, 'utf8')));
  }
  return out.sort((a, b) => b.createdAt.localeCompare(a.createdAt));
}
