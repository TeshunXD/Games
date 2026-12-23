// Jump points. Each scenario is a save state (turned into a real SC6 save code and loaded through the game's own
// Load Game path) plus where to stand and optional raw variable overrides. Add your own at the bottom.
//
// state fields (all optional, defaults = a fresh Open Seas character):
//   name, look [6], level, xp, points, stats [melee,defense,sword,fruit,haki], gold,
//   owned [item ids or names], equip {style, sword, fruit} (ids or names), slot (1 style / 2 sword / 3 fruit),
//   quest {step, active, prog}  (step 1-3 = Rook's chain, 4 = all done; active 0 none / 1 active / 2 ready to turn in)
//   trackpin, disc ('all' or names/indexes), miles ('all' or titles/indexes), chest, title, kills, maxcombo,
//   bclaimed, bstate [3], bprog [3], shuq (0-3)
// at: actor key/name (rook, mara, kade, seal...), zone name, discovery name, 'spawn', 'chief', or [x, y]
// set: { Var: value } applied after the load (stage variables; lists take arrays)

const SCENARIOS = {
    new:            { desc: 'Brand-new character straight from the creator (New Game, no save code)', newGame: true },
    q1:             { desc: "Bandit Beater active, 4/5 bandits down, standing at the Bandit Camp", state: { quest: { step: 1, active: 1, prog: 4 } }, at: 'Bandit Camp' },
    'q1-turnin':    { desc: 'Bandit Beater finished, next to Captain Rook to turn it in', state: { quest: { step: 1, active: 2, prog: 5 }, level: 2 }, at: 'rook' },
    q2:             { desc: 'Camp Cleanup active (Lv 3), at the Bandit Camp', state: { level: 3, gold: 420, quest: { step: 2, active: 1, prog: 0 }, owned: ['rusty'], equip: { sword: 'rusty' }, slot: 2 }, at: 'Bandit Camp' },
    chief:          { desc: "The Chief's Orders active (Lv 6), right next to the Bandit Chief", state: { level: 6, points: 0, stats: [6, 4, 5, 0, 0], gold: 900, quest: { step: 3, active: 1, prog: 0 }, owned: ['rusty', 'sailor'], equip: { sword: 'sailor' }, slot: 2 }, at: 'chief' },
    'chief-done':   { desc: 'Bandit Chief beaten, at Captain Rook to turn in (unlocks the sloop)', state: { level: 7, quest: { step: 3, active: 2, prog: 1 }, miles: ['Chief Breaker', 'Rising Star'], owned: ['rusty', 'sailor'], equip: { sword: 'sailor' }, slot: 2 }, at: 'rook' },
    sloop:          { desc: "All of Rook's quests done, starter sloop unlocked, at Dockmaster Hale", state: { level: 8, gold: 1500, quest: { step: 4, active: 0, prog: 0 }, miles: ['Chief Breaker', 'Rising Star', 'Captain of the Cay'], owned: ['rusty', 'sailor'], equip: { sword: 'sailor' }, slot: 2 }, at: 'hale' },
    'shusui-start': { desc: 'Hidden quest not started (Lv 5), outside the old house door', state: { level: 5, owned: ['rusty'], equip: { sword: 'rusty' }, slot: 2 }, at: 'door' },
    'shusui-kade':  { desc: 'Inside the old house next to Old Kade, quest not started', state: { level: 5, owned: ['rusty'], equip: { sword: 'rusty' }, slot: 2 }, at: 'kade' },
    'shusui-seal':  { desc: "Hidden quest step 1 (ShuQ 1), standing on the Captain's Seal", state: { level: 5, shuq: 1, owned: ['rusty'], equip: { sword: 'rusty' }, slot: 2 }, at: 'seal' },
    'shusui-return':{ desc: 'Seal found (ShuQ 2), inside the house next to Kade to hand it over', state: { level: 5, shuq: 2, owned: ['rusty'], equip: { sword: 'rusty' }, slot: 2 }, at: 'kade' },
    shusui:         { desc: 'Shusui owned and drawn (quest done), at the Training Grounds', state: { level: 12, shuq: 3, owned: ['rusty', 'shusui'], equip: { sword: 'shusui' }, slot: 2 }, at: 'Training Grounds' },
    swords:         { desc: 'All four swords owned (Lv 20, lots of energy), open meadow by Raider Beach', state: { level: 20, stats: [10, 10, 30, 5, 5], gold: 5000, shuq: 3, owned: ['rusty', 'sailor', 'saber', 'shusui'], equip: { sword: 'saber' }, slot: 2 }, at: [-1290, 0] },
    'fruit-volt':   { desc: 'Volt Fruit equipped (Lv 10)', state: { level: 10, stats: [5, 5, 0, 20, 0], owned: ['volt'], equip: { fruit: 'volt' }, slot: 3 }, at: [-1290, 0] },
    'fruit-ember':  { desc: 'Ember Fruit equipped (Lv 10)', state: { level: 10, stats: [5, 5, 0, 20, 0], owned: ['ember'], equip: { fruit: 'ember' }, slot: 3 }, at: [-1290, 0] },
    'fruit-pebble': { desc: 'Pebble Fruit equipped (Lv 10)', state: { level: 10, stats: [5, 5, 0, 20, 0], owned: ['pebble'], equip: { fruit: 'pebble' }, slot: 3 }, at: [-1290, 0] },
    'fruit-gust':   { desc: 'Gust Fruit equipped (Lv 10)', state: { level: 10, stats: [5, 5, 0, 20, 0], owned: ['gust'], equip: { fruit: 'gust' }, slot: 3 }, at: [-1290, 0] },
    haki:           { desc: 'All three Haki unlocked (Lv 8, Chief beaten)', state: { level: 8, quest: { step: 4 }, miles: ['Chief Breaker', 'Rising Star', 'Captain of the Cay'], owned: ['rusty'], equip: { sword: 'rusty' }, slot: 2 }, at: [-1290, 0] },
    shop:           { desc: 'Rich character (99,999 Gold) at Mara\'s Blade Stall', state: { level: 10, gold: 99999 }, at: 'st1' },
    bounty:         { desc: 'At the Bounty Board with all three bounties available', state: { level: 6, quest: { step: 4 }, miles: ['Chief Breaker'] }, at: 'board' },
    endgame:        { desc: 'Everything unlocked: Lv 50, every item, all discoveries/titles, quests done', state: {
        level: 50, points: 0, stats: [40, 40, 40, 13, 13], gold: 99999, owned: 'all', equip: { style: 'tide', sword: 'shusui', fruit: 'gust' }, slot: 2,
        quest: { step: 4 }, disc: 'all', miles: 'all', chest: 1, kills: 300, maxcombo: 40, bclaimed: 10, shuq: 3 }, at: 'spawn' },
};

