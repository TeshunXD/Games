#version 300 es
precision highp float;
// Star Courier key art: one ray marched scene, reframed for every format.
uniform vec2 res;      // full picture size
uniform vec4 view;     // horizontal shift, vertical shift, zoom, roll
uniform vec4 rockSeed;
uniform vec4 planet;   // screen x, y, radius, light
uniform vec2 gateAt;   // screen x, y offset of the gate
out vec4 color;

const vec3 SUN = normalize(vec3(.62, .52, .58));
const vec3 WARM = vec3(1., .62, .33), COOL = vec3(.2, .5, 1.);

float h11(float p) { return fract(sin(p * 127.1) * 43758.5453); }
float h31(vec3 p) { p = fract(p * .3183099 + .1); p *= 17.; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
float noise(vec3 x) {
  vec3 i = floor(x), f = fract(x); f = f * f * (3. - 2. * f);
  return mix(mix(mix(h31(i), h31(i + vec3(1,0,0)), f.x), mix(h31(i + vec3(0,1,0)), h31(i + vec3(1,1,0)), f.x), f.y),
             mix(mix(h31(i + vec3(0,0,1)), h31(i + vec3(1,0,1)), f.x), mix(h31(i + vec3(0,1,1)), h31(i + vec3(1,1,1)), f.x), f.y), f.z);
}
float fbm(vec3 p) { float a = .5, s = 0.; for (int i = 0; i < 6; i++) { s += a * noise(p); p = p * 2.03 + 7.1; a *= .5; } return s; }
mat2 rot(float a) { float c = cos(a), s = sin(a); return mat2(c, -s, s, c); }
float box(vec3 p, vec3 b, float r) { vec3 q = abs(p) - b + r; return length(max(q, 0.)) + min(max(q.x, max(q.y, q.z)), 0.) - r; }
float cyl(vec3 p, float h, float r) { vec2 d = abs(vec2(length(p.yz), p.x)) - vec2(r, h); return min(max(d.x, d.y), 0.) + length(max(d, 0.)); }
float smin(float a, float b, float k) { float h = max(k - abs(a - b), 0.) / k; return min(a, b) - h * h * k * .25; }
vec2 u2(vec2 a, vec2 b) { return a.x < b.x ? a : b; }

// Ship space: nose along +x, up +y.
vec3 toShip(vec3 p) { p.xy = rot(-.16) * p.xy; p.yz = rot(.34) * p.yz; return p; }
float hullR(float x) { float t = clamp((x + 1.7) / 3.7, 0., 1.); return .46 * pow(1. - pow(t, 2.6), .62) * smoothstep(-.35, .3, t) + .02; }

vec2 ship(vec3 q) {
  vec3 p = q, m = vec3(q.x, q.y, abs(q.z));
  float body = (length(p.yz * vec2(1.12, .92)) - hullR(p.x)) * .72;
  body = max(body, -p.x - 1.7);
  body = max(body, p.x - 1.99);
  vec2 d = vec2(body, 1.);
  // canopy
  vec3 c = p - vec3(.72, .24, 0.); d = u2(d, vec2((length(c / vec3(.66, .27, .25)) - 1.) * .24, 2.));
  // dorsal spine and intake
  d.x = smin(d.x, box(p - vec3(-.55, .36, 0.), vec3(.72, .1, .1), .06), .14);
  // nacelles
  vec3 n = m - vec3(-1.02, -.02, .68);
  float nr = .235 - .05 * smoothstep(.2, .75, n.x);
  float nac = max(cyl(n, .74, nr), -cyl(n - vec3(.74, 0., 0.), .22, nr - .055));
  d = u2(d, vec2(nac - .015, 3.));
  d = u2(d, vec2(max(cyl(n + vec3(.82, 0., 0.), .12, .2), -cyl(n + vec3(.95, 0., 0.), .12, .165)), 4.));
  d = u2(d, vec2(cyl(n + vec3(.84, 0., 0.), .02, .165), 5.));
  // wing with sweep, joins hull and nacelle
  vec3 w = m - vec3(-.72, -.06, .75); w.x += w.z * .62;
  float wing = box(w, vec3(.42 - .12 * clamp(w.z, 0., 1.), .035, .78), .02);
  d = u2(d, vec2(wing * .85, 6.));
  vec3 tip = m - vec3(-1.22, .02, 1.52); tip.x += tip.y * .5; d = u2(d, vec2(box(tip, vec3(.3, .2, .03), .02) * .85, 6.));
  // tail fin
  vec3 f = p - vec3(-1.18, .66, 0.); f.x += f.y * .75; d = u2(d, vec2(box(f, vec3(.34 - .16 * clamp(f.y + .3, 0., 1.), .36, .035), .02) * .8, 6.));
  // main engine bell and cargo clamp
  d = u2(d, vec2(max(cyl(p + vec3(1.76, 0., 0.), .14, .27), -cyl(p + vec3(1.9, 0., 0.), .14, .22)), 4.));
  d = u2(d, vec2(cyl(p + vec3(1.79, 0., 0.), .02, .22), 5.));
  // nose sensor and greebles
  d = u2(d, vec2(cyl(p - vec3(2.05, 0., 0.), .16, .012), 4.));
  d = u2(d, vec2(box(m - vec3(-.1, -.3, .16), vec3(.5, .06, .08), .02), 4.));
  return d;
}
vec3 cratePos(int i) { float k = float(i); return vec3(-3.15 - k * 1.02, -.12 - .10 * k + .16 * sin(k * 1.7), .10 * sin(k * 2.3) - .1 * k); }
vec2 crates(vec3 q) {
  vec2 d = vec2(1e5, 0.);
  for (int i = 0; i < 4; i++) {
    vec3 p = q - cratePos(i);
    p.xz = rot(.35 + float(i) * .5) * p.xz; p.xy = rot(.2 - float(i) * .23) * p.xy;
    float b = box(p, vec3(.33), .035);
    vec3 a = abs(p); float strap = max(b - .018, min(a.x, a.z) - .05);
    float corner = box(a - vec3(.29), vec3(.075), .02);
    d = u2(d, vec2(b, i == 1 ? 8. : 7.)); d = u2(d, vec2(min(strap, corner), 9.));
    vec3 from = i == 0 ? vec3(-1.75, -.1, 0.) : cratePos(i - 1), to = cratePos(i), pa = q - from, ba = to - from;
    d = u2(d, vec2(length(pa - ba * clamp(dot(pa, ba) / dot(ba, ba), 0., 1.)) - .012, 4.));
  }
  return d;
}
float rock(vec3 p, vec3 c, float r, float s) {
  p -= c; float l = length(p); if (l > r * 1.7) return l - r * 1.4;
  p.xy = rot(s) * p.xy; p.xz = rot(s * 1.7) * p.xz;
  vec3 k = p / r + s * 3.; float n = noise(k * 1.3) * .55 + noise(k * 2.9) * .24 + noise(k * 7.) * .08 + noise(k * 17.) * .03;
  return (l - r * (.62 + n * .62)) * .55;
}
vec3 gateC;
vec2 gate(vec3 p) {
  p -= gateC; p.xz = rot(1.02) * p.xz; p.xy = rot(.1) * p.xy;
  float a = atan(p.y, p.x), seg = 6.28318 / 20., b = mod(a + seg * .5, seg) - seg * .5, l = length(p.xy);
  vec3 q = vec3(cos(b) * l - 4.6, sin(b) * l, p.z);
  float ring = box(q, vec3(.3, 1., .34), .09);
  ring = max(ring, -box(q - vec3(.0, .0, .36), vec3(.16, .52, .07), .02));
  vec2 d = vec2(ring, 10.);
  d = u2(d, vec2(box(q - vec3(-.32, 0., 0.), vec3(.03, .42, .07), .02), 11.));
  d = u2(d, vec2(box(q - vec3(.36, 0., 0.), vec3(.16, .16, .22), .03), 4.));
  return d;
}
vec2 map(vec3 p) {
  vec3 q = toShip(p);
  vec2 d = vec2(length(q - vec3(-1.6, 0., 0.)) - 5.2, 0.);
  if (d.x < .4) d = u2(ship(q), crates(q)); else d.x = max(d.x, .3);
  d = u2(d, gate(p));
  vec4 s = rockSeed;
  d = u2(d, vec2(rock(p, vec3(-4.6 + s.x, 2.4 + s.y, -5.), 1.0, 1.3), 12.));
  d = u2(d, vec2(rock(p, vec3(4.3 + s.z, -2.6 + s.w, -1.5), .9, 2.1), 12.));
  d = u2(d, vec2(rock(p, vec3(-6.4 + s.x, -2.3 + s.y, 1.4), 1.15, 4.4), 12.));
  d = u2(d, vec2(rock(p, vec3(5.6 + s.z, 2.9 + s.w, -7.), .8, 5.2), 12.));
  d = u2(d, vec2(rock(p, vec3(1.2, -3.8 + s.y, -8.), 1.0, 7.7), 12.));
  return d;
}
vec3 normal(vec3 p, float e) { vec2 k = vec2(1, -1) * e; return normalize(k.xyy * map(p + k.xyy).x + k.yyx * map(p + k.yyx).x + k.yxy * map(p + k.yxy).x + k.xxx * map(p + k.xxx).x); }
float shadow(vec3 p) { float s = 1., t = .06; for (int i = 0; i < 40; i++) { float h = map(p + SUN * t).x; s = min(s, 9. * h / t); t += clamp(h, .03, .5); if (s < .01 || t > 9.) break; } return clamp(s, 0., 1.); }
float ao(vec3 p, vec3 n) { float o = 0., w = 1.; for (int i = 1; i < 6; i++) { float h = .09 * float(i); o += (h - map(p + n * h).x) * w; w *= .72; } return clamp(1. - 1.25 * o, 0., 1.); }

vec3 nebula(vec2 uv) {
  vec3 p = vec3(uv * 1.15, 3.7);
  vec3 w = vec3(fbm(p * 1.3 + 1.7), fbm(p * 1.3 + 9.2), 0.);
  float a = fbm(p * 1.6 + w * 1.9), b = fbm(p * 2.6 - w * 2.3 + 4.), band = exp(-pow((uv.y - .12 - uv.x * .3) * 1.5, 2.));
  vec3 c = mix(vec3(.006, .011, .035), vec3(.018, .03, .09), smoothstep(-1., 1., uv.y));
  c += vec3(.05, .19, .52) * pow(smoothstep(.32, .85, a), 1.5) * (.35 + band * 1.5);
  c += vec3(.03, .42, .47) * pow(smoothstep(.42, .85, b), 2.) * band * 1.0;
  c += vec3(.62, .17, .26) * pow(smoothstep(.45, .9, a * .6 + b * .5), 2.) * (.3 + band) * 1.4;
  c += vec3(1., .5, .2) * pow(smoothstep(.52, .95, b), 3.) * band * 1.2;
  c *= .55 + .75 * smoothstep(.25, .7, fbm(p * 4. + w * 3.)); c *= .5;
  return c;
}
vec3 stars(vec2 uv) {
  vec3 c = vec3(0.);
  for (int k = 0; k < 3; k++) {
    float s = 26. + 30. * float(k); vec2 g = uv * s, i = floor(g), f = fract(g) - .5;
    float r = h31(vec3(i, float(k) + 3.));
    if (r > .86) { vec2 o = vec2(h31(vec3(i, 11.)), h31(vec3(i, 17.))) - .5; float d = length(f - o * .7), b = (r - .86) / .14; c += mix(vec3(.6, .78, 1.), vec3(1., .85, .65), h31(vec3(i, 23.))) * (exp(-d * d * mix(900., 140., b * b)) * (.35 + 1.6 * b * b) + b * b * b * .06 / (1. + 90. * d * d)); }
  }
  return c;
}
// A ringed gas giant, painted in screen space so it can sit anywhere in the frame.
vec3 giant(vec2 uv, vec3 bg) {
  vec2 p = (uv - planet.xy) / planet.z; float r = length(p);
  vec3 L = normalize(vec3(.72, .5, .32)), c = bg;
  vec2 q = rot(-.42) * p; vec2 e = vec2(q.x, q.y / .2); float rr = length(e);
  float ring = smoothstep(1.28, 1.34, rr) * smoothstep(2.28, 2.2, rr) * (.35 + .65 * noise(vec3(rr * 26., 1., 2.))) * (1. - .85 * smoothstep(.035, .0, abs(rr - 1.78)));
  ring *= .3 + .7 * noise(vec3(rr * 90., 4., 1.));
  vec3 ringC = mix(vec3(.95, .68, .45), vec3(.55, .42, .5), noise(vec3(rr * 7., 0., 0.))) * (.25 + .95 * smoothstep(-1.6, 1.4, dot(p, L.xy)));
  c += vec3(1., .5, .22) * exp(-max(r - 1., 0.) * 7.) * .34 * smoothstep(-.9, .9, dot(p, L.xy)) * step(1., r);
  if (q.y > 0. || r > 1.) c = mix(c, ringC, ring * .85);
  if (r < 1.) {
    vec3 n = vec3(p, sqrt(1. - r * r)); vec3 t = n; t.xy = rot(-.42) * t.xy;
    float warp = fbm(vec3(t.x * 2.2, t.y * 5., t.z * 2.2)) - .5, b = t.y * 7.5 + warp * 1.9;
    vec3 a = mix(vec3(.86, .47, .24), vec3(.98, .8, .58), smoothstep(.3, .7, noise(vec3(b, 1.5, 0.))));
    a = mix(a, vec3(.5, .2, .2), smoothstep(.55, .85, noise(vec3(b * 1.7, 8.5, warp * 3.))) * .75);
    float dif = max(dot(n, L), 0.), sh = 1.;
    float y = (t.y + .1) / .2, band = length(vec2(t.x, y)); sh -= .5 * smoothstep(1.25, 1.4, band) * smoothstep(2.3, 2.1, band) * step(t.y, 0.);
    vec3 s = a * (pow(dif, .9) * .62 * sh + .008) * planet.w;
    s += vec3(1., .55, .3) * pow(1. - n.z, 3.) * dif * .35;
    c = mix(c, s, smoothstep(1., .994, r));
    if (q.y < 0.) c = mix(c, ringC, ring * .9);
  }
  return c;
}
vec3 shade(vec3 p, vec3 rd, float m, vec2 uv) {
  float e = m > 11.5 ? .006 : .0015;
  vec3 n = normal(p, e), q = toShip(p), al = vec3(.5); float rough = .5, metal = 0.; vec3 em = vec3(0.);
  if (m < 1.5) {
    al = vec3(.6, .56, .49); rough = .32;
    float s = q.y - .02; if (q.x < .55 && abs(s) < .105 && q.x > -1.5) al = vec3(.86, .17, .025);
    if (q.x < .55 && abs(abs(s) - .125) < .012) al = vec3(.12);
    if (q.x > 1.42) al = vec3(.86, .17, .025);
    float seams = min(abs(fract(q.x * 1.9) - .5) / 1.9, 1.); if (seams < .006 || abs(q.y - .3) < .004) al *= .32;
    al *= .82 + .3 * noise(q * vec3(5., 9., 9.)); al *= .8 + .2 * smoothstep(-1.75, -.7, q.x);
  } else if (m < 2.5) { al = vec3(.02, .06, .1); rough = .06; metal = .9; float fr = abs(q.x - .72); if (fr < .018 || abs(q.z) < .012) { al = vec3(.55); rough = .3; metal = .2; } }
  else if (m < 3.5) { al = vec3(.3, .33, .42); rough = .3; metal = .7; if (q.x > -.6 && q.x < -.42) al = vec3(.95, .3, .06); if (abs(fract(q.x * 5.) - .5) < .04) al *= .4; }
  else if (m < 4.5) { al = vec3(.13, .14, .18); rough = .38; metal = .8; }
  else if (m < 5.5) { em = vec3(.55, .9, 1.) * 9.; }
  else if (m < 6.5) { al = vec3(.84, .17, .025); rough = .35; float s = abs(q.z); if (s > 1.1 && s < 1.2) al = vec3(.9, .86, .78); if (q.y > .82) al = vec3(.9, .86, .78); al *= .85 + .25 * noise(q * 8.); }
  else if (m < 7.5) { al = vec3(.08, .27, .62); rough = .42; al *= .7 + .5 * noise(q * 6.); }
  else if (m < 8.5) { al = vec3(.95, .46, .05); rough = .3; metal = .5; al *= .8 + .4 * noise(q * 6.); }
  else if (m < 9.5) { al = vec3(.2, .22, .27); rough = .35; metal = .7; }
  else if (m < 10.5) { al = vec3(.33, .33, .37); rough = .42; metal = .35; al *= .6 + .6 * noise(p * 3.); }
  else if (m < 11.5) { em = vec3(1., .62, .2) * 5.; }
  else { al = mix(vec3(.13, .1, .11), vec3(.3, .23, .21), noise(p * 5.)); rough = .95; }
  float sh = shadow(p + n * .01), o = ao(p, n), nl = max(dot(n, SUN), 0.);
  vec3 h = normalize(SUN - rd); float sp = pow(max(dot(n, h), 0.), 2. / (rough * rough * rough * rough + .0008)) * (.04 + .22 * (1. - rough)) / (rough * rough + .02) * .35, fr = pow(1. - max(dot(n, -rd), 0.), 5.);
  vec3 c = al * (1. - metal * .6) * nl * sh * vec3(1.75, 1.38, 1.05);
  c += mix(vec3(1.), al, metal) * sp * nl * sh * vec3(2.2, 1.8, 1.4);
  c += al * o * (vec3(.07, .12, .26) * (1. + n.y) + vec3(.12, .07, .06) * max(-n.y, 0.));
  float rim = pow(1. - max(dot(n, -rd), 0.), 3.) * max(dot(n, normalize(vec3(-.8, .3, -.5))), 0.); c += COOL * rim * o * 2.2;
  vec3 r = reflect(rd, n); vec3 env = nebula(r.xy * .9 + .2) * 1.8 + WARM * pow(max(dot(r, SUN), 0.), 24.) * 3.; env += vec3(1., .55, .3) * .5 * smoothstep(.75, 1., dot(r, normalize(vec3(planet.x, planet.y, -1.2))));
  c += env * mix(vec3(.05 + .95 * fr) * (1. - rough), al * .9 + fr, metal) * o;
  // light spilled by the exhaust on crates and ring
  vec3 ex = toShip(p) - vec3(-2.1, 0., 0.); c += al * vec3(.25, .65, 1.) * 1.3 * max(dot(n, vec3(1., 0., 0.)), 0.) / (1. + 2.2 * dot(ex, ex)) * step(6.5, m);
  return c + em;
}
void main() {
  vec2 uv = (gl_FragCoord.xy * 2. - res) / res.y; vec2 sc = uv; uv = rot(-view.w) * (uv - view.xy) / view.z;
  vec3 ro = vec3(2.3, 1.05, 9.2), ta = vec3(-.55, -.05, 0.), f = normalize(ta - ro), r = normalize(cross(f, vec3(0., 1., 0.))), u = cross(r, f);
  vec3 rd = normalize(f * 3.3 + r * uv.x + u * uv.y);
  gateC = vec3(gateAt, -6.5);
  vec3 col = giant(sc, nebula(sc) + stars(sc));
  float t = 3., m = -1.; vec3 glow = vec3(0.);
  for (int i = 0; i < 190; i++) {
    vec3 p = ro + rd * t; vec2 d = map(p);
    if (d.x < .0007 * t) { m = d.y; break; }
    float st = d.x * .9;
    vec3 q = toShip(p);
    for (int k = 0; k < 3; k++) {
      vec3 a = q - vec3(k == 0 ? -1.85 : -1.9, k == 0 ? 0. : -.02, k == 0 ? 0. : k == 1 ? .68 : -.68);
      float len = k == 0 ? 2.2 : 1.75, x = -a.x / len;
      if (x > -.03) { float w = (k == 0 ? .17 : .13) * (1. - .75 * x) , dd = length(a.yz); st = min(st, max(.02, (dd - w) * .5 + .02)); if (x < 1.) glow += mix(vec3(.55, .9, 1.), vec3(.08, .25, 1.), smoothstep(0., .8, x)) * exp(-dd * dd / (w * w) * 2.) * pow(1. - x, 1.6) * st * 9.; }
    }
    t += st; if (t > 34.) break;
  }
  if (m >= 0. && t < 34.) { vec3 p = ro + rd * t; vec3 s = shade(p, rd, m, uv); float fog = smoothstep(12., 34., t); col = mix(s, col + nebula(sc) * .5, fog * .62); }
  col += glow;
  float sunA = length(sc - vec2(res.x / res.y * .98, .95)); col += WARM * (.16 / (.25 + sunA * sunA * 1.6)) * .22;
  color = vec4(col, 1.);
}
