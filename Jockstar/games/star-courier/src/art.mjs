// Vector art for Star Courier. Everything is drawn here, nothing is imported.
import { text, textPath, GLYPHS } from './font.mjs';

export const C = { ink: '#070a18', cream: '#f4ead6', creamDark: '#a99a8c', orange: '#ff7a2f', orangeDark: '#b8401a', gold: '#ffc24a', cyan: '#63e6ff', blue: '#3a7bff', red: '#ff4d5e', mint: '#6dffc4' };
const rng = seed => () => ((seed = (seed * 48271) % 2147483647) / 2147483647);
const f = n => +n.toFixed(2);
const svg = (w, h, body, defs = '') => `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">${defs ? `<defs>${defs}</defs>` : ''}${body}</svg>`;
const linear = (id, stops, dir = 'x1="0" y1="0" x2="0" y2="1"') => `<linearGradient id="${id}" ${dir}>${stops.map(([o, c, a]) => `<stop offset="${o}" stop-color="${c}"${a === undefined ? '' : ` stop-opacity="${a}"`}/>`).join('')}</linearGradient>`;
const radial = (id, stops, pos = '') => `<radialGradient id="${id}" ${pos}>${stops.map(([o, c, a]) => `<stop offset="${o}" stop-color="${c}"${a === undefined ? '' : ` stop-opacity="${a}"`}/>`).join('')}</radialGradient>`;
const costume = (name, w, h, body, defs, cx = w / 2, cy = h / 2) => ({ name, svg: svg(w, h, body, defs), cx, cy });

