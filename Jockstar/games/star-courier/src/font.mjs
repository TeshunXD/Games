// "Jockstar Lane": an original stroke typeface on a 4 x 6 grid with cut corners. Every glyph is a list of polylines.
const G = {
  A: ['0,6 0,1.6 1.6,0 4,0 4,6', '0,3.7 4,3.7'], B: ['0,0 3,0 3.8,.8 3.8,2 3,2.8 0,2.8', '3,2.8 4,3.8 4,5.2 3.2,6 0,6 0,0'], C: ['4,0 1.4,0 0,1.4 0,6 4,6'],
  D: ['0,0 2.6,0 4,1.4 4,6 0,6 0,0'], E: ['4,0 0,0 0,6 4,6', '0,3 3.2,3'], F: ['4,0 0,0 0,6', '0,3 3.2,3'], G: ['4,0 1.4,0 0,1.4 0,6 4,6 4,3.2 2.2,3.2'],
  H: ['0,0 0,6', '4,0 4,6', '0,3 4,3'], I: ['2,0 2,6'], J: ['4,0 4,4.6 2.6,6 0,6 0,4.4'], K: ['0,0 0,6', '4,0 .9,3 4,6', '0,3 .9,3'], L: ['0,0 0,6 4,6'],
  M: ['0,6 0,0 .6,0 2.3,2.6 4,0 4.6,0 4.6,6'], N: ['0,6 0,0 .6,0 4,5.4 4,6 4,0'], O: ['1.4,0 4,0 4,4.6 2.6,6 0,6 0,1.4 1.4,0'], P: ['0,6 0,0 2.8,0 4,1.2 4,3.5 0,3.5'],
  Q: ['1.4,0 4,0 4,4.6 2.6,6 0,6 0,1.4 1.4,0', '2.4,4.2 4.2,6.4'], R: ['0,6 0,0 2.8,0 4,1.2 4,3.4 0,3.4', '2,3.4 4,6'], S: ['4,0 1.2,0 0,1.2 0,3 4,3 4,4.8 2.8,6 0,6'],
  T: ['0,0 4,0', '2,0 2,6'], U: ['0,0 0,6 2.6,6 4,4.6 4,0'], V: ['0,0 2,6 4,0'], W: ['0,0 0,6 .6,6 2.3,3.4 4,6 4.6,6 4.6,0'], X: ['0,0 4,6', '4,0 0,6'], Y: ['0,0 2,3 4,0', '2,3 2,6'], Z: ['0,0 4,0 0,6 4,6'],
  0: ['1.4,0 4,0 4,4.6 2.6,6 0,6 0,1.4 1.4,0'], 1: ['.8,1 2.2,0 2.2,6', '.6,6 3.8,6'], 2: ['0,0 2.8,0 4,1.2 4,2.8 0,4.6 0,6 4,6'], 3: ['0,0 4,0 4,6 0,6', '.8,3 4,3'], 4: ['0,0 0,3.6 4,3.6', '4,0 4,6'],
  5: ['4,0 0,0 0,2.8 2.8,2.8 4,4 4,4.8 2.8,6 0,6'], 6: ['4,0 1.4,0 0,1.4 0,6 4,6 4,2.9 0,2.9'], 7: ['0,0 4,0 4,1.4 1.6,6'], 8: ['0,0 4,0 4,6 0,6 0,0', '0,3 4,3'], 9: ['4,3.1 0,3.1 0,0 4,0 4,4.6 2.6,6 0,6'],
  '+': ['2,1.4 2,4.6', '.4,3 3.6,3'], '-': ['.6,3 3.4,3'], '/': ['3.6,0 .4,6'], ':': ['2,1.6 2,2', '2,4.4 2,4.8'], '.': ['1.8,5.8 2.2,5.8'], ',': ['2,5.4 1.4,6.6'], '!': ['2,0 2,3.8', '2,5.6 2,6'], "'": ['2,0 2,1.4'], ' ': [],
};
const WIDE = { M: 4.6, W: 4.6, I: 2.4, ' ': 2.4, '.': 2.4, ',': 2.4, "'": 2.4, '!': 2.4, ':': 2.4 };
const SHIFT = { I: -.8, '.': -.8, ',': -.8, "'": -.8, '!': -.8, ':': -.8 };
export const GLYPHS = Object.keys(G);

/** Path data for a line of text. `h` is the cap height. Returns the path and its width. */
export function textPath(text, x, y, h, spacing = 1.7) {
  const u = h / 6;
  let d = '', at = 0;
  for (const ch of text.toUpperCase()) {
    if (!G[ch]) throw new Error(`No glyph for ${ch}`);
    for (const line of G[ch]) d += 'M' + line.split(' ').map(p => { const [a, b] = p.split(',').map(Number); return `${+(x + (at + a + (SHIFT[ch] ?? 0)) * u).toFixed(2)} ${+(y + b * u).toFixed(2)}`; }).join('L');
    at += (WIDE[ch] ?? 4) + spacing;
  }
  return { d, width: Math.max(0, at - spacing) * u };
}

/** An SVG path element for text, aligned to x. weight is the stroke width in grid units. */
export function text(str, x, y, h, { fill = '#fff', weight = 1, align = 'left', spacing = 1.7, extra = '' } = {}) {
  const { width } = textPath(str, 0, 0, h, spacing);
  const { d } = textPath(str, align === 'center' ? x - width / 2 : align === 'right' ? x - width : x, y, h, spacing);
  return `<path d="${d}" fill="none" stroke="${fill}" stroke-width="${+(weight * h / 6).toFixed(2)}" stroke-linejoin="miter" stroke-linecap="square" ${extra}/>`;
}
