// Builds the Grand Seas key art from the game's own map, ship, characters, clouds, emblem and lettering. Run: node render-art.mjs
import { execSync } from 'node:child_process';
import { readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';

const studio = createRequire(new URL('../../studio/package.json', import.meta.url)), JSZip = studio('@turbowarp/jszip');
const { chromium } = (() => { try { return createRequire(import.meta.url)('playwright'); } catch { return createRequire(`${execSync('npm root -g').toString().trim()}/`)('playwright'); } })();
const game = JSON.parse(readFileSync(new URL('./game.json', import.meta.url), 'utf8'));
const zip = await JSZip.loadAsync(readFileSync(new URL(game.project, import.meta.url)));
const project = JSON.parse(await zip.file('project.json').async('string'));
const cache = {};
for (const t of project.targets) for (const c of t.costumes) if (/^(Map|NPC|MainMenu|Avatar|Enemy)$/.test(t.name)) cache[`${t.name}/${c.name}`] = zip.file(c.md5ext);
const svg = name => cache[name].async('string');
const uri = async name => `data:image/svg+xml;base64,${Buffer.from(await svg(name)).toString('base64')}`;
// The Scratch "Marker" font that the in-game logo uses, from the TurboWarp runtime.
const fonts = readFileSync(studio.resolve('@turbowarp/packager/dist/scaffolding/scaffolding-min.js'), 'utf8').match(/d09GMg[A-Za-z0-9+/=]{2000,}/g);
const MARKER = fonts[2];

const tiles = await Promise.all(Array.from({ length: 12 }, (_, i) => uri(`Map/tile${i + 1}`)));
const [ship, cloud, logoSource] = await Promise.all([uri('NPC/ship'), uri('MainMenu/cloud'), svg('MainMenu/logo')]);
const people = Object.fromEntries(await Promise.all(['vil1_0', 'vil2_2', 'vil3_1', 'vil4_0', 'vil5_3', 'npc1_i1', 'npc5_i1', 'npc6_i1'].map(async n => [n, await uri(`NPC/${n}`)])));
const defs = logoSource.match(/<defs>.*?<\/defs>/s)[0], emblem = logoSource.slice(logoSource.indexOf('<g transform="translate(70 84)'), logoSource.indexOf('<text'));

const word = (t, x, y, size, w) => `<text x="${x}" y="${y}" font-family="Marker" font-size="${size}" fill="#3a1204" stroke="#3a1204" stroke-width="${w}" stroke-linejoin="round">${t}</text><text x="${x}" y="${y}" font-family="Marker" font-size="${size}" fill="url(#gold)" stroke="#ffeeb0" stroke-width=".7">${t}</text>`;
const logo = width => `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" viewBox="0 0 352 174" style="overflow:visible;display:block">${defs.replace('</defs>', '<linearGradient id="gold" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffe27a"/><stop offset=".5" stop-color="#ff9f26"/><stop offset="1" stop-color="#e2481a"/></linearGradient></defs>')}${emblem}${word('GRAND', 122, 74, 50, 10)}${word('SEAS', 132, 132, 62, 11)}</svg>`;

const wake = `<svg width="520" height="200" viewBox="0 0 520 200" style="position:absolute;left:-514px;top:-101px;overflow:visible"><defs><filter id="foam" x="-10%" y="-30%" width="120%" height="160%"><feTurbulence type="fractalNoise" baseFrequency=".035 .06" numOctaves="4" seed="4" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="26"/><feGaussianBlur stdDeviation=".9"/></filter><linearGradient id="wk" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".7" stop-color="#e9fbff" stop-opacity=".5"/><stop offset="1" stop-color="#fff" stop-opacity=".95"/></linearGradient></defs>
<g filter="url(#foam)"><path d="M0 22Q260 62 470 74L600 84Q520 70 440 60Q220 34 0 22ZM0 178Q260 138 470 126L600 116Q520 130 440 140Q220 166 0 178Z" fill="url(#wk)"/><path d="M60 88Q300 90 440 94V108Q300 112 60 114Z" fill="url(#wk)" opacity=".8"/><path d="M590 82Q618 90 622 100Q618 110 590 118Q606 100 590 82Z" fill="#fff" opacity=".85"/></g></svg>`;

/** World units: the map is 3200 x 2400 with open sea around it. `at` is the world point at the middle of the picture. */
function world({ w, h, scale, at, turn = 0, ships, crowd = [], clouds, sun }) {
  const img = (src, x, y, width, rot = 0, extra = '') => `<img src="${src}" style="position:absolute;left:${x}px;top:${y}px;width:${width}px;transform:translate(-50%,-50%) rotate(${rot}deg);${extra}">`;
  const sea = `<div style="position:absolute;left:-4000px;top:-4000px;width:11200px;height:10400px;background:#1f73c0"></div>
<svg style="position:absolute;left:-2400px;top:-2000px" width="8000" height="6400"><defs><pattern id="wave" width="150" height="64" patternUnits="userSpaceOnUse"><path d="M6 16q14 -6 28 0t28 0M84 46q14 -6 28 0t28 0" stroke="#4d97d8" stroke-width="2" fill="none" opacity=".55"/></pattern></defs><rect width="8000" height="6400" fill="url(#wave)"/>
<g transform="translate(2400 2000)" ><path d="M4 742C-55 860 -92 990 -92 1115S-55 1385 4 1503ZM1212 2396C1400 2436 1560 2452 1720 2450S2030 2430 2203 2396Z" fill="#3aa9d3"/><path d="M4 1008Q-24 1120 4 1234Z" fill="#74d3e5"/></g></svg>`;
  const land = tiles.map((t, i) => `<img src="${t}" style="position:absolute;left:${(i % 4) * 800}px;top:${Math.floor(i / 4) * 800}px;width:801px;height:801px">`).join('');
  // The shallows are cut off at the edge of the map, so the sea above completes their curve. This darkens the deep water.
  const deep = `<div style="position:absolute;left:-4000px;top:-4000px;width:11200px;height:10400px;background:radial-gradient(ellipse 2150px 1640px at 5600px 5200px,rgba(8,30,78,0) 72%,rgba(8,30,78,.34) 90%,rgba(5,18,58,.8) 150%)"></div>`;
  const vessels = ships.map(s => `<div style="position:absolute;left:${s.x}px;top:${s.y}px;transform:rotate(${s.rot}deg) scale(${s.size})">${s.still ? '' : wake}<img src="${ship}" style="position:absolute;left:-110px;top:-42px;width:220px;filter:drop-shadow(-7px 9px 5px rgba(3,14,44,.55))"></div>`).join('');
  const sky = clouds.map(([x, y, size, blur, a = 1, shade = 1]) => `<img src="${cloud}" style="position:absolute;left:${x - size * .16}px;top:${y + size * .32}px;width:${size}px;filter:brightness(0) blur(${blur + 9}px);opacity:${.3 * shade}"><img src="${cloud}" style="position:absolute;left:${x}px;top:${y}px;width:${size}px;filter:blur(${blur}px) drop-shadow(0 ${size * .02}px ${size * .03}px rgba(120,70,60,.5));opacity:${a}">`).join('');
  return `<div style="position:absolute;inset:0;overflow:hidden;background:#123c7c"><div style="position:absolute;left:${w / 2}px;top:${h / 2}px;transform:scale(${scale}) rotate(${turn}deg) translate(${-at[0]}px,${-at[1]}px);transform-origin:0 0">${sea}${land}${deep}${crowd.map(([n, x, y, r]) => img(people[n], x, y, 58, r, 'filter:drop-shadow(3px 5px 3px rgba(0,0,0,.4))')).join('')}${vessels}</div>
<svg width="${w}" height="${h}" style="position:absolute;inset:0;mix-blend-mode:screen;opacity:.8;-webkit-mask-image:radial-gradient(ellipse ${w * .5}px ${h * .75}px at ${sun[0]}% ${sun[1]}%,#000,transparent);mask-image:radial-gradient(ellipse ${w * .5}px ${h * .75}px at ${sun[0]}% ${sun[1]}%,#000,transparent)"><filter id="glint"><feTurbulence type="turbulence" baseFrequency=".012 .05" numOctaves="3" seed="9"/><feColorMatrix values="0 0 0 0 1  0 0 0 0 .9  0 0 0 0 .66  0 -9 0 0 1.35"/></filter><rect width="100%" height="100%" filter="url(#glint)" opacity=".22"/></svg>
<div style="position:absolute;inset:0;background:linear-gradient(115deg,rgba(24,34,104,.5),rgba(120,60,110,.16) 45%,rgba(255,150,60,.3));mix-blend-mode:multiply"></div>${sky}
<div style="position:absolute;inset:0;background:radial-gradient(ellipse 75% 120% at 100% -8%,rgba(255,196,96,.75),rgba(255,140,60,.25) 45%,rgba(255,120,60,0) 72%);mix-blend-mode:soft-light"></div>
<div style="position:absolute;inset:0;background:radial-gradient(ellipse 70% 100% at 100% -5%,rgba(255,200,110,.55),rgba(255,140,80,.12) 50%,rgba(255,140,80,0) 75%);mix-blend-mode:screen"></div>
<div style="position:absolute;inset:0;background:radial-gradient(ellipse at 56% 46%,rgba(4,10,34,0) 50%,rgba(4,10,34,.62) 100%)"></div></div>`;
}
const crowd = [['vil1_0', 1340, 1452, 40], ['vil2_2', 1190, 1440, 90], ['vil3_1', 1660, 1470, -70], ['npc5_i1', 1450, 1530, 10], ['vil4_0', 980, 1460, 0], ['vil5_3', 1500, 1290, 150], ['npc1_i1', 2215, 2090, 90], ['npc6_i1', 2282, 2190, 180]];
const SCENES = {
  hero: { w: 1920, h: 620, scale: .92, at: [330, 1400], turn: -4, crowd, sun: [38, 45], ships: [{ x: -260, y: 1360, rot: 11, size: 2.0 }, { x: -640, y: 1130, rot: 14, size: .95 }], clouds: [[-150, 470, 620, 5, .95], [1560, -140, 560, 6, .95], [640, 520, 380, 3, .85], [420, -90, 340, 3, .8]], over: '<div style="position:absolute;inset:0;background:linear-gradient(90deg,rgba(4,12,40,.62),rgba(4,12,40,0) 38%)"></div>' },
  landscape: { w: 920, h: 430, scale: .7, at: [250, 1420], turn: -4, crowd, sun: [30, 60], ships: [{ x: -190, y: 1500, rot: 9, size: 1.7 }], clouds: [[-150, 350, 330, 3, .95], [720, -80, 300, 3, .95], [400, 372, 230, 2, .85]], over: `<div style="position:absolute;inset:0;background:radial-gradient(ellipse 60% 90% at 12% 20%,rgba(4,12,40,.72),rgba(4,12,40,0))"></div><div style="position:absolute;left:26px;top:18px;filter:drop-shadow(0 5px 12px rgba(2,8,30,.8))">${logo(330)}</div>` },
  portrait: { w: 600, h: 900, scale: .88, at: [2235, 2210], turn: 0, crowd, sun: [50, 80], ships: [{ x: 2392, y: 2428, rot: -5, size: 1.4, still: true }], clouds: [[-150, 540, 330, 4, .95], [440, 640, 300, 4, .9], [330, -70, 380, 5, .95], [-170, -40, 300, 4, .85]], over: `<div style="position:absolute;inset:0;background:linear-gradient(0deg,rgba(3,9,34,.95),rgba(3,9,34,.72) 24%,rgba(3,9,34,0) 44%)"></div><div style="position:absolute;left:52px;top:622px;filter:drop-shadow(0 8px 18px rgba(2,6,24,.9))">${logo(500)}</div>` },
};
const iconHtml = `<div style="position:absolute;inset:0;background:radial-gradient(circle at 50% 42%,#3aa0e6,#144a94 55%,#071c4c)"></div>
<svg width="256" height="256" style="position:absolute;inset:0" viewBox="0 0 256 256"><g opacity=".16" fill="#ffe9a8">${Array.from({ length: 12 }, (_, i) => `<path d="M128 118L${(128 + 260 * Math.cos((i - .22) * Math.PI / 6)).toFixed(1)} ${(118 + 260 * Math.sin((i - .22) * Math.PI / 6)).toFixed(1)}L${(128 + 260 * Math.cos((i + .22) * Math.PI / 6)).toFixed(1)} ${(118 + 260 * Math.sin((i + .22) * Math.PI / 6)).toFixed(1)}Z"/>`).join('')}</g>
<path d="M0 208Q32 190 64 208T128 208T192 208T256 208V256H0Z" fill="#1f73c0"/><path d="M0 224Q32 206 64 224T128 224T192 224T256 224V256H0Z" fill="#0d3f86"/><path d="M0 208Q32 190 64 208T128 208T192 208T256 208" fill="none" stroke="#a9e6f2" stroke-width="4"/>
${defs}<g transform="translate(24 8) scale(1.49)" style="filter:drop-shadow(0 4px 5px rgba(2,8,30,.7))">${emblem}</g><rect x="2" y="2" width="252" height="252" fill="none" stroke="#e8a33a" stroke-width="4"/></svg>`;

const browser = await chromium.launch();
async function render(name, w, h, html, transparent = false) {
  const page = await browser.newPage({ viewport: { width: w, height: h } });
  await page.setContent(`<style>@font-face{font-family:Marker;src:url(data:font/woff2;base64,${MARKER})}</style><body style="margin:0;overflow:hidden;background:transparent">${html}</body>`);
  await page.evaluate(async () => { await document.fonts.load('20px Marker'); await Promise.all([...document.images].map(i => i.decode())); });
  writeFileSync(new URL(`art/${name}.png`, import.meta.url), await page.screenshot({ omitBackground: transparent }));
  await page.close();
}
await Promise.all([
  ...Object.entries(SCENES).map(([n, s]) => render(n, s.w, s.h, world(s) + s.over)),
  render('icon', 256, 256, iconHtml),
  render('logo', 960, 460, `<div style="padding:8px 30px">${logo(900)}</div>`, true),
]);
await browser.close();
