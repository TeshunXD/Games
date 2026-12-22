#!/usr/bin/env node
// The drive home: plays it with keys from the top of the stairs to the end card, then tries to break the car, the traffic, the route, the talk and the scenes.
//   node drive.js [build.sb3] [part ...]      parts: story replay handling fuel crashes poles traffic guide past talk skip walkers mouse leave; all of them if none is named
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
    const beat = async act => (await v('BtAct')).indexOf(act) + 1;                                                                     // the number of the line something starts with
    // looked at in every frame of the whole run: words, bodies, bumpers
    await g.page.evaluate(() => {
        const rt = vm.runtime, S = window.gs, seen = window.seen = { frames: 0, both: 0, blink: {}, since: 0, touch: {}, meet: [], wall: [], cars: [], clones: 0 }, name = t => t.getCurrentCostume().name;
        const say = /^(talk|find|after|nudge|say|ride|shout)/, box = t => rt.renderer.getBounds(t.drawableID);
        const corners = (x, y, h, l, w) => { const a = h * Math.PI / 180, s = Math.sin(a), c = Math.cos(a); return { p: [[l, w], [l, -w], [-l, w], [-l, -w]].map(([f, r]) => [x + s * f + c * r, y + c * f - s * r]), axes: [[s, c], [c, -s]] }; };
        const apart = (A, B, slack) => [...A.axes, ...B.axes].some(([ax, ay]) => { const q = P => P.p.map(([x, y]) => x * ax + y * ay), a = q(A), b = q(B); return Math.max(...a) <= Math.min(...b) + slack || Math.max(...b) <= Math.min(...a) + slack; });
        // everybody a scene can move, in every frame: nobody in a wall, a pole, a vehicle or another body, nobody gone or there from one frame to the next where it can be seen
        const NAMES = ['Marcus', 'the worker with the boxes', 'Ray', 'number 4', 'number 5', 'number 6'], ROOM = .36, was = seen.was = { G: [], X: [], Y: [] }; seen.body = {};
        const note = (what, i, d, step, is, x, y) => { const k = NAMES[i] + ' ' + what + ', step ' + step + ' ' + is, h = seen.body[k] = seen.body[k] || { frames: 0, worst: 0, at: [] }; h.frames++; if (d >= h.worst) { h.worst = +d.toFixed(2); h.at = [+x.toFixed(2), +y.toFixed(2)]; } };
        // the picture's own rectangle on the stage, turned as the sprite is: much cheaper than asking the renderer, and the pictures are cut to the figure
        const drawn = t => { const c = t.getCurrentCostume(), k = t.size / 100, a = (90 - t.direction) * Math.PI / 180, C = Math.cos(a), N = Math.sin(a); return { p: [0, c.size[0]].flatMap(px => [0, c.size[1]].map(py => { const u = (px - c.rotationCenterX) * k, w = (c.rotationCenterY - py) * k; return [t.x + u * C - w * N, t.y + u * N + w * C]; })), axes: [[C, N], [-N, C]] }; };
        const bodies = (L, X, Y, G, B, is, step) => {
            const black = L('Black') < 60, V = ['VhX', 'VhY', 'VhH', 'VhL', 'VhW'].map(L), fix = L('PFix'), cx = L('CamX'), cy = L('CamY'), ux = L('UX'), uy = L('UY'), n = +L('DT') / 30;
            const seenAt = (x, y) => Math.abs((x - cx) * ux) < 490 && Math.abs((y - cy) * uy) < 280, car = i => Math.hypot(X[i] - V[0][0], Y[i] - V[1][0]) < 2.6, door = i => Math.abs(X[i] - 42.5) < 1 && Y[i] > 125.9, lies = /^(fall_[3-6]|up_1)$/.test(fix[2]) && G[2] < 50;
            for (let i = 0; i < 6 && !black; i++) {
                const x = X[i], y = Y[i], a = was.G[i], b = G[i];
                if (a !== undefined && !was.black && seenAt(x, y)) {
                    const byCar = (i === 0 || i === 2) && car(i);
                    if (a < 60 && b >= 97 && !byCar) note('gone in view', i, 1, step, is, x, y); if (a >= 97 && b < 97 && !byCar && !door(i)) note('there from nowhere', i, 1, step, is, x, y);
                    if (i > 2 && b > 10 && b < 97) note('fades in view', i, b, step, is, x, y); const d = Math.hypot(x - was.X[i], y - was.Y[i]); if (a < 60 && b < 60 && d > (/^fall/.test(fix[i]) ? 14 : 7.5) * n + .02) note('jumps', i, d, step, is, x, y);
                }
                if (b > 60) continue;
                B[0].forEach((_, j) => { const d = Math.min(x - B[0][j], B[2][j] - x, y - B[1][j], B[3][j] - y) + ROOM; if (d > 0 && !door(i)) note('in a solid thing (' + B.map(q => q[j]) + ')', i, d, step, is, x, y); });
                V[0].forEach((_, j) => { if (!V[3][j]) return; const h = V[2][j] * Math.PI / 180, dx = x - V[0][j], dy = y - V[1][j], f = Math.abs(dx * Math.sin(h) + dy * Math.cos(h)), r = Math.abs(dx * Math.cos(h) - dy * Math.sin(h)), d = Math.min(V[3][j] - f, V[4][j] - r) + ROOM; if (d > 0) note('in ' + ['his car', 'the cruiser', 'the van', 'traffic', 'traffic', 'traffic'][j], i, d, step, is, x, y);
                    if (i === 2 && lies) for (const [px, py] of [[-1.5, 0], [-1, .6], [-1, -.6], [0, 0], [1.4, .3], [1.4, -.3]]) { const ex = dx + px, ey = dy + py; if (Math.abs(ex * Math.sin(h) + ey * Math.cos(h)) < V[3][j] && Math.abs(ex * Math.cos(h) - ey * Math.sin(h)) < V[4][j]) note('lies under ' + (j ? 'a vehicle' : 'his car'), i, 1, step, is, x, y); } });
                for (let j = i + 1; j < 6; j++) if (G[j] < 60) { const d = Math.hypot((x - X[j]) / 1.19, (y - Y[j]) / 1.41); if (d < .97) note('in ' + NAMES[j], i, 1 - d, step, is, x, y); }
                if (lies && i !== 2 && x > X[2] - 1.8 && x < X[2] + 1.7 && Math.abs(y - Y[2]) < .9) note('stands on Ray', i, 1, step, is, x, y);
            }
            if ((step === 5 || step === 6) && !black && L('Anim') !== 'shove') {                                                        // the crew and Ray as they are drawn: arms and strides reach further than the bodies
                const own = t => Object.values(t.variables).reduce((o, q) => (o[q.name] = q.value, o), {}), R = rt.targets.filter(t => !t.isOriginal && t.visible && t.sprite.name === 'People').map(t => [own(t), t]).filter(([o]) => +o.P === 2 && +o.W > 2).map(([o, t]) => [+o.W - 1, drawn(t)]);
                for (const [i, a] of R) for (const [j, b] of R) if (i < j && !apart(a, b, 7)) note('is drawn over ' + NAMES[j], i, 1, step, is, X[i], Y[i]);
            }
            was.G = [...G]; was.X = [...X]; was.Y = [...Y]; was.black = black;
        };
        rt.on('AFTER_EXECUTE', () => {
            seen.frames++; if (S.get('Area') !== 2 || S.get('Loading') > 0) return; seen.clones = Math.max(seen.clones, rt._cloneCounter);
            const L = n => S.get(n), up = rt.targets.filter(t => !t.isOriginal && t.visible && t.effects.ghost < 90 && (t.sprite.name === 'Words' && /^(talk|find|after|nudge|say|ride|shout|obj|keys_|ask)/.test(name(t)) || t.sprite.name === 'Map' && name(t) === 'map2' || t.sprite.name === 'Drive Hud' && /^(card|turn)/.test(name(t))));
            if (up.some(t => say.test(name(t))) && up.some(t => /^obj/.test(name(t)))) seen.both++;
            { const n = S.get('Obj'), play = 'wipvg'.includes(S.get('IS') || '-') && !S.get('Paused'), k = n + ' ' + play, o = up.filter(t => /^obj/.test(name(t))), at = o.map(t => [t.x, t.y, t.size]) + ''; seen.since = k === seen.order ? seen.since + (S.get('Paused') ? 0 : 1) : 0; seen.order = k; if (seen.since === 20) seen.place = at;
              if (seen.since >= 20 && !S.get('Paused') && (o.length !== (play && n > 0 ? 1 : 0) || o.length && (name(o[0]) !== 'obj' + n || o[0].effects.ghost > 5 || at !== seen.place))) seen.blink[S.get('IS') + ' ' + n + ' ' + S.get('Word')] = (seen.blink[S.get('IS') + ' ' + n + ' ' + S.get('Word')] || 0) + 1; }
            if (seen.frames % 10 === 0) for (const a of up) for (const b of up) if (name(a) < name(b)) { const p = box(a), q = box(b); if (p.left < q.right && q.left < p.right && p.bottom < q.top && q.bottom < p.top) seen.touch[name(a) + ' on ' + name(b)] = (seen.touch[name(a) + ' on ' + name(b)] || 0) + 1; }
            const X = L('PX'), Y = L('PY'), G = L('PGh'), B = ['BoxX0', 'BoxY0', 'BoxX1', 'BoxY1'].map(L), is = L('IS'), step = L('Step');
            if (is === 'w') for (const i of [0, 2]) if (G[i] < 50 && (i === 0 || step === 8)) { const k = B[0].findIndex((_, j) => X[i] > B[0][j] - .3 && X[i] < B[2][j] + .3 && Y[i] > B[1][j] - .3 && Y[i] < B[3][j] + .3); if (k >= 0) seen.wall.push([i + 1, X[i], Y[i], k]); }
            if (is === 'w' && step === 8) { const d = Math.hypot((X[0] - X[2]) / 1.19, (Y[0] - Y[2]) / 1.41); if (d < .97) seen.meet.push([d, X[0], Y[0], X[2], Y[2]]); }
            bodies(L, X, Y, G, B, is, step);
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
    let lines = new Set(); const watch = async max => { for (let i = 0; i < max && await v('IS') === 'c'; i++) { const w = await v('Word'); if (w) lines.add(w); if (i === 6) await pauses('in a scene'); await g.step(15); } }; await watch(200); ok('every line of it was up', lines.size, 12);
    ok('Ray is in the car', [await v('IS'), await v('Step'), (await v('PGh')).slice(0, 1).concat((await v('PGh')).slice(2)), await v('DoorWord')], ['v', 6, [100, 100, 100, 100, 100], '']); await g.step(10); ok('order: take Ray home', await objective(), 'obj9');
    lines = new Set(); const r = await g.drive([[163.75, 104], [157, 109.6], [146, 109.75], [60, 109.75], [51, 111], [43, 112]], { top: 10, watch: ['Word'] }); r[1].forEach(([w]) => w && lines.add(w)); ok('they talked on the way', lines.size > 0, true);
    for (let i = 0; i < 80 && await v('IS') === 'v'; i++) { lines.add(await v('Word')); await g.step(10); } lines.delete(''); ok('about the gun in the glove box, and nothing else', [...lines].sort(), ['ride1', 'ride2', 'ride3', 'ride4', 'ride5']);
    ok('in front of the house', await v('IS'), 'c'); await watch(100); ok('both are out', [await v('IS'), await v('Step'), (await v('PGh'))[0], (await v('PGh'))[2], await v('Name')], ['w', 8, 0, 0, ['marcusgun', 'walt', 'ray', 'lot1', 'lot2', 'lot3']]); await g.step(30); ok('order: the porch', await objective(), 'obj10'); await pauses('in front of the house');
    ok('no way back into the car now', await v('Near'), 0); await hold(['a'], 45); await hold(['w'], 48); await hold(['d'], 40); ok('round the car, Ray behind', [(await at())[1] > 114, Math.hypot((await at())[0] - (await at(3))[0], (await at())[1] - (await at(3))[1]) < 5], [true, true]);
    ok('to the steps', await g.page.evaluate(() => { const s = gs; for (let f = 0; f < 600 && s.get('IS') === 'w'; f++) { const x = s.item('PX', 1), y = s.item('PY', 1); x < 42.3 ? s.keyDown('d') : s.keyUp('d'); x > 42.7 ? s.keyDown('a') : s.keyUp('a'); Math.abs(x - 42.5) < .4 || y < 115.5 ? s.keyDown('w') : s.keyUp('w'); s.step(1); } for (const k of 'wad') s.keyUp(k); return s.get('IS'); }), 'c');
    lines = new Set(); let gunOnGround = 0; for (let i = 0; i < 160 && await v('IS') === 'c'; i++) { lines.add(await v('Word')); gunOnGround = Math.max(gunOnGround, await v('GunOn')); await g.step(10); } ok('the police', [lines.has('say' + await beat('police')), gunOnGround, await v('GunOn')], [true, 1, 0]);
    ok('the paper is up', [await v('IS'), (await words()).includes('paper')], ['q', true]); await pauses('with the paper up'); await g.step(300); ok('and stays up', await v('IS'), 'q'); await g.press('e', 2, 3); ok('until it is put away', await v('IS'), 'c'); await watch(100);
    ok('the end card', [await v('IS'), (await words()).includes('card_end')], ['x', true]); await g.press('Enter', 2, 20); await g.ready(); await g.step(20); ok('back on the menu', [await v('Page'), ...await Promise.all(['Ground', 'Over', 'Street Cars', 'People', 'Drive Hud', 'Drive Sound', 'Props', 'Map', 'Words', 'Traffic'].map(x => g.cloneCount(x)))], ['s', 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]);
    const seen = await g.page.evaluate(() => window.seen); console.log('most clones in the street:', seen.clones); ok('clones', seen.clones < 220, true);
    ok('an order stays where it is while somebody speaks, and until there is a new one', [seen.both > 100, seen.blink], [true, {}]); ok('no words on other words, the map or the car card', seen.touch, {}); ok('nobody stands in a wall', seen.wall.slice(0, 3), []); ok('Ray and Marcus never touch', seen.meet.slice(0, 3), []); ok('no vehicle in another', seen.cars.slice(0, 3), []);

    });

    // ---- again: nothing is left over from the first night
    await part('replay', async () => {
    await g.street('after'); await g.pause(4); await g.step(20); await g.ready(); await g.step(20);
    await g.street('drive', false); ok('a new night is a new night', [await v('Step'), Math.round(await v('Cond')), Math.round(await v('Fuel')), Math.round(await v('CarX')), await v('Heard'), await v('CopLit'), await v('GunOn'), (await v('Name')).slice(0, 3), (await v('PGh')).slice(2)], [3, 84, 75, 24, 0, 0, 0, ['marcus', 'walt', 'ray'], [100, 100, 100, 100]]);

    });

    // ---- how it drives
    await part('handling', async () => { await g.street('drive');
    { const keys = async () => { const w = (await g.sprites('Words')).filter(s => s.clone && s.visible && /^keys_/.test(s.costume)); return w.length ? w[0].costume : ''; }; await g.drive([[34, 16.2], [60, 16.25]], { top: 9, stop: false }); ok('all the keys at first', await keys(), 'keys_movecar0'); await g.drive([[140, 16.25]], { top: 9, stop: false }); ok('then none on the move', await keys(), ''); await hold(['s'], 40); await hold([' '], 40); ok('standing: how to get out', await keys(), 'keys_car0'); await g.seconds(5); ok('standing about: all of them again', await keys(), 'keys_movecar0'); }
    await g.car(60, 16.25, 90); const x0 = await v('CarX'); await g.keyDown('w'); await g.step(60); const s2 = await v('Speed'); await g.step(90); const s5 = await v('Speed'); await g.keyUp('w'); ok('it gathers speed, less and less', [s2 > 5.5, s5 > s2 + 1.5, s5 < 14], [true, true, true]); await hold(['s'], 45); ok('brakes', await v('Speed') < s5 - 8 || await v('Vf') <= .5, true); await hold(['s'], 60); ok('then backs up', await v('Vf') < -1.5, true);
    const turned = async speed => { await g.car(162, 45, 0, speed); await g.keyDown('d'); await g.keyDown('w'); await g.step(24); const a = [await v('CarW'), await v('CarW') / 57.3 / await v('Speed')]; await g.keyUp('d'); await g.keyUp('w'); await g.step(2); return a; };
    const [, k3] = await turned(3), [, k12] = await turned(12); ok('the wheel turns it less the faster it goes', k3 > k12 * 1.6, true); await g.car(162, 45, 0, 10); await hold(['d', ' '], 14); ok('the handbrake lets it slide', await v('Slide') > .8, true);
    ok('worn out it is slower', await (async () => { const go = async c => { await g.car(60, 16.25, 90); await g.set('Cond', c); await hold(['w'], 100); return v('Speed'); }; const a = await go(90), b = await go(15); await g.set('Cond', 84); return a > b * 1.25; })(), true);
    await g.set('Fuel', 4.01); await g.car(60, 16.25, 90); await hold(['w'], 90); ok('an empty tank stops at reserve and does not strand him', [await v('Fuel'), await v('Speed') > 6], [4, true]); await g.set('Fuel', 75);
    await g.set('Step', 3); await g.set('Heard', 0); await g.car(24, 13.3, 90); await hold(['e'], 6); ok('E gets out', await g.until("get('IS')=='w'", 3), true); await g.step(12); ok('and says to get back in', await objective(), 'obj11'); const p0 = await at(); await put(24, 15.6); await hold(['s'], 40); ok('a parked car is solid', (await at())[1] > 14.5, true); await g.enter(); await g.car(60, 16.25, 90, 9); await g.press('e', 2, 2); ok('at speed E brakes first', await v('IS'), 'v'); ok('and then gets out', await g.until("get('IS')=='w'", 5), true); await g.enter();

    });

    // ---- the tank: three quarters full, down evenly with every metre wherever that is, still while the car stands, and enough for the whole night
    await part('fuel', async () => { await g.street('drive');
    // what the ring shows, in percent: its second arc ends where the fuel does
    await g.page.evaluate(() => { const arcs = [3.125, 6.25, 12.5, 25, 50]; window.ring = first => { const a = vm.runtime.targets.filter(t => !t.isOriginal && t.visible && t.sprite.name === 'Drive Hud' && /^arc/.test(t.getCurrentCostume().name) && +Object.values(t.variables).find(q => q.name === 'K').value >= first && +Object.values(t.variables).find(q => q.name === 'K').value < first + 2); const n = arcs[a[0].getCurrentCostume().name[3] - 1], turn = Math.max(...a.map(t => (t.direction - 90 + 360) % 360)) / 3.6; return a.length === 2 && turn <= n + .01 ? n + turn : -1; }; });
    const ring = first => g.page.evaluate(f => +window.ring(f).toFixed(2), first); ok('three quarters at the start', [await v('Fuel'), await ring(11), await ring(9)], [75, 75, 84]); await g.seconds(20); ok('nothing used while he stands', [await v('Fuel'), await ring(11)], [75, 75]);
    ok('both rings show what is left, all the way down', await g.page.evaluate(() => { const out = [], s = gs, was = [s.get('Cond'), s.get('Fuel')]; for (let p = 100; p >= 4; p -= 1.7) { s.set('Cond', p); s.set('Fuel', p); s.step(1); if (Math.abs(ring(9) - p) > .05 || Math.abs(ring(11) - p) > .05) out.push([p, ring(9), ring(11)]); } s.set('Cond', was[0]); s.set('Fuel', was[1]); s.step(1); return out; }), []);
    for (const [name, x, y, h, points] of [['along Gant Avenue', 24, 16.25, 90, [[60, 16.25], [136, 16.25]]], ['up Halloran Street', 163.75, 24, 0, [[163.75, 60], [163.75, 98]]], ['down Alder Street', 150, 109.75, 270, [[100, 109.75], [52, 109.75]]]]) {
        await g.set('Step', 6); await g.set('RdI', 99); await g.set('Fuel', 75); await g.car(x, y, h); await g.step(3);
        await g.page.evaluate(() => { window.trip = { m: 0, at: null, mark: 0, from: ring(11), parts: [] }; if (!window.tripOn) { window.tripOn = true; vm.runtime.on('AFTER_EXECUTE', () => { const t = window.trip, p = [+gs.get('CarX'), +gs.get('CarY')]; if (gs.get('IS') !== 'v') return; if (t.at) t.m += Math.hypot(p[0] - t.at[0], p[1] - t.at[1]); t.at = p; if (t.m > t.mark + 10) { const r = ring(11); t.parts.push((t.from - r) / (t.m - t.mark)); t.from = r; t.mark = t.m; } }); } });
        await g.drive(points, { top: 9, stop: false }); const t = await g.page.evaluate(() => window.trip.parts); ok('the ring goes down evenly ' + name, [t.length > 5, t.every(p => p > .06 && p < .1)], [true, true]); }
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

    // ---- whose house: his own until Ray is in the car, then Ray's. Driving past the alley or going to either house without Ray changes nothing: the way leads back to him
    await part('past', async () => { await g.street('drive'); const way = async () => { await g.step(12); const n = await v('RtN'); return [await objective(), Math.round((await v('RtX'))[n - 1]), Math.round(await v('GoalX')), Math.round(await v('GoalY'))]; }, dot = async () => { const d = (await shown('Map')).find(s => s.costume === 'dot1'); return [Math.round(d.x), Math.round(d.y)]; };
    ok('home is his own house, at the far end of Alder Street', await way(), ['obj7', 18, 18, 106]); const own = await dot(); await g.car(100, 16.25, 90); ok('from anywhere before the shout', await way(), ['obj7', 18, 18, 106]);
    await g.car(152, 16.25, 90, 5); await g.step(5); await g.until("get('Word')==''", 5); await g.car(163.75, 40, 0, 9); const north = await way(); ok('then the alley', north, ['obj8', 162, 164, 57]);
    await g.drive([[163.75, 57], [163.75, 100], [157, 109.6], [60, 109.75], [24, 107]], { top: 10 }); ok('he can drive past and up to his own house: nothing happens there', [await v('IS'), await v('Step'), await v('Word'), Math.hypot(await v('CarX') - 17.6, await v('CarY') - 106.25) < 9, await v('Speed') < 1.2], ['v', 4, '', true, true]); ok('the way leads back to the alley', await way(), ['obj8', 162, 164, 57]);
    await g.seconds(6); ok('standing there neither', [await v('IS'), await v('Step')], ['v', 4]); await g.car(42.5, 112, 270); await g.seconds(3); ok('nor at Ray\'s', [await v('IS'), await v('Step')], ['v', 4]); await g.press('e', 2, 2); await g.until("get('IS')=='w'", 3); await put(42.5, 122.3); await g.step(20); ok('nor on his porch on foot', [await v('IS'), await v('Step'), await v('PGh').then(p => p.slice(2))], ['w', 4, [0, 0, 0, 0]]);
    await put(42.5, 113.9); await g.enter(); ok('the alley is still the order', await way(), ['obj8', 162, 164, 57]); await g.car(160.25, 75, 180, 6); await g.drive([[160.25, 58]], { top: 7 }); ok('coming back down the street he finds Ray', await g.until("get('IS')=='c'", 4), true); await g.step(20); await g.press('Escape', 2, 2); await g.until("get('IS')=='v'", 5);
    ok('from now on it is Ray\'s house', await way(), ['obj9', 43, 43, 112]); const his = await dot(); ok('and the two are apart on the map', own[0] < his[0] - 15 && own[1] < his[1], true); await g.set('RdI', 99); await g.car(24, 107, 270); await g.seconds(2); ok('his own house is no end to it either', [await v('IS'), await v('Step')], ['v', 6]);
    // the place itself: the lane in front of the house is free, and he can turn round there and leave
    await g.set('Cond', 84); await g.car(40, 106.25, 270); await g.drive([[17.6, 106.25]], { top: 5 }); ok('a car can stop at his house', [Math.abs(await v('CarX') - 17.6) < 2.5, Math.abs(await v('CarY') - 106.25) < 1, Math.round(await v('Cond'))], [true, true, 84]);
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

    // ---- everybody a scene moves keeps clear of everything, wherever the player stopped and however he hurries the scene along, and walks out of sight instead of vanishing
    await part('walkers', async () => {
    const clean = async name => ok('bodies: ' + name, await g.page.evaluate(() => { const b = window.seen.body; window.seen.body = {}; return b; }), {}), reset = () => g.page.evaluate(() => { window.seen.body = {}; window.seen.was.G = []; });
    const run = async (how, max = 2600) => { for (let i = 0; i < max && await v('IS') === 'c'; i += 5) { if (how === 'hurry') await g.press('e', 2, 3); else if (how === 'slow') await g.slowStep(5); else await g.step(5); } };
    // back to a moment in the street without a new start: everybody away, the step and the scene as they are then
    const back = async (step, is, ghosts) => { for (const [n, x] of [['Step', step], ['IS', is], ['Out', 0], ['Heard', 0], ['Word', ''], ['Anim', ''], ['Hint', ''], ['Black', 100], ['Skip', 0], ['Cut', 0], ['PGh', ghosts], ['TgV', [0, 0, 0, 0, 0, 0]], ['PFix', ['', '', '', '', '', '']], ['RdI', 99], ['GunOn', 0], ['CopLit', 0], ['CopGo', 0], ['VX', 0], ['VY', 0], ['DoorWord', '']]) await g.set(n, x); };
    const alley = async (x, y, h) => { await back(3, 'v', [100, 100, 100, 100, 100, 100]); await g.car(162.5, 30, 0); await g.step(4); await g.car(x, y, h); await reset(); if (!(await g.until("get('IS')=='c'", 6))) throw new Error('no scene at ' + [x, y]); };
    await g.street('drive');
    for (const [x, y, h, how, then] of [[163.75, 57, 0, 'watch', 'stay'], [163.75, 51.4, 0, 'hurry', 'go'], [163.75, 59.9, 0, 'hurry', 'go'], [165.9, 57.4, 8, 'hurry', 'go'], [163.75, 62.6, 0, 'hurry', 'stay'], [160.25, 58, 180, 'watch', 'go'], [167.4, 61.5, 60, 'hurry', 'chase'], [163.75, 57, 0, 'slow', 'go']]) {
        await alley(x, y, h); if (how === 'slow') await g.slow(100); await run(how); ok('the scene is over', [await v('IS'), await v('Step')], ['v', 6]);
        if (then === 'stay') await g.step(300); if (then === 'go') await hold(['w'], 150); if (then === 'chase') { await g.drive([[165, 61.4], [170, 61.6], [181, 61.6]], { top: 7, limit: 8 }); await g.step(120); } if (how === 'slow') await g.slow(0);
        await clean('the alley from ' + [x, y, h, how, then]); }
    await back(3, 'v', [100, 100, 100, 100, 100, 100]); await g.car(163.75, 40, 0); await g.step(3); await g.press('e', 2, 2); await g.until("get('IS')=='w'", 4); await g.setItem('PX', 1, 168.9); await g.setItem('PY', 1, 57.6); await g.step(2); await reset(); await hold(['w'], 25); ok('on foot', await v('IS'), 'c'); await run('hurry'); await g.step(60); await clean('the alley on foot');
    for (const [x, y, h, how] of [[42.5, 112, 270, 'watch'], [47, 110.4, 262, 'hurry'], [38, 108.4, 90, 'hurry']]) { await back(6, 'v', [100, 100, 100, 100, 100, 100]); await g.car(x, y, h, .5); await reset(); if (!(await g.until("get('IS')=='c'", 6))) throw new Error('no arrival'); await run(how); await g.step(40); await clean('in front of the house from ' + [x, y, h, how]); }
    // up to the porch from anywhere in the yard, Ray close behind, far behind or still outside the fence (then he has the way through the gate before him)
    const yard = async () => { await back(8, 'w', [0, 100, 0, 100, 100, 100]); await g.car(42.5, 112, 270); await g.set('VhX', [42.5, 25.05, 59.7, 0, 0, 0]); await g.set('VhY', [112, 103.2, 103.3, 0, 0, 0]); };
    const porch = async (x, y, x3, y3) => { for (const [i, a, b] of [[1, x, y], [3, x3, y3]]) { await g.setItem('PX', i, a); await g.setItem('PY', i, b); } await g.set('CamX', x); await g.set('CamY', y); await g.set('TrX', y3 < 117.8 ? [42.5, 42.5] : []); await g.set('TrY', y3 < 117.8 ? [116.2, 118.6] : []); await g.step(2); await reset(); await hold(['w'], 18); ok('at the steps', await v('IS'), 'c'); };
    for (const [x, x3, y3, how] of [[42.5, 42.5, 118.8, 'watch'], [40.2, 42.4, 117.6, 'hurry'], [44.7, 43.6, 119, 'hurry'], [42.6, 45.4, 114.6, 'hurry'], [44.6, 41.4, 119.8, 'hurry'], [41.6, 41.5, 115.2, 'slow']]) {
        await yard(); await porch(x, 120.6, x3, y3); if (how === 'slow') await g.slow(100); await run(how); ok('the paper', await v('IS'), 'q'); await g.step(30); await g.press('e', 2, 2); await run(how); if (how === 'slow') await g.slow(0); await clean('the porch, Marcus from ' + x + ', Ray from ' + [x3, y3, how]); }
    // and Ray anywhere near him as he comes to the steps, beside him, on his other side, or nearly in his way
    for (const [x, x3, y3] of [[44.5, 42.7, 120.9], [44.7, 42.9, 121.2], [40.2, 42.0, 121.2], [40.4, 42.6, 120.3], [42.5, 40.9, 121.1], [42.6, 44.2, 121.2], [41.5, 39.9, 120.9], [43.4, 41.2, 120.6]]) { await yard(); await porch(x, 121.2, x3, y3); await g.step(75); await clean('to the steps, Marcus from ' + x + ', Ray from ' + [x3, y3]); }
    });

    // ---- mouse
    await part('mouse', async () => {
    await g.street('street'); await put(24, 15.3); await g.step(20); const px = async (x, y) => [480 + (x - await v('CamX')) * await v('UX'), 270 - (y - await v('CamY')) * await v('UY')]; await g.click(...await px(24, 13.3)); ok('click on the car gets in', await g.until("get('IS')=='v'", 3), true); await g.car(60, 16.2, 90); await g.step(20);
    await g.call('mouse', 300, 0, true); await g.step(60); ok('holding the button drives there', await v('Speed') > 3, true); await g.call('mouse', 300, 0, false); await g.step(2); await g.click(...await px(await v('CarX'), await v('CarY'))); ok('click on the car gets out', await g.until("get('IS')=='w'", 5), true);
    });

    // ---- leave in the middle
    await part('leave', async () => {
    await g.street('alley'); await g.pause(4); await g.step(20); await g.ready(); await g.step(20); ok('quitting in a scene cleans up', [await v('Page'), await v('IS'), await g.cloneCount('People'), await g.cloneCount('Ground')], ['s', '', 0, 0]);
    const last = await g.page.evaluate(() => window.seen); ok('still no order that comes and goes, no words on words, no body in a body', [last.blink, last.touch, last.meet.slice(0, 3), last.wall.slice(0, 3)], [{}, {}, [], []]);
    });

    ok('no errors', [await g.errors(), g.pageErrors], [[], []]);
    console.log(fails ? fails + ' of ' + n + ' FAILED' : 'all ' + n + ' passed'); await g.close(); process.exit(fails ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
