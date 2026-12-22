// Renders the key art, icons and logo to art/. Run: node render-art.mjs [name ...]   Needs Playwright (global or local).
import { execSync } from 'node:child_process';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import * as art from './src/art.mjs';

const load = () => { try { return createRequire(import.meta.url)('playwright'); } catch { return createRequire(`${execSync('npm root -g').toString().trim()}/`)('playwright'); } };
const here = new URL('./', import.meta.url), out = new URL('art/', here), glsl = readFileSync(new URL('src/keyart.glsl', here), 'utf8');
mkdirSync(new URL('achievements/', out), { recursive: true });
const only = process.argv.slice(2), quality = Number(process.env.SCALE ?? 1);

const logo = art.logoMarkup('k');
const logoSvg = (w, extra = '') => `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${logo.w} ${logo.h}" width="${w}" style="overflow:visible;${extra}"><defs>${logo.defs}</defs>${logo.body}</svg>`;
// view: shift x, shift y, zoom. planet: x, y, radius, light. rock: offsets.
const SCENES = {
  hero: { w: 1920, h: 620, view: [1.28, -.02, 1.12, -.26], planet: [2.45, -.28, 1.05, 1], rock: [-.6, .4, 0, 0], gate: [-11.4, 1.2], logo: null, dark: 'linear-gradient(90deg,rgba(4,6,16,.62),rgba(4,6,16,0) 45%)' },
  landscape: { w: 920, h: 430, view: [.56, -.2, 1.04, -.3], planet: [1.5, -.5, .95, 1], rock: [.9, 1.2, .2, .6], gate: [-12.4, .6], logo: { w: 330, css: 'left:30px;top:26px' } },
  portrait: { w: 600, h: 900, view: [.05, .1, .6, -.86], planet: [.34, .62, .44, 1], rock: [.6, .6, -.6, .4], gate: [-9.2, 1.6], logo: { w: 500, css: 'left:50px;bottom:48px' }, dark: 'linear-gradient(0deg,rgba(4,6,16,.94),rgba(4,6,16,.5) 22%,rgba(4,6,16,0) 38%)' },
  icon: { w: 256, h: 256, view: [-.02, -.04, 1.2, -.62], planet: [.5, .52, .8, 1], rock: [30, 30, 30, 30], gate: [-60, 0], logo: null },
};

const { chromium } = load();
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
async function scene(name, s) {
  const page = await browser.newPage({ viewport: { width: s.w, height: s.h } }), up = s.w < 1000 ? 2 : 1.5, W = Math.round(s.w * up * quality), H = Math.round(s.h * up * quality);
  await page.setContent(`<body style="margin:0;background:#000;overflow:hidden"><canvas id="c" width="${W}" height="${H}" style="position:absolute;inset:0;width:${s.w}px;height:${s.h}px"></canvas>
<div style="position:absolute;inset:0;background:${s.dark ?? 'none'}"></div><div style="position:absolute;inset:0;background:radial-gradient(ellipse at center,rgba(2,3,12,0) 52%,rgba(2,3,12,.62) 100%)"></div>${s.logo ? `<div style="position:absolute;${s.logo.css};filter:drop-shadow(0 6px 18px rgba(2,3,12,.8))">${logoSvg(s.logo.w)}</div>` : ''}</body>`);
  await page.evaluate(async ({ glsl, s, W, H }) => {
    const gl = Object.assign(document.createElement('canvas'), { width: W, height: H }).getContext('webgl2', { preserveDrawingBuffer: true }), prog = gl.createProgram();
    for (const [type, src] of [[gl.VERTEX_SHADER, '#version 300 es\nvoid main(){vec2 p=vec2(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.);gl_Position=vec4(p,0.,1.);}'], [gl.FRAGMENT_SHADER, glsl.replace('color = vec4(col, 1.);', 'col *= 1.12; col = clamp((col * (2.51 * col + .03)) / (col * (2.43 * col + .59) + .14), 0., 1.); color = vec4(pow(col, vec3(1. / 2.2)), 1.);')]]) {
      const sh = gl.createShader(type); gl.shaderSource(sh, src); gl.compileShader(sh);
      if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(sh));
      gl.attachShader(prog, sh);
    }
    gl.linkProgram(prog); gl.useProgram(prog); gl.viewport(0, 0, W, H); gl.enable(gl.SCISSOR_TEST);
    const u = (n, v) => gl[`uniform${v.length}f`](gl.getUniformLocation(prog, n), ...v);
    u('res', [W, H]); u('view', s.view); u('planet', s.planet); u('rockSeed', s.rock); u('gateAt', s.gate);
    for (let y = 0; y < H; y += 128) for (let x = 0; x < W; x += 256) { gl.scissor(x, y, 256, 128); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.finish(); await new Promise(r => setTimeout(r)); }
    const c = document.getElementById('c').getContext('2d');
    c.drawImage(gl.canvas, 0, 0);
    // bloom: only the bright parts, blurred and added
    const b = Object.assign(document.createElement('canvas'), { width: W, height: H }), bc = b.getContext('2d');
    bc.filter = 'brightness(.56) contrast(5)'; bc.drawImage(gl.canvas, 0, 0);
    c.globalCompositeOperation = 'lighter';
    for (const [r, a] of [[.008, .35], [.03, .3], [.08, .22]]) { c.filter = `blur(${r * H}px)`; c.globalAlpha = a; c.drawImage(b, 0, 0); }
  }, { glsl, s, W, H });
  const mask = name === 'icon' ? { omitBackground: true } : {};
  writeFileSync(new URL(`${name}.png`, out), await page.screenshot(mask));
  await page.close();
}
async function still(file, w, h, html) {
  const page = await browser.newPage({ viewport: { width: w, height: h } });
  await page.setContent(`<body style="margin:0;background:transparent;overflow:hidden">${html}</body>`);
  writeFileSync(new URL(file, out), await page.screenshot({ omitBackground: true }));
  await page.close();
}
const wants = n => !only.length || only.includes(n);
await Promise.all(Object.entries(SCENES).filter(([n]) => wants(n)).map(([n, s]) => scene(n, s)));
if (wants('logo')) await still('logo.png', 960, 400, `<div style="padding:12px 20px">${logoSvg(920)}</div>`);
if (wants('achievements')) {
  const { ICONS, iconSvg } = await import('./src/icons.mjs');
  await Promise.all(Object.keys(ICONS).flatMap(id => [still(`achievements/${id}.png`, 128, 128, iconSvg(id, false)), still(`achievements/${id}_locked.png`, 128, 128, iconSvg(id, true))]));
}
await browser.close();