// ---------- SC6 save code builder (mirrors "make save code" in gen/game_stage.py) ----------
function resolveItem(world, ref) {
    if (typeof ref === 'number') return ref;
    const r = String(ref).toLowerCase();
    const it = world.items.find(i => i.name.toLowerCase() === r) || world.items.find(i => i.name.toLowerCase().includes(r));
    if (!it) throw new Error('unknown item "' + ref + '" (items: ' + world.items.map(i => i.name).join(', ') + ')');
    return it.id;
}
function flags(world, list, names, value) {
    const out = new Array(list.length).fill(0);
    if (value === 'all') return out.fill(1);
    (value || []).forEach(v => {
        const i = typeof v === 'number' ? v - 1 : list.findIndex(n => n.toLowerCase() === String(v).toLowerCase());
        if (i < 0 || i >= list.length) throw new Error('unknown ' + names + ' "' + v + '" (' + list.join(', ') + ')');
        out[i] = 1;
    });
    return out;
}
function saveFields(world, s = {}) {
    const SH = world.idx.SHUSUI;
    const owned = new Array(world.items.length).fill(0); owned[0] = 1;              // Combat style is always owned
    const ownList = s.owned === 'all' ? world.items.map(i => i.id) : (s.owned || []).map(r => resolveItem(world, r));
    ownList.forEach(id => { owned[id - 1] = 1; });
    // no gear given: the starter kit "new game" hands out for the creator's 6th look choice (1 Volt, 2 Rusty Cutlass, 3 Street Brawl)
    const look6 = (s.look || [1, 1, 2, 1, 1, 1])[5];
    const eq = s.equip || (s.owned ? {} : [{ fruit: 6 }, { sword: 4 }, { style: 2 }][look6 - 1] || {});
    const equip = [eq.style ? resolveItem(world, eq.style) : 1, eq.sword ? resolveItem(world, eq.sword) : 0, eq.fruit ? resolveItem(world, eq.fruit) : 0];
    equip.forEach(id => { if (id) owned[id - 1] = 1; });
    let slot = s.slot || (equip[1] ? 2 : equip[2] ? 3 : 1);
    if (!equip[slot - 1]) slot = 1;
    const q = Object.assign({ step: 1, active: 0, prog: 0 }, s.quest || {});
    const shuq = s.shuq || 0;
    if (shuq === 3) owned[SH - 1] = 1;
    const miles = flags(world, world.milestones, 'milestone', s.miles);
    const disc = flags(world, world.discoveries.map(d => d.name), 'discovery', s.disc);
    const f = ['SC6', s.name || 'Tester', ...(s.look || [1, 1, 2, 1, 1, 1]),
        s.level || 1, s.xp || 0, s.points || 0, ...(s.stats || [0, 0, 0, 0, 0]), s.gold === undefined ? 50 : s.gold,
        ...owned.slice(0, 10), ...equip, slot, q.step, q.active, q.prog, s.trackpin || 0,
        '1' + disc.join(''), '1' + miles.join(''), s.chest || 0, s.title || 0, s.kills || 0, s.maxcombo || 0, s.bclaimed || 0,
        ...(s.bstate || [0, 0, 0]), ...(s.bprog || [0, 0, 0]), owned[SH - 1], shuq];
    if (f.length !== 50) throw new Error('save layout drifted: ' + f.length + ' fields before checksum (expected 50)');
    let cs = 0; for (let i = 3; i <= 50; i++) cs = (cs + Math.round(Number(f[i - 1])) * i) % 9973;
    f.push(cs);
    return f;
}
const saveCode = (world, state) => saveFields(world, state).join('|');

