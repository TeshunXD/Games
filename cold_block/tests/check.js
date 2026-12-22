#!/usr/bin/env node
// Plays the menu in the TurboWarp player with keys and mouse and checks what it does.   node check.js
const { open } = require('./session');
const TILE = [[196, 200], [498, 200], [196, 380], [498, 380], [790, 280]];
let fails = 0, n = 0;
const ok = (name, got, want) => { n++; const g = JSON.stringify(got), w = JSON.stringify(want); if (g !== w) { fails++; console.log('FAIL', name, 'got', g, 'want', w); } };

(async () => {
    const g = await open({ scale: 1 });
    const sel = () => g.get('Sel'), page = () => g.get('Page');
    const menu = async (k, on = true) => (await g.sprites('Menu', { K: k })).filter(s => s.clone && s.visible === on);
    const shown = async () => (await g.sprites('Menu')).filter(s => s.clone && s.visible).map(s => s.costume);
    const vol = name => g.page.evaluate(n => (n ? vm.runtime.getSpriteTargetByName(n) : vm.runtime.getTargetForStage()).volume, name);
    const ghost = (sprite, pick) => g.page.evaluate(([s, p]) => vm.runtime.targets.filter(t => t.sprite.name === s && t.visible && t.getCostumes()[t.currentCostume].name === p).map(t => Math.round(t.effects.ghost))[0], [sprite, pick]);

    // New Game leads into the intro (tests/intro.js plays it); here only the way in and the way back matter
    const inIntro = async () => (await g.until("get('IS')=='t'", 4)) && (await g.sprites('Words')).some(s => s.clone && s.visible && s.costume === 'title');
    const leaveIntro = async () => { await g.until("get('Hint')=='keys_title'", 9); await g.step(3); await g.press('Enter', 2, 50); await g.press('Escape', 2, 6); await g.press('Escape', 2, 6); await g.press('Enter', 2, 20); await g.ready(); await g.step(12); };
    await g.boot();
    ok('starts on Story / New Game', [await page(), await sel()], ['s', 1]);

    // ---- keyboard across the uneven grid
    for (const [key, want] of [['ArrowRight', 2], ['ArrowRight', 5], ['ArrowRight', 5], ['ArrowLeft', 2], ['ArrowDown', 4], ['ArrowRight', 5], ['ArrowLeft', 4], ['ArrowLeft', 3], ['ArrowLeft', 3], ['ArrowUp', 1], ['ArrowUp', 1],
        ['s', 3], ['d', 4], ['w', 2], ['a', 1]]) { await g.tap(key); ok('nav ' + key, await sel(), want); }
    await g.keyDown('ArrowRight'); await g.seconds(1.2); await g.keyUp('ArrowRight'); await g.step(3); ok('held key repeats', await sel(), 5);

    // ---- every tile by key, and back
    for (const [i, p] of [[2, 's'], [3, 'o'], [4, 'p'], [5, 'e']]) {
        for (const [go, back] of [['Enter', 'Escape'], [' ', 'Backspace']]) {
            await g.set('Sel', i); await g.tap(go); await g.step(40); ok('open tile ' + i + ' with ' + JSON.stringify(go), await page(), p);
            if (p !== 's') { await g.tap(back); ok('back from ' + p + ' with ' + back, [await page(), await sel()], ['s', i]); }
        }
    }
    for (const key of ['Enter', ' ']) { await g.set('Sel', 1); await g.tap(key); ok('New Game with ' + JSON.stringify(key) + ' opens the intro', [await inIntro(), await page()], [true, 'h']); await leaveIntro(); ok('and leaving it comes back', [await page(), await sel()], ['s', 1]); }
    // ---- mouse: hover selects, click opens, the Back hint returns
    for (let i = 1; i <= 5; i++) { await g.move(...TILE[i - 1]); ok('hover tile ' + i, await sel(), i); }
    await g.click(...TILE[0]); ok('click New Game opens the intro', await inIntro(), true); await leaveIntro();
    for (const [i, p] of [[2, 's'], [3, 'o'], [4, 'p'], [5, 'e']]) {
        await g.click(...TILE[i - 1]); await g.step(40); ok('click tile ' + i, await page(), p);
        if (p !== 's') { await g.click(875, 491); ok('click Back on ' + p, await page(), 's'); }
    }
    await g.move(498, 380); await g.click(870, 491); ok('click Select hint opens the selected tile (moving there re-selects nothing)', await page(), 'p'); await g.tap('Escape');
    // a resting pointer must not fight the keys
    await g.move(...TILE[0]); await g.tap('ArrowRight'); await g.step(20); ok('resting mouse leaves key selection alone', await sel(), 2);
    ok('Continue locked: note shown, tile dimmed', [(await shown()).includes('labels0'), await ghost('Menu', 'tile2')], [true, 12]);

    // ---- tabs
    await g.tap('e'); ok('E opens The City', [await page(), (await shown()).includes('tabs_c0')], ['c', true]); await g.tap('q'); ok('Q returns', [await page(), (await shown()).some(c => /^tabs_s/.test(c))], ['s', true]);
    await g.click(190, 80); ok('click The City tab', await page(), 'c'); await g.click(94, 80); ok('click Story tab', await page(), 's');
    await g.move(190, 80); ok('tab hover state', (await shown()).includes('tabs_s2'), true);

    // ---- The City: arrows reach every place, hover picks each one
    await g.tap('e'); const seen = new Set([1]), todo = [1];
    while (todo.length) { const from = todo.shift(); for (const key of ['ArrowUp', 'ArrowRight', 'ArrowDown', 'ArrowLeft']) { await g.set('SelD', from); await g.press(key, 2, 2); const to = await g.get('SelD'); if (!seen.has(to)) { seen.add(to); todo.push(to); } } }
    ok('arrows reach all 10 places', seen.size, 10);
    const hits = { p: await g.get('HitP'), a: await g.get('HitA'), x0: await g.get('HitX0'), x1: await g.get('HitX1'), y0: await g.get('HitY0'), y1: await g.get('HitY1') };
    const mid = a => { const i = hits.a.findIndex((v, k) => v === a && hits.p[k] === (a[0] === 'd' ? 'c' : 'e')); return [(hits.x0[i] + hits.x1[i]) / 2 + 480, 270 - (hits.y0[i] + hits.y1[i]) / 2]; };
    for (let i = 1; i <= 10; i++) { await g.move(...mid('d' + i)); const c = await shown(); ok('hover place ' + i, [await g.get('SelD'), c.includes('card' + i), c.includes('spot' + i + '_1'), c.includes('ctx_c' + i), c.includes('seen0')], [i, true, true, true, true]); }
    await g.setItem('Places', 10, 1); await g.move(...mid('d1')); await g.move(...mid('d10')); await g.step(3); ok('visited badge reads the Places list', (await shown()).includes('seen1'), true); await g.setItem('Places', 10, 0);
    await g.tap('Escape'); ok('Esc leaves The City', await page(), 's');

    // ---- six frames a second: pages still arrive whole
    await g.slow(140); const slowTap = async key => { await g.call('keyDown', key); await g.slowStep(2); await g.call('keyUp', key); await g.slowStep(45); };
    for (const [i, p, part] of [[3, 'o', 'page_o'], [4, 'p', 'page_p'], [5, 'e', 'page_e']]) {
        await g.set('Sel', i); await slowTap('Enter');
        ok('slow machine: ' + p + ' arrives whole', [await page(), (await shown()).some(c => c.startsWith(part))], [p, true]);
        await slowTap('Escape'); ok('slow machine: back from ' + p, [await page(), (await shown()).includes('tabs_s0')], ['s', true]);
    }
    await g.set('Sel', 1); await slowTap('Enter'); ok('slow machine: the intro arrives with the menu gone', [await inIntro(), await shown()], [true, []]); await g.slow(0); await leaveIntro(); ok('slow machine: and back', [await page(), (await shown()).includes('tabs_s0')], ['s', true]);
    await g.slow(0);

    // ---- Settings: keys, mouse, and the real effect of each
    await g.set('Sel', 5); await g.tap('Enter');
    ok('defaults applied', [await vol(''), await vol('City Sound'), await vol('Clicks')], [49, 30, 56]);
    await g.tap('ArrowLeft'); ok('Music down by key', [await g.item('Settings', 1), await vol('')], [6, 42]);
    await g.click(400 + 196, mid('v1')[1]); ok('Music full by mouse', [await g.item('Settings', 1), await vol('')], [10, 70]);
    await g.click(400 + 1, mid('v2')[1]); ok('City sound off by mouse', [await g.get('Row'), await g.item('Settings', 2), await vol('City Sound')], [2, 0, 0]);
    await g.tap('ArrowDown'); await g.tap('ArrowRight'); ok('Menu sounds up', [await g.item('Settings', 3), await vol('Clicks')], [8, 64]);
    await g.tap('ArrowDown'); const shade = []; await g.setItem('Settings', 4, 1);
    for (let i = 1; i <= 5; i++) { await g.tap('ArrowRight'); const s = (await g.sprites('Shade'))[0]; shade.push([await g.item('Settings', 4), s.visible, s.visible ? s.costume : '']); }
    ok('Brightness steps change the sheet', shade, [[2, true, 'dark'], [3, false, ''], [4, true, 'light'], [5, true, 'light'], [5, true, 'light']]);
    await g.tap('ArrowDown'); const pos = async () => { const o = (await g.sprites('Glow')).filter(s => s.visible).map(s => [s.x, s.y]); return JSON.stringify(o); };
    let a = await pos(); await g.seconds(1); ok('background drifts with full motion', a !== await pos(), true);
    await g.tap('Enter'); ok('Motion reduced with Enter', await g.item('Settings', 5), 2); await g.step(4); a = await pos(); const l = await ghost('Menu', 'lite5'); await g.seconds(1);
    ok('reduced motion holds background and lights still', [a === await pos(), l === await ghost('Menu', 'lite5')], [true, true]);
    await g.click(400 + 180, mid('v6')[1]); ok('Highlight by mouse', [await g.item('Settings', 6), (await shown()).includes('rowbar2')], [2, true]);
    await g.tap('Escape'); ok('outline takes the highlight color', (await shown()).includes('ring3_2'), true);
    await g.set('Sel', 1); await g.press('Enter', 2, 14); ok('no train with reduced motion', await g.cloneCount('Train'), 0); await g.ready(); ok('still reaches the intro', [await inIntro(), await page()], [true, 'h']);
    await leaveIntro(); ok('intro clears', [await g.cloneCount('Words'), await page()], [0, 's']);
    await g.set('Sel', 5); await g.tap('Enter'); await g.click(...mid('r7')); ok('Reset puts all back', await g.get('Settings'), [7, 6, 7, 3, 1, 1]); ok('and applies it', [await vol(''), (await g.sprites('Shade'))[0].visible], [49, false]); await g.tap('Escape');
    await g.set('Sel', 1); await g.press('Enter', 2, 12); ok('train crosses with full motion', await g.cloneCount('Train') > 0, true); await g.ready(); await g.step(45); ok('train gone, intro up', [await g.cloneCount('Train'), await page()], [0, 'h']); await leaveIntro();

    // ---- the screens read real state
    const read = async () => { const G = '0123456789/$hm '; const c = await g.get('SlotC'), y = await g.get('SlotY'); const rows = {}; c.forEach((s, i) => { const m = /^g\d_(\d+)$/.exec(s); if (m) rows[y[i]] = (rows[y[i]] || '') + G[m[1] - 1]; }); return Object.keys(rows).map(Number).sort((p, q) => q - p).map(k => rows[k]); };
    await g.set('Sel', 4); await g.tap('Enter'); ok('Progress starts empty', await read(), ['0', '0', '0 / 24', '0 / 10', '$0', '0h 00m']); await g.tap('Escape');
    await g.set('Progress', [3, 12, 1840, 135]); for (const i of [1, 4, 7]) await g.setItem('Places', i, 1); for (const i of [2, 24]) await g.setItem('Frames', i, 1);
    await g.tap('Enter'); ok('Progress reads the lists', await read(), ['3', '12', '2 / 24', '3 / 10', '$1840', '2h 15m']); ok('place ticks', (await shown()).filter(c => c === 'tick').length, 3); if (process.env.CB_SHOT) await g.shot(process.env.CB_SHOT + '/state_progress.png'); await g.tap('Escape');
    ok('badge on the menu', await read(), ['2h 15m']); await g.set('Sel', 3); await g.tap('Enter'); ok('Collectibles reads the list', [await read(), (await shown()).filter(c => /^frame/.test(c))], [['2 / 24'], ['frame2', 'frame24']]); if (process.env.CB_SHOT) await g.shot(process.env.CB_SHOT + '/state_collect.png'); await g.tap('Escape');
    // ---- with a save, Continue wakes up
    await g.page.evaluate(() => { const v = Object.values(vm.runtime.getTargetForStage().variables).find(v => v.name === 'HasSave'); v.value = 1; vm.greenFlag(); }); await g.step(4); await g.ready(); await g.step(12);
    ok('with a save the menu opens on Continue', [await sel(), (await shown()).includes('labels1'), (await shown()).includes('ctx_s2'), await ghost('Menu', 'tile2')], [2, true, true, 0]);
    if (process.env.CB_SHOT) await g.shot(process.env.CB_SHOT + '/state_saved.png');
    await g.tap('Enter'); await g.step(40); ok('Continue goes on to the game', await page(), 'h');
    ok('runtime errors', [await g.errors(), g.pageErrors], [[], []]);
    console.log(fails ? fails + ' of ' + n + ' checks FAILED' : 'all ' + n + ' checks passed', '| clones', await g.cloneCount());
    await g.close(); process.exit(fails ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
