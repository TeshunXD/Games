// Opens the build in the TurboWarp player (Chromium) and steps it frame by frame on a virtual clock.
//   const g = await require('./session').open({ scale: 2 });  await g.boot();  await g.to(13.9);  await g.shot('x.png')
// Date.now and performance.now only move when a frame is stepped, so the opening takes as long as the machine needs to compute it.
// Borrows the player from ../../grand_seas/tests (run `npm install` there once). vendor/local-storage.js is the file extensions.turbowarp.org serves.
const fs = require('fs'), path = require('path');
const ROOT = path.resolve(__dirname, '..'), SHARED = path.resolve(ROOT, '..', 'grand_seas', 'tests');
const find = m => require.resolve(m, { paths: [SHARED, ...module.paths, ...(process.env.NODE_PATH || '').split(':').filter(Boolean)] });
const need = m => require(find(m));
const BUILD = path.join(ROOT, 'builds', 'Aethermon.sb3'), STORAGE = path.join(__dirname, 'vendor', 'local-storage.js');
const W = 960, H = 540, HOME = 'http://aethermon.test/';
const FLAGS = ['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'];

// runs in the page before anything else
function clock() {
    const real = performance.now.bind(performance), start = Date.now(), v = window.V = { on: false, t: 0, real, sounds: [], busy: 0 };
    const now = () => v.on ? v.t + Math.max(0, v.busy ? real() - v.busy - 1500 : 0) : real();      // a frame that hangs still sees time pass
    performance.now = now; Date.now = () => Math.round(start + now());
    const play = AudioBufferSourceNode.prototype.start;
    AudioBufferSourceNode.prototype.start = function (...a) { v.sounds.push({ at: v.t / 1000, seconds: this.buffer ? this.buffer.duration : 0, audio: this.context.currentTime }); return play.apply(this, a); };
}
// runs in the page once the project is loaded
function control(vm) {
    const rt = vm.runtime, v = window.V; v.on = true; v.t = v.real(); v.frame = 1000 / 60; v.cost = [];
    const errors = []; rt.on('RUNTIME_ERROR', e => errors.push(String(e))); rt.on('COMPILE_ERROR', (t, e) => errors.push('compile: ' + e));
    const num = x => typeof x === 'string' && x.trim() !== '' && !isNaN(x) ? Number(x) : x, game = rt.targets.find(t => t.sprite.name === 'Game');
    const find = n => { for (const t of [game, rt.getTargetForStage()]) for (const x of Object.values(t.variables)) if (x.name === n) return x; throw new Error('no variable ' + n); };
    const g = window.G = {
        errors: () => errors, get: n => { const x = find(n).value; return Array.isArray(x) ? x.map(num) : num(x); }, raw: n => find(n).value, set: (n, x) => { find(n).value = x; },
        step(n = 1) { for (let i = 0; i < n; i++) { v.t += v.frame; v.busy = v.real(); rt._step(); v.cost.push(v.real() - v.busy); v.busy = 0; } },
        async steps(n) { while (n > 0) { g.step(Math.min(n, 30)); n -= 30; await new Promise(r => setTimeout(r)); } },
        async until(e, s) { const f = new Function('get', 'return ' + e); for (let i = 0; i < s * 1000 / v.frame; i++) { if (f(g.get)) return true; g.step(1); if (i % 30 === 0) await new Promise(r => setTimeout(r)); } return !!f(g.get); },
        flag() { v.sounds.length = 0; vm.greenFlag(); }, key: (key, isDown) => vm.postIOData('keyboard', { key, isDown }),
        mouse: (x, y, isDown) => vm.postIOData('mouse', { x, y, canvasWidth: 960, canvasHeight: 540, isDown }),
        shown() { const l = ['DC', 'DX', 'DY', 'DS', 'DG', 'DB', 'DR'].map(n => find(n).value), c = game.getCostumes(); return Array.from({ length: g.get('DN') }, (_, i) => ({ pic: l[0][i] == 0 ? 'bar' : c[l[0][i] - 1].name, x: +l[1][i], y: +l[2][i], size: +l[3][i], ghost: +l[4][i], bright: +l[5][i], turn: +l[6][i] })); },
        clones: () => rt._cloneCounter, threads: () => rt.threads.length,
    };
}