// ---------- jump targets ----------
function resolveTarget(world, at) {
    if (Array.isArray(at)) return { x: Number(at[0]), y: Number(at[1]) };
    if (typeof at === 'string' && /^-?\d+(\.\d+)?\s*,\s*-?\d+(\.\d+)?$/.test(at)) { const [x, y] = at.split(',').map(Number); return { x, y }; }
    const k = String(at).toLowerCase();
    if (k === 'spawn') return { x: world.spawn[0], y: world.spawn[1] };
    if (k === 'chief') { const c = world.enemySpawns.find(e => e.type === 3); return { x: c.x - 150, y: c.y - 20 }; }
    const a = world.actors.find(a => a.key === k || a.name.toLowerCase() === k);
    if (a) return { x: a.x, y: a.y + (a.i === world.idx.SEAL_I ? 0 : a.i === world.idx.EXIT_I ? 22 : -22), actor: a.i, indoor: a.i === world.idx.KADE_I || a.i === world.idx.EXIT_I };
    const z = world.zones.find(z => z.name.toLowerCase() === k);
    if (z) return { x: z.x, y: z.y };
    const d = world.discoveries.find(d => d.name.toLowerCase() === k);
    if (d) return { x: d.x, y: d.y };
    throw new Error('unknown target "' + at + '". Try: x,y | spawn | chief | ' + world.actors.map(a => a.key).join(' ') +
        ' | ' + world.zones.map(z => '"' + z.name + '"').join(' ') + ' | ' + world.discoveries.map(d => '"' + d.name + '"').join(' '));
}

module.exports = { SCENARIOS, saveFields, saveCode, resolveTarget, resolveItem };
