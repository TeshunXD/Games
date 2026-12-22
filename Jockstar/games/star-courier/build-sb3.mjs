// Writes star-courier.sb3 from src/. Run: node build-sb3.mjs
import { readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import * as art from './src/art.mjs';
import { asset, compile } from './src/lang.mjs';
import { LAYERS, SOURCES } from './src/game.mjs';
import { sounds } from './src/sound.mjs';

const JSZip = createRequire(new URL('../../studio/package.json', import.meta.url))('@turbowarp/jszip');
const sdk = readFileSync(new URL('../../sdk/jockstar-extension.js', import.meta.url));
const zip = new JSZip(), when = new Date(Date.UTC(2026, 0, 1));
const add = a => { zip.file(a.file, a.data, { date: when }); return a.entry; };
const blank = { name: 'blank', svg: '<svg xmlns="http://www.w3.org/2000/svg" width="2" height="2"/>', cx: 1, cy: 1 };
const COSTUMES = {
  Stage: art.skies(), Stars: art.starLayers(), Planet: art.planets(), GateBack: art.gateBack(), GateFront: art.gateFront(), Pickup: [...art.crates(), ...art.pickups()], Cargo: art.crates(),
  Flame: art.flames(), Ship: art.ship(), Rock: art.rocks(), Drone: art.drones(), Bolt: art.bolts(), Aura: art.aura(), Fx: art.effects(), Text: art.glyphs(), UI: art.ui(), Flash: art.flash(),
};
const costumes = name => (COSTUMES[name] ?? [blank]).map(c => add(asset(c.name, c.svg, 'svg', { bitmapResolution: 1, rotationCenterX: c.cx, rotationCenterY: c.cy })));

const shared = { globals: new Set(), lists: new Set() };
const targets = ['Stage', ...LAYERS].map((name, i) => {
  const { blocks, variables } = compile(name, SOURCES[name], shared);
  const base = { isStage: i === 0, name, variables, lists: {}, broadcasts: {}, blocks, comments: {}, currentCostume: 0, costumes: costumes(name), sounds: [], volume: 100, layerOrder: i };
  return i === 0 ? { ...base, tempo: 60, videoTransparency: 50, videoState: 'off', textToSpeechLanguage: null } : { ...base, visible: false, x: 0, y: 0, size: 100, direction: 90, draggable: false, rotationStyle: 'all around' };
});
const [stage] = targets;
stage.variables = Object.fromEntries([...shared.globals].map(v => [`g:${v}`, [v, 0]]));
stage.lists = Object.fromEntries([...shared.lists].map(l => [`l:${l}`, [l, []]]));
stage.sounds = sounds().map(s => add(asset(s.name, s.wav, 'wav', { rate: s.rate, sampleCount: s.sampleCount })));
const config = { framerate: 60, runtimeOptions: { maxClones: 400, miscLimits: true, fencing: false }, interpolation: false, turbo: false, hq: false, width: 960, height: 540 };
stage.comments.config = { blockId: null, x: 0, y: 0, width: 350, height: 170, minimized: false, text: `Configuration for https://turbowarp.org/\nYou can move, resize, and minimize this comment, but don't edit it by hand. This comment can be deleted to remove the stored settings.\n${JSON.stringify(config)} // _twconfig_` };
const project = { targets, monitors: [], extensions: ['jockstar'], extensionURLs: { jockstar: `data:text/javascript;base64,${sdk.toString('base64')}` }, meta: { semver: '3.0.0', vm: '0.2.0', agent: '' } };
zip.file('project.json', JSON.stringify(project), { date: when });
const out = await zip.generateAsync({ type: 'nodebuffer', compression: 'DEFLATE', compressionOptions: { level: 9 } });
writeFileSync(new URL('./star-courier.sb3', import.meta.url), out);
console.log(`star-courier.sb3: ${targets.length - 1} sprites, ${targets.reduce((n, t) => n + Object.keys(t.blocks).length, 0)} blocks, ${(out.length / 1024).toFixed(0)} KB`);
