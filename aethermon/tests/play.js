// Plays the adventure through its own keys: finds a way round what is solid and walks it, reads on through scenes, fights the duel.
//   const p = await require('./play').open({ ... });  await p.begin('Rin');  await p.until(2);  await p.go('dig')
const session = require('./session');
const DOORS = { bedroom: { kitchen: ['stairs', 'ArrowDown'] }, kitchen: { bedroom: ['stairs', 'ArrowUp'], valley: ['door', 'ArrowDown'] }, valley: { kitchen: ['home_door', 'ArrowUp'], lab: ['lab_door', 'ArrowUp'] }, lab: { valley: ['door', 'ArrowDown'] } };
const PLACES = ['', 'valley', 'bedroom', 'kitchen', 'lab'], WORLD = JSON.parse(require('fs').readFileSync(session.ROOT + '/gen/world/index.json')), SPOTS = Object.fromEntries(Object.entries(WORLD).map(([k, e]) => [k, e.spots]));

// runs in the page: walk to a point by holding the arrow keys. Returns what stopped it: '' when it arrived
function walker() {
    const g = window.G, L = n => g.raw(n), arrows = ['ArrowLeft', 'ArrowRight', 'ArrowDown', 'ArrowUp'];
    G.release = () => { for (const a of arrows) g.key(a, false); g.key('Shift', false); };
    G.path = (x0, y0, x1, y1, r = .36) => {
        const p = g.get('Place') - 1, rows = L('Solid').slice(L('PlS')[p], L('PlS')[p] + L('PlH')[p] * 4), W = rows[0].length, H = rows.length, blocked = new Uint8Array(W * H), people = L('AP').map((a, i) => i && a == p + 1 ? [+L('AX')[i], +L('AY')[i]] : null).filter(Boolean);
        for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) if (rows[j][i] === '1') { const R = Math.ceil(r * 4 + .5); for (let b = -R; b <= R; b++) for (let a = -R; a <= R; a++) { const I = i + a, J = j + b; if (I < 0 || J < 0 || I >= W || J >= H) continue; const dx = Math.max(Math.abs(a) - .5, 0) / 4, dy = Math.max(Math.abs(b) - .5, 0) / 4; if (dx * dx + dy * dy < r * r) blocked[J * W + I] = 1; } }
        for (const [px, py] of people) for (let j = Math.floor((py - .8) * 4); j <= (py + .8) * 4; j++) for (let i = Math.floor((px - .8) * 4); i <= (px + .8) * 4; i++) if (i >= 0 && j >= 0 && i < W && j < H && Math.hypot((i + .5) / 4 - px, (j + .5) / 4 - py) < .72) blocked[j * W + i] = 1;
        const from = new Int32Array(W * H).fill(-1), c = v => Math.floor(v * 4), near = (x, y, reached) => { let best = null, d = 9; for (let j = c(y) - 4; j <= c(y) + 4; j++) for (let i = c(x) - 4; i <= c(x) + 4; i++) if (i >= 0 && j >= 0 && i < W && j < H && !blocked[j * W + i] && (!reached || from[j * W + i] > -1)) { const e = Math.hypot((i + .5) / 4 - x, (j + .5) / 4 - y); if (e < d) { d = e; best = j * W + i; } } return best; };
        const a = near(x0, y0); if (a == null) return null;
        const cost = new Float32Array(W * H).fill(1e9); let open = [[0, a]]; cost[a] = 0; from[a] = a;
        const buckets = []; const push = (f, n) => { const k = Math.floor(f * 2); (buckets[k] = buckets[k] || []).push(n); }; push(0, a); let k = 0;
        while (k < buckets.length) { const q = buckets[k]; if (!q || !q.length) { k++; continue; } const n = q.pop(); const i = n % W, j = (n / W) | 0;
            for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]]) { const I = i + dx, J = j + dy, m = J * W + I; if (I < 0 || J < 0 || I >= W || J >= H || blocked[m] || (dx && dy && (blocked[j * W + I] || blocked[J * W + i]))) continue; const v = cost[n] + Math.hypot(dx, dy); if (v < cost[m] - 1e-4) { cost[m] = v; from[m] = n; push(v, m); } } }
        const b = near(x1, y1, true); if (b == null) return null; const out = []; for (let n = b; n !== a; n = from[n]) out.push([(n % W + .5) / 4, ((n / W | 0) + .5) / 4]); return out.reverse();
    };
    G.walk = async (x, y, run, seconds, near) => {
        let still = 0, t = 0, path = null, at = 0, tries = 0; const X = () => +L('AX')[0], Y = () => +L('AY')[0], place = g.get('Place'), end = Math.floor(seconds * 1000 / V.frame);
        while (t < end) {
            if (g.get('Md') !== 'f') { G.release(); return 'mode ' + g.get('Md'); } if (g.get('Place') !== place) { G.release(); return 'place'; }
            if (Math.hypot(X() - x, Y() - y) < near) { G.release(); g.step(3); return ''; }
            if (!path || still > 25) { if (++tries > 40) { G.release(); return 'stuck at ' + X().toFixed(2) + ' ' + Y().toFixed(2); } path = G.path(X(), Y(), x, y); at = 0; still = 0; if (!path) { G.release(); return 'no way from ' + X().toFixed(2) + ' ' + Y().toFixed(2); } }
            while (at < path.length - 1 && Math.hypot(path[at][0] - X(), path[at][1] - Y()) < .22) at++;
            let [a, b] = path[at] || [x, y]; if (at === path.length - 1 && Math.hypot(a - X(), b - Y()) < .2) { a = x; b = y; }
            const dx = a - X(), dy = b - Y(), e = .05; g.key('ArrowLeft', dx < -e); g.key('ArrowRight', dx > e); g.key('ArrowDown', dy < -e); g.key('ArrowUp', dy > e); g.key('Shift', !!run && Math.hypot(X() - x, Y() - y) > .8);
            const x0 = X(), y0 = Y(); g.step(1); t++; still = Math.hypot(X() - x0, Y() - y0) < .004 ? still + 1 : 0; if (t % 40 === 0) await new Promise(r => setTimeout(r));
        }
        G.release(); return 'too long, at ' + X().toFixed(2) + ' ' + Y().toFixed(2);
    };
    // reads on until the condition holds; how = frames between two presses
    G.read = async (cond, seconds, every = 12) => { const f = new Function('get', 'return ' + cond); for (let i = 0; i < seconds * 1000 / V.frame; i++) { if (f(g.get)) { g.key('Enter', false); g.step(2); return true; } if (every) g.key('Enter', i % every < 3); g.step(1); if (i % 40 === 0) await new Promise(r => setTimeout(r)); } g.key('Enter', false); return !!f(g.get); };
}
async function open(options) {
    const g = await session.open(options), load = g.load, p = Object.create(g); let stop = () => { };
    const ev = (f, ...a) => g.page.evaluate(([f, a]) => window.G[f](...a), [f, a]);
    p.prepare = async () => g.page.evaluate('(' + walker + ')()'); await p.prepare(); p.load = async () => { await load(); await p.prepare(); };
    p.place = async () => PLACES[await g.get('Place')]; p.at = async () => [(await g.get('AX'))[0], (await g.get('AY'))[0]]; p.spot = (n, k) => Array.isArray(n) ? n : SPOTS[k][n];
    p.read = (cond, seconds = 60, every) => ev('read', cond, seconds, every);
    p.walk = async (to, { run = true, seconds = 60, near = .3 } = {}) => { const [x, y] = p.spot(to, await p.place()); return ev('walk', x, y, run, seconds, near); };
    p.must = async (what, got) => { if (got !== '' && got !== true) throw new Error(what + ': ' + got + ' | ' + JSON.stringify(await p.state())); };
    p.state = async () => { const o = {}; for (const n of ['Scr', 'Md', 'Bp', 'Step', 'Place', 'Pc', 'Stay', 'Mon', 'Level', 'Dark']) o[n] = await g.get(n); o.at = await p.at(); return o; };
    // through a door into the next place
    p.door = async (to, o) => { const here = await p.place(), [spot, key] = DOORS[here][to]; let r = await p.walk(spot, { near: .25, ...o }); if (r && r !== 'mode d') return r; if (!r) await g.down(key); const ok = await p.read(`get("Place") == ${PLACES.indexOf(to)} && get("Dark") == 0 || get("Md") == "s"`, 4, 0); await g.up(key); return ok ? '' : 'the door did not open'; };
    p.go = async to => { const way = { 'bedroom>valley': ['kitchen', 'valley'], 'bedroom>lab': ['kitchen', 'valley', 'lab'], 'kitchen>lab': ['valley', 'lab'], 'lab>kitchen': ['valley', 'kitchen'], 'lab>bedroom': ['valley', 'kitchen', 'bedroom'], 'valley>bedroom': ['kitchen', 'bedroom'] }[await p.place() + '>' + to] || (await p.place() === to ? [] : [to]); for (const w of way) await p.must('door to ' + w, await p.door(w)); };
    p.begin = async name => { await g.press('Enter', 0); await p.read('get("Md") == "n" && get("Dark") == 0', 60); await g.steps(4); if (name) { await g.type(name); await g.press('Enter', 20); await p.read('get("Md") == "f"', 30); } };
    // the duel: `best` picks the strongest move, `worst` the move that does no harm
    p.duel = async (how = 'best', seconds = 400) => { const end = Date.now() + 120000; while (await g.get('Md') === 'b') { if (Date.now() > end) throw new Error('the duel does not end ' + JSON.stringify(await p.state()));
        if (!await p.read('get("Md") != "b" || get("Bp") == "menu"', seconds, 6)) throw new Error('the duel hangs ' + JSON.stringify(await p.state())); if (await g.get('Md') !== 'b') break;
        await g.press('ArrowUp', 0); await g.press('Enter', 1); if (await g.get('Bp') !== 'moves') continue; const mon = await g.get('Mon'), uses = await g.get('Uses'), P = (await g.get('MvP')).slice((mon - 1) * 4, mon * 4), Q = P.map((v, i) => uses[i] ? v + 1 : -1), pick = how === 'worst' ? Q.indexOf(Math.min(...Q.filter(v => v > 0))) : Q.indexOf(Math.max(...Q));
        if (pick % 2) await g.press('ArrowRight', 0); if (pick > 1) await g.press('ArrowDown', 0); if (await g.get('Sel') !== pick + 1) throw new Error('move ' + pick + ' not chosen'); await g.press('Enter', 0); } };
    // from wherever the story is to its end; `each` is called as every step begins
    p.free = async (s = 120) => { if (!await p.read('get("Md") == "f" && get("Dark") == 0 && get("Blk") == 0', s)) throw new Error('the scene does not end ' + JSON.stringify(await p.state())); };
    p.story = async ({ mon = 1, how = 'best', each = async () => { }, until = 7, tour = ['ruins', 'camp', 'cart'] } = {}) => {
        let last = -1; for (let tries = 0; tries < 60; tries++) {
            const s = await g.get('Step'); if (s !== last) { if (s < last) throw new Error('from step ' + last + ' back to ' + s); last = s; await each(s); if (s >= until) return; tries = 0; }
            const md = await g.get('Md');
            if (md === 's' || md === 'd') await p.read(`!["s", "d"].includes(get("Md")) || get("Step") != ${s}`, 120);
            else if (md === 'n') { await g.type('Rin'); await g.press('Enter', 20); await g.press('Enter', 5); }
            else if (md === 'c') { if (await g.get('Ask') === 0) { await g.steps(10); while (await g.get('Sel') < mon) await g.press('ArrowRight', 1); } await g.press('Enter', 40); }
            else if (md === 'b') await p.duel(how);
            else if (md === 'e') { await g.press('ArrowRight', 1); await g.press('Enter', 5); }
            else if (await g.get('Dark') > 0 || await g.get('Blk') > 0) await g.steps(20);
            else if (s === 1) await p.go('valley');
            else if (s === 2) { await p.go('valley'); if (await g.get('Md') === 'f') await p.walk([111, 69.4]); }
            else if (s === 3) await p.go('lab');
            else if (s === 4) { await p.go('lab'); if (await g.get('Md') === 'f') await p.walk([11, 5.6]); }
            else if (s === 6) { await p.go('valley'); await p.must('to the bridge', await p.walk('bridge_w', { seconds: 90 })); for (const t of tour) await p.must('to ' + t, await p.walk(t, { seconds: 90, near: 1 })); const r = await p.walk('gate', { seconds: 150 }); if (!/^mode/.test(r)) await p.must('to the gate', r); }
        } throw new Error('stuck at step ' + last + ' ' + JSON.stringify(await p.state())); };
    return p;
}
module.exports = { ...session, open, SPOTS, PLACES, walker };