// ---- sky ----
const SKIES = [
  ['#050716', '#101a3f', ['#2b4fb8', '#12a0a8', '#5a3aa8']],
  ['#0d0610', '#2a1026', ['#c2472a', '#7a2350', '#e08a35']],
  ['#030d14', '#06303a', ['#0f9a8a', '#1c6fb0', '#46c98a']],
  ['#090418', '#1f0d45', ['#7a35d8', '#d0419a', '#3247c8']],
  ['#030308', '#0d0f1c', ['#5a6a92', '#33406a', '#8a4a4a']],
];
export function skies() {
  return SKIES.map(([top, bottom, clouds], k) => {
    const r = rng(900 + k * 37);
    let defs = linear('s', [[0, top], [1, bottom]]), body = '<rect width="960" height="540" fill="url(#s)"/>';
    clouds.forEach((c, i) => { defs += radial(`c${i}`, [[0, c, .34], [.45, c, .15], [1, c, 0]]); });
    // a diagonal river of overlapping soft clouds reads as one nebula
    for (let i = 0; i < 34; i++) {
      const u = r(), x = u * 1100 - 70, y = 420 - u * 300 + (r() - .5) * 190, w = 90 + r() * 210;
      body += `<ellipse cx="${f(x)}" cy="${f(y)}" rx="${f(w)}" ry="${f(w * (.32 + r() * .3))}" transform="rotate(${f(-18 + r() * 14)} ${f(x)} ${f(y)})" fill="url(#c${Math.floor(r() * 3)})"/>`;
    }
    for (let i = 0; i < 150; i++) body += `<circle cx="${f(r() * 960)}" cy="${f(r() * 540)}" r="${f(.3 + r() * .6)}" fill="#dfe8ff" opacity="${f(.2 + r() * .5)}"/>`;
    return costume(`sky${k + 1}`, 960, 540, body, defs);
  });
}
export function starLayers() {
  return [[70, .7, .55], [32, 1.2, .8], [12, 1.9, 1]].map(([n, size, a], k) => {
    const r = rng(50 + k);
    let body = '<rect width="960" height="540" fill="#fff" opacity="0"/>';
    for (let i = 0; i < n; i++) {
      const x = f(6 + r() * 948), y = f(6 + r() * 528), s = size * (.6 + r() * .7), c = ['#ffffff', '#bfe0ff', '#ffe3bd'][Math.floor(r() * 3)];
      body += `<circle cx="${x}" cy="${y}" r="${f(s)}" fill="${c}" opacity="${a}"/>`;
      if (k === 2) body += `<circle cx="${x}" cy="${y}" r="${f(s * 3.6)}" fill="${c}" opacity=".13"/>`;
    }
    return costume(`stars${k + 1}`, 960, 540, body);
  });
}
function planet(name, size, [lit, mid, dark, glow], ring, seed) {
  const r = rng(seed), R = size * .33, c = size / 2;
  const defs = radial('g', [[0, lit], [.5, mid], [.86, dark], [1, '#04050d']], 'cx=".28" cy=".26" r=".95"') + radial('a', [[.7, glow, .5], [.77, glow, .42], [.84, glow, .16], [.92, glow, .05], [1, glow, 0]]) + linear('r', [[0, lit, .9], [.5, mid, .8], [1, dark, .75]], `gradientUnits="userSpaceOnUse" x1="${c - R * 1.4}" y1="0" x2="${c + R * 1.4}" y2="0"`);
  let bands = '';
  for (let i = 0; i < 9; i++) {
    const y = c - R + (i + .7) * (2 * R / 9.6), half = Math.sqrt(Math.max(0, R * R - (y - c) ** 2)) * .985, h = R * (.03 + r() * .07);
    bands += `<path d="M${f(c - half)} ${f(y)}Q${f(c)} ${f(y + R * .14)} ${f(c + half)} ${f(y)}Q${f(c)} ${f(y + R * .14 + h * 2)} ${f(c - half)} ${f(y)}Z" fill="${i % 2 ? lit : dark}" opacity="${f(.12 + r() * .16)}"/>`;
  }
  const e = (a, sweep) => `<path d="M${f(c - R * a)} ${c}A${f(R * a)} ${f(R * a * .22)} 0 0 ${sweep} ${f(c + R * a)} ${c}" fill="none" stroke="url(#r)" stroke-width="${f(R * .09)}"/>`;
  const rings = sweep => (ring ? `<g transform="rotate(-14 ${c} ${c})">${e(1.28, sweep)}${e(1.44, sweep)}</g>` : '');
  return costume(name, size, size, `<circle cx="${c}" cy="${c}" r="${f(R * 1.3)}" fill="url(#a)"/>${rings(1)}<circle cx="${c}" cy="${c}" r="${f(R)}" fill="url(#g)"/>${bands}<circle cx="${c}" cy="${c}" r="${f(R)}" fill="url(#t)"/>${rings(0)}`,
    defs + radial('t', [[.55, '#04050d', 0], [1, '#04050d', .82]], 'cx=".26" cy=".24" r="1"'));
}
export const planets = () => [planet('planet1', 420, ['#ffd9a0', '#d9824a', '#5b2540', '#ffb070'], true, 11), planet('planet2', 300, ['#c2fff0', '#2f9fb0', '#123a66', '#7fe9ff'], false, 23), planet('planet3', 360, ['#f0c8ff', '#8a56d0', '#2a1a62', '#c79bff'], true, 35)];

// ---- ship ----
export const SHIP_DEFS = linear('hull', [[0, '#fffaf0'], [.45, C.cream], [.75, '#c4b3a2'], [1, '#6d6070']]) + linear('stripe', [[0, '#ffa04f'], [1, C.orangeDark]]) + linear('metal', [[0, '#8b97b5'], [.5, '#4c5674'], [1, '#232943']])
  + linear('glass', [[0, '#d9fbff'], [.5, '#38b6e0'], [1, '#0e4f86']], 'x1="0" y1="0" x2=".6" y2="1"') + linear('fin', [[0, '#ff9a4a'], [1, '#c94a1d']]);
