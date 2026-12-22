// Opens a Cold Block build in the TurboWarp player (Chromium) with the repo's frame-stepped harness core (tests/harness/core.js).
//   const g = await require('./session').open({ scale: 2 });   g.press / mouse / step / get / set / shot / errors ...
// Screenshots are taken at scale x 960x540. Needs `npm install` in ../../tests first.
const fs = require('fs');
const path = require('path');
const ROOT = path.resolve(__dirname, '..');
const SHARED = path.resolve(ROOT, '..', 'tests');
const need = m => require(require.resolve(m, { paths: [SHARED, ...module.paths, ...(process.env.NODE_PATH || '').split(':').filter(Boolean)] }));
const build = () => path.join(ROOT, 'builds', 'Cold_Block.sb3');
const W = 960, H = 540;

async function open({ sb3 = build(), scale = 2 } = {}) {
    const { chromium } = need('playwright');
    const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
    const page = await browser.newPage({ viewport: { width: W * scale, height: H * scale } });
    const pageErrors = [];
    page.on('pageerror', e => pageErrors.push(e.message));
    page.on('console', m => { if (m.type() === 'error') pageErrors.push(m.text()); });
    await page.setContent('<!doctype html><html><body style="margin:0;background:#000"><div id="project" style="width:' + W * scale + 'px;height:' + H * scale + 'px"></div></body></html>');
    await page.addScriptTag({ path: require.resolve('@turbowarp/packager/dist/scaffolding/scaffolding-min.js', { paths: [SHARED] }) });
    await page.addScriptTag({ path: path.join(SHARED, 'harness', 'core.js') });
    const loadMs = await page.evaluate(async ([b64, W, H]) => {
        const s = new Scaffolding.Scaffolding(); s.width = W; s.height = H; s.resizeMode = 'stretch';
        s.setup(); s.appendTo(document.getElementById('project'));
        const t = performance.now();
        await s.loadProject(Uint8Array.from(atob(b64), c => c.charCodeAt(0)).buffer);
        window.vm = s.vm; window.gs = GSCore(s.vm); return Math.round(performance.now() - t);
    }, [fs.readFileSync(sb3).toString('base64'), W, H]);
    const g = { page, loadMs, pageErrors, call: (m, ...a) => page.evaluate(([m, a]) => window.gs[m](...a), [m, a]) };
    for (const m of ['step', 'seconds', 'until', 'get', 'set', 'item', 'setItem', 'sprites', 'cloneCount', 'keyDown', 'keyUp', 'press', 'reset', 'errors', 'broadcast']) g[m] = (...a) => g.call(m, ...a);
    g.ready = () => g.until("get('Busy')==0", 6);
    g.boot = async () => { await g.reset(); await g.step(3); if (!(await g.ready())) throw new Error('menu never became ready'); await g.step(12); };
    g.tap = async key => { await g.press(key, 2, 2); await g.ready(); await g.step(8); };
    // pointer in screen pixels (0,0 top left), the way the art is laid out
    g.move = async (x, y) => { await g.call('mouse', x - W / 2, H / 2 - y, false); await g.step(2); };
    g.click = async (x, y) => { await g.move(x, y); await g.call('mouse', x - W / 2, H / 2 - y, true); await g.step(2); await g.call('mouse', x - W / 2, H / 2 - y, false); await g.step(2); await g.ready(); await g.step(8); };
    g.shot = async file => { fs.mkdirSync(path.dirname(path.resolve(file)), { recursive: true }); await page.evaluate(() => window.vm.renderer.draw()); await page.screenshot({ path: file }); return file; };
    // pause the intro and choose a row of the pause screen (1 Resume, 2 Controls, 3 Settings, 4 Quit to menu)
    g.pause = async (row = 0) => { await g.press('\t', 2, 3); for (let i = 1; i < row; i++) await g.press('ArrowDown', 2, 2); if (row) await g.press('Enter', 2, 3); };
    // a slow machine: every frame takes `ms` longer, so timed waits run out sooner than frame-counted fades
    g.slow = ms => page.evaluate(ms => { if (!window.lag) { const now = Date.now; window.lag = { sum: 0 }; Date.now = () => now() + window.lag.sum; } window.lag.ms = ms; }, ms);
    g.slowStep = n => page.evaluate(n => { for (let i = 0; i < n; i++) { window.lag.sum += window.lag.ms; window.gs.step(1); } }, n);
    g.close = () => browser.close();
    return g;
}
module.exports = { open, need, ROOT, SHARED, build };
