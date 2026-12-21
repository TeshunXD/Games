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
    await visit(3, 'collectibles'); await visit(4, 'progress'); await visit(5, 'settings'); await visit(1, 'handoff');
    console.log('errors', JSON.stringify([await g.errors(), g.pageErrors])); await g.close();
})().catch(e => { console.error(e); process.exit(1); });