/** The courier ship in side view, nose to the right, about 128 x 64 units. */
export const SHIP_BODY = `
<path d="M30 20L14 3L34 3L62 20Z" fill="url(#fin)" stroke="${C.ink}" stroke-width="1.6" stroke-linejoin="round"/><path d="M20 6L34 6L38 9L23 9Z" fill="#ffd08a" opacity=".7"/>
<path d="M34 44L20 61L42 61L66 44Z" fill="#8c3416" stroke="${C.ink}" stroke-width="1.6" stroke-linejoin="round"/>
<path d="M4 23L22 19L22 45L4 41Z" fill="url(#metal)" stroke="${C.ink}" stroke-width="1.6" stroke-linejoin="round"/><path d="M4 26L8 25L8 39L4 38Z" fill="#ffe9b8"/><path d="M12 21.4V42.6M17 20.2V43.8" stroke="#161b30" stroke-width="1.6"/>
<path d="M20 18Q44 12 74 14Q104 18 124 33Q104 45 74 48Q44 50 20 46Z" fill="url(#hull)" stroke="${C.ink}" stroke-width="1.8" stroke-linejoin="round"/>
<path d="M21 31L88 30Q108 31 123 33Q104 44 78 46.6Q46 49 21 45Z" fill="#59495a" opacity=".3"/>
<path d="M21 27.5L70 26L78 32L70 37L21 38Z" fill="url(#stripe)"/><path d="M21 28.6L69 27.2" stroke="#ffc58a" stroke-width="1.2"/>
<path d="M74 15.4Q88 13.6 100 20.6Q106 24.4 107 26.6Q92 28.4 80 26.2Q74 21 74 15.4Z" fill="url(#glass)" stroke="${C.ink}" stroke-width="1.5"/><path d="M79 17.2Q88 16.4 95 20.4" stroke="#fff" stroke-width="1.7" fill="none" stroke-linecap="round" opacity=".9"/>
<path d="M40 16.6V24.6M56 15V24M46 40V47.6M64 39V47.4" stroke="#8d7c78" stroke-width="1" opacity=".75"/>
<path d="M34 34L58 33.4L74 44L52 45Z" fill="url(#metal)" stroke="${C.ink}" stroke-width="1.4" stroke-linejoin="round"/><path d="M37 35.4L57 35" stroke="#b7c3e2" stroke-width="1.2"/>
<circle cx="116" cy="32.4" r="1.7" fill="${C.cyan}"/><circle cx="30" cy="22" r="1.4" fill="#5b4c55"/><circle cx="34.5" cy="21.6" r="1.4" fill="#5b4c55"/>`;
export const ship = () => [costume('ship', 128, 64, SHIP_BODY, SHIP_DEFS, 64, 32)];
export const flames = () => [0, 1, 2, 3].map(i => {
  const l = [58, 70, 50, 64][i], w = [9, 8, 10, 8.5][i];
  return costume(`flame${i + 1}`, 90, 40, `<ellipse cx="66" cy="20" rx="24" ry="18" fill="url(#o)"/><path d="M84 ${20 - w}Q${84 - l * .5} ${20 - w * .9} ${84 - l} 20Q${84 - l * .5} ${20 + w * .9} 84 ${20 + w}Z" fill="url(#f)"/><path d="M84 ${20 - w * .5}Q${84 - l * .3} ${20 - w * .45} ${84 - l * .58} 20Q${84 - l * .3} ${20 + w * .45} 84 ${20 + w * .5}Z" fill="#fff" opacity=".92"/>`,
    linear('f', [[0, C.blue, 0], [.5, '#35b8ff', .8], [1, '#d8fbff']], 'x1="0" y1="0" x2="1" y2="0"') + radial('o', [[0, C.cyan, .5], [1, C.blue, 0]]), 84, 20);
});
export const aura = () => [0, 1].map(i => costume(`aura${i + 1}`, 190, 120, `<ellipse cx="95" cy="60" rx="90" ry="55" fill="url(#a)"/><path d="M60 ${12 - i * 3}Q176 ${16 + i * 4} 184 60Q176 ${104 - i * 4} 60 ${108 + i * 3}" fill="none" stroke="#e9fdff" stroke-width="${3 - i}" stroke-linecap="round" opacity=".9"/><path d="M36 ${28 + i * 6}H${84 + i * 14}M20 ${88 - i * 8}H${74 - i * 12}" stroke="${C.cyan}" stroke-width="2" stroke-linecap="round" opacity=".55"/>`,
  radial('a', [[.4, C.cyan, 0], [.85, C.cyan, .3], [1, '#ffffff', 0]])));

