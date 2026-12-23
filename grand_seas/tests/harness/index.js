// Grand Seas harness: open a build in the TurboWarp VM and jump straight to any point in the game.
//
//   const GS = require('./harness');
//   const g = await GS.open();                      // headless (fast). GS.open({ render: true }) for screenshots
//   await g.jump('chief');                          // named scenario (see harness/scenarios.js)
//   await g.jump({ state: { level: 9, gold: 3000, owned: ['saber'] }, at: 'mara' });  // or an ad-hoc one
//   await g.hold('d', 1.5); await g.press('j'); await g.seconds(2);
//   console.log(await g.status()); await g.shot('out.png'); await g.close();
//
// Every core method (step, seconds, until, get, set, item, setItem, sprites, spriteSet, press, hold, keyDown, keyUp,
// mouse, answer, broadcast, status, errors, ready, ...) is available on g as an async function.
const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');
const { SCENARIOS, saveCode, resolveTarget } = require('./scenarios');

const ROOT = path.resolve(__dirname, '..', '..');
const CORE_FILE = path.join(__dirname, 'core.js');

function latestBuild() {
    const dir = path.join(ROOT, 'builds');
    const files = fs.readdirSync(dir).filter(f => f.endsWith('.sb3')).map(f => path.join(dir, f));
    if (!files.length) throw new Error('no .sb3 in builds/');
    return files.sort((a, b) => fs.statSync(b).mtimeMs - fs.statSync(a).mtimeMs)[0];
}

let worldCache = null;
function world() {
    if (!worldCache) worldCache = JSON.parse(execFileSync('python3', [path.join(ROOT, 'tools', 'world_json.py')], { encoding: 'utf8' }));
    return worldCache;
}

// ---------------- backends ----------------
async function nodeBackend(buf) {
    const VM = require('scratch-vm');
    const log = require('scratch-vm/src/util/log');   // headless needs no art: drop the per-asset "no storage" warnings
    const warn = log.warn; log.warn = (...a) => { if (!a.some(x => String(x).includes('No storage module'))) warn(...a); };
    const vm = new VM();
    await vm.loadProject(buf);
    const core = require(CORE_FILE)(vm);
    return { call: async (m, args) => core[m](...args), close: async () => {}, vm, core };
}

// stage size from the project's TurboWarp config comment (falls back to Scratch's 480x360)
async function stageSize(buf) {
    const JSZip = require('@turbowarp/jszip');
    const json = await (await JSZip.loadAsync(buf)).file('project.json').async('string');
    const m = json.match(/\\"width\\":(\d+),\\"height\\":(\d+)/) || json.match(/"width":(\d+),"height":(\d+)/);
    return m ? [Number(m[1]), Number(m[2])] : [480, 360];
}

async function browserBackend(buf) {
    const { chromium } = require('playwright');
    const [W, H] = await stageSize(buf);
    const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'] });
    const page = await browser.newPage({ viewport: { width: W, height: H } });
    page.on('pageerror', e => console.error('[page]', e.message));
    await page.setContent('<!doctype html><html><body style="margin:0;background:#000"><div id="project" style="width:' + W + 'px;height:' + H + 'px"></div></body></html>');
    await page.addScriptTag({ path: require.resolve('@turbowarp/packager/dist/scaffolding/scaffolding-min.js') });
    await page.addScriptTag({ path: CORE_FILE });
    await page.evaluate(async ([b64, W, H]) => {
        const s = new Scaffolding.Scaffolding();
        s.width = W; s.height = H; s.resizeMode = 'stretch';
        s.setup(); s.appendTo(document.getElementById('project'));
        const bin = Uint8Array.from(atob(b64), c => c.charCodeAt(0));
        await s.loadProject(bin.buffer);
        window.scaffolding = s; window.vm = s.vm; window.gs = GSCore(s.vm);
    }, [buf.toString('base64'), W, H]);
    return {
        call: (m, args) => page.evaluate(([m, args]) => window.gs[m](...args), [m, args]),
        close: () => browser.close(),
        page,
        shot: async file => { await page.evaluate(() => window.vm.renderer.draw()); return page.screenshot({ path: file, clip: { x: 0, y: 0, width: W, height: H } }); },
    };
}

