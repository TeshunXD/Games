#!/usr/bin/env node
// The drive home: plays it with keys from the top of the stairs to the end card, then tries to break the car, the traffic, the route, the talk and the scenes.
//   node drive.js [build.sb3] [part ...]      parts: story replay handling crashes poles traffic guide talk skip mouse leave; all of them if none is named
//   g.street('alley') in session.js starts a run at any point of it, for tests that need only that
const { open } = require('./session');
let fails = 0, n = 0;
const ok = (name, got, want) => { n++; const g = JSON.stringify(got), w = JSON.stringify(want); if (g !== w) { fails++; console.log('FAIL', name, 'got', g, 'want', w); } };

const args = process.argv.slice(2), file = args.find(a => a.endsWith('.sb3')), only = args.filter(a => a !== file);

(async () => {
    const g = await open({ scale: 1, sb3: file && require('path').resolve(file) });
    await g.page.evaluate(() => { window.realDraw = vm.renderer.draw; vm.renderer.draw = () => {}; });                                 // no pictures needed here; the clones still move
    const v = x => g.get(x), at = async (i = 1) => [await g.item('PX', i), await g.item('PY', i)], words = async () => (await g.sprites('Words')).filter(s => s.clone && s.visible).map(s => s.costume);
    const objective = async () => (await words()).filter(w => /^obj/.test(w))[0] || '', shown = async name => (await g.sprites(name)).filter(s => s.clone && s.visible);
    const hold = async (keys, frames) => { for (const k of keys) await g.keyDown(k); await g.step(frames); for (const k of keys) await g.keyUp(k); await g.step(2); };
    const put = async (x, y, i = 1) => { await g.setItem('PX', i, x); await g.setItem('PY', i, y); await g.step(2); };
    const part = async (name, run) => { if (only.length && !only.includes(name)) return; const t = Date.now(), f = fails; process.stdout.write(name + ' ...'); await run(); console.log(fails > f ? ' FAILED ' : ' ok ', Math.round((Date.now() - t) / 1000) + ' s'); };
    // looked at in every frame of the whole run: words, bodies, bumpers
    await g.page.evaluate(() => {
        const rt = vm.runtime, S = window.gs, seen = window.seen = { frames: 0, both: 0, touch: {}, meet: [], wall: [], cars: [], clones: 0 }, name = t => t.getCurrentCostume().name;
        const say = /^(talk|find|after|nudge|say|ride|shout)/, box = t => rt.renderer.getBounds(t.drawableID);
        const corners = (x, y, h, l, w) => { const a = h * Math.PI / 180, s = Math.sin(a), c = Math.cos(a); return { p: [[l, w], [l, -w], [-l, w], [-l, -w]].map(([f, r]) => [x + s * f + c * r, y + c * f - s * r]), axes: [[s, c], [c, -s]] }; };
        const apart = (A, B, slack) => [...A.axes, ...B.axes].some(([ax, ay]) => { const q = P => P.p.map(([x, y]) => x * ax + y * ay), a = q(A), b = q(B); return Math.max(...a) <= Math.min(...b) + slack || Math.max(...b) <= Math.min(...a) + slack; });
        rt.on('AFTER_EXECUTE', () => {
            seen.frames++; if (S.get('Area') !== 2 || S.get('Loading') > 0) return; seen.clones = Math.max(seen.clones, rt._cloneCounter);
            const L = n => S.get(n), up = rt.targets.filter(t => !t.isOriginal && t.visible && t.effects.ghost < 90 && (t.sprite.name === 'Words' && /^(talk|find|after|nudge|say|ride|shout|obj|keys_|ask)/.test(name(t)) || t.sprite.name === 'Map' && name(t) === 'map2' || t.sprite.name === 'Drive Hud' && /^(card|turn)/.test(name(t))));
            if (up.some(t => say.test(name(t))) && up.some(t => /^obj/.test(name(t)))) seen.both++;
            if (seen.frames % 10 === 0) for (const a of up) for (const b of up) if (name(a) < name(b)) { const p = box(a), q = box(b); if (p.left < q.right && q.left < p.right && p.bottom < q.top && q.bottom < p.top) seen.touch[name(a) + ' on ' + name(b)] = (seen.touch[name(a) + ' on ' + name(b)] || 0) + 1; }
            const X = L('PX'), Y = L('PY'), G = L('PGh'), B = ['BoxX0', 'BoxY0', 'BoxX1', 'BoxY1'].map(L), is = L('IS'), step = L('Step');
            if (is === 'w') for (const i of [0, 2]) if (G[i] < 50 && (i === 0 || step === 8)) { const k = B[0].findIndex((_, j) => X[i] > B[0][j] - .3 && X[i] < B[2][j] + .3 && Y[i] > B[1][j] - .3 && Y[i] < B[3][j] + .3); if (k >= 0) seen.wall.push([i + 1, X[i], Y[i], k]); }
            if (is === 'w' && step === 8) { const d = Math.hypot((X[0] - X[2]) / 1.19, (Y[0] - Y[2]) / 1.41); if (d < .97) seen.meet.push([d, X[0], Y[0], X[2], Y[2]]); }
            const V = ['VhX', 'VhY', 'VhH', 'VhL', 'VhW'].map(L), q = V[0].map((x, i) => V[3][i] ? corners(x, V[1][i], V[2][i], V[3][i], V[4][i]) : null);
            for (let i = 0; i < 6; i++) for (let j = i + 1; j < 6; j++) if (q[i] && q[j] && !apart(q[i], q[j], i ? .03 : .2 + L('Slim'))) seen.cars.push([i + 1, j + 1, seen.frames, L('Slim'), L('Speed'), q[i].p, q[j].p]); });
    });
    // Tab stops everything, whatever is going on, and gives it back unchanged
    const pauses = async where => { const all = async () => JSON.stringify([await v('IS'), await v('IT'), await v('CarX'), await v('Bt'), await v('BtT'), await v('RdT'), await v('Clock'), await v('CPos'), await v('PX'), await v('SayT')]); await g.press('p', 2, 2); const a = await all(), p = [await v('Paused'), await v('Page')]; await g.keyDown('w'); await g.step(25); await g.keyUp('w'); const b = await all(), left = [...await shown('Drive Hud'), ...await shown('Map')].length;
        await g.press('p', 2, 0); ok('pause holds everything: ' + where, [p, a === b, left, await v('Paused')], [[1, 'u'], true, 0, 0]); await g.step(2); };

    // ---- the whole way with keys
    await part('story', async () => {
    await g.street('stairs'); await g.step(10); ok('order: the stairs', [await objective(), await v('Goal'), await v('Marked')], ['obj5', 1, [1, 0, 0, 0, 0, 0]]);
    await hold(['a'], 16); ok('prompt at the top of the stairs', [await v('Near'), (await words()).includes('ask7')], [7, true]); await g.press('e', 2, 8); ok('he goes down', await v('IS'), 's'); await pauses('on the stairs');
    ok('out on the avenue', await g.until("get('IS')=='w'", 9), true); await g.step(30); ok('the station is gone', [await g.cloneCount('Deck'), await g.cloneCount('Street'), await g.cloneCount('Canopy'), await g.cloneCount('Marks'), await v('Area')], [0, 0, 0, 0, 2]);
    ok('order: the car', await objective(), 'obj6'); await pauses('on the avenue');
    ok('walks to the car', await g.page.evaluate(() => { const s = gs; for (let f = 0; f < 400 && s.get('Near') !== 8; f++) { const x = s.item('PX', 1), y = s.item('PY', 1), a = s.get('CarX') - x, b = s.get('CarY') - y; a > .3 ? s.keyDown('d') : s.keyUp('d'); b < -.3 ? s.keyDown('s') : s.keyUp('s'); s.step(1); } s.keyUp('d'); s.keyUp('s'); s.step(2); return s.get('Near'); }), 8);
    ok('it asks', (await words()).includes('ask8'), true); await g.enter(); await g.step(12); ok('order: home', [await objective(), await v('Step'), (await shown('Drive Hud')).filter(s => /^(card|turn|engine|fuel)/.test(s.costume)).length], ['obj7', 3, 4]); await pauses('at the wheel');
    const fuel = await v('Fuel'); await g.drive([[34, 16.2], [90, 16.2], [140, 16.25]], { top: 11, stop: false }); ok('nothing is said too early', [await v('Step'), await v('Word')], [3, '']); await g.drive([[153, 16.3]], { top: 10, stop: false });
    ok('somebody shouts before the corner', [await v('Step'), await v('Word')], [4, 'shout']); ok('fuel goes down', await v('Fuel') < fuel - 1, true); await g.drive([[159, 16.6], [163.6, 24], [163.75, 34]], { top: 7, stop: false }); await g.until("get('Word')==''", 4); await g.step(12); ok('order: the alley', await objective(), 'obj8');
    await g.drive([[163.75, 57]], { top: 8 }); ok('he pulls up: the scene', await g.until("get('IS')=='c'", 4), true); await pauses('at the alley');
    let lines = new Set(); const watch = async max => { for (let i = 0; i < max && await v('IS') === 'c'; i++) { const w = await v('Word'); if (w) lines.add(w); if (i === 6) await pauses('in a scene'); await g.step(15); } }; await watch(200); ok('every line of it was up', lines.size, 15);
    ok('Ray is in the car', [await v('IS'), await v('Step'), (await v('PGh')).slice(0, 1).concat((await v('PGh')).slice(2)), await v('DoorWord')], ['v', 6, [100, 100, 100, 100, 100], '']); await g.step(10); ok('order: take Ray home', await objective(), 'obj9');
    lines = new Set(); const r = await g.drive([[163.75, 104], [157, 109.6], [146, 109.75], [60, 109.75], [51, 111], [43, 112]], { top: 10, watch: ['Word'] }); r[1].forEach(([w]) => w && lines.add(w)); ok('they talked on the way', lines.size >= 5, true);
    for (let i = 0; i < 80 && await v('IS') === 'v'; i++) { lines.add(await v('Word')); await g.step(10); } lines.delete(''); ok('the part about the mail is never missed', ['ride15', 'ride16', 'ride17'].every(x => lines.has(x)), true);
    ok('in front of the house', await v('IS'), 'c'); await watch(100); ok('both are out', [await v('IS'), await v('Step'), (await v('PGh'))[0], (await v('PGh'))[2], await v('Name')], ['w', 8, 0, 0, ['marcusgun', 'walt', 'ray', 'lot1', 'lot2', 'lot3']]); await g.step(30); ok('order: the porch', await objective(), 'obj10'); await pauses('in front of the house');
    ok('no way back into the car now', await v('Near'), 0); await hold(['a'], 45); await hold(['w'], 48); await hold(['d'], 40); ok('round the car, Ray behind', [(await at())[1] > 114, Math.hypot((await at())[0] - (await at(3))[0], (await at())[1] - (await at(3))[1]) < 5], [true, true]);
    ok('to the steps', await g.page.evaluate(() => { const s = gs; for (let f = 0; f < 600 && s.get('IS') === 'w'; f++) { const x = s.item('PX', 1), y = s.item('PY', 1); x < 42.3 ? s.keyDown('d') : s.keyUp('d'); x > 42.7 ? s.keyDown('a') : s.keyUp('a'); Math.abs(x - 42.5) < .4 || y < 115.5 ? s.keyDown('w') : s.keyUp('w'); s.step(1); } for (const k of 'wad') s.keyUp(k); return s.get('IS'); }), 'c');
    lines = new Set(); let gunOnGround = 0; for (let i = 0; i < 160 && await v('IS') === 'c'; i++) { lines.add(await v('Word')); gunOnGround = Math.max(gunOnGround, await v('GunOn')); await g.step(10); } ok('the police', [lines.has('say33'), gunOnGround, await v('GunOn')], [true, 1, 0]);
    ok('the paper is up', [await v('IS'), (await words()).includes('paper')], ['q', true]); await pauses('with the paper up'); await g.step(300); ok('and stays up', await v('IS'), 'q'); await g.press('e', 2, 3); ok('until it is put away', await v('IS'), 'c'); await watch(100);
    ok('the end card', [await v('IS'), (await words()).includes('card_end')], ['x', true]); await g.press('Enter', 2, 20); await g.ready(); await g.step(20); ok('back on the menu', [await v('Page'), ...await Promise.all(['Ground', 'Over', 'Street Cars', 'People', 'Drive Hud', 'Drive Sound', 'Props', 'Map', 'Words', 'Traffic'].map(x => g.cloneCount(x)))], ['s', 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]);
    const seen = await g.page.evaluate(() => window.seen); console.log('most clones in the street:', seen.clones); ok('clones', seen.clones < 220, true);
    ok('an order and a line are never up together', seen.both, 0); ok('no words on other words, the map or the car card', seen.touch, {}); ok('nobody stands in a wall', seen.wall.slice(0, 3), []); ok('Ray and Marcus never touch', seen.meet.slice(0, 3), []); ok('no vehicle in another', seen.cars.slice(0, 3), []);

    });

    // ---- again: nothing is left over from the first night
    await part('replay', async () => {
    await g.street('after'); await g.pause(4); await g.step(20); await g.ready(); await g.step(20);
    await g.street('drive', false); ok('a new night is a new night', [await v('Step'), Math.round(await v('Cond')), Math.round(await v('Fuel')), Math.round(await v('CarX')), await v('Heard'), await v('CopLit'), await v('GunOn'), (await v('Name')).slice(0, 3), (await v('PGh')).slice(2)], [3, 84, 41, 24, 0, 0, 0, ['marcus', 'walt', 'ray'], [100, 100, 100, 100]]);

    });

    // ---- how it drives
    await part('handling', async () => { await g.street('drive');
    { const keys = async () => { const w = (await g.sprites('Words')).filter(s => s.clone && s.visible && /^keys_/.test(s.costume)); return w.length ? w[0].costume : ''; }; await g.drive([[34, 16.2], [60, 16.25]], { top: 9, stop: false }); ok('all the keys at first', await keys(), 'keys_movecar0'); await g.drive([[140, 16.25]], { top: 9, stop: false }); ok('then none on the move', await keys(), ''); await hold(['s'], 40); await hold([' '], 40); ok('standing: how to get out', await keys(), 'keys_car0'); await g.seconds(5); ok('standing about: all of them again', await keys(), 'keys_movecar0'); }
    await g.car(60, 16.25, 90); const x0 = await v('CarX'); await g.keyDown('w'); await g.step(60); const s2 = await v('Speed'); await g.step(90); const s5 = await v('Speed'); await g.keyUp('w'); ok('it gathers speed, less and less', [s2 > 5.5, s5 > s2 + 1.5, s5 < 14], [true, true, true]); await hold(['s'], 45); ok('brakes', await v('Speed') < s5 - 8 || await v('Vf') <= .5, true); await hold(['s'], 60); ok('then backs up', await v('Vf') < -1.5, true);
    const turned = async speed => { await g.car(162, 45, 0, speed); await g.keyDown('d'); await g.keyDown('w'); await g.step(24); const a = [await v('CarW'), await v('CarW') / 57.3 / await v('Speed')]; await g.keyUp('d'); await g.keyUp('w'); await g.step(2); return a; };
    const [, k3] = await turned(3), [, k12] = await turned(12); ok('the wheel turns it less the faster it goes', k3 > k12 * 1.6, true); await g.car(162, 45, 0, 10); await hold(['d', ' '], 14); ok('the handbrake lets it slide', await v('Slide') > .8, true);
    ok('worn out it is slower', await (async () => { const go = async c => { await g.car(60, 16.25, 90); await g.set('Cond', c); await hold(['w'], 100); return v('Speed'); }; const a = await go(90), b = await go(15); await g.set('Cond', 84); return a > b * 1.25; })(), true);
    await g.set('Fuel', 4.01); await g.car(60, 16.25, 90); await hold(['w'], 90); ok('an empty tank stops at reserve and does not strand him', [await v('Fuel'), await v('Speed') > 6], [4, true]); await g.set('Fuel', 41);
    await g.set('Step', 3); await g.set('Heard', 0); await g.car(24, 13.3, 90); await hold(['e'], 6); ok('E gets out', await g.until("get('IS')=='w'", 3), true); await g.step(12); ok('and says to get back in', await objective(), 'obj11'); const p0 = await at(); await put(24, 15.6); await hold(['s'], 40); ok('a parked car is solid', (await at())[1] > 14.5, true); await g.enter(); await g.car(60, 16.25, 90, 9); await g.press('e', 2, 2); ok('at speed E brakes first', await v('IS'), 'v'); ok('and then gets out', await g.until("get('IS')=='w'", 5), true); await g.enter();

    });

    // ---- into everything, at a normal and at a very low frame rate: never in it, never through it, never stuck
    await part('crashes', async () => { await g.street('drive');
    const wreck = (frames, lag, seed) => g.page.evaluate(([frames, lag, seed]) => {
        const s = window.gs, v = n => +s.get(n), rand = () => (seed = seed * 16807 % 2147483647) / 2147483647, B = ['BoxX0', 'BoxY0', 'BoxX1', 'BoxY1'].map(n => s.get(n)), C = [0, 1, 2, 3, 4, 5, 6].map(i => ['CkF', 'CkR', 'CkQ'].map(n => s.get(n)[i]));
        const deep = () => { const x = v('CarX'), y = v('CarY'), h = v('CarH') * Math.PI / 180, S = Math.sin(h), K = Math.cos(h), slim = v('Slim'); let m = 0; for (const [f, r, q] of C) { const px = x + S * f + K * r, py = y + K * f - S * r; for (let i = 0; i < B[0].length; i++) m = Math.max(m, q - slim - Math.hypot(px - Math.max(B[0][i], Math.min(B[2][i], px)), py - Math.max(B[1][i], Math.min(B[3][i], py)))); } return m; };
        const home = v('CarX') > 140 ? 6 : 3, down = {}, key = (k, on) => { if (!!down[k] !== on) { down[k] = on; on ? s.keyDown(k) : s.keyUp(k); } }, one = () => { if (lag) window.lag.sum += lag; s.step(1); }, off = () => { for (const k of 'wasd ') key(k, false); }, out = { deepest: 0, stuck: [], through: 0 };
        for (let f = 0; f < frames; f++) {
            if (f % 25 === 0) { const a = rand(), t = rand(); key('w', a < .72); key('s', a > .8); key('a', t < .33); key('d', t > .67); key(' ', rand() < .08); s.set('Cond', 84); s.set('Step', home); }
            if (f % 700 === 699) { off(); const p = [v('CarX'), v('CarY')], far = () => Math.hypot(v('CarX') - p[0], v('CarY') - p[1]); key('s', true); for (let i = 0; i < 50; i++) one(); key('s', false); if (far() < 1) { key('w', true); for (let i = 0; i < 50; i++) one(); key('w', false); for (let t = 0; t < 4 && far() < 1; t++) { key(t % 2 ? 'w' : 's', true); key('a', t > 1); for (let i = 0; i < 50; i++) one(); off(); } if (far() < 1) out.stuck.push([...p, v('CarH')]); } }
            const p = [v('CarX'), v('CarY')]; one(); if (Math.hypot(v('CarX') - p[0], v('CarY') - p[1]) > 14.5 * Math.min(.1, .034 + lag / 1000) + .35) out.through++; out.deepest = Math.max(out.deepest, deep());
        } off(); out.deepest = +out.deepest.toFixed(3); return out;
    }, [frames, lag, seed]);
    const report = r => [r.deepest < .06 || r.deepest, r.stuck, r.through]; for (const [x, y, h] of [[60, 16.2, 90], [162, 60, 0], [100, 108, 270], [43, 110, 0]]) { await g.car(x, y, h, 6); const w = await wreck(1800, 0, x); ok('crashing about from ' + [x, y], report(w), [true, [], 0]); }
    await g.slow(150); for (const [x, y, h] of [[90, 16.2, 90], [160, 90, 180]]) { await g.car(x, y, h, 9); ok('the same at six frames a second from ' + [x, y], report(await wreck(700, 150, x)), [true, [], 0]); } await g.slow(0);
    ok('no vehicle ends up in another', (await g.page.evaluate(() => window.seen.cars.splice(0))).slice(0, 3), []);

    });

    // ---- poles, signs and trees: on foot he never stands in one and never sticks to one, the car stops at them
    await part('poles', async () => {
    { const thin = await g.page.evaluate(() => { const B = ['BoxX0', 'BoxY0', 'BoxX1', 'BoxY1'].map(n => window.gs.get(n)); return B[0].map((x, i) => [x, B[1][i], B[2][i], B[3][i]]).filter(b => Math.max(b[2] - b[0], b[3] - b[1]) < .62); });
      await g.street('street'); const r = await g.page.evaluate(([thin, lag]) => { const s = window.gs, v = (n, i) => +s.item(n, i), out = { walks: 0, inside: [], stuck: [], ran: 0 }; let L = 0;
          const B = ['BoxX0', 'BoxY0', 'BoxX1', 'BoxY1'].map(n => s.get(n)), free = (x, y) => !B[0].some((_, j) => x > B[0][j] - .4 && x < B[2][j] + .4 && y > B[1][j] - .4 && y < B[3][j] + .4), one = () => { if (L) window.lag.sum += L; s.step(1); };
          for (L of [0, lag]) for (const b of thin) for (const [k, dx, dy] of [['d', -1, 0], ['a', 1, 0], ['w', 0, -1], ['s', 0, 1]]) for (const off of [0, .3, -.3]) {
              const mx = (b[0] + b[2]) / 2, my = (b[1] + b[3]) / 2, x = mx + dx * 1.5 + (dy ? off : 0), y = my + dy * 1.5 + (dx ? off : 0); const lane = [-.9, 0, .9].map(q => [0, .5, 1, 1.5, 2, 2.5, 3].every(t => q === 0 && Math.abs(t - 1.5) < .9 || free(x - dx * t + (dy ? q - off : 0), y - dy * t + (dx ? q - off : 0)))); if (Math.abs(mx - 59.7) < 5 && Math.abs(my - 102) < 4 || !lane[0] || !lane[1] || !lane[2]) continue;      // only where there is nothing else beside it
              s.setItem('PX', 1, x); s.setItem('PY', 1, y); s.set('VX', 0); s.set('VY', 0); s.step(1); const run = out.walks % 3 === 1; out.walks++; if (run) { s.keyDown('Shift'); out.ran++; } s.keyDown(k); let deep = false; for (let f = 0; f < (L ? 26 : 70); f++) { one(); const X = v('PX', 1), Y = v('PY', 1); if (X > b[0] - .3 && X < b[2] + .3 && Y > b[1] - .3 && Y < b[3] + .3) deep = true; } s.keyUp(k); if (run) s.keyUp('Shift'); s.step(1);
              if (deep) out.inside.push([mx, my, k, off, L]); if ((v('PX', 1) - mx) * dx + (v('PY', 1) - my) * dy > -.6) out.stuck.push([mx, my, k, off, L]); } return out; }, [thin, 130]);
      console.log('poles, signs and trees:', thin.length, ' walks at them:', r.walks); ok('he walks round every one', [r.walks > 200, r.inside.slice(0, 5), r.stuck.slice(0, 5)], [true, [], []]);
      await g.street('drive'); let through = []; for (const b of thin.filter(b => b[1] > 23 && b[1] < 25 || b[0] > 155 && b[0] < 156 || b[0] > 168 && b[0] < 169)) { const mx = (b[0] + b[2]) / 2, my = (b[1] + b[3]) / 2, [x, y, h] = b[1] < 25 && b[1] > 23 ? [mx, my - 5, 0] : mx < 160 ? [mx + 5, my, 270] : [mx - 5, my, 90]; await g.set('Step', 3); await g.set('Cond', 84); await g.car(x, y, h, 11); await g.step(30); const a = h * Math.PI / 180, f = (mx - await v('CarX')) * Math.sin(a) + (my - await v('CarY')) * Math.cos(a); const side = (mx - await v('CarX')) * Math.cos(a) - (my - await v('CarY')) * Math.sin(a); if (Math.abs(f) < 2.3 && Math.abs(side) < .8) through.push([mx, my, f, side]); } ok('and none lets the car through', through, []); await g.car(60, 16.2, 90); }
    });

    // ---- a head-on: the other car stops for him, both take a knock, nobody overlaps
    await part('traffic', async () => { await g.street('drive');
    await g.car(120, 19.75, 90); await g.set('Step', 3); await g.set('CWait', [0, 0, 0, 0, 0, 0, 0]); await g.set('CLane', [0, 0, 0, 0, 0, 0, 0]); await g.step(5); let came = 0; for (let i = 0; i < 40 && !came; i++) { await g.step(15); const L = await v('CLane'), X = await v('CX'), Y = await v('CY'), V = await v('CV'); came = [0, 1, 2].some(k => L[k] && Math.abs(Y[k] - 19.75) < 1 && X[k] > 120 && X[k] < 132 && V[k] < .1) ? 1 : 0; } ok('traffic stops for a car in its lane', came, 1);
    // ---- traffic keeps to its side and its distance
    const flow = await g.page.evaluate(() => { const s = gs; s.set('CarX', 150); s.set('CarY', 14); s.set('CarH', 90); let most = 0, side = 0, gap = 99, twins = 0; for (let f = 0; f < 2400; f++) { s.set('CarX', 140 - f % 1200 / 12); s.set('CarY', 14); s.set('CVX', 0); s.step(1); const L = s.get('CLane'), X = s.get('CX'), Y = s.get('CY'), P = s.get('CPos'), H = s.get('CH'); const on = [0, 1, 2].filter(i => L[i]); most = Math.max(most, on.length); const M = s.get('CModel'); if (new Set(on.map(i => M[i])).size < on.length) twins++; for (const i of on) { if (X[i] < 150 && Y[i] < 30 && Math.abs(Y[i] - 19.75) > .2) side++; if (Y[i] > 40 && Y[i] < 90 && Math.abs(X[i] - 160.25) > .2) side++; for (const j of on) if (P[j] > P[i]) gap = Math.min(gap, P[j] - P[i]); } } return [most, side, gap > 5.5, twins]; }); ok('never two of a kind', flow[3], 0); ok('oncoming traffic: at most three, always on its own side, always apart', [flow[0] > 0 && flow[0] < 4, flow[1], flow[2]], [true, 0, true]);

    });

    // ---- what the turn box and the map say is so
    await part('guide', async () => { await g.street('drive');
    const says = async (x, y, h, step = 3) => { await g.set('Step', step); await g.car(x, y, h); await g.step(6); const m = (await g.sprites('Map')).filter(s => s.visible && /^digit/.test(s.costume)).sort((a, b) => a.x - b.x).map(s => s.costume[5]).join(''); return [(await g.sprites('Drive Hud')).filter(s => s.visible && /^turn/.test(s.costume)).map(s => s.costume)[0], +m]; };
    const feet = m => { const f = m * 3.2808; return f > 100 ? Math.round(f / 10) * 10 : Math.round(f / 5) * 5; };
    ok('left at the corner', await says(100, 16.25, 90), ['turn1', feet(62)]); ok('close to it', await says(148, 16.25, 90), ['turn1', feet(14)]); ok('left again', await says(163.75, 80, 0, 6), ['turn1', feet(28)]); ok('then stop', await says(80, 109.75, 270, 6), ['turn4', feet(37.5)]); ok('the wrong way', await says(80, 16.25, 270), ['turn3', feet(82)]);
    ok('past the corner: round', (await says(172, 16.25, 90))[0], 'turn3'); ok('from the far side it is a right', (await says(172, 19.75, 270))[0], 'turn2'); ok('down Halloran the wrong way: round', (await says(160.25, 9, 180, 6))[0], 'turn3'); ok('from the north a right', await says(160.25, 119, 180, 6), ['turn2', feet(11)]);
    { await says(100, 16.25, 90); ok('the way there runs along the streets', [(await v('RtX')).slice(1, 3).map(Math.round), (await v('RtY')).slice(0, 4).map(Math.round), await v('RtN')], [[162, 162], [18, 18, 108, 108], 4]); const bars = (await g.sprites('Map')).filter(s => s.visible && /^bar/.test(s.costume)); ok('and is drawn, two bars to a leg', bars.length, 6); }
    ok('feet in the street', await (async () => { await g.set('Heard', 1); await g.set('Word', ''); await g.set('Step', 4); await g.car(163.75, 51, 0, 4); await g.step(4); const m = (await g.sprites('Drive Hud')).filter(s => s.visible && /^digit\d/.test(s.costume)).sort((a, b) => a.x - b.x).map(s => s.costume[5]).join(''); return [+m === Math.round((57 - await v('CarY')) * 3.2808), (await g.sprites('Drive Hud')).some(s => s.visible && s.costume === 'mark_noise')]; })(), [true, true]);

    });

    // ---- the talk on the way: only while they are moving, never cut off by arriving
    await part('talk', async () => {
    await g.street('ride'); await g.car(120, 109.75, 270); await g.seconds(9); ok('no talk while the car stands', [await v('RdI'), await v('Word')], [0, '']); await g.drive([[60, 109.75]], { top: 7, stop: false, until: 'Word' }); ok('it starts on the way', (await v('Word')), 'ride1');
    await g.car(43, 111.8, 270); await g.seconds(1); ok('parked in the middle of a sentence: they finish first', [await v('IS'), !!(await v('Word'))], ['v', true]); ok('then he sees the door', await g.until("get('IS')=='c'", 25), true);
    });

    // ---- on foot to the alley works too; so does skipping, which leaves everybody where watching would have
    await part('skip', async () => {
    await g.street('noise'); await g.until("get('Heard')==1", 3); await g.car(163.75, 40, 0); await g.press('e', 2, 2); await g.until("get('IS')=='w'", 4); await put(168.9, 56); await hold(['w'], 20); ok('walking up starts it as well', await v('IS'), 'c'); await g.step(20); await g.press('Escape', 2, 2); ok('skipped', await g.until("get('IS')=='v'", 4), true); ok('and in place', [await v('Step'), Math.round(await v('CarX') * 4) / 4, Math.round(await v('CarY')), await v('Word')], [6, 163.75, 57, '']);
    await g.street('porch'); await g.press('Escape', 2, 2); ok('the paper cannot be skipped unseen', await g.until("get('IS')=='q'", 4), true); await g.step(40); await g.press('e', 2, 10); await g.press('Escape', 2, 2); ok('the rest can', await g.until("get('IS')=='x'", 4), true);
    ok('Ray makes room', await (async () => { await g.street('yard'); await put(42.5, 119.5); await put(42.5, 117.4, 3); await g.set('TrX', []); await g.set('TrY', []); const a = (await at())[1]; await hold(['s'], 45); return a - (await at())[1] > 1.5; })(), true);
    });

    // ---- mouse
    await part('mouse', async () => {
    await g.street('street'); await put(24, 15.3); await g.step(20); const px = async (x, y) => [480 + (x - await v('CamX')) * await v('UX'), 270 - (y - await v('CamY')) * await v('UY')]; await g.click(...await px(24, 13.3)); ok('click on the car gets in', await g.until("get('IS')=='v'", 3), true); await g.car(60, 16.2, 90); await g.step(20);
    await g.call('mouse', 300, 0, true); await g.step(60); ok('holding the button drives there', await v('Speed') > 3, true); await g.call('mouse', 300, 0, false); await g.step(2); await g.click(...await px(await v('CarX'), await v('CarY'))); ok('click on the car gets out', await g.until("get('IS')=='w'", 5), true);
    });

    // ---- leave in the middle
    await part('leave', async () => {
    await g.street('alley'); await g.pause(4); await g.step(20); await g.ready(); await g.step(20); ok('quitting in a scene cleans up', [await v('Page'), await v('IS'), await g.cloneCount('People'), await g.cloneCount('Ground')], ['s', '', 0, 0]);
    const last = await g.page.evaluate(() => window.seen); ok('still no order over a line, no body in a body', [last.both, last.touch, last.meet.slice(0, 3), last.wall.slice(0, 3)], [0, {}, [], []]);
    });

    ok('no errors', [await g.errors(), g.pageErrors], [[], []]);
    console.log(fails ? fails + ' of ' + n + ' FAILED' : 'all ' + n + ' passed'); await g.close(); process.exit(fails ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
