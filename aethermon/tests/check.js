#!/usr/bin/env node
// Plays the game in the TurboWarp player and checks what it does.   node check.js            every part, a few at a time
//                                                                    node check.js skip save  only these
const { open, save } = require('./session'), { spawn } = require('child_process');
const T = { skip: [899, 507], card: [400, 200], more: [392, 446], add: [796, 457], alone: [480, 270], second: [516, 457], slot: i => [300, 146 + 108 * (i - 1)] };
let fails = 0, n = 0;
const ok = (name, got, want) => { n++; const a = JSON.stringify(got), b = JSON.stringify(want); if (a !== b) { fails++; console.log('FAIL', name, '\n   got ', a, '\n   want', b); } };
const near = (name, got, want, by) => { n++; if (!(Math.abs(got - want) <= by)) { fails++; console.log('FAIL', name, 'got', got, 'want', want, '+-', by); } };
const THREE = { save1: save('Teshun', 181299, 2026, 1, 11, 8, 132), save2: save('Mika', 4000, 2026, 3, 2), save3: save('WWWWWWWWWWWW', 59, 2025, 12, 31), last: 2 };
const letters = l => l.filter(s => /^#/.test(s.pic)).map(s => s.pic.slice(-1)).join('');

const parts = {
    // every time in the timeline, within a frame and a half
    async timeline() {
        const g = await open(), first = {}, last = {}, order = []; await g.boot(); let peak = 0, peakAt = 0, most = 0;
        while (await g.get('T') < 24.6) {
            const seen = await g.page.evaluate(() => { const out = []; for (let i = 0; i < 60; i++) { out.push([G.get('T'), G.shown()]); G.step(1); } return out; });
            for (const [t, l] of seen) {
                most = Math.max(most, l.length); const now = new Set();
                for (const s of l) { let k = s.pic.startsWith('#') ? s.pic + '@' + s.y : /^(red|violet|smoke)/.test(s.pic) ? 'smoke' : s.pic; if (now.has(k)) k += '+'; now.add(k); if (!(k in first)) { first[k] = t; order.push(k); } last[k] = t; }
                const w = l.find(s => s.pic === 'white'); if (w && 100 - w.ghost > peak) { peak = 100 - w.ghost; peakAt = t; }
            }
        }
        const f = 0.026, line = y => Object.keys(first).filter(k => k.startsWith('#') && k.includes('@' + y)); const lo = y => Math.min(...line(y).map(k => first[k])), hi = y => Math.max(...line(y).map(k => last[k]));
        ok('starts with the loading screen', order.slice(0, 3), ['now', 'loading', 'loader']);
        near('shutters', first.shutter_top, .45, f); near('shutters gone', last.shutter_top, 1.1, f); near('SKIP comes', first.skip0, 1.1, f); near('SKIP goes', last.skip0, 24.1, f);
        near('Teshun', lo(103), 3.2, f); near('presents', lo(32), 3.9, f); near('in association with', lo(-35), 6.1, f);
        near('Teshun gone', hi(103), 7.22, f); near('Jockstar Games', lo(-114), 7.7, f); near('emblem', first.jockstar, 7.7, f); ok('credits gone by 12.40', hi(-114) < 12.41 && hi(-35) < 11.4, true);
        near('hit', first.white, 13.75, f); near('peak', peakAt, 13.88, f); ok('one flash, near white', peak > 94 && peak <= 96, true); near('title stands', first.logo, 14.05, f); near('back to black', last.white, 14.05, f);
        near('subtitle', first.subtitle, 20.2, f); near('smoke', first.smoke, 22, f); near('click to play', first.prompt, 23.9, f);
        ok('the title wipes on in order', order.filter(k => k.startsWith('logo')), [1, 2, 3, 4, 5, 6, 7, 8].map(i => 'logo_cut_' + i).concat('logo'));
        const s = await g.sounds(); near('song, first part', s[0].at - (await g.page.evaluate(() => V.t / 1000)) + await g.get('Clock'), 0, .03);
        const b = s.filter(x => x.seconds > 100); ok('second part starts once', b.length, 1); near('second part', b[0].at - s[0].at, 20.375, .02); near('no gap', s[0].at + s[0].seconds - b[0].at, .1, .04);
        ok('list has room', most < 140, true); return g;
    },
    // smoke: random, never the same twice running, gaps and fades as written; the song starts again when it ends
    async title() {
        const g = await open(); await g.boot(); await g.to(1.3); await g.press('Enter', 0);
        const runs = await g.page.evaluate(async () => { const out = []; let cur = null; for (let i = 0; i < 60 * 45; i++) { G.step(1); const s = G.shown().find(s => /^(red|violet|smoke)/.test(s.pic)), t = V.t / 1000; if (s) { if (!cur) out.push(cur = { burst: G.get('SmOn'), from: t, first: s.ghost, order: [] }); cur.to = t; cur.last = s.ghost; cur.order.push(s.pic); } else cur = null; if (i % 60 === 0) await new Promise(r => setTimeout(r)); } return out.slice(1, -1); });      // the first may have begun before the recording
        ok('many bursts', runs.length > 10, true); ok('never the same twice running', runs.every((r, i) => !i || r.burst !== runs[i - 1].burst), true);
        const gaps = runs.slice(1).map((r, i) => r.from - runs[i].to); ok('gaps 0.4-2.5 s ' + gaps.map(x => x.toFixed(2)), gaps.every(x => x > .37 && x < 2.56), true);
        ok('fades in and out', runs.every(r => r.first > 60 && r.last > 60), true); if (runs[0].order[0].includes(':')) ok('0.4-1.2 s each', runs.every(r => r.to - r.from > .37 && r.to - r.from < 1.22), true);
        ok('still waiting', [await g.scr(), (await g.pics()).includes('prompt')], ['o', true]);
        await g.press('a', 60); ok('any key goes on', await g.scr(), 'e'); await g.fps(20); await g.steps(20 * 140);
        const b = (await g.sounds()).filter(x => x.seconds > 100); ok('the song starts again', b.length, 2); near('without a gap', b[1].at - b[0].at, 177.28, .03); return g;
    },
    async skip() {
        const g = await open();
        await g.boot(); await g.to(.5); await g.press('Enter', 0); await g.click(...T.skip, 0); ok('nothing to skip before 1.10', await g.get('T') < 1, true);
        for (const [t, how] of [[1.2, 'Enter'], [3.4, ' '], [8, 'Escape'], [13.86, 'mouse'], [20.3, 'Enter'], [20.6, 'mouse'], [23.8, ' ']]) {
            await g.boot(); await g.to(t); const before = (await g.sounds()).filter(s => s.seconds > 100).length; if (how === 'mouse') await g.click(...T.skip, 0); else await g.press(how, 0); await g.steps(24);
            const l = await g.pics(), s = (await g.sounds()).filter(s => s.seconds > 100); ok('skip at ' + t + ' with ' + how, [await g.scr(), ['logo', 'subtitle', 'prompt'].every(p => l.includes(p)), l.some(p => /^skip|^#|white/.test(p))], ['o', true, false]);
            near('  lands at 23.9', await g.get('T'), 24.35, .12); ok('  the second part plays, once', [before, s.length], [t > 20.38 ? 1 : 0, 1]);
        }
        await g.boot(); await g.to(5); await g.click(300, 300, 0); await g.press('b', 0); ok('a click elsewhere or another key does not skip', await g.get('T') < 6, true);
        await g.move(...T.skip); ok('hover', (await g.pics()).includes('skip1'), true); await g.move(800, 400); ok('and off', (await g.pics()).includes('skip0'), true); return g;
    },
    // a key or button held down across a change of screen does nothing on the next one
    async held() {
        const g = await open({ store: THREE }); await g.boot(); await g.to(2);
        await g.down('Enter'); await g.steps(200); ok('held through SKIP: the title waits', [await g.scr(), await g.get('T') > 26], ['o', true]);
        await g.up('Enter'); await g.step(3); await g.down('Enter'); await g.steps(120); ok('held into the menu', [await g.scr(), await g.get('Sel')], ['m', 1]); await g.up('Enter');
        await g.press('ArrowRight', 5); await g.down(' '); await g.steps(120); ok('held Space types nothing', [await g.scr(), await g.raw('Name')], ['n', '']); await g.up(' ');
        await g.down('a'); await g.steps(60); ok('a held letter counts once', await g.raw('Name'), 'A'); await g.press('b', 5); ok('two at a time', await g.raw('Name'), 'Ab'); await g.up('a');
        await g.down('Backspace'); await g.steps(60); ok('Backspace repeats', await g.raw('Name'), ''); await g.steps(60); ok('and stays here', await g.scr(), 'n'); await g.up('Backspace');
        await g.press('x', 5); await g.down('Enter'); await g.steps(120); ok('held Enter stops at the question', await g.scr(), 'r'); await g.up('Enter'); await g.down('Escape'); await g.steps(90); ok('held Escape goes back one screen', await g.scr(), 'n'); await g.up('Escape'); await g.step(3); await g.press('Escape');
        await g.page.evaluate(() => G.mouse(400, 200, true)); await g.steps(120); ok('held button: Continue', await g.scr(), 'g'); await g.page.evaluate(() => G.mouse(400, 200, false)); await g.steps(3); await g.click(100, 100, 60); ok('and a new click comes back', await g.scr(), 'm');
        // taps shorter than a frame: down and up with no frame in between
        const tap = k => g.page.evaluate(k => { G.key(k, true); G.key(k, false); }, k), poke = async (x, y) => { await g.move(x, y); await g.page.evaluate(([x, y]) => { G.mouse(x, y, true); G.mouse(x, y, false); }, [x, y]); await g.steps(90); };
        await g.flag(); await g.steps(150); await poke(905, 510); ok('a tap on SKIP', [await g.scr(), await g.get('T') > 20], ['o', true]); await poke(480, 300); ok('a tap on the title', await g.scr(), 'm');
        await g.press('ArrowRight', 5); await tap('Enter'); await g.steps(90); for (const k of 'mira') { await tap(k); await g.steps(3); } ok('tapped letters', [await g.scr(), await g.raw('Name')], ['n', 'Mira']);
        await tap('Backspace'); await g.steps(60); ok('a tapped Backspace takes one letter', await g.raw('Name'), 'Mir'); await tap('Escape'); await g.steps(90); ok('a tapped Escape', await g.scr(), 'm');
        await g.down('Enter'); await g.step(1); await g.flag(); await g.steps(240); ok('held over the green flag', [await g.scr(), await g.get('T') < 5], ['o', true]); await g.up('Enter'); return g;
    },
    async keys() {
        const g = await open({ store: { nothing: 1 } }); ok('without a save there is only New Game', [await g.menu(), await g.pics()], ['e', ['new1', 'version']]);
        for (const k of ['ArrowUp', 'ArrowLeft', 's', 'Escape']) await g.press(k); ok('nothing else to reach', [await g.scr(), await g.get('Sel')], ['e', 3]);
        await g.press('Enter'); await g.press('Enter'); ok('a name is needed', await g.scr(), 'n'); await g.press(' ', 2); await g.type("te-sh_un o'b9x"); ok('typing', await g.raw('Name'), "Te-sh_un O'b"); await g.press('Backspace', 2); await g.press('Backspace', 2); await g.press('Backspace', 2); ok('Backspace', await g.raw('Name'), 'Te-sh_un ');
        await g.press('ArrowLeft', 3); ok('arrows reach Back', await g.get('Sel'), 1); await g.press('ArrowRight', 3); await g.press('Enter', 60); ok('starts, the last space gone', [await g.scr(), await g.words()], ['g', ['Welcome,Te-sh_un.']]);
        await g.steps(60 * 12); await g.press('q', 60); const w = await g.words(); ok('the card', [await g.scr(), w[0], /^1[234]s$/.test(w[1]), w[3], w[4]], ['m', 'Te-sh_un', true, '0', '0']);
        ok('one save: no More Adventures', (await g.pics()).filter(p => !p.startsWith('g_')), ['card', 'new0', 'version']);
        await g.press('s', 3); ok('down skips to New Game', await g.get('Sel'), 3); await g.press('Enter'); await g.type('Bo'); await g.press('Enter', 60); await g.press('Enter', 60); ok('the newest is on the card', [(await g.words())[0], (await g.pics()).includes('more0')], ['Bo', true]);
        const nav = []; for (const k of ['ArrowDown', 'd', 'a', 'w', 'ArrowRight', 'ArrowUp']) { await g.press(k, 3); nav.push(await g.get('Sel')); } ok('arrows and WASD', nav, [2, 3, 2, 1, 3, 1]);
        await g.press('s', 3); await g.press('Enter'); ok('the list opens on the one shown', [await g.scr(), await g.get('Sel')], ['l', 2]); await g.press('ArrowDown', 3); ok('the empty place is passed over', await g.get('Sel'), 4); await g.press('ArrowUp', 3); await g.press('ArrowUp', 3); await g.press('Enter'); ok('chosen', [await g.scr(), (await g.words())[0]], ['m', 'Te-sh_un']);
        await g.press(' ', 60); ok('Continue', await g.words(), ['Welcomeback,Te-sh_un.']); await g.press('Escape', 60); ok('back', await g.scr(), 'm'); return g;
    },
    async mouse() {
        const g = await open({ store: THREE }); await g.menu(); ok('opens on the last one played', (await g.words())[0], 'Mika');
        for (const [at, i] of [[T.add, 3], [T.more, 2], [T.card, 1]]) { await g.move(...at); ok('hover ' + i, await g.get('Sel'), i); } await g.move(900, 100); ok('off everything keeps it', await g.get('Sel'), 1);
        await g.move(...T.add); await g.press('ArrowLeft', 20); ok('a resting pointer leaves the keys alone', await g.get('Sel'), 2);
        await g.click(...T.more); await g.click(...T.slot(1)); ok('choosing', [await g.scr(), await g.words()], ['m', ['Teshun', '2d:2h:21m:39s', 'January11,2026', '8', '132']]);
        await g.click(...T.more); await g.click(...T.add); ok('Back', await g.scr(), 'm');
        await g.click(...T.add); await g.click(...T.add); ok('Start needs a name', await g.scr(), 'n'); await g.type('Rin'); await g.click(...T.second); ok('Back from the name', await g.scr(), 'm');
        await g.click(...T.add); ok('the box is empty again', await g.raw('Name'), ''); await g.type('Rin'); await g.click(...T.add); ok('all three are full', await g.scr(), 'r'); const before = await g.storage();
        await g.click(...T.slot(3)); ok('asks first', [await g.scr(), await g.words()], ['c', ['ReplaceWWWWWWWWWWWW?']]); await g.click(...T.add); ok('Keep it', [await g.scr(), await g.storage() === before], ['r', true]);
        await g.click(...T.slot(2)); await g.click(...T.second, 60); ok('Replace', await g.words(), ['Welcome,Rin.']); await g.click(480, 270, 60); ok('and back', [(await g.words())[0], await g.raw('SvN')], ['Rin', ['Teshun', 'Rin', 'WWWWWWWWWWWW']]);
        // the widest name stays clear of its label and inside every panel
        await g.click(...T.more); await g.click(...T.slot(3)); const row = (await g.shown()).filter(s => s.pic === 'g_W'); ok('widest name on the card', row[0].x > -480 + 124 + 130 && row[11].x < 180, true); await g.click(...T.card, 60); const hi = (await g.shown()).filter(s => s.pic.startsWith('g_')); ok('and in the greeting', hi[0].x > -440 && hi[hi.length - 1].x < 440, true); await g.click(480, 270, 60); return g;
    },
    // saves outlive the page; what is not a save is left alone
    async save() {
        const g = await open({ store: THREE }); await g.menu(); await g.press('Enter', 0); await g.steps(60 * 70); await g.press('Enter', 60); const t = (await g.words())[1]; ok('a minute more ' + t, /^1h:7m:(4[89]|5[0-2])s$/.test(t), true);
        await g.steps(60 * 30); await g.load(); await g.menu(); ok('after a reload; the menu does not count', await g.words(), ['Mika', t, 'March2,2026', '0', '0']);
        await g.press('Enter', 0); await g.steps(60 * 25); await g.load(); await g.menu(); ok('closing the page loses ten seconds at most', /^1h:8m:(0\d|1[0-7])s$|^1h:8m:\ds$/.test((await g.words())[1]), true);
        const good = save('Ann', 5, 2026, 2, 28), one = async s => { await g.store({ save2: s, last: 2 }); await g.load(); await g.boot(); return (await g.raw('SvN'))[1]; };
        ok('a good one', await one(good), 'Ann');
        for (const [why, s] of [['empty', ''], ['a number', 12], ['true', true], ['noise', 'x'.repeat(50)], ['bars only', '|'.repeat(30)], ['cut short', good.slice(0, -1)], ['changed time', good.replace('|5|', '|9|')], ['newer kind', good.replace('AE1', 'AE2')], ['long', 'AE1|' + 'a'.repeat(5000)],
            ['no name', save('')], ['13 letters', save('aaaaaaaaaaaaa')], ['strange letters', save('Ann<b>')], ['month 13', save('Ann', 5, 2026, 13, 1)], ['February 30', save('Ann', 5, 2026, 2, 30)], ['time -5', save('Ann', -5)], ['time 1.5', save('Ann', 1.5)], ['time NaN', save('Ann', 'NaN')], ['9 badges', save('Ann', 1, 2026, 1, 1, 9)]]) ok('ignored: ' + why, await one(s), '');
        for (const raw of ['not json', '{"data":5}', '[]']) { await g.store(raw); await g.load(); ok('storage holding ' + raw, await g.menu(), 'e'); }
        await g.store({ save1: 'broken', save3: good, last: 'nonsense' }); await g.load(); await g.menu(); ok('one good among bad', [(await g.words())[0], await g.get('Count')], ['Ann', 1]);
        g.pageErrors.splice(0, 9, ...g.pageErrors.filter(e => !/Error reading from local storage/.test(e))); return g;       // the extension says so when its own text is not JSON
    },
    // 10 and 20 frames a second: the same times, every screen whole
    async slow() {
        const g = await open({ store: THREE });
        for (const fps of [10, 20]) {
            await g.fps(fps); await g.boot(); const at = {}; let teshun = 0, both = 0; while (await g.get('T') < 24.3) { const t = await g.get('T'), l = await g.shown(); for (const s of l) if (!(s.pic in at)) at[s.pic] = t; if (t > 3.8 && t < 6.5) teshun = Math.max(teshun, letters(l.filter(s => s.y === 103)).length); if (t > 14.1 && l.some(s => s.pic === 'white')) both++; await g.step(1); }
            const f = 1.5 / fps; near(fps + ' fps: title', at.logo, 14.05, f); near('  subtitle', at.subtitle, 20.2, f); near('  prompt', at.prompt, 23.9, f); ok('  words whole', [teshun, both], [6, 0]);
            const s = (await g.sounds()).filter(x => x.seconds > 15); near('  second part of the song', s[1].at - s[0].at, 20.375, .6 / fps);
            await g.press('Enter', 15); ok('  menu', [await g.scr(), (await g.words())[0], await g.get('Blk')], ['m', 'Mika', 0]); await g.press('ArrowRight', 2); await g.press('Enter', 8); await g.type('Zo'); ok('  typing', await g.raw('Name'), 'Zo'); await g.press('Enter', 10); ok('  the question', await g.scr(), 'r');
        } return g;
    },
};

(async () => {
    const names = process.argv.slice(2);
    if (names.length !== 1) {                                                  // each part in its own process, three at a time
        const todo = names.length ? names : Object.keys(parts); let bad = 0; const began = Date.now();
        await Promise.all([0, 1, 2].map(async () => { while (todo.length) { const p = todo.shift(), t = Date.now(); let out = ''; await new Promise(r => { const c = spawn(process.execPath, [__filename, p], { env: process.env }); c.stdout.on('data', d => out += d); c.stderr.on('data', d => out += d); c.on('close', e => { if (e) bad++; r(); }); }); console.log(out.trim() + ' (' + Math.round((Date.now() - t) / 1000) + ' s)'); } }));
        console.log(bad ? bad + ' parts FAILED' : 'every part passed', Math.round((Date.now() - began) / 1000) + ' s'); process.exit(bad ? 1 : 0);
    }
    const g = await parts[names[0]](); ok('errors', [await g.errors(), g.pageErrors], [[], []]); ok('no clones', await g.clones(), 0);
    await g.close(); console.log(names[0] + ': ' + (fails ? fails + ' of ' + n + ' checks FAILED' : 'all ' + n + ' checks passed')); process.exit(fails ? 1 : 0);
})().catch(e => { console.error(process.argv[2], e); process.exit(1); });
