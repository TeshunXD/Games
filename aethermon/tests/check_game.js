// The parts of check.js that play the adventure, from New Game to the gate, through its own keys and mouse.
const { open, save, save2, SPOTS } = require('./play');
const MJ = JSON.parse(require('fs').readFileSync(require('path').join(__dirname, '../gen/mons/mons.json'))), MONS = MJ.duel.player.map(n => MJ.mons[n]), NAME = MONS[0].name, HP = MONS[0].hp;
const fast = o => open({ fast: true, ...o });
module.exports = (ok, near) => {
    // what is on the Trainer Card, in the bag and in the save must be what the story gave
    const after = async (g, mon, won) => { ok('after the duel', [await g.get('Mon'), await g.get('Duel'), await g.get('Level'), await g.get('Money'), await g.get('Balls'), await g.get('Shard'), await g.get('Seen'), (await g.get('SvX'))[0]], [mon, won ? 1 : 2, won ? 6 : 5, won ? 420 : 300, 5, 1, 7, 1]); ok('rested', await g.page.evaluate(() => { const m = G.get('Mon'), u = G.get('MvU').slice((m - 1) * 4, m * 4), q = (G.get('Level') + 10) / 15; return G.get('Health') === Math.round(G.get('Hp5')[m - 1] * q) && JSON.stringify(u) === JSON.stringify(G.get('Uses')); }), true); };
    const whole = mon => async () => {
        const g = await fast(), goals = {}; await g.menu(); await g.begin('Rin'); ok('the name is on the card', await g.raw('Name'), 'Rin'); let duel = 0;
        await g.story({ mon, each: async n => { if (n === 5) duel = await g.get('Duel'); if (await g.get('Md') === 'f') { await g.steps(40); goals[n] = (await g.pics()).filter(p => /^ob/.test(p)).length; } if (n === 6) await after(g, mon, duel === 1); } });
        ok('an objective at every step', goals, { 1: 1, 2: 1, 3: 1, 4: 1, 6: 1 }); await g.read('get("Md") == "e"', 20); ok('the end card', (await g.pics()).filter(p => /^e(nd|_)/.test(p)), ['end1', 'end2', 'e_menu0', 'e_walk1']);
        await g.press('Enter', 60); ok('keep walking', [await g.get('Md'), await g.get('Step')], ['f', 7]); await g.go('kitchen'); ok('home again', await g.place(), 'kitchen'); return g;
    };
    return {
        story1: whole(1), story2: whole(2), story3: whole(3),
        // losing goes on kindly
        async lose() {
            const g = await fast({ store: { save1: save2('Rin', { health: 1 }) } }); await g.menu(); await g.press('Enter', 60); for (let i = 0; i < 12; i++) { await g.story({ how: 'worst', until: 5 }); if (await g.get('Duel') === 2) break; await g.store({ save1: save2('Rin', { health: 1 }) }); await g.load(); await g.menu(); await g.press('Enter', 60); }
            ok('lost', [await g.get('Duel'), await g.get('Health')], [2, 0]); await g.free(); await after(g, 1, false); await g.story(); ok('and the story goes on to its end', await g.get('Step'), 7); return g;
        },
        // the page closed and opened again at every step
        async resume() {
            const g = await fast(); await g.menu(); await g.begin('Rin'); const seen = [];
            await g.story({ mon: 3, each: async n => {
                const before = [n, await g.get('Place'), ...(await g.at()).map(v => Math.round(v * 10)), await g.get('Mon'), await g.get('Level'), await g.get('Tonics')]; seen.push(n); await g.load(); await g.menu(); await g.press('Enter', 90); const after = [await g.get('Step'), await g.get('Place'), ...(await g.at()).map(v => Math.round(v * 10)), await g.get('Mon'), await g.get('Level'), await g.get('Tonics')];
                if (n === 5) ok('back into the gifts', [after[0], after[1], await g.get('Md')], [5, 4, 's']); else ok('back at step ' + n, after, before);
            } }); ok('every step', seen, [1, 2, 3, 4, 5, 6, 7]); return g;
        },
        // the page closed in the middle of a scene, a menu or the duel: Continue leads to a place from which the story can be finished
        async midway() {
            const g = await fast(), again = async (what, want) => { await g.load(); await g.menu(); await g.press('Enter', 90); ok(what, [await g.get('Step'), await g.raw('Name')], want); };
            await g.menu(); await g.press('Enter', 0); await g.steps(400); await g.load(); ok('left before there was a name: no save', await g.menu(), 'e');
            await g.begin('Rin'); await g.go('valley'); ok('Jake is talking', await g.get('Md'), 's'); await g.steps(100); await again('during Jake', [1, 'Rin']); await g.story({ until: 2 });
            await g.walk([111, 69.4]); await g.steps(120); await again('during the dig', [2, 'Rin']); await g.story({ until: 3 }); await g.walk([113.6, 58]); await g.steps(600); await again('on the way to the lab', [3, 'Rin']); ok('they still lead', (await g.get('AP')).slice(2, 4), [1, 1]);
            await g.go('lab'); await g.steps(100); await again('during the professor', [3, 'Rin']); await g.read('get("Md") == "c"', 90); await g.press('ArrowRight', 5); await g.press('Enter', 40); await again('while choosing', [3, 'Rin']); ok('nothing chosen yet', await g.get('Mon'), 0);
            await g.story({ mon: 2, until: 4 }); await g.walk([11, 5.6]); await g.read('get("Bp") == "menu"', 90, 6); await g.press('Enter', 5); await g.press('Enter', 100); await again('in the duel', [4, 'Rin']); ok('rested', await g.get('Health'), MONS[1].hp); await g.story({ until: 5 }); await g.steps(500); await again('during the gifts', [5, 'Rin']); await g.story(); ok('to the end', await g.get('Step'), 7); return g;
        },
        // an adventure from before the adventure existed
        async older() { const g = await fast({ store: { save1: save('Teshun', 181299, 2026, 1, 11), last: 1 } }); await g.menu(); await g.press('Enter', 60); ok('starts at the beginning', [await g.get('Step'), await g.raw('Name')], [0, 'Teshun']); await g.free(); ok('the name is known already', [await g.get('Step'), await g.raw('Name'), await g.get('Secs') > 181299], [1, 'Teshun', true]); await g.load(); await g.menu(); ok('and now it is a new save', (await g.words())[0], 'Teshun'); return g; },
        // every word of the whole story with the widest name, inside its bubble; the lines of the duel inside their strip
        async wide() {
            const g = await fast(); await g.menu(); await g.begin('WWWWWWWWWWWW');
            await g.page.evaluate(() => { window.WIDE = { bad: [], seen: new Set() }; const step = G.step; G.step = n => { for (let i = 0; i < n; i++) { step(1); if (G.get('Scr') !== 'w') continue; const md = G.get('Md'), talk = G.get('Say') == 1, l = talk || md === 'b' ? G.shown() : []; if (!l.length) continue; const line = G.raw('Line');
                if (talk) { const b = l.find(s => s.pic === 'bubble'); if (!b) continue; for (const s of l) if (/^[gn]_/.test(s.pic) && s.y < b.y && s.y > b.y - 146) { if (s.x < b.x + 25 || s.x > b.x + 640 || s.y < b.y - 134) WIDE.bad.push(line); } WIDE.seen.add(line); }
                else if (G.get('Bp') === 'play') { for (const s of l) if (s.pic.startsWith('g_') && s.y < -190 && (s.x < -460 || s.x > 455 || s.y < -262)) WIDE.bad.push(line); WIDE.seen.add(line); } } }; });
            await g.story({ mon: 1 }); for (const [k, who] of [['valley', 'jake_gate'], ['kitchen', 'mom_home'], ['kitchen', 'dad_home'], ['lab', 'prof'], ['lab', 'aide1'], ['lab', 'aide2']]) { await g.read('get("Md") == "f" || get("Md") == "e"', 20); if (await g.get('Md') === 'e') await g.press('Enter', 60); await g.go(k); const s = SPOTS[k][who]; if (!s) continue; await g.walk(s, { near: 1.45, seconds: 90 }); await g.press('e', 3); await g.free(); }
            const r = await g.page.evaluate(() => ({ bad: [...new Set(WIDE.bad)], seen: WIDE.seen.size })); ok('nothing sticks out', r.bad, []); ok('many lines were read: ' + r.seen, r.seen > 60, true); return g;
        },
        // the player is never inside anything, never on top of anybody, and can always walk away
        async walls() {
            const g = await fast({ store: { save1: save2('Rin', { step: 6, balls: 5, shard: 1 }) } }); await g.menu(); await g.press('Enter', 90);
            const roam = (seconds, seed) => g.page.evaluate(async ([seconds, seed]) => { const L = G.raw, keys = ['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown']; let r = seed; const rnd = () => (r = (r * 16807) % 2147483647) / 2147483647, out = { inside: 0, onto: 0, far: 0, held: 0 }, cells = new Set(); let dir = [], left = 0, run = false, held = 0;
                for (let i = 0; i < seconds * 60; i++) { if (G.get('Md') !== 'f') { G.key('Enter', i % 12 < 3); for (const k of keys) G.key(k, false); G.step(1); continue; } G.key('Enter', false);
                    if (left-- <= 0) { left = 10 + rnd() * 90; dir = [rnd() < .7 ? keys[rnd() * 2 | 0] : null, rnd() < .7 ? keys[2 + (rnd() * 2 | 0)] : null]; run = rnd() < .6; } for (const k of keys) G.key(k, dir.includes(k)); G.key('Shift', run); G.step(1);
                    const p = G.get('Place') - 1, x = +L('AX')[0], y = +L('AY')[0], rows = L('Solid'), base = +L('PlS')[p]; let hit = false; for (let j = Math.floor((y - .27) * 4); j <= (y + .27) * 4; j++) for (let k = Math.floor((x - .27) * 4); k <= (x + .27) * 4; k++) if ((rows[base + j] || '')[k] === '1') { const dx = Math.max(Math.abs(x * 4 - k - .5) - .5, 0) / 4, dy = Math.max(Math.abs(y * 4 - j - .5) - .5, 0) / 4; if (dx * dx + dy * dy < .27 * .27) hit = true; } if (hit) out.inside++;
                    if (L('AP').some((a, n) => n && a == p + 1 && +L('AV')[n] == 0 && Math.hypot(L('AX')[n] - x, L('AY')[n] - y) < .5)) out.onto++; cells.add(p + ',' + Math.round(x) + ',' + Math.round(y)); if (i % 200 === 0) await new Promise(q => setTimeout(q)); }
                for (const k of keys) G.key(k, false); G.key('Shift', false); G.key('Enter', false); G.step(3); out.far = cells.size; return out; }, [seconds, seed]);
            for (const [k, s] of [['lab', 11], ['valley', 22], ['kitchen', 33], ['bedroom', 44]]) { await g.free(); await g.go(k); for (const n of [1, 2, 3]) { const o = await roam(150, s * 97 + n); ok('roaming from ' + k + ' ' + n + ': ' + o.far + ' places', [o.inside, o.onto, o.far > 12], [0, 0, true]); if (await g.get('Md') === 'e') await g.press('Enter', 60); await g.free(); } }
            return g;
        },
        // walking straight at everything there is, and still able to turn round
        async bump() {
            const g = await fast({ store: { save1: save2('Rin', { step: 6, balls: 5, shard: 1 }) } }); await g.menu(); await g.press('Enter', 90); const opposite = { ArrowLeft: 'ArrowRight', ArrowRight: 'ArrowLeft', ArrowUp: 'ArrowDown', ArrowDown: 'ArrowUp' };
            for (const k of ['lab', 'kitchen', 'bedroom', 'valley']) { await g.go(k); for (const [n, at] of Object.entries(SPOTS[k])) { if (!await g.page.evaluate(([x, y]) => !!G.path(+G.raw('AX')[0], +G.raw('AY')[0], x, y), at)) continue; if (await g.place() !== k) await g.go(k); const r = await g.walk(at, { near: 1.2, seconds: 90 }); if (/^stuck|^no way|^too/.test(r)) { ok(k + ' ' + n, r, ''); continue; }
                for (const key of Object.keys(opposite)) { if (await g.place() !== k || await g.get('Md') !== 'f') { await g.free(); continue; } await g.down(key); await g.steps(50); await g.up(key); await g.steps(8); if (await g.place() !== k || await g.get('Md') !== 'f') { await g.free(); continue; } const a = await g.at(); let free = false; for (const o of [opposite[key], ...Object.keys(opposite)]) { await g.down(o); await g.steps(12); await g.up(o); await g.steps(6); const b = await g.at(); if (Math.hypot(a[0] - b[0], a[1] - b[1]) > .15 || await g.get('Md') !== 'f') { free = true; break; } } if (!free) ok(k + ' ' + n + ' ' + key + ': can turn round', a, 'free'); await g.free(); if (await g.get('Md') === 'e') await g.press('Enter', 60); } } } ok('walked at everything', true, true);
            for (const [from, k, keys] of [['bedroom', 'kitchen', ['ArrowRight', 'ArrowUp']], ['valley', 'kitchen', ['ArrowLeft', 'ArrowDown']], ['kitchen', 'bedroom', ['ArrowLeft', 'ArrowDown']]]) { await g.go(from); await g.go(k); for (const key of keys) await g.down(key); await g.steps(60); for (const key of keys) await g.up(key); ok('from ' + from + ' to ' + k + ' and off at a slant: stays there', await g.place(), k); await g.free(); }
            return g;
        },
        // the same speed at any frame rate; a short tap moves a little and stops
        async pace() {
            const g = await fast({ store: { save1: save2('Rin', { step: 6, place: 1, x: 103, y_: 32, h: 0 }) } }), run = {}; for (const fps of [60, 30, 15]) { await g.load(); await g.menu(); await g.press('Enter', 90); await g.fps(fps); const a = await g.at(); await g.down('d'); await g.steps(2 * fps); await g.up('d'); await g.steps(fps); const b = await g.at(); await g.down('Shift'); await g.down('ArrowRight'); await g.steps(fps); await g.up('ArrowRight'); await g.up('Shift'); await g.steps(fps); const c = await g.at(); run[fps] = [b[0] - a[0], c[0] - b[0]]; near(fps + ' fps: walking 2 s', b[0] - a[0], 5.4, .25); near(fps + ' fps: running 1 s', c[0] - b[0], 4.8, .4); ok('  straight', [Math.abs(b[1] - a[1]) < .01, (await g.get('AH'))[0]], [true, 0]);
                await g.press('a', fps / 2); const d = await g.at(); ok('  a tap: a small step', [c[0] - d[0] > .02, c[0] - d[0] < .5], [true, true]); await g.fps(60); }
            await g.down('a'); await g.down('w'); await g.steps(6); ok('two keys: north west', (await g.get('AG'))[0], 6); await g.up('a'); await g.steps(30); ok('turns smoothly to north', (await g.get('AH'))[0], 4); await g.up('w'); return g;
        },
        // both keys, every key, the mouse, in the wrong places and all at once
        async mash() {
            const g = await fast(); await g.menu(); await g.press('Enter', 0);
            const mash = (seconds, seed) => g.page.evaluate(async ([seconds, seed]) => { let r = seed; const rnd = () => (r = (r * 16807) % 2147483647) / 2147483647, keys = ['Enter', ' ', 'e', 'Escape', 'Backspace', 'ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown', 'w', 'a', 's', 'd', 'p', 'Shift', '\\t', 'q', '1', 'z'], down = new Set(); let left = 0;
                for (let i = 0; i < seconds * 60; i++) { for (let k = 0; k < 2; k++) if (rnd() < .35) { const n = keys[rnd() * keys.length | 0]; if (down.has(n)) { down.delete(n); G.key(n, false); } else { down.add(n); G.key(n, true); } } if (rnd() < .2) G.mouse(rnd() * 960, rnd() * 540, rnd() < .5); G.step(1); if (G.get('Scr') !== 'w') { left++; G.key('Enter', true); G.step(2); G.key('Enter', false); G.step(2); } if (i % 200 === 0) await new Promise(q => setTimeout(q)); }
                for (const n of keys) G.key(n, false); G.mouse(5, 300, false); G.step(5); return left; }, [seconds, seed]);
            let top = 0; for (let n = 1; n <= 8; n++) { await mash(50, 1234 * n + 7); const s = await g.state(); top = Math.max(top, s.Step); ok('whole after mashing ' + n, [['f', 's', 'n', 'c', 'b', 'd', 'p', 'e'].includes(s.Md) || s.Scr !== 'w', await g.errors()], [true, []]); }
            for (let i = 0; i < 12 && !(await g.get('Scr') === 'w' && await g.get('Md') === 'f'); i++) { if (await g.get('Scr') !== 'w') { if (/[lrc]/.test(await g.scr())) await g.press('Escape', 40); else await g.press('Enter', 90); } else if (await g.get('Md') === 'p') await g.press('Escape', 20); else if (await g.get('Md') === 'e') { await g.press('ArrowRight', 2); await g.press('Enter', 30); } else await g.story({ until: (await g.get('Step')) + 1 }).catch(() => { }); }
            await g.story(); ok('and the story can still be finished (got to step ' + top + ' by itself)', await g.get('Step'), 7); return g;
        },
        // everything in the pause menu does what it says
        async pause() {
            const g = await fast({ store: { save1: save2('Rin', { step: 6, level: 6, exp: 260, health: 9, balls: 5, shard: 1, money: 420, duel: 1, x: 11, y_: 6 }) } }); await g.menu(); await g.press('Enter', 90); const pics = async () => (await g.pics()).filter(p => !/^[gn]_|_g_|_o_|^shadow/.test(p));
            for (const k of ['Escape', 'p', '\t']) { await g.press(k, 10); ok('opens with ' + JSON.stringify(k), await g.get('Md'), 'p'); await g.press(k, 10); ok('  and closes', await g.get('Md'), 'f'); }
            await g.press('Escape', 10); const w = await g.words(); ok('the Aethermon', [w.some(l => /9\/\d+/.test(l)), w.some(l => l.includes('Level6')), w.some(l => l.includes('83tolevel7'))], [true, true, true]); await g.press('ArrowDown', 5); ok('the bag', (await pics()).filter(p => /^(tonic|ball_0|keepsake)$/.test(p)), ['tonic', 'ball_0', 'keepsake']);
            await g.press('Enter', 5); ok('a Tonic helps', [await g.get('Tonics'), await g.get('Health'), (await pics()).includes('w_better')], [1, 19, true]); await g.press('Enter', 5); await g.press('Enter', 5); ok('not more than full', [await g.get('Tonics'), await g.get('Health') === await g.get('SMax')], [0, true]); await g.press('Enter', 5); ok('and none are left', (await pics()).includes('a_use1'), false);
            await g.press('ArrowDown', 5); ok('the Trainer Card', [(await pics()).includes('tcard'), (await g.words()).some(l => l.includes('Rin'))], [true, true]); await g.press('ArrowDown', 5); await g.set('Money', 421); await g.press('Enter', 5); ok('Save', [(await pics()).includes('w_saved'), (await g.storage()).includes('|421|')], [true, true]);
            await g.press('ArrowDown', 5); await g.press('Enter', 60); ok('Main menu', [await g.scr(), (await g.words())[0]], ['m', 'Rin']); ok('the song is back', (await g.sounds()).filter(s => s.seconds > 100).length > 0, true); await g.press('Enter', 90); ok('Continue: the same spot, the same things', [await g.get('Md'), (await g.at()).map(v => Math.round(v * 10)), await g.get('Tonics')], ['f', [110, 60], 0]);
            await g.click(60, 28, 10); ok('the button in the corner', await g.get('Md'), 'p'); for (const [y, i] of [[182, 2], [244, 3], [306, 4], [368, 5], [120, 1]]) { await g.click(140, y, 5); ok('click ' + i, await g.get('Sel'), i); } await g.click(140, 306, 5); await g.click(764, 234, 5); ok('click Save now', (await pics()).includes('w_saved'), true); await g.press('Escape', 10); ok('closed', await g.get('Md'), 'f'); return g;
        },
        // many duels with moves at random: the rules hold in every one
        async duels() {
            const g = await fast({ store: {} }), end = { 1: 0, 2: 0 }; let rounds = 0;
            for (let n = 0; n < 15; n++) {
                const mon = n % 3 + 1; await g.store({ save1: save2('Rin', { mon, health: MONS[mon - 1].hp, uses: n % 5 === 4 ? [0, 0, 0, 0] : [30, 20, 20, 5], y_: 6.6 }) }); await g.load(); await g.menu(); await g.press('Enter', 60); await g.walk([11, 5.8]);
                const r = await g.page.evaluate(async n => { const bad = [], L = G.raw, E = { fx: 2, hp: 3, faint: 5, choose: 11 }; let seen = '', rounds = 0; for (let i = 0; i < 60 * 400; i++) { G.key('Enter', i % 6 < 2); if (i % 12 === 5) for (const k of ['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown']) G.key(k, Math.random() < .3); if (i % 12 === 8) for (const k of ['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown']) G.key(k, false); G.step(1); if (i % 200 === 0) await new Promise(q => setTimeout(q)); if (G.get('Step') === 5) break; if (G.get('Md') !== 'b') continue;
                    const ops = G.get('EvO'), a = G.get('EvA'), b = G.get('EvB'), hp = G.get('BHp'), key = JSON.stringify([ops, a, b, G.get('EvT')]); if (key === seen || !ops.length) continue; seen = key; rounds++;
                    const f = ops.indexOf(E.faint); if (f > -1 && ops.slice(f).some((o, k) => o === E.fx || o === E.hp)) bad.push('acts after the end'); if (f > -1 && ops.includes(E.choose)) bad.push('goes on after the end'); if (hp.some(h => h < 0 || h !== Math.floor(h))) bad.push('health ' + hp); if ((f > -1) !== hp.includes(0)) bad.push('fainted without reason'); if (ops.filter((o, k) => o === E.fx && a[k] === 1).length > 1 || ops.filter((o, k) => o === E.fx && a[k] === 2).length > 1) bad.push('twice in a round'); if (G.get('Uses').some(u => u < 0) || G.get('BUse').some(u => u < 0)) bad.push('uses'); if (G.get('Tonics') < 0) bad.push('tonics'); if (L('BSt').some(s => Math.abs(s) > 4)) bad.push('stages'); }
                    for (const k of ['Enter', 'ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown']) G.key(k, false); return { bad, rounds, duel: G.get('Duel'), level: G.get('Level'), step: G.get('Step') }; }, n);
                ok('duel ' + n, [r.bad, r.step, r.level === (r.duel === 1 ? 6 : 5)], [[], 5, true]); end[r.duel]++; rounds += r.rounds;
            } ok('some won, some lost ' + JSON.stringify(end) + ', rounds ' + rounds, end[1] > 1 && end[2] > 1, true); return g;
        },
        // the buttons of the duel, by mouse and keys
        async duel() {
            const g = await fast({ store: { save1: save2('Rin', { y_: 6.6, health: HP }) } }); await g.menu(); await g.press('Enter', 60); await g.walk([11, 5.8]); const menu = () => g.read('get("Bp") == "menu"', 60, 6), line = async () => { await g.steps(3); return g.raw('Line'); }; await menu();
            for (const [at, i] of [[[440, 459], 2], [[840, 459], 3], [[640, 494], 4], [[640, 424], 1]]) { await g.move(...at); ok('hover ' + i, await g.get('Sel'), i); }
            await g.click(640, 494, 0); ok('Run', await line(), 'Run away from Jake? You would never hear the end of it!'); await menu(); await g.click(840, 459, 0); ok('Aethermon', await line(), NAME + ' is already out there!'); await menu();
            await g.click(440, 459, 5); ok('Bag', await g.get('Bp'), 'bag'); await g.click(478, 426, 0); ok('a Tonic at full health', [await line(), await g.get('Tonics')], [NAME + ' is in the best of health already.', 2]); await menu();
            await g.click(640, 424, 5); ok('Fight', [await g.get('Bp'), await g.get('Sel')], ['moves', 1]); await g.click(900, 460, 5); ok('Back', await g.get('Bp'), 'menu'); await g.press('ArrowUp', 1); await g.press('Enter', 3); await g.press('ArrowRight', 1); ok('arrows', await g.get('Sel'), 2); await g.press('ArrowDown', 1); ok('  down', await g.get('Sel'), 4); await g.press('Escape', 5); ok('Escape', await g.get('Bp'), 'menu');
            for (let i = 0; i < 9 && await g.get('Health') === HP; i++) { await g.press('ArrowUp', 1); await g.press('Enter', 3); await g.press('Enter', 0); await g.read('get("Bp") == "menu" || get("Md") != "b"', 90, 6); if (await g.get('Md') !== 'b') break; }
            if (await g.get('Md') === 'b') { const h = await g.get('Health'); await g.press('ArrowLeft', 1); await g.press('Enter', 3); await g.press('Enter', 1); ok('a Tonic', [await g.get('Tonics'), (await g.get('EvB'))[1]], [1, Math.min(HP, h + 10)]); } return g;
        },
        // everybody and everything there is to talk to, before and after
        async talk() {
            for (const step of [2, 6]) { const g = await fast({ store: { save1: save2('Rin', { step, mon: step > 3 ? 1 : 0, place: 1, x: 103, y_: 32, balls: 5, shard: 1 }) } }); await g.menu(); await g.press('Enter', 90); const said = {};
                for (const k of step > 3 ? ['valley', 'kitchen', 'bedroom', 'lab'] : ['valley', 'kitchen', 'bedroom']) { await g.go(k); const all = await g.page.evaluate(() => { const p = G.get('Place'), P = G.get('ThP'), X = G.get('ThX'), Y = G.get('ThY'), R = G.get('ThR'), A = G.get('AP'), ax = G.get('AX'), ay = G.get('AY'); return [...P.map((q, i) => q === p ? [101 + i, X[i], Y[i], R[i] * .8] : null), ...A.map((q, i) => i && q === p ? [i + 1, ax[i], ay[i], 1.35] : null)].filter(Boolean); });
                    for (const [id, x, y, r] of all) { if (step === 2 && (id === 3 || id === 4 || y > 68 && k === 'valley')) continue; await g.free(); if (await g.place() !== k) await g.go(k); const w = await g.walk([x, y], { near: r, seconds: 120 }); if (w) { if (/^mode/.test(w)) { await g.free(); continue; } ok('reach ' + id + ' in ' + k, w, ''); continue; } const n = await g.get('Near'); if (n !== id) { said[id] = 'other ' + n; continue; } await g.press('e', 0); await g.steps(4); ok('says something ' + id, [await g.get('Say'), (await g.raw('Line')).length > 8], [1, true]); said[id] = await g.raw('Line'); await g.read('get("Md") == "f" || get("Md") == "e"', 60); if (await g.get('Md') === 'e') await g.press('Enter', 60); } }
                ok('few were out of reach at step ' + step + ' ' + JSON.stringify(Object.entries(said).filter(([, v]) => /^other/.test(v))), Object.values(said).filter(v => /^other/.test(v)).length < 3, true); if (step === 6) return g; ok('no errors', await g.errors(), []); await g.close(); }
        },
        // the bridge is shut before the duel, the lab before the dig, and somebody says why
        async shut() {
            const g = await fast({ store: { save1: save2('Rin', { step: 2, mon: 0, place: 1, x: 95, y_: 35.6 }) } }); await g.menu(); await g.press('Enter', 90); await g.down('ArrowLeft'); await g.steps(200); await g.up('ArrowLeft'); ok('the keeper steps in', [await g.get('Md'), await g.get('Who') === 8], ['s', true]); await g.free(); const [x] = await g.at(); ok('and you are back on this side', x > 90, true);
            for (let i = 0; i < 6; i++) { await g.down('ArrowLeft'); await g.down('Shift'); await g.steps(90); await g.up('Shift'); await g.up('ArrowLeft'); await g.free(); } ok('again and again', (await g.at())[0] > 89, true);
            await g.walk('lab_door', { seconds: 120 }); await g.down('ArrowUp'); await g.steps(20); await g.up('ArrowUp'); ok('the lab', [await g.get('Md'), (await g.raw('Line')).startsWith('I promised')], ['s', true]); await g.free(); ok('still outside', await g.place(), 'valley'); return g;
        },
    };
};
