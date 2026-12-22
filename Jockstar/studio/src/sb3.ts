import { createHash } from 'node:crypto';
import { readZip, ZIP_LIMITS, type ZipLimits } from './zip.ts';

export interface Extension { id: string; url: string | null; status: 'ok' | 'review' | 'unsupported'; note: string }
export interface TwConfig { framerate?: number; interpolation?: boolean; turbo?: boolean; hq?: boolean; width?: number; height?: number; runtimeOptions?: { maxClones?: number | string; miscLimits?: boolean; fencing?: boolean } }
export interface Report {
  ok: boolean; errors: string[]; warnings: string[];
  sprites: number; blocks: number; costumes: number; sounds: number; comments: number; bytes: number;
  extensions: Extension[]; twconfig: TwConfig | null; cloudVariables: string[]; usesJockstar: boolean; achievementIds: string[];
  stage: { width: number; height: number; framerate: number };
}
export interface Project { json: any; assets: Map<string, Buffer>; report: Report }

const BUILT_IN: Record<string, [Extension['status'], string]> = {
  pen: ['ok', 'Built in'], music: ['ok', 'Built in, samples are packed with the game'], tw: ['ok', 'TurboWarp blocks, built in'],
  makeymakey: ['ok', 'Built in'], argument: ['ok', 'Built in'], procedures: ['ok', 'Built in'],
  videoSensing: ['unsupported', 'Needs a camera, which the player does not allow'],
  text2speech: ['unsupported', 'Needs a Scratch web service, and games run without network access'],
  translate: ['unsupported', 'Needs a Scratch web service, and games run without network access'],
  faceSensing: ['unsupported', 'Needs a camera and a web download'],
  microbit: ['unsupported', 'Needs Scratch Link hardware'], wedo2: ['unsupported', 'Needs Scratch Link hardware'], ev3: ['unsupported', 'Needs Scratch Link hardware'],
  boost: ['unsupported', 'Needs Scratch Link hardware'], gdxfor: ['unsupported', 'Needs Scratch Link hardware'],
  steamworks: ['unsupported', 'Steam only'],
};

export function readTwConfig(stage: any): TwConfig | null {
  for (const c of Object.values<any>(stage?.comments ?? {})) {
    if (typeof c?.text !== 'string' || !c.text.includes('_twconfig_')) continue;
    const line = c.text.split('\n').find((l: string) => l.includes('_twconfig_')) ?? '';
    try {
      // TurboWarp writes Infinity as a string placeholder in some versions, and as a bare word in others
      return JSON.parse(line.slice(line.indexOf('{'), line.lastIndexOf('}') + 1).replace(/:\s*Infinity/g, ':"Infinity"'));
    } catch { return null; }
  }
  return null;
}

