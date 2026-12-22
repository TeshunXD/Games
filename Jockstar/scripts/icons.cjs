// Renders assets/*.svg to the PNG, ICO and installer bitmaps. Run: node scripts/icons.cjs
const fs = require('fs'), path = require('path');
const { chromium } = require('playwright');
const dir = path.join(__dirname, '..', 'assets');
const uri = f => 'data:image/svg+xml;base64,' + fs.readFileSync(path.join(dir, f)).toString('base64');
(async () => {
  const b = await chromium.launch(), p = await b.newPage();
  const shot = async (w, h, html, transparent = true) => {
    await p.setViewportSize({ width: w, height: h });
    await p.setContent(`<body style="margin:0;overflow:hidden">${html}</body>`);
    await p.waitForFunction(() => [...document.images].every(i => i.complete));
    return p.screenshot({ omitBackground: transparent });
  };
  const sizes = [16, 20, 24, 32, 40, 48, 64, 128, 256];
  const pngs = [];
  for (const s of sizes) pngs.push(await shot(s, s, `<img src="${uri('mark.svg')}" width=${s} height=${s} style="display:block">`));
  const head = Buffer.alloc(6 + 16 * sizes.length); head.writeUInt16LE(1, 2); head.writeUInt16LE(sizes.length, 4);
  let off = head.length;
  sizes.forEach((s, i) => { const o = 6 + 16 * i; head[o] = head[o + 1] = s & 255; head.writeUInt16LE(1, o + 4); head.writeUInt16LE(32, o + 6); head.writeUInt32LE(pngs[i].length, o + 8); head.writeUInt32LE(off, o + 12); off += pngs[i].length; });
  fs.writeFileSync(path.join(dir, 'jockstar.ico'), Buffer.concat([head, ...pngs]));
  fs.writeFileSync(path.join(dir, 'mark-256.png'), pngs.at(-1));
  fs.writeFileSync(path.join(dir, 'wordmark.png'), await shot(1120, 144, `<img src="${uri('wordmark.svg')}" width=1120>`));
  fs.writeFileSync(path.join(dir, 'installer-side.png'), await shot(328, 628, `<div style="width:328px;height:628px;background:linear-gradient(160deg,#222831,#0b0d10 60%);position:relative;overflow:hidden">
    <svg viewBox="0 0 328 628" style="position:absolute" fill="none" stroke="#FFB72B"><path d="M250 330L300 450L420 500L300 550L250 670L200 550L80 500L200 450Z" opacity=".35" stroke-width="2"/><path d="M250 390L284 466L360 500L284 534L250 610L216 534L140 500L216 466Z" fill="#FFB72B" opacity=".12"/></svg>
    <img src="${uri('mark.svg')}" width=132 style="position:absolute;left:40px;top:64px"><img src="${uri('wordmark.svg')}" width=248 style="position:absolute;left:40px;top:226px"></div>`, false));
  await b.close();
})();
