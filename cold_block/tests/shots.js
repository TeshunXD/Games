#!/usr/bin/env node
// Saves every screen at 2x (1920x1080) to ../screenshots.   node shots.js [folder]
const path = require('path');
const { open, ROOT } = require('./session');
(async () => {
    const g = await open({ scale: 2 }), dir = path.resolve(process.argv[2] || path.join(ROOT, 'screenshots')), shot = n => g.shot(path.join(dir, n + '.png'));
    const visit = async (sel, name) => { await g.set('Sel', sel); await g.tap('Enter'); await g.step(40); await shot(name); await g.tap('Escape'); await g.step(20); };
    await g.boot(); await g.step(20); await shot('menu');
    await g.set('Sel', 4); await g.tap('ArrowRight'); await g.step(20); await shot('menu_settings_selected');
    await g.tap('e'); await g.step(20); await shot('city');
    await g.set('SelD', 9); await g.tap('ArrowDown'); await g.step(6); await shot('city_outside'); await g.tap('Escape');
    await visit(3, 'collectibles'); await visit(4, 'progress'); await visit(5, 'settings');
    // the intro, stage by stage
    const until = async (e, s) => { if (!(await g.until(e, s))) throw new Error('never: ' + e); }, put = async (x, y, f = 70) => { await g.setItem('PX', 1, x); await g.setItem('PY', 1, y); await g.step(f); };
    await g.set('HasTab', 1);                                                          // the prompts as the packaged page shows them
    await g.set('Sel', 1); await g.press('Enter', 2, 2); await until("get('Hint')=='keys_title'", 9); await g.step(3); await shot('intro_1_title');
    await g.press('Enter', 2, 60); for (let i = 1; i < 7; i++) await g.press('Enter', 2, 8); await g.step(30); await shot('intro_2_talk'); await g.press('Escape', 2, 4); await g.step(70);
    await g.keyDown('ArrowLeft'); await g.step(95); await shot('intro_3_walk'); await g.keyUp('ArrowLeft');
    await g.pause(); await shot('pause'); await g.press('ArrowDown', 2, 2); await g.press('Enter', 2, 4); await shot('controls'); await g.press('\t', 2, 4);
    await put(21.65, 3.2); await g.press('e', 2, 45); await shot('intro_4_search'); await g.press('Enter', 2, 4); await put(15, 3.2); await g.press('e', 2, 60);
    const at = await g.get('PostOf'); for (const i of [0, 1]) { const w = await g.get('Wire'); await g.press('Enter', 2, 3); for (let t = 0; t < 4 && await g.get('Post') !== at[w - 1]; t++) await g.press('ArrowDown', 2, 2); await g.press('Enter', 2, 4); }
    const w = await g.get('Wire'), row = [142, 216, 290, 364]; await g.call('mouse', -105, 254 - row[w - 1], true); await g.step(3); await g.call('mouse', 70, 270 - (row[w - 1] + row[at[w - 1] - 1]) / 2, true); await g.step(12); await shot('intro_5_wires'); await g.call('mouse', 160, 270 - row[at[w - 1] - 1], true); await g.step(10); await g.call('mouse', 160, 270 - row[at[w - 1] - 1], false); await g.step(4);
    const l = await g.get('Wire'); await g.press('Enter', 2, 3); for (let t = 0; t < 4 && await g.get('Post') !== at[l - 1]; t++) await g.press('ArrowDown', 2, 2); await g.press('Enter', 2, 4);
    await until("get('Word')=='after'", 20); await g.step(40); await shot('intro_6_line_back'); await until("get('IS')=='x'", 12); await g.step(6); await shot('intro_7_end');
    console.log('errors', JSON.stringify([await g.errors(), g.pageErrors])); await g.close();
})().catch(e => { console.error(e); process.exit(1); });
