import { existsSync } from 'node:fs';
import { mkdir, readdir, readFile, rename, writeFile } from 'node:fs/promises';
import { basename, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { ACHIEVEMENT_ID_PATTERN, ID_PATTERN } from './paths.ts';

export const ART_SIZES = { icon: [256, 256], portrait: [600, 900], landscape: [920, 430], hero: [1920, 620], logo: null } as const;
export type ArtSlot = keyof typeof ART_SIZES;
export interface Achievement { id: string; name: string; description: string; icon: string; iconLocked: string; hidden: boolean; maxProgress: number }
export interface RuntimeOverrides { resizeMode?: 'preserve-ratio' | 'integer' | 'stretch'; fullscreenDefault?: boolean; startMode?: 'auto' | 'flag'; mouseLock?: boolean; gamepad?: boolean }
export interface GameFile {
  id: string; slug: string; title: string; tagline: string; description: string;
  status: 'comingSoon' | 'released' | 'beta'; releaseDate: string | null; free: boolean;
  genres: string[]; input: ('keyboard' | 'mouse' | 'gamepad')[];
  requirements: { os: string; cpu: string; memory: string; storage: string };
  cloudSaves: boolean; project: string; art: Record<ArtSlot, string>; screenshots: string[];
  allowedExtensions: string[]; runtime: RuntimeOverrides; achievements: Achievement[];
}
export interface Game { dir: string; data: GameFile }

export const GAMES_ROOT = process.env.JOCKSTAR_GAMES || fileURLToPath(new URL('../../games/', import.meta.url));

export const blankGame = (id: string, title: string): GameFile => ({
  id, slug: id, title, tagline: '', description: '', status: 'comingSoon', releaseDate: null, free: true, genres: [], input: ['keyboard'],
  requirements: { os: 'Windows 10 64-bit (2004) or newer', cpu: 'Dual-core 2 GHz', memory: '4 GB RAM', storage: '200 MB' },
  cloudSaves: false, project: '', art: { icon: '', portrait: '', landscape: '', hero: '', logo: '' }, screenshots: [], allowedExtensions: [], runtime: {}, achievements: [],
});

export function checkGame(g: GameFile): string[] {
  const out: string[] = [];
  const need = (ok: boolean, m: string) => { if (!ok) out.push(m); };
  need(ID_PATTERN.test(g.id ?? ''), 'The game ID needs 3 to 40 characters: a-z, 0-9 and -');
  need(ID_PATTERN.test(g.slug ?? ''), 'The slug needs 3 to 40 characters: a-z, 0-9 and -');
  need(typeof g.title === 'string' && g.title.trim().length > 0 && g.title.length <= 80, 'The title needs 1 to 80 characters');
  need(['comingSoon', 'released', 'beta'].includes(g.status), 'Unknown status');
  need(!g.releaseDate || !Number.isNaN(Date.parse(g.releaseDate)), 'The release date is not a date');
  need(Array.isArray(g.genres) && Array.isArray(g.input) && Array.isArray(g.screenshots) && Array.isArray(g.achievements), 'Lists are missing');
  const ids = new Set<string>();
  for (const a of g.achievements ?? []) {
    need(ACHIEVEMENT_ID_PATTERN.test(a.id ?? ''), `Achievement ID "${a.id}" must use a-z, 0-9, _ and - (48 at most)`);
    need(!ids.has(a.id), `Achievement ID "${a.id}" is used twice`);
    ids.add(a.id);
    need(!!a.name?.trim(), `Achievement "${a.id}" has no name`);
    need(Number.isInteger(a.maxProgress) && a.maxProgress >= 1 && a.maxProgress <= 1e9, `Achievement "${a.id}" needs a goal of 1 or more`);
  }
  return out;
}

export async function loadGame(dirOrSlug: string): Promise<Game> {
  const direct = resolve(dirOrSlug);
  const dir = existsSync(join(direct, 'game.json')) ? direct : join(GAMES_ROOT, basename(dirOrSlug));
  const file = join(dir, 'game.json');
  if (!existsSync(file)) throw new Error(`No game.json in ${direct}`);
  const raw = JSON.parse(await readFile(file, 'utf8'));
  const blank = blankGame(raw.id, raw.title);
  return { dir, data: { ...blank, ...raw, art: { ...blank.art, ...raw.art }, requirements: { ...blank.requirements, ...raw.requirements } } };
}

export async function saveGame(game: Game): Promise<void> {
  const problems = checkGame(game.data);
  if (problems.length) throw new Error(problems.join('. '));
  await mkdir(game.dir, { recursive: true });
  const file = join(game.dir, 'game.json');
  await writeFile(`${file}.tmp`, JSON.stringify(game.data, null, 2) + '\n');
  await rename(`${file}.tmp`, file);
}

export async function listGames(root = GAMES_ROOT): Promise<Game[]> {
  if (!existsSync(root)) return [];
  const names = (await readdir(root, { withFileTypes: true })).filter(d => d.isDirectory() && existsSync(join(root, d.name, 'game.json'))).map(d => d.name).sort();
  return Promise.all(names.map(n => loadGame(join(root, n))));
}

/** Width and height of a PNG, or null for anything else. */
export function pngSize(b: Buffer): [number, number] | null {
  return b.length > 24 && b.readUInt32BE(0) === 0x89504e47 && b.toString('latin1', 12, 16) === 'IHDR' ? [b.readUInt32BE(16), b.readUInt32BE(20)] : null;
}