// ---------------- game session ----------------
const CORE_METHODS = ['step', 'seconds', 'until', 'get', 'set', 'item', 'setItem', 'vars', 'allVars', 'sprites', 'spriteSet',
    'cloneCount', 'clickSprite', 'keyDown', 'keyUp', 'press', 'hold', 'mouse', 'answer', 'broadcast', 'status', 'errors',
    'ready', 'frame', 'time', 'reset', 'size'];

async function open(opts = {}) {
    const sb3 = path.resolve(opts.sb3 || latestBuild());
    const buf = fs.readFileSync(sb3);
    const be = opts.render ? await browserBackend(buf) : await nodeBackend(buf);
    const g = { sb3, render: !!opts.render, backend: be, world, scenarios: SCENARIOS };
    for (const m of CORE_METHODS) {
        g[m] = (...args) => {
            // functions can't cross into the page: send pure predicates as source
            if (m === 'until' && typeof args[0] === 'function' && opts.render) args[0] = '(' + args[0].toString() + ')(g)';
            return be.call(m, args);
        };
    }

    // fresh load + green flag -> main menu (virtual time, so this costs a fraction of a second)
    g.boot = async () => {
        await be.call('reset', []);
        if (!(await g.until("get('GameState')==='menu' && get('Busy')==0", 15))) throw new Error('menu never became ready');
    };

    // put the player at a target (see scenarios.resolveTarget). Handles walking into / out of Kade's house.
    g.teleport = async at => {
        const w = world(); const t = resolveTarget(w, at);
        if (t.indoor) {
            if (Number(await g.get('InDoor')) !== 1) {
                await g.set('IReq', w.idx.DOOR_I);                       // the game's own "knock on the door" interaction
                await g.until("get('InDoor')==1", 3);
            }
        } else if (Number(await g.get('InDoor')) === 1) {
            await g.set('InDoor', 0);
        }
        await g.set('PX', t.x); await g.set('PY', t.y);
        await g.step(2);
        return t;
    };

    // jump to a scenario: name, or { state, at, set, newGame }. extra = { at, set, state } merged on top.
    g.jump = async (scn, extra = {}) => {
        const base = typeof scn === 'string' ? SCENARIOS[scn] : scn;
        if (!base) throw new Error('unknown scenario "' + scn + '". Known: ' + Object.keys(SCENARIOS).join(', '));
        const s = Object.assign({}, base, extra, { state: Object.assign({}, base.state || {}, extra.state || {}), set: Object.assign({}, base.set || {}, extra.set || {}) });
        await g.boot();
        let code = null;
        // a fresh New Game unless the caller asked for any state beyond name/look (then a save code carries it)
        if (s.newGame && Object.keys(s.state).every(k => k === 'name' || k === 'look')) {
            if (s.state.name) await g.set('PlayerName', s.state.name);
            if (s.state.look) await g.set('Look', s.state.look);
            await g.broadcast('New Game');
        } else {
            code = saveCode(world(), s.state);
            await g.answer(code);                 // answers the "Paste your save code" prompt
            await g.set('MenuSel', 3);
            await g.broadcast('Menu Confirm');    // same path as choosing LOAD GAME in the menu
        }
        if (!(await g.until('ready()', 20))) throw new Error('game never became ready (LoadOK=' + (await g.get('LoadOK')) + ')');
        if (code && Number(await g.get('LoadOK')) !== 1) throw new Error('save code rejected: ' + code);
        if (s.at) await g.teleport(s.at);
        for (const [k, v] of Object.entries(s.set)) await g.set(k, v);
        await g.seconds(s.settle === undefined ? 0.5 : s.settle);
        return { code, status: await g.status() };
    };

    g.code = state => saveCode(world(), typeof state === 'string' ? SCENARIOS[state].state : state);
    g.shot = async file => {
        if (!be.shot) throw new Error('screenshots need GS.open({ render: true }) / --render');
        fs.mkdirSync(path.dirname(path.resolve(file)), { recursive: true });
        await be.shot(file); return file;
    };
    g.close = () => be.close();
    return g;
}

module.exports = { open, SCENARIOS, saveCode: (state) => saveCode(world(), state), world, latestBuild };