// ---- cargo and pickups ----
const crate = (name, a, b, c, glow) => costume(name, 56, 56, `<circle cx="28" cy="28" r="27" fill="url(#g)"/><path d="M28 9L45 18V37L28 47L11 37V18Z" fill="${c}" stroke="${C.ink}" stroke-width="2" stroke-linejoin="round"/><path d="M28 9L45 18L28 28L11 18Z" fill="${a}"/><path d="M11 18L28 28V47L11 37Z" fill="${b}"/><path d="M19.5 13.6L36.5 22.8V29L33 27.2V24.6L16 15.6Z" fill="${C.ink}" opacity=".45"/><path d="M28 28V47M28 28L45 18M28 28L11 18" stroke="${C.ink}" stroke-width="1.2" opacity=".6"/><path d="M13 19.6L27 27.6" stroke="#fff" stroke-width="1.3" opacity=".6"/><rect x="33" y="32" width="7" height="4.4" transform="skewY(-28) translate(0 18.6)" fill="${glow}"/>`,
  radial('g', [[.3, glow, .42], [1, glow, 0]]));
export const crates = () => [crate('crate', '#9fd4ff', '#3f6fc8', '#28457f', C.cyan), crate('crateGold', '#fff0b0', '#e59a22', '#8f4f12', C.gold)];
export const pickups = () => [
  costume('cell', 48, 48, `<circle cx="24" cy="24" r="23" fill="url(#g)"/><rect x="16" y="12" width="16" height="26" rx="3" fill="#132a45" stroke="${C.cyan}" stroke-width="2"/><rect x="20.5" y="8.6" width="7" height="4" fill="${C.cyan}"/><path d="M25.6 15.6L19.4 26H23.6L22 34.4L28.8 23.6H24.4Z" fill="#eaffff"/>`, radial('g', [[.2, C.cyan, .5], [1, C.cyan, 0]])),
  costume('repair', 48, 48, `<circle cx="24" cy="24" r="23" fill="url(#g)"/><path d="M24 8L37 13V25Q36 35 24 40Q12 35 11 25V13Z" fill="#0f3d36" stroke="${C.mint}" stroke-width="2" stroke-linejoin="round"/><path d="M21 16H27V21H32V27H27V32H21V27H16V21H21Z" fill="#eafff6"/>`, radial('g', [[.2, C.mint, .5], [1, C.mint, 0]])),
];

// ---- gate: a tall ring seen at an angle, split in two so the ship flies through it ----
const gateHalf = (name, front) => {
  const side = front ? 1 : 0, arc = (rx, ry) => `M60 ${130 - ry}A${rx} ${ry} 0 0 ${side} 60 ${130 + ry}`;
  let lights = '';
  for (let i = 0; i < 7; i++) { const a = (i + .5) / 7 * Math.PI, s = front ? 1 : -1; lights += `<circle cx="${f(60 + s * Math.sin(a) * 40)}" cy="${f(130 - Math.cos(a) * 112)}" r="3" fill="${i % 2 ? C.gold : '#fff6dc'}"/>`; }
  const shade = front ? ['#a08d88', '#f6e6ca'] : ['#4a4258', '#a08d88'];
  return costume(name, 120, 260, `${front ? '' : `<ellipse cx="60" cy="130" rx="40" ry="112" fill="url(#p)"/>`}<path d="${arc(40, 112)}" fill="none" stroke="${C.gold}" stroke-opacity=".22" stroke-width="30"/><path d="${arc(40, 112)}" fill="none" stroke="${C.ink}" stroke-width="19"/><path d="${arc(40, 112)}" fill="none" stroke="url(#m)" stroke-width="15"/><path d="${arc(front ? 45 : 35, front ? 117 : 107)}" fill="none" stroke="#fff" stroke-opacity="${front ? .55 : .15}" stroke-width="1.6"/>${lights}`,
    linear('m', [[0, shade[0]], [1, shade[1]]], `gradientUnits="userSpaceOnUse" x1="${front ? 60 : 14}" y1="0" x2="${front ? 106 : 60}" y2="0"`) + radial('p', [[0, C.gold, .3], [.7, C.orange, .16], [1, C.orange, .02]]));
};
export const gateBack = () => [gateHalf('back', false)];
export const gateFront = () => [gateHalf('front', true)];

