// Opens a Cold Block build in the TurboWarp player (Chromium) with the repo's frame-stepped harness core (grand_seas/tests/harness/core.js).
//   const g = await require('./session').open({ scale: 2 });   g.press / mouse / step / get / set / shot / errors ...
// Screenshots are taken at scale x 960x540. Needs `npm install` in ../../grand_seas/tests first.
const fs = require('fs');
const path = require('path');
const ROOT = path.resolve(__dirname, '..');
const SHARED = path.resolve(ROOT, '..', 'grand_seas', 'tests');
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
    // a driver with keys: through the points, no faster than `top`; stop = come to rest at the last one. watch: names to log on the way. Returns [seconds, log]
    g.drive = (points, { top = 9, stop = true, watch = [], limit = 60, until = '' } = {}) => page.evaluate(([points, top, stop, watch, limit, until]) => {
        const s = window.gs, v = n => +s.get(n), down = {}, key = (k, on) => { if (!!down[k] !== !!on) { down[k] = on; on ? s.keyDown(k) : s.keyUp(k); } }, log = []; let f = 0, i = 0;
        for (; f < limit * 30 && i < points.length; f++) {
            const [x, y] = points[i], dx = x - v('CarX'), dy = y - v('CarY'), d = Math.hypot(dx, dy), last = i === points.length - 1, sp = v('Speed'); let a = Math.atan2(dx, dy) * 57.3 - v('CarH'); a = ((a + 540) % 360 + 360) % 360 - 180;
            if (d < (last ? stop ? 1.6 : 4 : 6) || last && Math.abs(a) > 100 && d < 6) { i++; continue; }
            const want = last && stop ? Math.min(top, Math.max(1.6, (d - 1) * 1.1)) : Math.min(top, Math.abs(a) > 25 ? 5.5 : top);
            key('d', a > 3); key('a', a < -3); key('w', sp < want); key('s', sp > want + 1.2); s.step(1); if (watch.length) log.push(watch.map(n => s.get(n)));
            if (s.get('IS') !== 'v' || until && s.get(until)) break;
        }
        for (const k of 'wasd') key(k, false);
        if (stop && s.get('IS') === 'v') { s.keyDown(' '); for (let q = 0; q < 45 && v('Speed') > .4; q++, f++) s.step(1); s.keyUp(' '); }
        return [f / 30, log];
    }, [points, top, stop, watch, limit, until]);
    // a slow machine: every frame takes `ms` longer, so timed waits run out sooner than frame-counted fades
    g.slow = ms => page.evaluate(ms => { if (!window.lag) { const now = Date.now; window.lag = { sum: 0 }; Date.now = () => now() + window.lag.sum; } window.lag.ms = ms; }, ms);
    g.slowStep = n => page.evaluate(n => { for (let i = 0; i < n; i++) { window.lag.sum += window.lag.ms; window.gs.step(1); } }, n);
    // ---- the drive home: start anywhere.  await g.street('drive')  boots, begins a new game and jumps
    g.begin = async () => { await g.set('Sel', 1); await g.press('Enter', 2, 2); if (!(await g.until("get('Hint')=='keys_title'", 9))) throw new Error('title never ready'); await g.step(3); };
    g.car = async (x, y, h, speed = 0) => { const r = h * Math.PI / 180; for (const [n, v] of [['CarX', x], ['CarY', y], ['CarH', h], ['CVX', speed * Math.sin(r)], ['CVY', speed * Math.cos(r)], ['CarW', 0], ['Steer', 0], ['CamX', x], ['CamY', y], ['Zm', .8]]) await g.set(n, v); };
    g.enter = async () => { await g.press('e', 2, 2); if (!(await g.until("get('IS')=='v'", 4))) throw new Error('did not get in: ' + await g.get('IS')); };
    g.street = async (where, fresh = true) => {
        if (fresh) await g.boot();
        await g.begin(); await g.press('Enter', 2, 45); await g.press('Escape', 2, 6);                                    // past the title and the talk
        if (where === 'stairs') { for (const [n, v] of [['Fixed', 1], ['LitG', 0], ['Awake', 9]]) await g.set(n, v); await g.setItem('PGh', 2, 100); await g.set('Way', 9); await g.set('IS', 'b'); await g.set('IT', 11.2); await g.step(4); await g.setItem('PX', 1, 7); await g.setItem('PY', 1, 1.3); await g.step(2); return; }
        await g.setItem('PX', 1, 1.9); await g.setItem('PY', 1, 1.17); await g.set('IT', 0); await g.set('IS', 's'); await g.step(2); if (!(await g.until("get('IS')=='w'", 8))) throw new Error('never reached the street'); await g.step(30);
        if (where === 'street') return;
        await g.setItem('PX', 1, 24); await g.setItem('PY', 1, 15.4); await g.step(2); await g.enter();
        if (where === 'drive') return;
        if (where === 'noise') { await g.car(145, 16.25, 90, 8); return; }
        if (where === 'alley') { await g.car(152, 16.25, 90); await g.step(3); await g.car(163.7, 55, 0, 1.5); if (!(await g.until("get('IS')=='c'", 6))) throw new Error('no alley scene'); return; }
        await g.set('Step', 6); await g.set('RdI', 0); await g.set('Heard', 1); await g.step(1);
        if (where === 'ride') { await g.car(163.75, 60, 0, 6); return; }
        await g.set('RdI', 99); await g.car(43.4, 111.6, 270, 1);
        if (!(await g.until("get('IS')=='c'", 6))) throw new Error('no arrival'); if (where === 'arrive') return;
        await g.press('Escape', 2, 2); await g.until("get('IS')=='w'", 5); await g.step(30); if (where === 'yard') return;
        await g.setItem('PX', 1, 42.5); await g.setItem('PY', 1, 121); await g.setItem('PX', 3, 42.6); await g.setItem('PY', 3, 118.6); await g.keyDown('ArrowUp'); await g.until("get('IS')=='c'", 4); await g.keyUp('ArrowUp'); if (where === 'porch') return;
        await g.press('Escape', 2, 2); await g.until("get('IS')=='q'", 5); await g.step(40); if (where === 'paper') return;
        await g.press('e', 2, 2); if (where === 'after') return;
        throw new Error('no such place: ' + where);
    };
    g.close = () => browser.close();
    return g;
}
module.exports = { open, need, ROOT, SHARED, build };
