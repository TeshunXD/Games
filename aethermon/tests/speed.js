#!/usr/bin/env node
// What a frame costs: script time, pictures stamped, and the textures the graphics card holds.   node speed.js [size 1-2: how large the window is]
const { open, save2 } = require('./play');
function count() {
    const t = window.TEX = { on: null, all: new Map() }; for (const P of [WebGLRenderingContext.prototype, WebGL2RenderingContext.prototype]) { const bind = P.bindTexture, image = P.texImage2D, gone = P.deleteTexture;
    P.bindTexture = function (k, x) { if (k === 3553) t.on = x; return bind.call(this, k, x); }; P.deleteTexture = function (x) { t.all.delete(x); return gone.call(this, x); };
    P.texImage2D = function (...a) { const s = a.length > 6 ? { width: a[3], height: a[4] } : a[5]; if (s && t.on && a[1] === 0) t.all.set(t.on, [s.width, s.height]); return image.apply(this, a); }; }
}
module.exports = { count };
if (require.main === module) (async () => {
    const scale = +(process.argv[2] || 1);
    const run = async (fast, body) => { const g = await open({ scale, fast, init: count, store: { save1: save2('Rin', { step: 6, place: 1, x: 103, y_: 32, balls: 5, shard: 1 }), save2: save2('Bo', { y_: 6.6, health: 23 }), last: 1 } }); await body(g); console.log('errors', JSON.stringify([await g.errors(), g.pageErrors])); await g.close(); };
    const show = async (g, name, act) => { await g.page.evaluate(() => { V.cost.length = 0; window.N = []; const s = G.step; if (!G.plain) { G.plain = s; G.step = n => { for (let i = 0; i < (n || 1); i++) { G.plain(1); N.push(G.get('DN')); } }; } }); await act(); const r = await g.page.evaluate(() => { const c = [...V.cost].sort((a, b) => a - b), s = [...TEX.all.values()]; return { n: c.length, mid: c[c.length >> 1], high: c[Math.floor(c.length * .95)], top: c[c.length - 1], stamps: Math.max(...N), tex: s.length, mb: s.reduce((a, [w, h]) => a + w * h * 4, 0) / 1e6, big: Math.max(0, ...s.map(x => Math.max(...x))) }; });
        console.log(name.padEnd(34), String(r.n).padStart(5), 'frames ', r.mid.toFixed(2), 'ms median ', r.high.toFixed(2), '95% ', r.top.toFixed(1), 'worst ', r.stamps, 'pictures ', r.tex + ' textures', r.mb.toFixed(0) + ' MB, widest', r.big); };
    for (const fast of [true, false]) await run(fast, async g => {
        console.log(fast ? 'SCRIPT ONLY' : 'WITH DRAWING (by the processor, without a graphics card)');
        await show(g, 'opening and menu', () => g.menu()); await show(g, 'Continue', () => g.press('Enter', 90)); await show(g, 'standing still', () => g.steps(300)); await show(g, 'walking in town', () => g.walk('plaza')); await show(g, 'running over the bridge', () => g.walk('bridge_w', { seconds: 90 }));
        await show(g, 'Route 1', async () => { for (const k of ['ruins', 'camp', 'cart']) await g.walk(k, { seconds: 90, near: 1 }); }); await show(g, 'the gate and the end', async () => { await g.walk([66, 75.2], { seconds: 90 }); await g.read('get("Md") == "e"', 60); await g.press('Enter', 30); });
        await g.store({ save1: save2('Bo', { y_: 6.6, health: 23 }) }); await g.load(); await g.menu(); await g.press('Enter', 60); await show(g, 'a scene in the lab', async () => { await g.walk([11, 5.8]); await g.read('get("Md") == "b"', 60); }); await show(g, 'the duel', () => g.duel());
    });
})().catch(e => { console.error(e); process.exit(1); });
