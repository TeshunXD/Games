#!/usr/bin/env node
// Opens the packaged page the way a player does: real time, real clicks and keys, sound on the audio clock.   node page.js     (run package.js first)
const path = require('path'), { need, ROOT, FLAGS } = require('./session');
let fails = 0, n = 0; const ok = (name, good, note) => { n++; if (!good) fails++; console.log(good ? 'ok  ' : 'FAIL', name, note === undefined ? '' : note); };
(async () => {
    const browser = await need('playwright').chromium.launch({ args: FLAGS.filter(f => !/autoplay/.test(f)) }), page = await browser.newPage({ viewport: { width: 960, height: 540 } }), errors = []; page.on('pageerror', e => errors.push(e.message)); page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
    await page.addInitScript(() => { window.S = []; const p = AudioBufferSourceNode.prototype.start; AudioBufferSourceNode.prototype.start = function (...a) { if (this.buffer && this.buffer.duration > 5) S.push({ at: this.context.currentTime, long: this.buffer.duration, state: this.context.state }); return p.apply(this, a); }; });
    await page.goto('file://' + path.resolve(process.argv[2] || path.join(ROOT, 'builds', 'Aethermon.html')));
    await page.waitForFunction(() => window.vm && !document.getElementById('launch').hidden, null, { timeout: 60000 });
    if (process.env.SHOT) await page.screenshot({ path: process.env.SHOT }); ok('waits for one click', await page.evaluate(() => document.getElementById('launch').textContent), await page.evaluate(() => S.length) + ' sounds so far');
    await page.mouse.click(480, 270);
    await page.evaluate(() => { const rt = vm.runtime, step = rt._step.bind(rt); window.F = []; rt._step = () => { const t = performance.now(), T = get('T'); step(); F.push([t, performance.now() - t, T]); }; const game = rt.targets.find(t => t.sprite.name === 'Game'); window.get = n => Object.values(game.variables).find(v => v.name === n).value; });
    await page.waitForFunction(() => get('T') > 24.5, null, { timeout: 90000 });
    const s = await page.evaluate(() => S); ok('the song has two starts', s.length === 2 && s.every(x => x.state === 'running'), JSON.stringify(s.map(x => [x.at.toFixed(3), x.long.toFixed(3)])));
    const gap = s[1].at - s[0].at; ok('second part 20.375 s after the first', Math.abs(gap - 20.375) < .035, gap.toFixed(3) + ' s; overlap ' + (s[0].long - gap).toFixed(3) + ' s');
    const f = await page.evaluate(() => F), show = (name, a, b) => { const l = f.filter(x => x[2] >= a && x[2] < b), c = l.map(x => x[1]).sort((p, q) => p - q); console.log('     ' + name + ': ' + ((l.length - 1) / ((l[l.length - 1][0] - l[0][0]) / 1000)).toFixed(0) + ' frames a second, script and draw calls ' + c[c.length >> 1].toFixed(2) + ' ms median, ' + c[Math.floor(c.length * .95)].toFixed(2) + ' at the 95th percentile, ' + c[c.length - 1].toFixed(1) + ' worst'); };
    show('loading', 0, 1.1); show('dark', 1.1, 3.2); show('credits', 3.2, 12.4); show('flash', 13.7, 14.1); show('title', 14.1, 22); show('smoke', 22, 25);
    await page.keyboard.press('Enter', { delay: 90 }); await page.waitForTimeout(1500); ok('the menu', ['m', 'e'].includes(await page.evaluate(() => get('Scr'))));
    await page.keyboard.press('Enter', { delay: 90 }); await page.waitForTimeout(700); for (const c of 'Teshun') await page.keyboard.press(c, { delay: 70 }); await page.waitForTimeout(150); ok('typing', await page.evaluate(() => get('Name')) === 'Teshun', await page.evaluate(() => get('Name')));
    await page.keyboard.press('Enter', { delay: 90 }); await page.waitForTimeout(1500); ok('the adventure starts', await page.evaluate(() => get('Scr')) === 'g'); await page.keyboard.press('Enter', { delay: 90 }); await page.waitForTimeout(1200);
    await page.reload(); await page.waitForFunction(() => window.vm && !document.getElementById('launch').hidden, null, { timeout: 60000 }); await page.focus('#launch'); await page.keyboard.press('Enter', { delay: 60 }); await page.waitForTimeout(1500);
    await page.keyboard.press('Escape', { delay: 90 }); await page.waitForTimeout(800); await page.mouse.click(480, 270, { delay: 90 }); await page.waitForTimeout(1500);
    ok('the save outlives the page', await page.evaluate(() => { const v = n => vm.runtime.targets.flatMap(t => Object.values(t.variables)).find(v => v.name === n).value; return v('Scr') + v('SvN')[0]; }) === 'mTeshun'); if (process.env.SHOT) await page.screenshot({ path: process.env.SHOT.replace('.png', '2.png') });
    ok('no errors', !errors.length, errors.join(' | ')); await browser.close(); console.log(fails ? fails + ' of ' + n + ' FAILED' : 'all ' + n + ' passed'); process.exit(fails ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