// ---- hazards ----
export function rocks() {
  return [0, 1, 2, 3].map(k => {
    const r = rng(300 + k * 91), pts = [], n = 13;
    for (let i = 0; i < n; i++) { const a = i / n * Math.PI * 2, d = 44 * (.78 + r() * .24); pts.push([60 + Math.cos(a) * d, 60 + Math.sin(a) * d]); }
    const poly = (s, dx = 0, dy = 0) => pts.map(([x, y]) => `${f(60 + (x - 60) * s + dx)},${f(60 + (y - 60) * s + dy)}`).join(' ');
    let craters = '';
    for (let i = 0; i < 6; i++) { const a = r() * 6.28, d = 6 + r() * 26, s = 2.5 + r() * 6.5, x = f(60 + Math.cos(a) * d), y = f(60 + Math.sin(a) * d); craters += `<ellipse cx="${x}" cy="${y}" rx="${f(s)}" ry="${f(s * .8)}" fill="#2a2338" opacity=".6"/><path d="M${f(x - s * .9)} ${f(y + s * .3)}A${f(s)} ${f(s * .8)} 0 0 0 ${f(x + s * .9)} ${f(y + s * .3)}" stroke="#cdb9b4" stroke-width="1.3" fill="none" opacity=".55"/>`; }
    const [hi, mid, lo] = [['#c9b2a8', '#7d6674', '#2c2440'], ['#b8b4c8', '#69688a', '#23223f'], ['#d3a98c', '#8a5a56', '#33203a'], ['#aebfc4', '#5a7080', '#1e2a40']][k];
    let facets = '';
    for (let i = 0; i < n; i += 2) { const [a, b] = [pts[i], pts[(i + 1) % n]]; facets += `<path d="M60 60L${f(a[0])} ${f(a[1])}L${f(b[0])} ${f(b[1])}Z" fill="${i % 4 ? '#fff' : '#000'}" opacity=".07"/>`; }
    return costume(`rock${k + 1}`, 120, 120, `<polygon points="${poly(1)}" fill="url(#g)" stroke="${C.ink}" stroke-width="2.4" stroke-linejoin="round"/>${facets}${craters}<polygon points="${poly(.93, -1.5, -1.5)}" fill="none" stroke="#fff" stroke-width="1.4" opacity=".2"/>`, radial('g', [[0, hi], [.5, mid], [1, lo]], 'cx=".3" cy=".25" r=".9"'));
  });
}
export const drones = () => [0, 1].map(i => costume(`drone${i + 1}`, 96, 80, `<circle cx="42" cy="40" r="34" fill="url(#g)"/>
<path d="M66 34L90 18L82 40L90 62L66 46Z" fill="#3a2036" stroke="${C.ink}" stroke-width="1.8" stroke-linejoin="round"/><path d="M34 22L52 4L62 24Z" fill="#7c2440" stroke="${C.ink}" stroke-width="1.8" stroke-linejoin="round"/><path d="M34 58L52 76L62 56Z" fill="#4b1a34" stroke="${C.ink}" stroke-width="1.8" stroke-linejoin="round"/>
<path d="M8 40L28 22H62L76 40L62 58H28Z" fill="url(#h)" stroke="${C.ink}" stroke-width="2" stroke-linejoin="round"/><path d="M12 39L29 24.4H61" stroke="#ff9aa8" stroke-width="1.6" fill="none" opacity=".8"/><path d="M2 36H20V44H2Z" fill="url(#k)" stroke="${C.ink}" stroke-width="1.5"/>
<circle cx="42" cy="40" r="11" fill="#1a0b16"/><circle cx="${40 + i}" cy="40" r="${7 - i * 1.6}" fill="${C.red}"/><circle cx="${38 + i}" cy="38" r="2.4" fill="#fff"/><path d="M58 32H68M58 40H71M58 48H68" stroke="#2a1020" stroke-width="2.4"/>`,
  linear('h', [[0, '#c9405a'], [.5, '#7c2440'], [1, '#341429']]) + linear('k', [[0, '#8b97b5'], [1, '#232943']]) + radial('g', [[.4, C.red, .35], [1, C.red, 0]]), 42, 40));
