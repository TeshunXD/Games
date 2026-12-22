#!/usr/bin/env node
// Screenshot tour: every screen of the game, rendered by the TurboWarp player at the project's stage size.
//   node tour.js [out_dir] [--sb3 FILE] [--only menu,hud,...]
// Writes one PNG per screen plus contact.png (all screens on one sheet) for quick layout review.
const path = require('path');
const fs = require('fs');
const GS = require('./harness');

const args = process.argv.slice(2);
const opt = k => { const i = args.indexOf('--' + k); return i >= 0 ? args.splice(i, 2)[1] : undefined; };
const sb3 = opt('sb3'); const only = (opt('only') || '').split(',').filter(Boolean);
const OUT = path.resolve(args[0] || 'out/tour');

const panel = mode => async g => { await g.set('UIMode', mode); await g.set('PanelSel', 1); await g.broadcast('Panel Open'); await g.seconds(0.8); };
const SHOTS = [
    ['menu', async g => { await g.boot(); await g.seconds(0.5); }],
    ['options', async g => { await g.boot(); await g.set('MenuSel', 4); await g.broadcast('Menu Confirm'); await g.until("get('GameState')==='options' && get('Busy')==0", 10); await g.seconds(0.3); }],
    ['options_page', async g => { await g.boot(); await g.set('OptSel', 1); await g.set('OptPage', 1); await g.set('RowSel', 1); await g.broadcast('Open Options'); await g.step(2); await g.until("get('Busy')==0", 10); await g.seconds(0.3); }],
    ['options_game', async g => { await g.boot(); await g.set('OptSel', 2); await g.set('OptPage', 2); await g.set('RowSel', 1); await g.broadcast('Open Options'); await g.step(2); await g.until("get('Busy')==0", 10); await g.seconds(0.3); }],
    ['creator', async g => { await g.boot(); await g.set('MenuSel', 2); await g.broadcast('Menu Confirm'); await g.until("get('GameState')==='creator' && get('Busy')==0", 10); await g.seconds(0.3); }],
    ['hud_village', async g => { await g.jump('new'); await g.seconds(1.5); }],
    ['fight_chief', async g => { await g.jump('chief'); await g.keyDown('d'); await g.seconds(0.6); await g.keyUp('d'); await g.press('j'); await g.seconds(0.4); }],
    ['tracker_notes', async g => { await g.jump('q1', { state: { trackpin: 1 } }); await g.seconds(0.6); }],
    ['dialog_rook', async g => { await g.jump('q1-turnin'); await g.press('e'); await g.seconds(0.8); }],
    ['shop_blades', async g => { await g.jump('shop'); await g.press('e'); await g.seconds(0.8); }],
    ['journal', async g => { await g.jump('q2'); await g.set('OpenJ', 1); await g.seconds(0.8); }],
    ['stats', async g => { await g.jump('swords', { state: { points: 6 } }); await g.press('p'); await g.seconds(0.8); }],
    ['pause', async g => { await g.jump('new'); await g.press('m'); await g.seconds(0.8); }],
    ['save_code', panel('save')],
    ['bounty', async g => { await g.jump('bounty'); await g.press('e'); await g.seconds(0.8); }],
    ['sail', async g => { await g.jump('sloop'); await panel('sail')(g); }],
    ['house', async g => { await g.jump('shusui-kade'); await g.seconds(0.5); }],
    ['minimap_edge', async g => { await g.jump('new', { at: 'Sunken Shipwreck' }); await g.seconds(1); }],
];

(async () => {
    fs.mkdirSync(OUT, { recursive: true });
    const g = await GS.open({ sb3, render: true });
    const [W, H] = await g.size();
    const done = [];
    for (const [name, fn] of SHOTS) {
        if (only.length && !only.includes(name)) continue;
        try {
            if (name === 'save_code') { await g.jump('new'); }
            await fn(g);
            const f = path.join(OUT, name + '.png'); await g.shot(f); done.push(f);
            const e = await g.errors(); console.log(name.padEnd(14), 'ok', e.length ? 'ERR ' + e[0] : '');
        } catch (e) { console.log(name.padEnd(14), 'FAILED', String(e.message || e)); }
    }
    await g.close();
    // contact sheet (python + PIL keeps node deps small)
    const cols = 3, tw = Math.round(W / 2), th = Math.round(H / 2);
    const py = `
from PIL import Image, ImageDraw
import sys, json
files=json.loads(sys.argv[1]); cols=${cols}; tw=${tw}; th=${th}
rows=(len(files)+cols-1)//cols; sheet=Image.new('RGB',(cols*tw,rows*(th+18)),(20,20,24)); d=ImageDraw.Draw(sheet)
for i,f in enumerate(files):
    im=Image.open(f).convert('RGB').resize((tw,th)); x=(i%cols)*tw; y=(i//cols)*(th+18)
    sheet.paste(im,(x,y+18)); d.text((x+6,y+3),f.split('/')[-1][:-4],fill=(230,230,230))
sheet.save(sys.argv[2])`;
    require('child_process').execFileSync('python3', ['-c', py, JSON.stringify(done), path.join(OUT, 'contact.png')]);
    console.log('contact sheet:', path.join(OUT, 'contact.png'));
})().catch(e => { console.error(e); process.exit(1); });
