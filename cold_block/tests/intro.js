#!/usr/bin/env node
// Plays the whole intro in the TurboWarp player, once with keys and once with the mouse, and tries to break it.   node intro.js [build.sb3]
const { open } = require('./session');
const ROWS = [142, 216, 290, 364];                       // junction box rows (station.py BOX_ROWS)
let fails = 0, n = 0;
const ok = (name, got, want) => { n++; const g = JSON.stringify(got), w = JSON.stringify(want); if (g !== w) { fails++; console.log('FAIL', name, 'got', g, 'want', w); } };

(async () => {
    const g = await open({ scale: 1, sb3: process.argv[2] && require('path').resolve(process.argv[2]) });
    const is = () => g.get('IS'), at = async () => [await g.item('PX', 1), await g.item('PY', 1)];
    const put = async (x, y) => { await g.setItem('PX', 1, x); await g.setItem('PY', 1, y); await g.step(2); };
    const start = async () => { await g.set('Sel', 1); await g.press('Enter', 2, 2); if (!(await g.until("get('Hint')=='keys_title'", 9))) throw new Error('title never ready'); await g.step(3); };
    const toWalk = async () => { await start(); await g.press('Enter', 2, 45); await g.press('Escape', 2, 6); };
    const hold = async (keys, frames) => { for (const k of keys) await g.keyDown(k); await g.step(frames); for (const k of keys) await g.keyUp(k); await g.step(8); };
    const mouse = (x, y, d) => g.call('mouse', x - 480, 270 - y, d);
    const drag = async (wire, row) => { await mouse(375, ROWS[wire - 1] + 16, false); await g.step(2); await mouse(375, ROWS[wire - 1] + 16, true); await g.step(2); for (let k = 1; k <= 4; k++) { await mouse(375 + 66 * k, ROWS[wire - 1] + (ROWS[row - 1] - ROWS[wire - 1]) * k / 4, true); await g.step(2); } await g.step(3); await mouse(640, ROWS[row - 1], false); await g.step(3); };
    const words = async () => (await g.sprites('Words')).filter(s => s.clone && s.visible).map(s => s.costume);
    const vol = (name, k) => g.page.evaluate(([n, k]) => { const t = vm.runtime.targets.find(t => t.sprite.name === n && Object.values(t.variables).some(v => v.name === 'K' && v.value === k)); return t && Math.round(t.volume); }, [name, k]);
    await g.boot();

    // ---- keyboard, start to finish
    await start(); ok('title card is up', [await is(), (await words()).includes('title')], ['t', true]);
    await g.press('Enter', 2, 45);
    for (let i = 1; i <= 14; i++) { ok('line ' + i + ' shows', (await words()).includes('talk' + i), true); await g.press(i % 2 ? 'Enter' : ' ', 2, 4); }
    ok('after the talk he can walk', await is(), 'w'); const walt = await g.item('PX', 2); await g.step(60); ok('Walt sets off for the stairs', walt - await g.item('PX', 2) > 2, true);
    const [x0] = await at(); await hold(['ArrowRight'], 40); ok('walks right', (await at())[0] - x0 > 1.5, true);
    const visit = async (i, x) => { await put(x, 2.6); await hold(['ArrowUp'], 25); ok('spot ' + i + ' offers itself', await g.get('Near'), i); await g.press('e', 2, 40); if (i !== 5) { ok('spot ' + i + ' reports', (await words()).includes('find' + i), true); await g.press('Enter', 2, 4); ok('spot ' + i + ' lets go', [await is(), await g.item('Checked', i)], ['w', 1]); } };
    for (const [i, x] of [[1, 35.4], [2, 30.6], [3, 26.2], [4, 21.65], [6, 9.2]]) await visit(i, x);
    const far = await vol('Station Sound', 1); await visit(5, 15.0); ok('crackle is louder at the box', await vol('Station Sound', 1) > far, true); ok('box opens', [await is(), await g.cloneCount('Box') > 20], ['p', true]);
    await g.press('Escape', 2, 6); ok('Esc closes the box', [await is(), await g.cloneCount('Box')], ['w', 0]); await g.press('e', 2, 40);
    let post = await g.get('PostOf'); ok('posts are shuffled', post.filter((r, i) => r === i + 1).length < 2 && [...post].sort().join() === '1,2,3,4', true);
    // keys: a wrong post first, then all four
    const byKey = async right => { await g.press('Enter', 2, 3); const w = await g.get('Wire'), want = right ? post[w - 1] : post[w - 1] % 4 + 1; for (let t = 0; t < 4 && await g.get('Post') !== want; t++) await g.press('ArrowDown', 2, 2); await g.press('Enter', 2, 3); return w; };
    let w = await byKey(false); ok('wrong post: refused, lamp blinks', [await g.item('WireDone', w), await g.get('BadT') > 0, await g.get('Left')], [0, true, 4]); await g.step(25); ok('wire is back and free', await g.get('Hold'), '');
    await g.press('ArrowDown', 2, 2); ok('keys choose another wire', await g.get('Wire') !== w, true); for (let i = 0; i < 4; i++) { w = await byKey(true); ok('right post holds', await g.item('WireDone', w), 1); }
    ok('box shuts by itself', await g.until("get('IS')=='b'", 5), true); ok('dark before', await g.get('Awake'), 0); await g.seconds(2.6); ok('call lamps came on', (await g.sprites('Marks')).filter(s => s.clone && s.visible && s.costume === 'call').length, 3); await g.seconds(2); ok('rear car is lit', await g.get('LitG') < 5, true); ok('train hums', await vol('Station Sound', 2) > 5, true);
    await g.seconds(3.6); ok('Marcus speaks', (await words()).includes('after'), true); ok('end card', await g.until("get('IS')=='x'", 12), true); await g.step(4); ok('end card shows', (await words()).includes('card_end'), true);
    await g.press('Enter', 2, 20); await g.ready(); await g.step(20); ok('back on the menu', [await g.get('Page'), await g.get('Sel'), await g.cloneCount('Deck') + await g.cloneCount('People') + await g.cloneCount('Words')], ['s', 1, 0]);
    ok('menu music is back', await g.page.evaluate(() => vm.runtime.getTargetForStage().volume), 49);

    // ---- again, with the mouse alone
    await g.click(196, 200); await g.until("get('Hint')=='keys_title'", 9); await g.step(3); ok('replay starts clean', [await is(), await g.get('Left'), await g.get('Checked'), await g.get('Fixed')], ['t', 4, [0, 0, 0, 0, 0, 0], 0]);
    const click = async (x, y) => { await mouse(x, y, false); await g.step(2); await mouse(x, y, true); await g.step(2); await mouse(x, y, false); await g.step(3); };
    await click(480, 200); await g.step(45); ok('click starts the talk', await is(), 'd'); await click(480, 200); ok('click turns the line', await g.get('Line'), 2);
    await click(800, 491); ok('Skip hint works', await is(), 'w'); const from = await at(); await mouse(200, 200, true); await g.step(60); await mouse(200, 200, false); ok('holding the button walks there', from[0] - (await at())[0] > 3, true);
    await put(15.0, 3.2); await g.step(70); const cx = await g.get('CamX'), cy = await g.get('CamY'); await click(480 + (15 - cx) * 45.24, 270 - (4.0 - cy) * 44.7); await g.step(40); ok('click on the mark opens the box', await is(), 'p');
    post = await g.get('PostOf'); await drag(1, post[0] % 4 + 1); ok('mouse: wrong post refused', [await g.item('WireDone', 1), await g.get('BadT') > 0], [0, true]); await g.step(25);
    await mouse(375, ROWS[0] + 16, true); await g.step(4); await mouse(480, 250, true); await g.step(4); await mouse(480, 250, false); await g.step(20); ok('let go in the middle: wire goes back', [await g.get('Hold'), await g.item('WireDone', 1)], ['', 0]);
    for (let i = 1; i <= 4; i++) await drag(i, post[i - 1]); ok('mouse: all four hold', await g.get('WireDone'), [1, 1, 1, 1]);
    ok('mouse run reaches the end', await g.until("get('IS')=='x'", 25), true); await g.step(4); await g.click(860, 491); await g.step(20); await g.ready(); ok('click returns to the menu', await g.get('Page'), 's');

    // ---- edges: he never leaves the platform or enters a solid thing, at normal and at very low frame rates
    await g.step(20); await toWalk(); const S = { x0: await g.get('SolX0'), y0: await g.get('SolY0'), x1: await g.get('SolX1'), y1: await g.get('SolY1') }; const bad = [];
    const inside = ([x, y]) => x < .44 || x > 39.56 || y < .44 || y > 3.39 || S.x0.some((_, i) => x > S.x0[i] + 1e-6 && x < S.x1[i] - 1e-6 && y > S.y0[i] + 1e-6 && y < S.y1[i] - 1e-6);
    const push = async (x, y, keys) => { await put(x, y); for (const k of keys) await g.keyDown(k); for (let i = 0; i < 12; i++) { await g.step(5); const p = await at(); if (inside(p)) bad.push([x, y, keys, p]); } for (const k of keys) await g.keyUp(k); await g.step(2); };
    const DIRS = [['ArrowUp'], ['ArrowDown'], ['ArrowLeft'], ['ArrowRight'], ['ArrowUp', 'ArrowLeft'], ['ArrowUp', 'ArrowRight'], ['ArrowDown', 'ArrowLeft'], ['ArrowDown', 'ArrowRight']];
    for (const [x, y] of [[1, 2.6], [39.2, 2.6], [5, 1.2], [18, 1.9], [20.7, 1.6], [26.3, 1.9], [31, 2.4], [29.6, 1.2], [37.4, 1.6], [16, .7]]) for (const d of DIRS) await push(x, y, d);
    ok('never off the platform or inside anything', bad.slice(0, 3), []);
    await g.slow(170); bad.length = 0; for (const [x, y, d] of [[2, 3, ['ArrowUp', 'ArrowLeft']], [18, 1.9, ['ArrowDown']], [31, 2.6, ['ArrowDown']], [38, 3, ['ArrowRight', 'ArrowUp']]]) { await put(x, y); for (const k of d) await g.call('keyDown', k); for (let i = 0; i < 8; i++) { await g.slowStep(3); const p = await at(); if (inside(p)) bad.push([d, p]); } for (const k of d) await g.call('keyUp', k); await g.slowStep(2); }
    ok('nor at five frames a second', bad, []); await g.slow(0);
    // Walt blocks the way but never traps
    await g.set('Way', 0); await g.setItem('PX', 2, 20); await g.setItem('PY', 2, 2.6); await g.setItem('PGh', 2, 0); await put(20.1, 2.6); await hold(['ArrowRight'], 30); ok('can step out of Walt', (await at())[0] > 20.8, true); await hold(['ArrowLeft'], 60); ok('Walt is solid', (await at())[0] > 20.4, true);

    // ---- pause, leave half way, start over
    await g.press('Escape', 2, 5); const c0 = await g.get('Clock'), p0 = await at(); await g.keyDown('ArrowRight'); await g.step(20); await g.keyUp('ArrowRight'); ok('pause holds everything', [await g.get('Clock') === c0, JSON.stringify(await at()) === JSON.stringify(p0), (await words()).includes('card_pause')], [true, true, true]);
    await g.press('Escape', 2, 5); ok('Esc resumes', await g.get('Paused'), 0); await put(15, 3.2); await g.press('e', 2, 40); await drag(2, (await g.get('PostOf'))[1]); await g.press('Escape', 2, 5); await g.press('Escape', 2, 5); await g.press('Enter', 2, 20); await g.ready(); await g.step(20);
    ok('leaving half way cleans up', [await g.get('Page'), await g.get('IS'), await g.cloneCount('Box'), await g.cloneCount('Traffic')], ['s', '', 0, 0]);
    await toWalk(); ok('starting over is a fresh start', [await is(), await g.get('WireDone'), await g.get('Left'), (await at()).map(Math.round)], ['w', [0, 0, 0, 0], 4, [33, 3]]);

    // ---- settings reach the intro
    await g.setItem('Settings', 5, 2); await g.step(10); ok('reduced motion: no snow, steady lamp', [(await g.sprites('Air')).filter(s => s.clone && s.visible && /^flake/.test(s.costume)).length, await g.get('Bulb')], [0, 1]); await g.setItem('Settings', 5, 1);
    // ---- a car and the light it throws are two clones: both have to move every frame
    const apart = await g.page.evaluate(() => { const at = {}; for (const t of window.vm.runtime.targets) if (t.sprite.name === 'Traffic' && !t.isOriginal && t.visible) { const n = t.getCurrentCostume().name; if (n === 'go' || n === 'stop') continue; const kind = n.startsWith('beam') ? 'beam' : 'car'; (at[kind] = at[kind] || []).push(Math.round(t.x) + ',' + Math.round(t.y)); } return [(at.beam || []).sort(), (at.car || []).sort()]; });
    ok('every car sits on its own headlights', apart[0], apart[1]);
    // ---- traffic keeps its distance for two minutes
    const crash = []; let most = 0; const LEN = await g.get('ModelLen'); for (let i = 0; i < 240; i++) { await g.step(15); const L = await g.get('CLane'), P = await g.get('CPos'), M = await g.get('CModel'); most = Math.max(most, L.filter(Boolean).length); for (let a = 0; a < 7; a++) for (let b = 0; b < a; b++) if (L[a] && L[a] === L[b] && Math.abs(P[a] - P[b]) < (LEN[M[a] - 1] + LEN[M[b] - 1]) / 2) crash.push([i, a, b]); }
    ok('no car drives into another', crash.slice(0, 3), []); ok('there is traffic', most > 3, true);
    ok('runtime errors', [await g.errors(), g.pageErrors], [[], []]);
    console.log(fails ? fails + ' of ' + n + ' checks FAILED' : 'all ' + n + ' checks passed', '| clones', await g.cloneCount()); await g.close(); process.exit(fails ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