export const bolts = () => [costume('bolt', 56, 28, `<ellipse cx="28" cy="14" rx="27" ry="13" fill="url(#g)"/><path d="M8 14Q16 8 46 11Q52 14 46 17Q16 20 8 14Z" fill="#ffd9d0"/>`, radial('g', [[0, C.red, .9], [.5, C.red, .35], [1, C.red, 0]]))];

// ---- effects ----
const dot = (name, a, b, s = 24) => costume(name, s, s, `<circle cx="${s / 2}" cy="${s / 2}" r="${s / 2}" fill="url(#g)"/>`, radial('g', [[0, '#fff'], [.25, a, .95], [1, b, 0]]));
export function effects() {
  const r = rng(77);
  const shards = [0, 1].map(k => { const p = Array.from({ length: 6 }, (_, i) => { const a = i / 6 * 6.28, d = 6 + r() * 6; return `${f(14 + Math.cos(a) * d)},${f(14 + Math.sin(a) * d)}`; }).join(' '); return costume(`shard${k + 1}`, 28, 28, `<polygon points="${p}" fill="${k ? '#69688a' : '#8d7480'}" stroke="${C.ink}" stroke-width="1.4"/><path d="M8 12L15 9" stroke="#fff" stroke-width="1.2" opacity=".5"/>`); });
  return [dot('spark', C.cyan, C.blue), dot('ember', C.gold, C.orange), dot('mint', C.mint, '#1a9c80'), ...shards,
    costume('blast', 200, 200, '<circle cx="100" cy="100" r="98" fill="url(#g)"/>', radial('g', [[0, '#fff'], [.2, '#ffe6a8', .95], [.5, C.orange, .55], [1, C.red, 0]])),
    costume('ring', 200, 200, `<circle cx="100" cy="100" r="88" fill="none" stroke="url(#g)" stroke-width="14"/>`, radial('g', [[.82, C.gold, 0], [.9, '#fff2c8'], [1, C.gold, 0]], 'gradientUnits="userSpaceOnUse" cx="100" cy="100" r="96"')),
    costume('ringBlue', 200, 200, `<circle cx="100" cy="100" r="88" fill="none" stroke="url(#g)" stroke-width="14"/>`, radial('g', [[.82, C.cyan, 0], [.9, '#eaffff'], [1, C.cyan, 0]], 'gradientUnits="userSpaceOnUse" cx="100" cy="100" r="96"'))];
}