/** Reads an sb3 and checks its structure. Throws only when the file cannot be read as a project at all. */
export function inspectSb3(data: Buffer, allowedExtensions: string[] = [], limits: ZipLimits = ZIP_LIMITS): Project {
  const files = readZip(data, limits);
  const errors: string[] = [], warnings: string[] = [];
  const raw = files.get('project.json');
  if (!raw) throw new Error('This is not an sb3 project: project.json is missing');
  let json: any;
  try { json = JSON.parse(raw.toString('utf8')); } catch { throw new Error('project.json is not valid JSON'); }
  if (!Array.isArray(json?.targets) || !json?.meta?.semver) throw new Error('This is not a Scratch 3 project');
  if (!String(json.meta.semver).startsWith('3.')) errors.push(`Unsupported project version ${json.meta.semver}`);
  const stages = json.targets.filter((t: any) => t?.isStage === true);
  if (stages.length !== 1 || json.targets[0] !== stages[0]) throw new Error('The project needs exactly one Stage as its first target');

  const assets = new Map<string, Buffer>();
  let blocks = 0, costumes = 0, sounds = 0, comments = 0;
  const achievementIds = new Set<string>(), opcodes = new Set<string>(), names = new Set<string>();
  for (const t of json.targets) {
    const name = typeof t.name === 'string' ? t.name : '?';
    if (names.has(name)) errors.push(`Two sprites are called "${name}"`);
    names.add(name);
    if (typeof t.blocks !== 'object' || !t.blocks || !Array.isArray(t.costumes) || !Array.isArray(t.sounds)) { errors.push(`"${name}" is missing blocks, costumes or sounds`); continue; }
    if (!t.costumes.length) errors.push(`"${name}" has no costume`);
    comments += Object.keys(t.comments ?? {}).length;
    costumes += t.costumes.length;
    sounds += t.sounds.length;
    for (const a of [...t.costumes, ...t.sounds]) {
      const file = a.md5ext ?? `${a.assetId}.${a.dataFormat}`;
      if (!/^[0-9a-f]{32}\.[a-z0-9]{1,5}$/.test(file)) { errors.push(`"${name}" has a bad asset name: ${file}`); continue; }
      const content = files.get(file);
      if (!content) { errors.push(`"${name}" is missing the file for "${a.name}" (${file})`); continue; }
      if (!assets.has(file) && createHash('md5').update(content).digest('hex') !== file.slice(0, 32)) warnings.push(`${file} ("${a.name}") does not match its MD5 name`);
      assets.set(file, content);
    }
    for (const b of Object.values<any>(t.blocks)) {
      blocks++;
      if (Array.isArray(b) || typeof b?.opcode !== 'string') continue;
      opcodes.add(b.opcode);
      if (/^jockstar_(unlock|progress|unlocked)$/.test(b.opcode)) {
        const v = b.inputs?.ID?.[1];
        if (Array.isArray(v) && v[0] === 10) achievementIds.add(String(v[1]));
      }
    }
  }
  const extra = files.size - 1 - assets.size;
  if (extra > 0) warnings.push(`${extra} unused file${extra > 1 ? 's' : ''} in the archive will be left out`);

  const listed: string[] = Array.isArray(json.extensions) ? json.extensions.map(String) : [];
  const extensions = listed.map((id): Extension => {
    const url = typeof json.extensionURLs?.[id] === 'string' ? json.extensionURLs[id] : null;
    if (id === 'jockstar') return { id, url: null, status: 'ok', note: 'Jockstar SDK, replaced with the version in this Studio' };
    const known = Object.hasOwn(BUILT_IN, id) ? BUILT_IN[id] : undefined;
    if (known && !url) return { id, url, status: known[0], note: known[1] };
    if (!url) return { id, url, status: 'unsupported', note: 'Unknown extension without a source' };
    const source = url.startsWith('data:') ? 'Custom code inside the project' : `Downloaded from ${url.slice(0, 100)} at build time`;
    if (!/^(data:|https:\/\/)/.test(url)) return { id, url, status: 'unsupported', note: 'Extensions must come from the project or from https' };
    return allowedExtensions.includes(id) ? { id, url, status: 'ok', note: `${source}, allowed in game.json` } : { id, url, status: 'review', note: `${source}. Read its code, then add "${id}" to allowedExtensions` };
  });
  for (const e of extensions) {
    if (e.status === 'unsupported') errors.push(`Extension "${e.id}": ${e.note}`);
    if (e.status === 'review') errors.push(`Extension "${e.id}" is not approved. ${e.note}`);
  }
  if (opcodes.has('sensing_askandwait')) warnings.push('Uses "ask and wait". It works, with the default Scratch text box');
  const cloudVariables = Object.values<any>(stages[0].variables ?? {}).filter(v => v?.[2]).map(v => String(v[0]));
  if (cloudVariables.length) warnings.push(`Cloud variables stay on the player's computer: ${cloudVariables.join(', ')}`);
  const tw = readTwConfig(stages[0]);
  return {
    json, assets,
    report: {
      ok: errors.length === 0, errors, warnings, sprites: json.targets.length - 1, blocks, costumes, sounds, comments, bytes: data.length,
      extensions, twconfig: tw, cloudVariables, usesJockstar: listed.includes('jockstar'), achievementIds: [...achievementIds].sort(),
      stage: { width: tw?.width ?? 480, height: tw?.height ?? 360, framerate: tw?.framerate ?? 30 },
    },
  };
}
