// Achievement icons, 128 x 128. The locked version is the same drawing in grey behind a padlock.
import { SHIP_BODY, SHIP_DEFS, crates, rocks, drones, planets, gateBack, gateFront } from './art.mjs';
import { text } from './font.mjs';

let scope = 0;
/** Places a costume inside the icon with its own gradient names. */
function place(svg, x, y, scale, rotate = 0) {
  const id = `i${scope++}_`, [, vw, vh] = svg.match(/viewBox="0 0 (\S+) (\S+)"/).map(Number), body = svg.replace(/^<svg[^>]*>|<\/svg>$/g, '').replace(/id="/g, `id="${id}`).replace(/url\(#/g, `url(#${id}`);
  return `<g transform="translate(${x} ${y}) rotate(${rotate}) scale(${scale}) translate(${-vw / 2} ${-vh / 2})">${body}</g>`;
}
const ship = (x, y, s, r) => place(`<svg viewBox="0 0 128 64"><defs>${SHIP_DEFS}</defs>${SHIP_BODY}</svg>`, x, y, s, r);
const [crate, gold] = crates().map(c => c.svg), rock = rocks().map(c => c.svg), drone = drones()[0].svg, planet = planets().map(c => c.svg);
const lines = (y, w, c = '#ffe2ae') => `<path d="M${8} ${y}H${8 + w}M14 ${y + 9}H${w}" stroke="${c}" stroke-width="3" stroke-linecap="round" opacity=".7"/>`;
export const ICONS = {
  first_class: ['#ffb24a', '#7c2f12', () => place(crate, 64, 66, 1.75, -8) + '<path d="M91 20L95 31L106 35L95 39L91 50L87 39L76 35L87 31Z" fill="#fff3cf"/>'],
  full_load: ['#4f8dff', '#152a66', () => place(crate, 40, 82, .98) + place(crate, 88, 82, .98) + place(crate, 64, 92, .98) + place(gold, 64, 55, 1.05) + place(crate, 40, 47, .7) + place(crate, 88, 47, .7) + place(gold, 64, 28, .62)],
  paint_scraper: ['#ff7a4a', '#5a1430', () => place(rock[2], 82, 92, .98, 20) + ship(58, 44, .86, 10) + '<path d="M66 63L58 74M76 65L72 77M86 65L87 74M54 60L44 68" stroke="#ffe9a8" stroke-width="3" stroke-linecap="round"/>'],
  clean_run: ['#5ff0c0', '#0d4a4a', () => '<path d="M64 14L104 28V62Q102 94 64 114Q26 94 24 62V28Z" fill="#0b2b30" stroke="#d7fff1" stroke-width="4" stroke-linejoin="round"/><path d="M64 20L98 32V62Q96 90 64 107Z" fill="#fff" opacity=".07"/>' + ship(64, 62, .66, -18)],
  outer_dark: ['#b06bff', '#1a0d40', () => place(planet[2], 78, 52, .3) + ship(44, 90, .58, -32) + text('5', 98, 90, 24, { fill: '#fff', align: 'center', weight: 1.2 })],
  century_courier: ['#ffd15a', '#6e3208', () => place(gateBack()[0].svg, 64, 58, .38) + place(gold, 64, 56, .95) + place(gateFront()[0].svg, 64, 58, .38) + `<path d="M14 88H114L106 114H22Z" fill="#2a0f08" stroke="#ffe2ae" stroke-width="2.5" stroke-linejoin="round"/>` + text('100', 64, 94, 14, { fill: '#ffe2ae', align: 'center', weight: 1.2 })],
  return_to_sender: ['#ff5468', '#3c0a28', () => lines(96, 34) + '<path d="M70 20L77 42L98 30L89 52L114 58L90 68L102 90L78 80L70 104L62 80L42 88L52 68L34 58L52 50L44 32L64 42Z" fill="#ffc24a" stroke="#fff3cf" stroke-width="2.5"/>' + place(drone, 80, 54, .74, 12) + ship(40, 82, .56, -22)],
};
export function iconSvg(id, locked) {
  const [glow, deep, draw] = ICONS[id];
  const art = `<rect width="128" height="128" fill="url(#bg)"/><path d="M0 0H128V128H0Z" fill="url(#ray)"/>${draw()}`;
  const frame = c => `<path d="M2 2H126V126H2Z" fill="none" stroke="${c}" stroke-width="4"/><path d="M6 6H122V122H6Z" fill="none" stroke="#000" stroke-opacity=".35" stroke-width="2"/>`;
  return `<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 128 128" style="display:block"><defs><radialGradient id="bg" cx=".5" cy=".42" r=".78"><stop offset="0" stop-color="${glow}"/><stop offset="1" stop-color="${deep}"/></radialGradient><linearGradient id="ray" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".28"/><stop offset=".45" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".35"/></linearGradient></defs>
${locked ? `<g style="filter:grayscale(1) brightness(.5) contrast(.85)">${art}</g><rect x="42" y="58" width="44" height="36" rx="3" fill="#1b2027" stroke="#9aa6b8" stroke-width="4"/><path d="M50 58V46Q50 33 64 33Q78 33 78 46V58" fill="none" stroke="#9aa6b8" stroke-width="6"/><path d="M64 70V82" stroke="#9aa6b8" stroke-width="6" stroke-linecap="round"/>${frame('#4a5362')}` : art + frame('#ffe2ae')}</svg>`;
}