// fast: nothing is drawn, for tests that only look at what the game does
async function open({ sb3 = process.env.SB3 || BUILD, scale = 1, store = null, fast = false, init = null } = {}) {
    const browser = await need('playwright').chromium.launch({ args: FLAGS }), context = await browser.newContext({ viewport: { width: W * scale, height: H * scale } }), page = await context.newPage(), pageErrors = [];
    page.on('pageerror', e => pageErrors.push(e.message)); page.on('console', m => { if (m.type() === 'error') pageErrors.push(m.text()); });
    await page.addInitScript(clock); if (init) await page.addInitScript(init);
    if (!process.env.HTML) await page.route('**/*', r => r.request().url() === HOME ? r.fulfill({ contentType: 'text/html', body: '<!doctype html><link rel="icon" href="data:,"><body style="margin:0;background:#000"><div id="p" style="width:' + W * scale + 'px;height:' + H * scale + 'px"></div>' })
        : r.request().url().endsWith('/local-storage.js') ? r.fulfill({ contentType: 'text/javascript', path: STORAGE }) : r.abort());
    const g = { page, pageErrors };
    g.load = async () => {
        if (process.env.HTML) {       // the packaged page itself, stepped by the same clock
            await page.goto('file://' + path.resolve(process.env.HTML)); await page.waitForFunction(() => window.vm && !document.getElementById('launch').hidden, null, { timeout: 120000 }); await page.evaluate(() => { document.getElementById('launch').click(); vm.runtime.frameLoop.stop(); });
            if (fast) await page.evaluate(() => { for (const f of ['draw', 'penStamp', 'penLine', 'penPoint', 'penClear']) vm.renderer[f] = () => { }; }); return page.evaluate('(' + control + ')(vm)');
        }
        await page.goto(HOME); await page.addScriptTag({ path: find('@turbowarp/packager/dist/scaffolding/scaffolding-min.js') });
        await page.evaluate(async ([b64, W, H]) => {
            const s = new Scaffolding.Scaffolding(); s.width = W; s.height = H; s.resizeMode = 'stretch'; s.setup(); s.setExtensionSecurityManager({ getSandboxMode: () => 'unsandboxed', canLoadExtensionFromProject: () => true });
            s.appendTo(document.getElementById('p')); await s.loadProject(Uint8Array.from(atob(b64), c => c.charCodeAt(0)).buffer); window.vm = s.vm;
        }, [fs.readFileSync(sb3).toString('base64'), W, H]);
        if (fast) await page.evaluate(() => { for (const f of ['draw', 'penStamp', 'penLine', 'penPoint', 'penClear']) vm.renderer[f] = () => { }; });
        await page.evaluate('(' + control + ')(vm)');
    };
    const call = m => (...a) => page.evaluate(([m, a]) => window.G[m](...a), [m, a]);
    for (const m of ['get', 'raw', 'set', 'step', 'steps', 'until', 'flag', 'shown', 'errors', 'clones', 'threads']) g[m] = call(m);
    g.boot = async () => { await g.flag(); await g.step(1); };
    g.to = async t => { if (!(await g.until('get("T") >= ' + t, 60))) throw new Error('never reached ' + t); };
    g.down = k => call('key')(k, true); g.up = k => call('key')(k, false);
    g.press = async (k, after = 30) => { await g.down(k); await g.step(2); await g.up(k); await g.step(2); await g.steps(after); };          // after: long enough for a change of screen
    g.type = async s => { for (const c of s) { if (/[A-Z]/.test(c)) await g.down('Shift'); await g.press(c, 0); if (/[A-Z]/.test(c)) await g.up('Shift'); } };
    g.move = async (x, y) => { await call('mouse')(x, y, false); await g.step(2); };
    g.click = async (x, y, after = 30) => { await g.move(x, y); await call('mouse')(x, y, true); await g.step(2); await call('mouse')(x, y, false); await g.step(2); await g.steps(after); };
    g.pics = async () => (await g.shown()).map(s => s.pic);
    // the words made of single letters, line by line, as a reader sees them
    g.words = async () => { const rows = {}; for (const s of await g.shown()) if (s.pic.startsWith('g_')) { const k = Math.round(s.y); (rows[k] = rows[k] || []).push(s); } return Object.keys(rows).map(Number).sort((a, b) => b - a).map(k => rows[k].sort((a, b) => a.x - b.x).map(s => s.pic[2]).join('')); };
    g.scr = () => g.get('Scr'); g.fps = n => page.evaluate(n => { V.frame = 1000 / n; }, n);
    g.sounds = () => page.evaluate(() => V.sounds.slice()); g.storage = () => page.evaluate(() => localStorage.getItem('extensions.turbowarp.org/local-storage:aethermon'));
    g.store = data => page.evaluate(d => localStorage.setItem('extensions.turbowarp.org/local-storage:aethermon', typeof d === 'string' ? d : JSON.stringify({ time: 0, data: d })), data);
    g.menu = async () => { await g.boot(); await g.to(1.3); await g.press('Escape', 10); await g.press('Enter', 60); return g.scr(); };
    g.shot = async file => { fs.mkdirSync(path.dirname(path.resolve(file)), { recursive: true }); await page.evaluate(() => vm.renderer.draw()); await page.screenshot({ path: file }); };
    g.close = () => browser.close();
    await page.goto(process.env.HTML ? 'file://' + path.resolve(process.env.HTML) : HOME).catch(() => {}); if (store) await g.store(store);
    await g.load(); return g;
}
// saves the way the game writes them: AE1 as the menu knew it, AE2 with the adventure in it
function sealed(parts) {
    const chars = "abcdefghijklmnopqrstuvwxyz0123456789 -_.'", s = [...parts, ''].join('|'); let sum = 7, bars = 0;
    for (const c of s) { if (c === '|') bars++; if (bars < parts.length) sum = (sum * 31 + chars.indexOf(c.toLowerCase()) + 2) % 999983; }
    return s + sum;
}
const save = (name, secs = 0, y = 2026, m = 1, d = 11, badges = 0, dex = 0) => sealed(['AE1', name, secs, y, m, d, badges, dex]);
const save2 = (name, o = {}) => { const v = { secs: 60, y: 2026, m: 3, d: 2, badges: 0, dex: 1, step: 4, place: 4, x: 11, y_: 8.3, h: 12, mon: 1, level: 5, exp: 125, health: 20, uses: [30, 20, 20, 15], tonics: 2, balls: 0, shard: 0, money: 300, seen: 7, duel: 0, ...o };
    return sealed(['AE2', name, v.secs, v.y, v.m, v.d, v.badges, v.dex, v.step, v.place, Math.round(v.x * 100), Math.round(v.y_ * 100), v.h, v.mon, v.level, v.exp, v.health, ...v.uses, v.tonics, v.balls, v.shard, v.money, v.seen, v.duel]); };
module.exports = { open, save, save2, need, find, ROOT, BUILD, STORAGE, FLAGS, HOME };
