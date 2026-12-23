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
    // what is said, what is ordered and where the pieces lie is looked at in every frame of the whole run
    await g.page.evaluate(() => {
        const vm = window.vm, rt = vm.runtime, seen = window.hud = { both: 0, blink: {}, since: 0, touch: [], frames: 0 }, name = t => t.getCurrentCostume().name;
        const wordy = t => t.visible && t.effects.ghost < 90, say = /^(talk|find|after|nudge)/;
        rt.on('AFTER_EXECUTE', () => { seen.frames++;
            const up = rt.targets.filter(t => !t.isOriginal && wordy(t) && (t.sprite.name === 'Words' && /^(talk|find|after|nudge|obj|keys_|ask)/.test(name(t)) || t.sprite.name === 'Map' && name(t) === 'map1'));
            if (up.some(t => say.test(name(t))) && up.some(t => /^obj/.test(name(t)))) seen.both++;
            // the order: up in its one place all the time he can do something, whoever speaks, and nowhere to be seen in scenes that play by themselves
            const S = window.gs, n = S.get('Obj'), is = S.get('IS'), play = ['w', 'i', 'p'].includes(is), k = n + ' ' + play, o = up.filter(t => /^obj/.test(name(t))), at = o.map(t => [t.x, t.y, t.size]) + '';
            if (!S.get('Paused')) { seen.since = k === seen.order ? seen.since + 1 : 0; seen.order = k; if (seen.since === 20) seen.place = at; if (seen.since >= 20 && (o.length !== (play && n > 0 ? 1 : 0) || o.length && (name(o[0]) !== 'obj' + n || o[0].effects.ghost > 5 || at !== seen.place))) seen.blink[is + ' ' + n + ' ' + S.get('Word')] = (seen.blink[is + ' ' + n + ' ' + S.get('Word')] || 0) + 1; }
            if (seen.frames % 15) return;
            const box = up.map(t => [name(t), rt.renderer.getBounds(t.drawableID)]);
            for (const [a, p] of box) for (const [b, q] of box) if (a < b && p.left < q.right && q.left < p.right && p.bottom < q.top && q.bottom < p.top) seen.touch.push(a + ' on ' + b); });
    });
    const objective = async () => (await words()).filter(w => /^obj/.test(w))[0] || '', said = async () => (await words()).filter(w => /^(talk|find|after|nudge)/.test(w))[0] || '';
    const tabHolds = async scene => { const before = [await is(), await g.get('Clock'), await g.get('IT'), await at()]; await g.press('\t', 2, 2); const p = [await g.get('Paused'), await g.get('Page')]; await g.keyDown('ArrowRight'); await g.step(15); await g.keyUp('ArrowRight'); const during = [await is(), await g.get('Clock'), await g.get('IT'), await at()];
        await g.press('\t', 2, 0); ok('Tab pauses in ' + scene + ', holds everything, and resumes', [p, JSON.stringify(during) === JSON.stringify(before), await g.get('Paused'), await is(), await g.cloneCount('Pause')], [[1, 'u'], true, 0, before[0], 0]); };
    await g.boot();

    // ---- keyboard, start to finish
    await start(); ok('title card is up', [await is(), (await words()).includes('title')], ['t', true]); await tabHolds('the title');
    await g.press('Enter', 2, 45);
    for (let i = 1; i <= 14; i++) { ok('line ' + i + ' shows', (await words()).includes('talk' + i), true); if (i === 3) await tabHolds('the talk'); await g.press(['Enter', ' ', 'e'][i % 3], 2, 4); }
   
    ok('after the talk he can walk', [await is(), await said()], ['w', '']); await g.step(10); ok('the first objective', await objective(), 'obj1'); ok('the menu music has made way', await g.page.evaluate(() => vm.runtime.getTargetForStage().volume), 0); await tabHolds('the walk'); const walt = await g.item('PX', 2); await g.step(60); ok('Walt sets off for the stairs', walt - await g.item('PX', 2) > 2, true);
    const [x0] = await at(); await hold(['ArrowRight'], 40); ok('walks right', (await at())[0] - x0 > 1.5, true);
    const visit = async (i, x) => { await put(x, 2.6); await hold(['ArrowUp'], 25); ok('spot ' + i + ' offers itself', [await g.get('Near'), (await words()).includes('ask' + i)], [i, true]); await g.press('Enter', 2, 4); ok('only E looks', await is(), 'w'); await g.press('e', 2, 40); if (i !== 5) { ok('spot ' + i + ' reports, and the order stays above it', [await said(), await objective()], ['find' + i, 'obj1']); if (i === 1) await tabHolds('a look'); await g.press('e', 2, 4); ok('spot ' + i + ' lets go', [await is(), await g.item('Checked', i)], ['w', 1]); await g.step(12); ok('the objective is still there', await objective(), 'obj1'); } };
    for (const [i, x] of [[1, 35.4], [2, 30.6], [3, 26.2], [4, 21.65], [6, 9.2]]) await visit(i, x);
    const far = await vol('Station Sound', 1); await visit(5, 15.0); ok('crackle is louder at the box', await vol('Station Sound', 1) > far, true); ok('box opens', [await is(), await g.cloneCount('Box') > 20], ['p', true]); ok('Marcus says what he sees', [await said(), await g.get('Hint')], ['find5', '']); await g.seconds(3.6); ok('then the order for the wires and its keys', [await said(), await objective(), await g.get('Hint')], ['', 'obj4', 'keys_box']); await tabHolds('the box');
    await g.press('Escape', 2, 6); await g.step(12); ok('Esc closes the box', [await is(), await g.cloneCount('Box'), await objective(), await g.get('Marked')], ['w', 0, 'obj3', [0, 0, 0, 0, 1, 0]]); await g.press('e', 2, 40);
    let post = await g.get('PostOf'); ok('posts are shuffled', post.filter((r, i) => r === i + 1).length < 2 && [...post].sort().join() === '1,2,3,4', true);
    // keys: a wrong post first, then all four
    const byKey = async right => { await g.press('Enter', 2, 3); const w = await g.get('Wire'), want = right ? post[w - 1] : post[w - 1] % 4 + 1; for (let t = 0; t < 4 && await g.get('Post') !== want; t++) await g.press('ArrowDown', 2, 2); await g.press('Enter', 2, 3); return w; };
    let w = await byKey(false); ok('wrong post: refused, lamp blinks', [await g.item('WireDone', w), await g.get('BadT') > 0, await g.get('Left')], [0, true, 4]); await g.step(25); ok('wire is back and free', await g.get('Hold'), '');
    await g.press('ArrowDown', 2, 2); ok('keys choose another wire', await g.get('Wire') !== w, true); for (let i = 0; i < 4; i++) { w = await byKey(true); ok('right post holds', await g.item('WireDone', w), 1); }
    ok('box shuts by itself', await g.until("get('IS')=='b'", 5), true); ok('dark before', await g.get('Awake'), 0); await tabHolds('the line coming back'); await g.seconds(2.6); ok('call lamps came on', (await g.sprites('Marks')).filter(s => s.clone && s.visible && s.costume === 'call').length, 3); await g.seconds(2); ok('rear car is lit', await g.get('LitG') < 5, true); ok('train hums', await vol('Station Sound', 2) > 5, true);
    await g.seconds(3.6); ok('Marcus speaks', [await said(), await objective()], ['after', '']); ok('then he may go', await g.until("get('IS')=='w'", 12), true); await g.step(14); ok('the order for the stairs', [await objective(), await g.get('Goal'), await g.get('Marked')], ['obj5', 1, [1, 0, 0, 0, 0, 0]]); await tabHolds('the walk to the stairs');
    await put(5.6, 2.4); ok('the stairs offer themselves', [await g.get('Near'), (await words()).includes('ask7')], [7, true]); await g.press('e', 2, 10); ok('he goes down', await is(), 's'); { const cut = []; for (let i = 0; i < 80 && await g.get('Area') === 1; i++) { const [x, y] = await at(); if (x < 4.95 && x > 4.4 && Math.abs(y - 1.17) > .3) cut.push([x, y]); await g.step(3); } ok('through the gap in the railing, not through the railing', [cut, await g.get('Area')], [[], 2]); }
    ok('and is out on the avenue (the rest: drive.js)', await g.until("get('IS')=='w'", 9), true); await g.pause(4);
    await g.step(20); await g.ready(); await g.step(20); ok('back on the menu', [await g.get('Page'), await g.get('Sel'), await g.cloneCount('Deck') + await g.cloneCount('People') + await g.cloneCount('Words')], ['s', 1, 0]);
    ok('menu music is back', await g.page.evaluate(() => vm.runtime.getTargetForStage().volume), 49);

    // ---- again, with the mouse alone
    await g.click(196, 200); await g.until("get('Hint')=='keys_title'", 9); await g.step(3); ok('replay starts clean', [await is(), await g.get('Left'), await g.get('Checked'), await g.get('Fixed')], ['t', 4, [0, 0, 0, 0, 0, 0], 0]);
    const click = async (x, y) => { await mouse(x, y, false); await g.step(2); await mouse(x, y, true); await g.step(2); await mouse(x, y, false); await g.step(3); };
    await click(480, 200); await g.step(45); ok('click starts the talk', await is(), 'd'); await click(480, 200); ok('click turns the line', await g.get('Line'), 2);
    await click(815, 500); ok('Skip hint works', await is(), 'w'); const from = await at(); await mouse(200, 200, true); await g.step(60); await mouse(200, 200, false); ok('holding the button walks there', from[0] - (await at())[0] > 3, true);
    await put(15.0, 3.2); await g.step(70); const cx = await g.get('CamX'), cy = await g.get('CamY'); await click(480 + (15 - cx) * 45.24, 270 - (4.0 - cy) * 44.7); await g.step(40); ok('click on the mark opens the box', await is(), 'p');
    post = await g.get('PostOf'); await drag(1, post[0] % 4 + 1); ok('mouse: wrong post refused', [await g.item('WireDone', 1), await g.get('BadT') > 0], [0, true]); await g.step(25);
    await mouse(375, ROWS[0] + 16, true); await g.step(4); await mouse(480, 250, true); await g.step(4); await mouse(480, 250, false); await g.step(20); ok('let go in the middle: wire goes back', [await g.get('Hold'), await g.item('WireDone', 1)], ['', 0]);
    for (let i = 1; i <= 4; i++) await drag(i, post[i - 1]); ok('mouse: all four hold', await g.get('WireDone'), [1, 1, 1, 1]);
    ok('mouse run gets to the stairs', await g.until("get('IS')=='w'", 25), true); await put(5.6, 1.4); await g.step(70); await click(480 + (4.95 - await g.get('CamX')) * 45.24, 270 - (1.17 - await g.get('CamY')) * 44.7); await g.step(3); ok('a click on their mark goes down', await is(), 's'); await g.until("get('Area')==2", 9); await g.until("get('IS')=='w'", 9); await g.pause(4); await g.step(20); await g.ready(); ok('and quitting returns to the menu', await g.get('Page'), 's');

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

    // ---- running: faster, his feet keep to the ground he covers, and nothing lets him through
    const go = async run => { await put(24, 2.8); if (run) await g.keyDown('Shift'); await g.keyDown('a'); await g.step(20); const a = (await at())[0]; let feet = 0, last = await g.item('PStep', 1); for (let i = 0; i < 20; i++) { await g.step(1); const f = await g.item('PStep', 1); feet += (f - last + 1) % 1; last = f; } const d = a - (await at())[0]; await g.keyUp('a'); if (run) await g.keyUp('Shift'); await g.step(12); return [d, d / feet]; };
    await g.setItem('PGh', 2, 100); const [slow, s1] = await go(false), [fast, s2] = await go(true); ok('Shift runs', fast / slow > 1.5, true); ok('same ground per step, walking or running', Math.abs(s1 - s2) < .02, true);
    bad.length = 0; await g.keyDown('Shift'); for (const [x, y] of [[5, 1.2], [18, 1.9], [31, 2.4], [38.6, 2.6], [1, 2.6]]) for (const d of DIRS) await push(x, y, d); await g.slow(170); await put(18, 2.6); await g.call('keyDown', 'ArrowDown'); for (let i = 0; i < 6; i++) { await g.slowStep(3); if (inside(await at())) bad.push('slow'); } await g.call('keyUp', 'ArrowDown'); await g.slowStep(2); await g.slow(0); await g.keyUp('Shift'); ok('nor does he run through anything', bad.slice(0, 3), []);

    // ---- everything that stands on the platform stops him, from every side, walking, running and at a low frame rate
    // where it touches the floor as the picture shows it (render/gant_station.py), not where the game thinks it is: name, x0, y0, x1, y1, how near his middle may come, how near he has to be able to come from the platform side
    const THINGS = [...[6.3, 28.6, 34.2, 39].map(x => ['lamp post ' + x, x - .06, .1, x + .06, .22, .3, .55]), ...[10.2, 14.4, 18.6, 22.8].map(x => ['column ' + x, x - .1, .18, x + .1, .38, .28, x === 18.6 ? 9 : .4]),
        ['stair railing, near post', 4.57, .38, 4.63, .44, .28, 9], ['stair railing, far post', 4.57, 1.76, 4.63, 1.82, .22, .35], ['shovel', 25.36, 1.5, 25.72, 1.84, .17, .3], ['work lamp', 32.25, 1.95, 32.6, 2.2, .2, .3], ['lid of the box', 15.2, 3.28, 15.75, 3.7, .1, .35],
        ['bench', 16.9, .3, 19.1, .92, .3, .4], ['bin', 20.4, .28, 21, .88, .22, .35], ['salt box', 25.75, .28, 26.95, 1.02, .3, .5], ['tool trolley', 30.5, 1.05, 31.5, 1.65, .28, .4], ['ladder', 36.4, .3, 38.3, .68, .25, .35], ['cone', 38.4, .4, 38.7, .7, .25, .35]];
    // hold keys (or the button, at a place on the platform) for a while; how near he came to each thing, how long he stood still, and where he ended
    const drive = o => g.page.evaluate(async ([o, T]) => {
        const G = window.gs, draw = vm.renderer.draw, near = T.map(() => 9), out = []; vm.renderer.draw = () => {}; G.setItem('PX', 1, o.at[0]); G.setItem('PY', 1, o.at[1]); G.set('VX', 0); G.set('VY', 0); for (const k of o.keys || []) G.keyDown(k); let still = 0, stood = 0, last = o.at, first = -1, seed = o.seed || 1, held = []; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
        for (let f = 0; f < o.frames; f++) {
            if (o.seed && f % 9 === 0) { for (const k of held) G.keyUp(k); held = [['ArrowUp'], ['ArrowDown'], ['ArrowLeft'], ['ArrowRight'], ['ArrowUp', 'ArrowLeft'], ['ArrowDown', 'ArrowRight'], ['ArrowDown', 'ArrowLeft'], ['ArrowUp', 'ArrowRight']][Math.floor(rnd() * 8)]; for (const k of held) G.keyDown(k); }
            if (o.to) G.mouse((o.to[0] - G.get('CamX')) * 45.24, (o.to[1] - G.get('CamY')) * 44.74, true); if (o.lag) window.lag.sum += o.lag; await G.step(1); const x = G.get('PX')[0], y = G.get('PY')[0];
            T.forEach((t, i) => { near[i] = Math.min(near[i], Math.hypot(Math.max(t[1] - x, 0, x - t[3]), Math.max(t[2] - y, 0, y - t[4]))); }); still = Math.hypot(x - last[0], y - last[1]) < .005 ? still + 1 : 0; if (f > 12 && first < 0) stood = Math.max(stood, still); last = [x, y]; if (first < 0 && o.past !== undefined && (x - o.past) * (o.past - o.at[0]) > 0) first = f;
        }
        for (const k of [...(o.keys || []), ...held]) G.keyUp(k); if (o.to) G.mouse(0, 0, false); await G.step(3); vm.renderer.draw = draw; T.forEach((t, i) => { if (near[i] < t[5]) out.push([t[0], +near[i].toFixed(2)]); }); return { out, near, last, stood, first, spot: G.get('Near') };
    }, [o, THINGS]);
    const free = (x, y) => x > .45 && x < 39.55 && y > .45 && y < 3.38 && !S.x0.some((_, i) => x > S.x0[i] && x < S.x1[i] && y > S.y0[i] && y < S.y1[i]), WAYS = [[0, 1, 'ArrowDown'], [0, -1, 'ArrowUp'], [1, 0, 'ArrowLeft'], [-1, 0, 'ArrowRight'], [1, 1, 'ArrowDown', 'ArrowLeft'], [-1, 1, 'ArrowDown', 'ArrowRight'], [1, -1, 'ArrowUp', 'ArrowLeft'], [-1, -1, 'ArrowUp', 'ArrowRight']];
    await g.setItem('PGh', 2, 100); await g.set('Way', 0); await g.set('Aside', 0); await g.slow(0); const through = [], air = []; let tried = 0;
    for (const [how, shift, lag] of [['walking', 0, 0], ['running', 1, 0], ['walking, low frame rate', 0, 130], ['running, low frame rate', 1, 130]]) for (const [k, t] of THINGS.entries()) { let best = 9; for (const [dx, dy, ...keys] of WAYS) for (const off of dx && dy ? [0] : [-.2, 0, .13]) {
        const x = (t[1] + t[3]) / 2 + dx * ((t[3] - t[1]) / 2 + 1) + (dx ? 0 : off), y = Math.min(3.35, Math.max(.47, (t[2] + t[4]) / 2 + dy * ((t[4] - t[2]) / 2 + 1) + (dx && !dy ? off : 0))); if (!free(x, y)) continue;
        tried++; const r = await drive({ at: [x, y], keys: shift ? [...keys, 'Shift'] : keys, frames: lag ? 18 : 40, lag }); best = Math.min(best, r.near[k]); if (r.out.length) through.push([how, keys.join('+'), r.out]); } if (best > t[6] + (lag ? .45 : .1)) air.push([how, t[0], +best.toFixed(2)]); }
    ok('nothing upright can be walked through, from any side, at any pace (' + tried + ' tries)', [through.length, through.slice(0, 4)], [0, []]); ok('and he gets close to it: no wall of air', air, []);
    // along the railing, along the edge and along the middle he goes round what is thin without stopping, with one key or with the key that presses him to it as well, and with the mouse
    const snag = []; for (const lag of [0, 130]) for (const run of [[], ['Shift']]) for (const [x, y] of [[6.3, .47], [10.2, .47], [14.4, .47], [28.6, .47], [34.2, .47], [22.8, .47], [32.4, 2], [32.4, 2.3], [15.5, 3.36]]) for (const d of [1, -1]) for (const by of ['key', 'keys', 'mouse']) {
        const at = [x - d * 1.05, y], r = await drive({ at, keys: by === 'mouse' ? run : [d > 0 ? 'ArrowRight' : 'ArrowLeft', ...run, ...(by === 'keys' ? [y > 3 ? 'ArrowUp' : 'ArrowDown'] : [])], to: by === 'mouse' && [x + d * 1.6, y], frames: lag ? 30 : 75, lag, past: x + d * .5 }); if (r.first < 0 || r.stood > 3 || r.out.length) snag.push([x, y, d, by, lag, run.length, r.first, r.stood, r.out]); }
    ok('he goes round thin things without a stop', [snag.length, snag.slice(0, 4)], [0, []]);
    // every bit of open platform hangs together, and there is no place he cannot leave
    const GRID = 20, cell = {}, todo = [[680, 54]]; let cells = 0; for (let i = 9; i < 791; i++) for (let j = 9; j < 68; j++) if (free(i / GRID, j / GRID)) { cells++; cell[i + ',' + j] = 0; } cell['680,54'] = 1; let got = 1; while (todo.length) { const [i, j] = todo.pop(); for (const [a, b] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) if (cell[(i + a) + ',' + (j + b)] === 0) { cell[(i + a) + ',' + (j + b)] = 1; got++; todo.push([i + a, j + b]); } }
    ok('all of the open platform can be reached', [cells > 25000, Object.keys(cell).filter(k => !cell[k]).slice(0, 5)], [true, []]);
    const lost = [], stuck = []; for (const [lag, run] of [[0, []], [0, ['Shift']], [130, ['Shift']]]) for (const [i, x] of [[1, 35.4], [2, 30.6], [3, 26.2], [4, 21.65], [5, 15], [6, 9.2]]) for (const from of [[x + 3, 3.3], [x - 3, 2.5], [x + 1, 2.2]]) { const r = await drive({ at: from, keys: run, to: [x, 3.3], frames: lag ? 40 : 100, lag }); if (r.spot !== i || r.out.length) lost.push(['mouse', i, from, r.last, r.out]); }
    for (const [i, x] of [[1, 35.4], [2, 30.6], [3, 26.2], [4, 21.65], [5, 15], [6, 9.2]]) for (const d of [1, -1]) { const from = [x - 2.6 * d, 2.6], r = await drive({ at: from, keys: [d > 0 ? 'ArrowRight' : 'ArrowLeft'], frames: 28 }), q = await drive({ at: r.last, keys: ['ArrowUp'], frames: 25 }); if (q.spot !== i) lost.push(['keys', i, d, q.last, q.spot]); }
    { const r = await drive({ at: [7.4, 1.2], keys: ['ArrowLeft'], frames: 60 }); if (Math.abs(r.last[0] - 4.56) > .1 || Math.abs(r.last[1] - 1.2) > .1) lost.push(['stairs by key', r.last]); const m = await drive({ at: [7.4, 2.4], to: [4.3, 1.1], frames: 90 }); if (m.last[0] > 4.95 || m.last[1] > 1.46) lost.push(['stairs by mouse', m.last]); }
    ok('all six places and the stairs, by mouse and by keys', lost.slice(0, 4), []);
    for (let k = 1; k <= 24; k++) { const x = [5, 6.3, 32.4, 15.5, 39, 25.5, 10.2, 34.2][k % 8], r = await drive({ at: [Math.min(39.4, x + .6), 2.6], seed: k * 7919, keys: k % 2 ? ['Shift'] : [], frames: 400, lag: k % 3 ? 0 : 90 }), up = await drive({ at: r.last, keys: ['ArrowRight', 'ArrowUp'], frames: 60 }), away = await drive({ at: up.last, keys: ['ArrowLeft', 'ArrowUp'], frames: 60 }); if (r.out.length || away.last[1] < 2.9 && Math.hypot(away.last[0] - r.last[0], away.last[1] - r.last[1]) < 1) stuck.push([k, r.out, r.last, away.last]); }
    ok('wandering about he is never caught and never in anything', stuck.slice(0, 4), []);
    // whoever is beside a lamp post is behind it: the post, its arm and its lamp lie over both people, and under the words
    ok('posts lie over people', await g.page.evaluate(() => { const R = vm.renderer, order = f => vm.runtime.targets.filter(t => !t.isOriginal && t.visible && f(t)).map(t => R._drawList.indexOf(t.drawableID)), n = t => t.getCurrentCostume().name, posts = order(t => t.sprite.name === 'Canopy' && /^post/.test(n(t))), people = order(t => t.sprite.name === 'People'), words = order(t => t.sprite.name === 'Words'); return [posts.length > 0, Math.min(...posts) > Math.max(...people), words.every(w => w > Math.max(...posts))]; }), [true, true, true]);

    // ---- the map: the arrow, the dots, the distance and the way there say what is really so
    const map = async () => (await g.sprites('Map')).filter(s => s.clone && s.visible), MX = x => 40 + (x + 3) * 4 - 480, MY = y => 270 - 398 - (2 + 55 / 4 - y) * 4, near = (a, b) => Math.abs(a - b) < .6;
    const angle = k => g.page.evaluate(k => window.vm.runtime.targets.find(t => t.sprite.name === 'Map' && Object.values(t.variables).some(v => v.name === 'K' && v.value === k)).direction, k);
    await g.setItem('PGh', 2, 100); await g.set('Obj', 1); await g.set('Checked', [1, 0, 0, 1, 0, 0]);
    for (const [x, y, keys, head] of [[33, 2.8, ['ArrowLeft'], -90], [24, 2.2, ['ArrowUp'], 0], [12, 1.4, ['ArrowRight'], 90], [36, 2.6, ['ArrowDown'], 180]]) {
        await put(x, y); await hold(keys, 8); const p = await at(), m = await map(), a = m.find(s => s.costume === 'arrow'), dots = m.filter(s => /^dot/.test(s.costume)), X = await g.get('SpotX'), open = [1, 2, 4, 5], d = i => Math.hypot(p[0] - X[i], p[1] - 3.2), best = open.reduce((a, b) => d(b) < d(a) ? b : a);
        ok('arrow stands where he stands and looks where he looks', [near(a.x, MX(p[0])), near(a.y, MY(p[1])), Math.abs(((await angle(9)) - head + 540) % 360 - 180) < 12], [true, true, true]);
        ok('a dot for every place not looked at, no others', dots.map(s => Math.round((s.x + 480 - 40) / 4 - 3)).sort((a, b) => a - b), open.map(i => Math.round(X[i])).sort((a, b) => a - b));
        ok('the big one is the nearest', near(dots.find(s => s.costume === 'dot1').x, MX(X[best])), true); ok('feet', m.filter(s => /^digit/.test(s.costume)).sort((a, b) => a.x - b.x).map(s => s.costume[5]).join(''), String(Math.round(d(best) * 3.2808)));
    }
    await g.set('Obj', 3); await put(33, 1.5); { const m = await map(), way = m.find(s => /^route/.test(s.costume)), p = await at(); ok('with one place to go, one dot', m.filter(s => /^dot/.test(s.costume)).map(s => near(s.x, MX(15))), [true]); ok('the way starts at the dot and points at him', [near(way.x, MX(15)), near(way.y, MY(3.2)), Math.abs(await angle(2) - (90 - Math.atan2(p[1] - 3.2, p[0] - 15) * 180 / Math.PI)) < 1, Math.abs(8 + 8 * way.costume.slice(5) - Math.hypot(p[0] - 15, p[1] - 3.2) * 4) < 14], [true, true, true, true]); if (process.env.CB_SHOT) await g.shot(process.env.CB_SHOT + '/map_route.png'); }
    await put(9.2, 3.2); ok('ends of the way do not poke through at close range', (await map()).length > 0, true); await g.set('Obj', 1); await g.set('Checked', [0, 0, 0, 0, 0, 0]);

    // ---- the objective stays up until there is a new one, on the move and standing still
    await put(24, 2.8); await g.keyDown('ArrowLeft'); await g.step(75); ok('it stays while he walks', await objective(), 'obj1'); await g.keyUp('ArrowLeft'); await g.seconds(14); ok('and while he stands about', await objective(), 'obj1');
    await put(24, 2.4); await g.set('Quiet', 44.9); await g.step(10); ok('Marcus says what he hears', [await said(), await objective()], ['nudge', 'obj1']); await g.seconds(5); ok('and the order follows', [await said(), await objective(), await g.get('Marked')], ['', 'obj2', [0, 0, 0, 0, 1, 1]]);

    // ---- one press is one press
    const held = async (key, f) => { await g.keyDown(key); await g.step(f); await g.keyUp(key); await g.step(3); };
    await held('\t', 40); ok('a held Tab pauses once', await g.get('Paused'), 1); await g.keyDown('Enter'); await g.step(20); ok('Enter on Resume closes it once', [await g.get('Paused'), await is()], [0, 'w']); await g.press('\t', 2, 3); await g.keyUp('Enter'); await g.step(5); ok('letting go of Enter chooses nothing', await g.get('Paused'), 1); await g.press('p', 2, 3); ok('P works as well', await g.get('Paused'), 0);
    await g.press('Escape', 2, 3); await g.press('Escape', 2, 10); ok('Esc closes the pause screen and does not open it again', await g.get('Paused'), 0);

    // ---- the pause screen by keys
    const shown = async () => (await g.sprites('Pause')).filter(s => s.clone && s.visible).map(s => s.costume), row1 = async () => (await g.sprites('Pause')).find(s => /^rowbar/.test(s.costume) && s.visible).y;
    await g.pause(); ok('pause screen: list, note, prompts, objective; no map, no prompt over the platform', [(await shown()).sort(), await objective(), (await map()).length, (await words()).length], [['ctx_u1', 'head_u', 'hint_u0', 'page_u', 'rowbar_u1', 'sheet'], 'obj2', 0, 1]);
    await g.press('ArrowUp', 2, 2); ok('stops at the top', await g.get('PRow'), 1); for (let i = 0; i < 5; i++) await g.press('s', 2, 2); ok('and at the bottom', [await g.get('PRow'), (await shown()).includes('ctx_u4')], [4, true]);
    await g.press('w', 2, 2); await g.press('w', 2, 2); await g.press('Enter', 2, 3); ok('Controls', [await g.get('Page'), (await shown()).sort(), await objective()], ['k', ['head_k', 'hint_k0', 'page_k0', 'sheet'], '']); await g.press('Escape', 2, 3); ok('Esc goes back to the list', [await g.get('Page'), await g.get('PRow')], ['u', 2]);
    await g.press('ArrowDown', 2, 2); await g.press(' ', 2, 3); ok('Settings', [await g.get('Page'), (await shown()).filter(c => /^val/.test(c)).length], ['e', 6]); const music = () => g.page.evaluate(() => window.vm.runtime.getTargetForStage().volume); await g.press('ArrowLeft', 2, 3); ok('Music goes down but the menu music stays out of the intro', [await g.item('Settings', 1), await music()], [6, 0]); await g.press('d', 2, 3);
    await g.press('ArrowDown', 2, 2); await g.press('ArrowRight', 2, 3); ok('City sound is heard at once', await vol('City Sound', 0) || await g.page.evaluate(() => window.vm.runtime.getSpriteTargetByName('City Sound').volume), 35); await g.press('a', 2, 3); await g.press('\t', 2, 3); ok('Tab leaves from any page', [await g.get('Paused'), await g.get('Page'), await g.cloneCount('Pause')], [0, 'h', 0]);
    // ---- and by mouse
    const X0 = (await at()), pt = i => [200, 150 + 42 * i + 20]; await click(890, 500); ok('the Pause prompt pauses', await g.get('Paused'), 1); await mouse(...pt(1), false); await g.step(3); ok('hover chooses', await g.get('PRow'), 2); await click(...pt(1)); ok('click opens Controls', await g.get('Page'), 'k'); await click(875, 491); ok('Back prompt', await g.get('Page'), 'u');
    await click(...pt(2)); ok('click opens Settings', await g.get('Page'), 'e'); await click(401, 201.6); ok('a bar takes the click', await g.item('Settings', 2), 0); await click(...[200, 419]); ok('Reset puts all back', await g.get('Settings'), [7, 6, 7, 3, 1, 1]); await click(875, 491);
    await mouse(...pt(0), false); await g.step(2); await mouse(...pt(0), true); await g.step(30); ok('Resume by mouse, and that same press does not walk him off', [await g.get('Paused'), JSON.stringify(await at()) === JSON.stringify(X0)], [0, true]); await mouse(...pt(0), false); await g.step(3);

    // ---- leave half way, start over
    await put(15, 3.2); await g.press('e', 2, 40); await drag(2, (await g.get('PostOf'))[1]); await click(890, 500); ok('Leave prompt closes the box', await is(), 'w'); await click(890, 500); await click(...pt(3)); await g.step(20); await g.ready(); await g.step(20);
    ok('leaving half way cleans up', [await g.get('Page'), await g.get('IS'), await g.cloneCount('Box'), await g.cloneCount('Traffic'), await g.cloneCount('Pause') + await g.cloneCount('Map')], ['s', '', 0, 0, 0]);
    await toWalk(); ok('starting over is a fresh start', [await is(), await g.get('WireDone'), await g.get('Left'), (await at()).map(Math.round)], ['w', [0, 0, 0, 0], 4, [34, 3]]);

    // ---- settings reach the intro
    await g.setItem('Settings', 5, 2); await g.step(10); ok('reduced motion: no snow, steady lamp', [(await g.sprites('Air')).filter(s => s.clone && s.visible && /^flake/.test(s.costume)).length, await g.get('Bulb')], [0, 1]); await g.setItem('Settings', 5, 1);
    // ---- a car and the light it throws are two clones: both have to move every frame
    const apart = await g.page.evaluate(() => { const at = {}; for (const t of window.vm.runtime.targets) if (t.sprite.name === 'Traffic' && !t.isOriginal && t.visible) { const n = t.getCurrentCostume().name; if (n.startsWith('signal')) continue; const kind = n.startsWith('beam') ? 'beam' : 'car'; (at[kind] = at[kind] || []).push(Math.round(t.x) + ',' + Math.round(t.y)); } return [(at.beam || []).sort(), (at.car || []).sort()]; });
    ok('every car sits on its own headlights', apart[0], apart[1]);
    // ---- Walt leaves. Marcus stands in every kind of place, runs at him, runs ahead of him, camps on the stairs: the two never touch, and Walt always gets down the stairs
    // node intro.js old.sb3 shows these and the traffic checks failing on a build from before they existed
    const leave = o => g.page.evaluate(async o => {
        const G = window.gs, draw = vm.renderer.draw, down = {}; vm.renderer.draw = () => {}; const key = (k, d) => { if (!!down[k] !== d) { down[k] = d; d ? G.keyDown(k) : G.keyUp(k); } }; let seed = o.seed || 1, goal = null; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
        G.setItem('PX', 1, o.m[0]); G.setItem('PY', 1, o.m[1]); G.setItem('PX', 2, o.w[0]); G.setItem('PY', 2, o.w[1]); G.setItem('PGh', 2, 0); G.set('Way', o.w[0] > 32.1 ? 1 : 2); G.set('VX', 0); G.set('VY', 0);
        const has = n => { try { return G.get(n); } catch (e) { return null; } }, trail = []; let f = 0, close = 9, at = null, wall = null, hit = null, helped = false, paced = 0; const S = ['SolX0', 'SolY0', 'SolX1', 'SolY1'].map(n => G.get(n));
        for (; f < 1800 && G.get('PGh')[1] < 97; f++) {
            const X = G.get('PX'), Y = G.get('PY'); if (o.lag) window.lag.sum += o.lag;
            if (o.bot === 'ahead') goal = [X[1] - 1.2, Y[1]]; if (o.bot === 'stairs') goal = [4.7, 1.17]; if (o.bot === 'at him') goal = [X[1], Y[1]]; if (o.bot === 'about' && f % 25 === 0) goal = [X[1] - 3 + 5 * rnd(), .5 + 2.9 * rnd()];
            if (goal) { key('ArrowRight', goal[0] - X[0] > .1); key('ArrowLeft', X[0] - goal[0] > .1); key('ArrowUp', goal[1] - Y[0] > .1); key('ArrowDown', Y[0] - goal[1] > .1); }
            await G.step(1); const x = G.get('PX'), y = G.get('PY'), d = Math.hypot((x[0] - x[1]) / 1.05, (y[0] - y[1]) / 1.2);           // 1.05 m beside, 1.2 m above or below: where the two pictures begin to touch
            helped = helped || !!has('Aside'); trail.push([x[1], y[1]]); const far = (i, j) => Math.hypot(trail[i][0] - trail[j][0], trail[i][1] - trail[j][1]); if (!o.bot && f > 30) { let steps = 0; for (let i = f - 29; i <= f; i++) steps += far(i, i - 1); paced += steps > .8 && far(f, f - 30) < .35; }      // walking on the spot
            if (d < close) { close = d; at = [f, x, y]; } for (const t of o.things) if (Math.hypot(Math.max(t[1] - x[1], 0, x[1] - t[3]), Math.max(t[2] - y[1], 0, y[1] - t[4])) < t[5]) hit = [t[0], x[1], y[1]]; if (S[0].some((_, i) => x[0] > S[0][i] + 1e-6 && x[0] < S[2][i] - 1e-6 && y[0] > S[1][i] + 1e-6 && y[0] < S[3][i] - 1e-6)) wall = [x[0], y[0]];
        }
        for (const k in down) key(k, false); await G.step(4); let free = false; const end = ['IS', 'Paused', 'Aside', 'Wait', 'Way', 'PX', 'PY'].map(has);
        for (const k of ['ArrowLeft', 'ArrowRight', 'ArrowUp']) { const x0 = G.get('PX')[0], y0 = G.get('PY')[0]; G.keyDown(k); await G.step(15); G.keyUp(k); await G.step(4); free = free || Math.abs(G.get('PX')[0] - x0) + Math.abs(G.get('PY')[0] - y0) > .3; } vm.renderer.draw = draw;
        return { gone: f < 1800, touched: close < .999 && [close, at], wall, hit, free, helped, paced, seconds: f / 30, end };
    }, { ...o, things: THINGS });
    const blocked = []; let runs = 0, longest = 0; const tryLeave = async o => { const r = await leave(o); runs++; longest = Math.max(longest, r.seconds); if (!r.gone || r.touched || r.wall || r.hit || !r.free || r.paced || (o.open && r.helped)) blocked.push([o, r]); };
    await put(34, 2.7); await tryLeave({ m: [34, 2.7], w: [35.55, 2.62], open: 1 });                                                                               // the way the talk leaves them
    for (const [x, ys] of [[4.7, [.9, 1.2, 2.1, 2.7, 3.3]], [5.6, [.5, 1.4, 2.4]], [6.8, [1, 2.3, 3]], [13, [1.4, 2.3, 2.6, 3.3]], [18, [1.4, 2.3, 2.7]], [27.8, [1, 2.2]], [31, [2, 2.4, 2.66, 3, 3.35]], [32.3, [1.2, 1.7, 2.5, 2.9]], [33.2, [1.2, 2.7, 3.3]], [6.3, [.8, 1.6]], [15.5, [2.4, 2.95]], [25.5, [2.1, 2.7]], [22.8, [.8, 2.1]], [28.6, [.8, 1.7]]]) for (const y of ys) await tryLeave({ m: [x, y], w: [Math.min(34.75, x + 2.6), 2.28] });
    for (const [x, y] of [[13, 2.1], [24.1, 2.1], [8.5, 2.6]]) await tryLeave({ m: [x, y], w: [x + 3, 2.28], open: 1 });                                          // room to go round: he does, and the controls stay with the player
    for (const bot of ['ahead', 'stairs', 'at him']) for (const x of [34.75, 20, 9]) await tryLeave({ m: [x - 1.6, 2.6], w: [x, 2.28], bot });
    for (let k = 1; k < 7; k++) await tryLeave({ m: [31, 2.6], w: [34.75, 2.62], bot: 'about', seed: k * 7919 });
    await g.slow(0); for (const [x, y] of [[33.2, 2.7], [31, 2.6], [4.8, 1.2]]) await tryLeave({ m: [x, y], w: [Math.min(34.75, x + 2.6), 2.4], lag: 90 });
    ok('Walt and Marcus never touch, Walt walks into nothing and always leaves, Marcus is free again (' + runs + ' tries, longest ' + longest.toFixed(0) + ' s)', blocked.slice(0, 4), []);

    // ---- traffic: every frame for six minutes, then two at about eight frames a second. Bodies are measured as drawn, mirrors included
    const watch = (frames, lag) => g.page.evaluate(async ([frames, lag]) => {
        const G = window.gs, R = vm.renderer, draw = R.draw, bad = { overlap: [], redRun: [], lamp: [], twice: [], beam: [], wrongSide: [] }, note = (k, v) => { if (bad[k].length < 4) bad[k].push(v); }, get = n => { try { return G.get(n); } catch (e) { return null; } };
        R.draw = () => {}; const LX = G.get('LnX'), LY = G.get('LnY'), DX = G.get('LnDX'), DY = G.get('LnDY'), STOP = G.get('LnStop'), LEN = G.get('ModelLen'), nose = {}, last = {}, was = {}, held = new Set(), seen = new Set(), side = {}, at0 = {}, sides = new Set(); let count = 0; const kind = m => m === 4 ? 3 : m;
        for (let i = 0; i < frames; i++) {
            if (lag) window.lag.sum += lag; await G.step(1); const L = G.get('CLane'), P = G.get('CPos'), M = G.get('CModel'), V = G.get('CV'), sig = get('Sig'), clock = Math.round(G.get('Clock')), drawn = [], all = vm.runtime.targets.filter(t => t.sprite.name === 'Traffic' && !t.isOriginal && t.visible);
            all.forEach((t, z) => { const n = t.getCurrentCostume().name, v = Object.values(t.variables).find(v => v.name === 'C').value - 1; if (/^car/.test(n)) { const b = R.getBounds(t.drawableID); drawn.push([v, b.left, b.right, b.bottom, b.top]); count += b.right > -480 && b.left < 480 && b.top > -270 && b.bottom < 270; }
                if (/^signal/.test(n)) { side.signal = 1; if (n !== 'signal' + (sig === 6 ? 3 : sig)) note('lamp', [clock, n, sig]); } if (/^beam/.test(n) && all.some(c => /^car/.test(c.getCurrentCostume().name) && R._drawList.indexOf(c.drawableID) < R._drawList.indexOf(t.drawableID))) note('beam', [clock, v]); });
            for (let a = 0; a < drawn.length; a++) for (let b = 0; b < a; b++) { const p = drawn[a], q = drawn[b]; if (Math.min(p[2], q[2]) - Math.max(p[1], q[1]) > 0 && Math.min(p[4], q[4]) - Math.max(p[3], q[3]) > 0) note('overlap', [clock, 'lanes', L[p[0]], L[q[0]], 'models', M[p[0]], M[q[0]]]); }
            // the side comes from how the picture moves and which way its nose points, against the middle of each road: the centre line at y -3.65, the island at x 43.25
            const camX = G.get('CamX'), camY = G.get('CamY');
            for (const [v, l, r, b, t] of drawn) {
                const x = (l + r) / 2 / 36.1917 + camX, y = (b + t) / 2 / 36.1917 + camY, p = at0[v]; at0[v] = [x, y, L[v]]; if (!p || p[2] !== L[v]) continue; const dx = x - p[0], dy = y - p[1], d = Math.hypot(dx, dy); if (d < .02 || d > 3) continue;
                const right = Math.abs(dx) > Math.abs(dy) ? (y + 3.65) * -Math.sign(dx) : (x - 43.25) * Math.sign(dy), nose = all.find(t => /^car/.test(t.getCurrentCostume().name) && Object.values(t.variables).find(q => q.name === 'C').value - 1 === v).direction * Math.PI / 180;
                sides.add(L[v]); if (right < 1 || (Math.sin(nose) * dx + Math.cos(nose) * dy) / d < .99) note('wrongSide', [clock, 'lane', L[v], 'moving', +dx.toFixed(2), +dy.toFixed(2), 'metres right of the middle', +right.toFixed(2)]);
            }
            seen.add(sig); for (let c = 0; c < L.length; c++) { if (!L[c]) { delete nose[c]; delete was[c]; continue; } const l = L[c] - 1, f = P[c] + LEN[M[c] - 1] / 2, red = l < 2 ? sig > 2 : sig < 4 || sig === 6; if (nose[c] < STOP[l] + .04 && f > STOP[l] + .06 && red) note('redRun', [clock, l + 1, sig]); if (red && V[c] < .05 && STOP[l] - f < .3) held.add(l + 1); nose[c] = f;
                const at = l < 2 ? LX[l] + DX[l] * P[c] : LY[l] + DY[l] * P[c]; for (const mark of l < 2 ? [2, 20, 35, 46] : [-5, 3]) { const id = (l < 2 ? 'x' : 'y') + mark; if (was[c] !== undefined && (was[c] - mark) * (at - mark) <= 0 && was[c] !== mark) { const k = kind(M[c]); if (last[id] === k) note('twice', [clock, id, k]); last[id] = k; } } was[c] = at; }
        }
        R.draw = draw; return { bad, mean: count / frames, held: [...held].sort(), seen: [...seen].sort(), signal: side.signal, sides: [...sides].sort() };
    }, [frames, lag]);
    await put(35.4, 2.6); const none = { overlap: [], redRun: [], lamp: [], twice: [], beam: [], wrongSide: [] }, day = await watch(10800, 0); ok('six minutes of traffic: no bodies overlap, nobody runs a red, the lamps match, no model twice in a row, everybody keeps to the right', day.bad, none);
    ok('cars wait at the line in every lane, all six phases come round, the mast is there, and the side was measured in every lane', [day.held, day.seen, day.signal, day.sides], [[1, 2, 3, 4], [1, 2, 3, 4, 5, 6], 1, [1, 2, 3, 4]]); ok('there is traffic', day.mean > 2, true);
    ok('the same at a low frame rate', (await watch(960, 90)).bad, none);
    const hud = await g.page.evaluate(() => window.hud); ok('the objective stays where it is while somebody speaks, and until there is a new one', [hud.frames > 5000, hud.both > 100, hud.blink], [true, true, {}]); ok('words, prompts and map never touch', [...new Set(hud.touch)], []);
    ok('runtime errors', [await g.errors(), g.pageErrors], [[], []]);
    console.log(fails ? fails + ' of ' + n + ' checks FAILED' : 'all ' + n + ' checks passed', '| clones', await g.cloneCount()); await g.close(); process.exit(fails ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