// ---- interface ----
export const glyphs = () => GLYPHS.filter(c => c !== ' ').map(c => {
  const w = textPath(c, 0, 0, 40).width, x = 20 - w / 2 + (['I', '.', ',', "'", '!', ':'].includes(c) ? 5.3 : 0);
  const p = textPath(c, (['I', '.', ',', "'", '!', ':'].includes(c) ? 20 - 13.3 + 5.3 : x), 8, 40).d;
  return costume(`c${c}`, 40, 56, `<path d="${p}" fill="none" stroke="${C.ink}" stroke-opacity=".75" stroke-width="12" stroke-linejoin="round"/><path d="${p}" fill="none" stroke="#fff" stroke-width="6.4" stroke-linejoin="miter" stroke-linecap="square"/>`);
});
/** STAR COURIER wordmark with a delivery-stripe tail. Used in the game and in the key art. */
export function logoMarkup(pre = '') {
  const big = textPath('COURIER', 40, 98, 78, 1.8), top = textPath('STAR', 118, 26, 46, 2.6), w = 40 + big.width + 40;
  const cross = (x, y, s, c) => `<path d="M${x} ${y - s}L${x + s * .2} ${y - s * .2}L${x + s} ${y}L${x + s * .2} ${y + s * .2}L${x} ${y + s}L${x - s * .2} ${y + s * .2}L${x - s} ${y}L${x - s * .2} ${y - s * .2}Z" fill="${c}"/>`;
  const defs = linear(pre + 'lg', [[0, '#fffaf0'], [.52, '#ffe2ae'], [.54, '#ffb24a'], [1, '#f0641f']], `gradientUnits="userSpaceOnUse" x1="0" y1="92" x2="0" y2="184"`) + linear(pre + 'ls', [[0, '#ffffff'], [1, '#a9ecff']], 'gradientUnits="userSpaceOnUse" x1="0" y1="22" x2="0" y2="76"') + linear(pre + 'tail', [[0, C.orange, 0], [1, C.gold]], 'x1="0" y1="0" x2="1" y2="0"');
  const right = 118 + top.width + 26, end = 40 + big.width + 8;
  const body = `<path d="${big.d}" fill="none" stroke="#1a0b1c" stroke-width="30" stroke-linejoin="round" stroke-linecap="square"/><path d="${top.d}" fill="none" stroke="#1a0b1c" stroke-width="19" stroke-linejoin="round" stroke-linecap="square"/>
<path d="${big.d}" fill="none" stroke="url(#${pre}lg)" stroke-width="17" stroke-linejoin="miter" stroke-linecap="square"/><path d="${top.d}" fill="none" stroke="url(#${pre}ls)" stroke-width="8.4" stroke-linejoin="miter" stroke-linecap="square"/>
<path d="M${right} 31H${end}V38H${right}ZM${right + 16} 46H${end}V53H${right + 16}ZM${right + 32} 61H${end}V68H${right + 32}Z" fill="url(#${pre}tail)"/>${cross(72, 49, 33, '#1a0b1c')}${cross(72, 49, 26, '#fff3cf')}${cross(72, 49, 12, C.gold)}`;
  return { body, defs, w, h: 210 };
}
const keycap = (x, y, w, label) => `<rect x="${x}" y="${y}" width="${w}" height="26" rx="4" fill="#131a33" stroke="#8fa2cc" stroke-width="1.5"/><path d="M${x + 3} ${y + 22.5}H${x + w - 3}" stroke="#8fa2cc" stroke-width="1.5" opacity=".5"/>${text(label, x + w / 2, y + 8.4, 9.4, { fill: '#e8efff', align: 'center', weight: .95 })}`;
export const SECTORS = ['HARBOR LANE', 'CINDER BELT', 'THE SHALLOWS', 'VIOLET DEEP', 'OUTER DARK'];
export function ui() {
  const out = [], logo = logoMarkup(), k = .92;
  out.push(costume('logo', f(logo.w * k), f(logo.h * k), `<g transform="scale(${k})">${logo.body}</g>`, logo.defs));
  out.push(costume('prompt', 420, 40, `<rect x="6" y="3" width="408" height="34" fill="#05070f" opacity=".45"/>${text('PRESS SPACE OR CLICK TO FLY', 210, 13, 14, { fill: '#ffe2ae', align: 'center', weight: 1 })}`));
  const small = { fill: '#aebbe0', weight: .9 };
  out.push(costume('controls', 740, 66, `<rect x="0" y="4" width="740" height="58" fill="#05070f" opacity=".5"/>
${keycap(24, 20, 74, 'ARROWS')}${text('OR', 108, 29, 8.5, small)}${keycap(134, 20, 56, 'WASD')}${text('OR HOLD MOUSE', 200, 29, 8.5, small)}${text('STEER', 326, 28, 10, { fill: '#fff' })}
${keycap(398, 20, 64, 'SPACE')}${text('BOOST', 472, 28, 10, { fill: '#fff' })}${keycap(546, 20, 28, 'P')}${text('PAUSE', 582, 29, 8.5, small)}${keycap(644, 20, 28, 'M')}${text('MUTE', 682, 29, 8.5, small)}`));
  for (let i = 0; i <= 3; i++) out.push(costume(`hull${i}`, 130, 44, [0, 1, 2].map(n => `<g transform="translate(${4 + n * 42} 4)"><path d="M18 1L34 6.6V19Q32.6 30 18 36Q3.4 30 2 19V6.6Z" fill="${n < i ? 'url(#h)' : '#141a30'}" stroke="${n < i ? '#ffe2ae' : '#4a5578'}" stroke-width="1.8" stroke-linejoin="round"/>${n < i ? '<path d="M7 9.5L17 6V31" stroke="#fff" stroke-width="1.6" fill="none" opacity=".55"/>' : ''}</g>`).join(''), linear('h', [[0, '#ffb24a'], [1, '#d9481f']]), 0, 22));
  for (let i = 0; i <= 20; i++) out.push(costume(`energy${i}`, 150, 24, `<path d="M8 2H148L142 22H2Z" fill="#0a1024" stroke="#8fa2cc" stroke-width="1.6"/>${i ? `<path d="M10.4 5H${f(12 + i * 6.6)}L${f(8 + i * 6.6)} 19H6Z" fill="${i >= 6 ? 'url(#e)' : '#5a6a92'}"/>` : ''}<path d="M45 3L39.4 21" stroke="#0a1024" stroke-width="2"/>`, linear('e', [[0, '#d9fbff'], [1, '#2b9be0']]), 0, 12));
  SECTORS.forEach((n, i) => out.push(costume(`sector${i + 1}`, 700, 70, `<path d="M0 35H700" stroke="url(#l)" stroke-width="70"/>${text(n, 350, 20, 30, { fill: '#fff6e2', align: 'center', weight: 1, spacing: 2.4 })}`, linear('l', [[0, C.ink, 0], [.3, C.ink, .72], [.7, C.ink, .72], [1, C.ink, 0]], 'gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="700" y2="0"'))));
  out.push(costume('over', 520, 330, `<path d="M20 1H519V309L499 329H1V21Z" fill="#070b1c" fill-opacity=".9" stroke="${C.gold}" stroke-width="2"/><path d="M1 74H519" stroke="${C.gold}" stroke-opacity=".35"/>${text('END OF ROUTE', 260, 28, 24, { fill: '#ffe2ae', align: 'center', weight: 1.05, spacing: 2.2 })}
${text('SCORE', 60, 108, 12, small)}${text('PARCELS', 60, 164, 12, small)}${text('BEST', 60, 220, 12, small)}<path d="M60 142H460M60 198H460M60 252H460" stroke="#8fa2cc" stroke-opacity=".22"/>${text('SPACE TO FLY AGAIN', 260, 284, 13, { fill: '#fff', align: 'center' })}`));
  out.push(costume('best', 200, 34, `<path d="M10 1H199L189 33H1Z" fill="url(#b)"/>${text('NEW BEST', 100, 10, 13, { fill: '#2a0f08', align: 'center', weight: 1.15 })}`, linear('b', [[0, '#ffe2ae'], [1, '#ff8a35']])));
  out.push(costume('paused', 360, 90, `<path d="M16 1H359V73L343 89H1V17Z" fill="#070b1c" fill-opacity=".92" stroke="${C.gold}" stroke-width="2"/>${text('PAUSED', 180, 20, 24, { fill: '#ffe2ae', align: 'center', spacing: 2.6 })}${text('P TO CONTINUE', 180, 62, 10, { ...small, align: 'center' })}`));
  return out;
}
export const flash = () => [costume('flash', 960, 540, '<rect width="960" height="540" fill="#fff"/>'), costume('hurt', 960, 540, '<rect width="960" height="540" fill="url(#g)"/>', radial('g', [[.45, C.red, 0], [1, C.red, .85]], 'cx=".5" cy=".5" r=".72"'))];
