#!/usr/bin/env node
// Grand Seas command line: jump anywhere in the game without playing through it.
//
//   node gs.js list                                   scenarios + jump targets
//   node gs.js jump chief                             load a scenario headless, print the game state
//   node gs.js jump chief --keys "d:1,j,j,k" --run 3 --shot out/chief.png
//   node gs.js jump swords --set ActiveSlot=2 --state '{"equip":{"sword":"shusui"}}' --at mara
//   node gs.js jump new --level 9 --gold 5000 --at "Bandit Camp"
//   node gs.js code shusui-seal                       print an SC6 save code to paste into Load Game on turbowarp.org
//   node gs.js repl chief                             interactive session with `g` (await g.press('j') ...)
//
// Options: --sb3 FILE (default: newest builds/*.sb3)  --render (TurboWarp player in Chromium; implied by --shot)
//   --at TARGET  --set Var=value (repeatable; JSON values ok)  --state JSON (merged into the save state)
//   --level N --gold N --xp N --points N (state shortcuts)   --keys SCRIPT  --run SECONDS
//   --shot FILE   --shots DIR --every SECONDS (a screenshot series while --run plays)   --eval "JS"   --json
//
// --keys script: comma separated steps. "j" taps a key, "d:1.5" holds it 1.5 s, "wait:2" just plays 2 s,
//   "space" / "enter" / "left arrow" etc are TurboWarp key names.
const GS = require('./harness');
const { resolveTarget } = require('./harness/scenarios');

function parse(argv) {
    const o = { _: [], set: {} };
    for (let i = 0; i < argv.length; i++) {
        const a = argv[i];
        if (!a.startsWith('--')) { o._.push(a); continue; }
        const k = a.slice(2);
        if (['render', 'json'].includes(k)) { o[k] = true; continue; }
        const v = argv[++i];
        if (k === 'set') { const j = v.indexOf('='); o.set[v.slice(0, j)] = val(v.slice(j + 1)); } else o[k] = v;
    }
    return o;
}
const val = s => { try { return JSON.parse(s); } catch (e) { return s; } };

function buildExtra(o) {
    const state = o.state ? JSON.parse(o.state) : {};
    for (const k of ['level', 'gold', 'xp', 'points']) if (o[k] !== undefined) state[k] = Number(o[k]);
    const extra = { state, set: o.set };
    if (o.at) extra.at = o.at;
    return extra;
}

async function runKeys(g, script) {
    for (const step of script.split(',').map(s => s.trim()).filter(Boolean)) {
        const [k, t] = step.split(':');
        if (k === 'wait') await g.seconds(Number(t));
        else if (t) await g.hold(k, Number(t));
        else await g.press(k);
    }
}

function show(o, label, data) {
    if (o.json) console.log(JSON.stringify({ [label]: data }));
    else console.log(label + ':', typeof data === 'string' ? data : JSON.stringify(data, null, 1).replace(/\n\s*/g, ' '));
}

(async () => {
    const o = parse(process.argv.slice(2));
    const cmd = o._[0] || 'help';
    if (cmd === 'help') { console.log(require('fs').readFileSync(__filename, 'utf8').split('\n').slice(1, 20).map(l => l.replace(/^\/\/ ?/, '')).join('\n')); return; }
    if (cmd === 'list') {
        console.log('Scenarios (node gs.js jump NAME):');
        for (const [k, s] of Object.entries(GS.SCENARIOS)) console.log('  ' + k.padEnd(15) + s.desc);
        const w = GS.world();
        console.log('\nJump targets (--at): x,y | spawn | chief');
        console.log('  actors:      ' + w.actors.map(a => a.key + ' (' + a.name + ')').join(', '));
        console.log('  zones:       ' + w.zones.map(z => z.name).join(', '));
        console.log('  discoveries: ' + w.discoveries.map(d => d.name).join(', '));
        console.log('  items:       ' + w.items.map(i => i.id + ' ' + i.name).join(', '));
        return;
    }
    if (cmd === 'code') {
        const name = o._[1] || 'new';
        const base = GS.SCENARIOS[name];
        if (!base) throw new Error('unknown scenario ' + name);
        const extra = buildExtra(o);
        const code = GS.saveCode(Object.assign({}, base.state || {}, extra.state));
        if (o.json) console.log(JSON.stringify({ code })); else {
            console.log(code);
            const at = extra.at || base.at;
            if (at) { const t = resolveTarget(GS.world(), at); console.error('(the save code has no position; the scenario puts you at ' + at + ' = ' + t.x + ',' + t.y + ')'); }
        }
        return;
    }
    if (cmd !== 'jump' && cmd !== 'repl') throw new Error('unknown command ' + cmd + ' (try: list, jump, code, repl)');

    const render = !!(o.render || o.shot || o.shots);
    const g = await GS.open({ sb3: o.sb3, render });
    try {
        const name = o._[1] || 'new';
        const r = await g.jump(name, buildExtra(o));
        if (r.code) show(o, 'save code', r.code);
        if (o.keys) await runKeys(g, o.keys);
        if (o.run) {
            if (o.shots) {
                const every = Number(o.every || 0.5); let n = 0;
                for (let t = 0; t < Number(o.run); t += every) { await g.shot(require('path').join(o.shots, String(n++).padStart(3, '0') + '.png')); await g.seconds(every); }
            } else await g.seconds(Number(o.run));
        }
        if (o.eval) {
            const fn = new Function('g', 'return (async () => { ' + (/\breturn\b/.test(o.eval) ? o.eval : 'return (' + o.eval + ');') + ' })();');
            show(o, 'eval', await fn(g));
        }
        if (o.shot) { await g.shot(o.shot); show(o, 'screenshot', o.shot); }
        show(o, 'status', await g.status());
        const errs = await g.errors(); if (errs.length) show(o, 'runtime errors', errs.slice(0, 5));
        if (cmd === 'repl') {
            console.log('\n`g` is live (await g.press("j"), await g.get("HP"), await g.jump("chief"), await g.shot("x.png") ...). Ctrl+D quits.');
            const r2 = require('repl').start({ prompt: 'gs> ' });
            r2.context.g = g; r2.context.GS = GS;
            await new Promise(res => r2.on('exit', res));
        }
    } finally { await g.close(); }
})().catch(e => { console.error(String(e && e.stack || e)); process.exit(1); });
