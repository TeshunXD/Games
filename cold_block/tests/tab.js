#!/usr/bin/env node
// Opens the packaged page the way a player does (real time, real key events) and checks that Tab pauses and the page keeps the focus.
//   node tab.js [page.html]     (run package.js first)
const path = require('path');
const { need, ROOT } = require('./session');
let fails = 0, n = 0;
const ok = (name, got, want) => { n++; const g = JSON.stringify(got), w = JSON.stringify(want); if (g !== w) { fails++; console.log('FAIL', name, 'got', g, 'want', w); } };

(async () => {
    const browser = await need('playwright').chromium.launch({ args: ['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
    const page = await browser.newPage({ viewport: { width: 960, height: 540 } }), errors = []; page.on('pageerror', e => errors.push(e.message));
    await page.goto('file://' + path.resolve(process.argv[2] || path.join(ROOT, 'builds', 'Cold_Block.html')));
    const get = n => page.evaluate(n => { const v = Object.values(window.vm.runtime.getTargetForStage().variables).find(v => v.name === n).value; return Array.isArray(v) ? v : isNaN(v) || v === '' ? v : Number(v); }, n);
    const when = (n, want, ms = 30000) => page.waitForFunction(([n, w]) => window.vm && window.vm.runtime.getTargetForStage() && String(Object.values(window.vm.runtime.getTargetForStage().variables).find(v => v.name === n).value) === String(w), [n, want], { timeout: ms }).then(() => true, () => false);
    // software rendering takes up to seconds for a frame while the map loads, so a key is held until the game has seen it, and seen it go up
    const until = async (key, n, want, ms = 20000) => { await page.keyboard.down(key); const r = await when(n, want, ms); await page.keyboard.up(key); await page.waitForFunction(() => Object.values(window.vm.runtime.getTargetForStage().variables).find(v => v.name === 'Held').value.slice(4).every(h => !Number(h))); return r; };
    const focus = () => page.evaluate(() => document.activeElement === document.body && document.hasFocus());
    ok('the menu comes up', await when('Page', 's', 120000) && await when('Busy', 0), true); ok('the page says Tab', await get('HasTab'), 1);
    ok('the intro starts', await until('Enter', 'IS', 't'), true); ok('Tab pauses on the title card', await until('Tab', 'Paused', 1), true); ok('and resumes', await until('Tab', 'Paused', 0), true);
    ok('talk', await until('Enter', 'Hint', 'keys_talk'), true);
    ok('Tab pauses the talk', [await until('Tab', 'Paused', 1), await get('Page'), await focus()], [true, 'u', true]);
    if (process.env.CB_SHOT) await page.screenshot({ path: process.env.CB_SHOT });
    await page.keyboard.down('Tab'); for (let i = 0; i < 6; i++) { await page.waitForTimeout(60); await page.keyboard.down('Tab'); } await page.waitForTimeout(300); ok('a held Tab counts once', await get('Paused'), 0); await page.keyboard.up('Tab');
    ok('walking', await until('Escape', 'IS', 'w'), true);
    await page.keyboard.down('Shift'); await page.keyboard.down('a'); await page.waitForTimeout(700); ok('Tab pauses while running with Shift held', [await until('Tab', 'Paused', 1), await focus()], [true, true]);
    await page.keyboard.up('a'); await page.keyboard.up('Shift'); ok('and resumes', await until('Tab', 'Paused', 0), true);
    ok('P pauses too', await until('p', 'Paused', 1), true); ok('and resumes', await until('p', 'Paused', 0), true);
    await page.click('.standalone-fullscreen-button').catch(() => ok('fullscreen button found', false, true)); await page.waitForTimeout(500); ok('Tab still arrives after using the fullscreen button', [await until('Tab', 'Paused', 1), await focus()], [true, true]); await until('Tab', 'Paused', 0);
    await page.keyboard.down('d'); await page.waitForTimeout(400); await page.evaluate(() => window.dispatchEvent(new Event('blur'))); await page.waitForTimeout(1500); const x = (await get('PX'))[0]; await page.waitForTimeout(400); ok('losing the window lets go of the keys', Math.abs((await get('PX'))[0] - x) < .02, true); await page.keyboard.up('d');
    ok('page errors', errors, []); console.log(fails ? fails + ' of ' + n + ' checks FAILED' : 'all ' + n + ' checks passed'); await browser.close(); process.exit(fails ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
