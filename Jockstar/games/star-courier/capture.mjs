// Plays the built game with a small bot and saves three real screenshots to art/. Run: node capture.mjs
import { execSync } from 'node:child_process';
import { readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';

const { chromium } = (() => { try { return createRequire(import.meta.url)('playwright'); } catch { return createRequire(`${execSync('npm root -g').toString().trim()}/`)('playwright'); } })();
const scaffolding = createRequire(new URL('../../studio/package.json', import.meta.url)).resolve('@turbowarp/packager/dist/scaffolding/scaffolding-min.js');
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 960, height: 540 }, deviceScaleFactor: 2 });
await page.setContent('<body style="margin:0;background:#000"><div id="p" style="width:960px;height:540px"></div>');
await page.addScriptTag({ path: scaffolding });
await page.evaluate(async b64 => {
  const s = new window.Scaffolding.Scaffolding();
  s.width = 960; s.height = 540; s.setup(); s.appendTo(document.getElementById('p'));
  s.setExtensionSecurityManager({ getSandboxMode: () => 'unsandboxed', canLoadExtensionFromProject: () => true });
  await s.loadProject(Uint8Array.from(atob(b64), c => c.charCodeAt(0)).buffer);
  s.start();
  const { vm } = s, rt = vm.runtime, held = {}, draw = rt.renderer.draw.bind(rt.renderer);
  rt.renderer.setUseHighQualityRender(true);
  const find = (t, n) => Object.values(t.variables).find(v => v.name === n && v.type === '');
  const G = n => find(rt.getTargetForStage(), n).value, C = n => rt.targets.filter(t => t.sprite.name === n && !t.isOriginal), at = (t, n) => find(t, n)?.value;
  const key = (k, down) => { if (!!held[k] !== down) vm.postIOData('keyboard', { key: k, isDown: held[k] = down }); };
  // steers to parcels and gates, away from rocks, and boosts when something is right ahead
  const think = () => {
    if (G('state') !== 1) { key(' ', G('t') % 20 < 8); return; }
    const sx = G('shipX'), sy = G('shipY');
    let want = 0, best = 1e9, push = 0, block = false;
    if (G('gateOn') === 1 && G('cargo') > 0 && G('gateX') > sx) want = G('gateY');
    else for (const p of C('Pickup')) { const d = at(p, 'px') - sx + Math.abs(at(p, 'py') - sy) * 1.2; if (at(p, 'px') > sx - 20 && at(p, 'px') < 480 && d < best && (G('cargo') < 6 || at(p, 'kind') > 2)) { best = d; want = at(p, 'py'); } }
    for (const r of [...C('Rock'), ...C('Bolt'), ...C('Drone')]) { const dx = at(r, 'px') - sx, dy = sy - at(r, 'py'), rad = (at(r, 'r') || .6) * 44 + 48; if (dx > -40 && dx < 200 && Math.abs(dy) < rad) { push += (dy >= 0 ? 1 : -1) * (1 - dx / 320) * 260; block ||= dx < 95 && Math.abs(dy) < rad - 30; } }
    want += push;
    if (want > 200) want -= 200; if (want < -215) want += 200;
    key('ArrowUp', want > sy + 12); key('ArrowDown', want < sy - 12); key('ArrowRight', sx < -200); key('ArrowLeft', sx > -120); key(' ', block && G('t') % 4 < 2);
  };
  window.playUntil = (test, max) => {
    const done = new Function('G', 'C', `return ${test}`);
    rt.renderer.draw = () => {};
    for (let i = 0; i < max; i++) { think(); rt._step(); if (done(G, C)) return true; }
    return false;
  };
  window.paint = () => { rt.renderer.draw = draw; rt.renderer.dirty = true; draw(); };
}, readFileSync(new URL('./star-courier.sb3', import.meta.url)).toString('base64'));

const SHOTS = [
  "G('state')==1&&G('inv')==0&&G('sector')==1&&G('delivered')>0&&G('cargo')>=3&&G('gateOn')==1&&G('gateX')<150&&G('gateX')>60&&C('Rock').length>2",
  "G('state')==1&&G('inv')==0&&G('sector')>1&&G('sector')<4&&G('banner')==0&&G('boost')>10&&G('boost')<20&&C('Fx').length>8&&C('Drone').length>0",
  "G('state')==1&&G('inv')==0&&G('sector')==4&&G('banner')==0&&G('cargo')>2&&C('Drone').length>0&&C('Bolt').length>0&&C('Rock').length>3",
];
for (const [i, test] of SHOTS.entries()) {
  if (!await page.evaluate(([t, n]) => window.playUntil(t, n), [test, 400000])) throw new Error(`Screenshot ${i + 1} never came up`);
  await page.evaluate(() => { window.paint(); window.paint(); });
  writeFileSync(new URL(`art/screenshot-${i + 1}.png`, import.meta.url), await page.screenshot());
}
await browser.close();
