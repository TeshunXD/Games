#!/usr/bin/env node
// Saves the screens at 2x (1920x1080) to ../screenshots.   node shots.js [folder] [opening|menu]
const path = require('path'), { open, save, ROOT } = require('./session');
(async () => {
    const [folder, only] = [process.argv[2] || path.join(ROOT, 'screenshots'), process.argv[3]], g = await open({ scale: 2, store: { save1: save('Teshun', 181299, 2026, 1, 11), save2: save('Mika', 8044, 2026, 3, 2), last: 1 } }), shot = n => g.shot(path.join(folder, n + '.png'));
    if (only !== 'menu') { await g.boot(); for (const [t, n] of [[.3, 'loading'], [.75, 'shutters'], [5, 'credits_1'], [6.7, 'credits_2'], [9.6, 'credits_3'], [13.82, 'hit_1'], [13.9, 'hit_2'], [16, 'title'], [21, 'subtitle']]) { await g.to(t); await shot('opening_' + n); }
        for (const k of ['a', 'b', 'c']) { await g.until('get("T") > 24.4 && get("SmOn") > 0 && get("T") - get("SmT") > 0.3 && get("SmOn") != ' + (g.last || 0), 20); g.last = await g.get('SmOn'); await shot('title_' + k); } }
    if (only !== 'opening') { await g.menu(); await shot('menu'); await g.press('ArrowRight'); await shot('menu_new_game_chosen'); await g.press('ArrowLeft'); await g.press('Enter'); await shot('more_adventures'); await g.press('Escape'); await g.press('ArrowRight'); await g.press('Enter'); await g.type('Rin'); await shot('name');
        await g.press('Enter', 60); await shot('adventure'); await g.press('Enter', 60); await g.press('ArrowRight'); await g.press('Enter'); await g.type('Bo'); await g.press('Enter'); await shot('replace_which'); await g.press('Enter'); await shot('replace_sure'); await g.store({}); await g.load(); await g.menu(); await shot('menu_first_time'); }
    console.log('errors', JSON.stringify([await g.errors(), g.pageErrors])); await g.close();
})().catch(e => { console.error(e); process.exit(1); });
