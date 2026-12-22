// Star Courier game logic, one source per sprite, in the language of lang.mjs. 960 x 540, 60 fps.
// state: 0 title, 1 flying, 2 wreck, 3 results, 4 paused
export const LAYERS = ['Stars', 'Planet', 'GateBack', 'Pickup', 'Cargo', 'Flame', 'Ship', 'Rock', 'Drone', 'Bolt', 'GateFront', 'Aura', 'Fx', 'UI', 'Text', 'Flash'];

const shared = `
global state, t, run, runT, score, best, total, combo, hull, energy, cargo, gold, sector, prog, quota, delivered, near, hits, inv, boost, ws, camX,
  shipX, shipY, vx, vy, tilt, shake, shx, shy, hurt, flashA, banner, tap, tapHeld, muted, gateX, gateY, gateOn, gateGlow, newBest, stateT, droneN;
list CX, CY, FxK, FxX, FxY, FxN, PopT, PopX, PopY, Sfx, BoltX, BoltY, HudT, HudX, HudY, HudS, HudA;
`;

export const SOURCES = {
Stage: shared + `
on flag {
  state = 0; t = 0; run = 0; score = 0; combo = 1; hull = 3; energy = 100; cargo = 0; gold = 0; sector = 1; ws = 3; camX = 0; boost = 0; inv = 0;
  shake = 0; shx = 0; shy = 0; hurt = 0; flashA = 0; banner = 0; tap = 0; tapHeld = 1; gateOn = 0; gateX = 700; newBest = 0; stateT = 0; prog = 0; quota = 5; delivered = 0; droneN = 0;
  shipX = -240; shipY = 0;
  empty(CX); empty(CY); empty(FxK); empty(FxX); empty(FxY); empty(FxN); empty(PopT); empty(PopX); empty(PopY); empty(Sfx); empty(BoltX); empty(BoltY);
  repeat (6) { push(CX, -240); push(CY, 0); }
  empty(HudT); empty(HudX); empty(HudY); empty(HudS); empty(HudA);
  hudSlot(456, 242, 62, 1); hudSlot(456, 208, 40, 1); hudSlot(0, 242, 46, 2); hudSlot(200, 57, 60, 1); hudSlot(200, 1, 60, 1); hudSlot(200, -55, 60, 1); hudSlot(0, -176, 38, 2); hudSlot(0, 176, 40, 2);
  best = read("best") + 0;
  total = read("parcels") + 0;
  muted = read("muted") + 0;
  presence("On the title screen");
  backdrop("sky1");
  forever {
    t += 1; stateT += 1;
    frame();
    while (Sfx.length > 0) { if (muted == 0) { play(Sfx[1]); } removeFirst(Sfx); }
    }
}
on flag { forever { volume(60 * (1 - muted)); playWait("music"); } }
on flag { forever { if (key("m")) { muted = 1 - muted; volume(60 * (1 - muted)); save("muted", muted); while (key("m")) { wait(0); } } } }
def hudSlot(px, py, s, a) { push(HudT, ""); push(HudX, px); push(HudY, py); push(HudS, s); push(HudA, a); }
def frame() {
  tap = 0;
  if (key("space") || (mouseDown && state != 1)) { if (tapHeld == 0) { tap = 1; } tapHeld = 1; } else { tapHeld = 0; }
  if (state == 0) { ws = 3; if (tap == 1 && stateT > 20) { start(); } }
  else if (state == 1) { play_(); }
  else if (state == 2) { ws *= 0.97; if (stateT > 100) { results(); } }
  else if (state == 3) { ws = 2; if (tap == 1 && stateT > 40) { start(); } }
  if (state != 4) { camX += ws; }
  if (shake > 0.4) { shx = random(-shake, shake); shy = random(-shake, shake); shake *= 0.88; } else { shx = 0; shy = 0; shake = 0; }
  hurt *= 0.94; flashA *= 0.9; gateGlow *= 0.93;
  hud();
}
def start() {
  run += 1; state = 1; stateT = 0; runT = 0; score = 0; combo = 1; hull = 3; energy = 100; cargo = 0; gold = 0; sector = 1; prog = 0; quota = 5; delivered = 0; near = 0; hits = 0; droneN = 0;
  inv = 90; boost = 0; vx = 0; vy = 0; gateOn = 0; gateX = 700; newBest = 0; banner = 150; flashA = 40;
  push(Sfx, "start"); backdrop("sky1"); say_();
}
def say_() { presence(join("Sector ", sector, ", ", score, " points")); }
def play_() {
  runT += 1;
  if (inv > 0) { inv -= 1; }
  if (banner > 0) { banner -= 1; }
  if (boost > 0) { boost -= 1; } else if (energy < 100) { energy += 0.16; }
  ws = 4.6 + sector * 0.55 + boost * 0.35;
  if (gateOn == 0) { gateX += 1; if (gateX > 800) { gateOn = 1; gateX = 560; gateY = random(-130, 120); gateGlow = 0; } }
  else {
    gateX -= ws;
    if (gateX < -580) { gateOn = 0; gateX = 560; }
    if (gateX < shipX && gateX > shipX - ws - 14 && abs(shipY - gateY) < 104 && cargo > 0) { deliver(cargo * cargo * 50 + gold * 200); }
  }
  if (runT % 300 == 0) { say_(); }
  if (hull < 1) { wreck(); }
}
def deliver(points) {
  score += points * combo;
  push(PopT, join("+", points * combo)); push(PopX, shipX); push(PopY, shipY + 60);
  unlock("first_class");
  if (cargo > 4) { unlock("full_load"); }
  delivered += cargo; total += cargo; prog += cargo;
  save("parcels", total); progress("century_courier", total);
  fx("gate", gateX, gateY, 1); push(Sfx, "deliver"); gateGlow = 100;
  cargo = 0; gold = 0;
  if (combo < 9) { combo += 1; }
  if (prog >= quota) { nextSector(); }
}
def nextSector() {
  sector += 1; prog = 0; quota += 2; banner = 170; flashA = 55; energy = 100; if (hull < 3) { hull += 1; }
  push(Sfx, "sector"); backdrop(join("sky", (sector - 1) % 5 + 1)); say_();
  if (sector == 3 && hits == 0) { unlock("clean_run"); }
  if (sector == 5) { unlock("outer_dark"); }
}
def fx(k, px, py, n) { push(FxK, k); push(FxX, px); push(FxY, py); push(FxN, n); }
def wreck() {
  state = 2; stateT = 0; hull = 0; shake = 26; flashA = 80; push(Sfx, "boom"); fx("wreck", shipX, shipY, 1);
  if (score > best) { best = score; newBest = 1; save("best", best); }
}
def results() { state = 3; stateT = 0; gateOn = 0; presence(join("Finished a route with ", score, " points")); }
def hud() {
  if (state == 1 || state == 2 || state == 4) {
    HudT[1] = score;
    HudT[2] = join("X", combo);
    HudT[3] = join(prog, "/", quota);
    if (banner > 0) { HudT[8] = join("SECTOR ", sector); } else { HudT[8] = ""; }
  } else { HudT[1] = ""; HudT[2] = ""; HudT[3] = ""; HudT[8] = ""; }
  if (state == 3) { HudT[4] = score; HudT[5] = delivered; HudT[6] = best; } else { HudT[4] = ""; HudT[5] = ""; HudT[6] = ""; }
  if (state == 0 && best > 0) { HudT[7] = join("BEST ", best); } else { HudT[7] = ""; }
}
`,

Stars: `
local layer, half, px;
on flag { hide(); layer = 1; repeat (3) { half = 0; repeat (2) { clone(); half = 1; } layer += 1; } }
on clone {
  costume(join("stars", layer)); show();
  forever { px = 0 - (camX * (layer * layer * 0.09)) % 960 + half * 960; goto(px + shx * 0.4, shy * 0.4); }
}`,

Planet: `
local px, k;
on flag {
  px = 300; k = 1; costume("planet1"); bright(-14); ghost(12); show(); goto(300, 90);
  forever {
    if (state != 4) { px -= ws * 0.045; }
    if (px < -700) { px = 700; k = k % 3 + 1; costume(join("planet", k)); goto(700, random(-150, 170)); }
    goto(px, y); }
}`,

GateBack: `
on flag { costume("back"); forever { if (gateOn == 1 && state != 3 && state != 0) { goto(gateX + shx, gateY + shy); bright(gateGlow * 0.7); show(); } else { hide(); } } }`,
GateFront: `
on flag { costume("front"); forever { if (gateOn == 1 && state != 3 && state != 0) { goto(gateX + shx, gateY + shy); bright(gateGlow * 0.7); show(); } else { hide(); } } }`,

Pickup: `
local kind, myRun, timer1, px, py, age, d;
on flag {
  hide(); timer1 = 0;
  forever {
    if (state == 1) {
      timer1 -= 1;
      if (timer1 < 0) {
        d = random(1, 100);
        if (d < 9) { kind = 2; } else if (d < 22) { kind = 3; } else if (d < 28 && hull < 3) { kind = 4; } else { kind = 1; }
        timer1 = random(62, 98) - sector * 2; if (timer1 < 40) { timer1 = 40; }
        myRun = run; px = 540; py = random(-205, 195); age = random(0, 90); clone();
      }
    }
    }
}
on clone {
  if (kind == 1) { costume("crate"); } else if (kind == 2) { costume("crateGold"); } else if (kind == 3) { costume("cell"); } else { costume("repair"); }
  size(92);
  goto(px, py); show();
  forever {
    if (myRun != run || state == 3 || px < -540) { die(); }
    if (state != 4) {
      age += 1; px -= ws * 0.82;
      if (state == 1) {
        d = sqrt((shipX - px) * (shipX - px) + (shipY - py) * (shipY - py));
        if (d < 110 && (kind > 2 || cargo < 6)) { px += (shipX - px) * 0.14; py += (shipY - py) * 0.14; }
        if (d < 46) { take(); }
      }
    }
    goto(px + shx, py + sin(age * 3) * 7 + shy); point(90 + sin(age * 2) * 12); }
}
def fx(k, n) { push(FxK, k); push(FxX, px); push(FxY, py); push(FxN, n); }
def pop(s) { push(PopT, s); push(PopX, px); push(PopY, py + 30); }
def take() {
  if (kind < 3) {
    if (cargo < 6) {
      cargo += 1; if (kind == 2) { gold += 1; score += 25; pop("GOLD"); } 
      score += 10; push(Sfx, join("pick", cargo)); fx("spark", 8); die();
    }
  } else if (kind == 3) { energy += 40; if (energy > 100) { energy = 100; } push(Sfx, "cell"); fx("spark", 10); die(); }
  else { if (hull < 3) { hull += 1; } else { score += 200; } push(Sfx, "fix"); fx("mint", 12); pop("REPAIR"); die(); }
}`,

Cargo: `
local i, tx, ty, lead;
on flag {
  hide(); i = 0; repeat (6) { i += 1; clone(); }
  forever {
    if (state != 4) {
      tx = shipX - 64; ty = shipY; i = 0;
      repeat (6) { i += 1; lead = CX[i]; lead += (tx - lead) * 0.32; if (lead > tx) { lead = tx; } CX[i] = lead; CY[i] = CY[i] + (ty - CY[i]) * 0.24; tx = CX[i] - 27; ty = CY[i]; }
    }
    }
}
on clone {
  size(66);
  forever {
    if (cargo >= i && (state == 1 || state == 4)) {
      if (gold >= i) { costume("crateGold"); } else { costume("crate"); }
      goto(CX[i] + shx, CY[i] + shy + sin(t * 4 + i * 50) * 2); show();
    } else { hide(); }
    }
}`,

Flame: `
on flag { forever {
  if (state == 0 || state == 1) {
    costume(join("flame", floor(t / 3) % 4 + 1)); point(90 + tilt); size(78 + ws * 3 + boost * 3 + random(0, 6));
    goto(shipX - cos(tilt) * 47 + shx, shipY + sin(tilt) * 47 + shy); show();
  } else { hide(); }
  } }`,

Ship: `
local ax, ay, grip;
on flag { costume("ship"); size(84); vx = 0; vy = 0; tilt = 0; forever { move(); } }
def move() {
  if (state == 0) { shipX = -262 + sin(t * 0.8) * 16; shipY = -4 + sin(t * 1.7) * 13; tilt = cos(t * 1.7) * -5; }
  if (state == 1) { fly(); }
  if (state == 2 || state == 3) { hide(); } else {
    goto(shipX + shx, shipY + shy); point(90 + tilt);
    if (inv > 0 && boost == 0 && floor(inv / 5) % 2 == 1) { ghost(60); } else { ghost(0); }
    if (boost > 0) { bright(18); } else { bright(0); }
    show();
  }
}
def fly() {
  ax = 0; ay = 0;
  if (key("right arrow") || key("d")) { ax += 1; } if (key("left arrow") || key("a")) { ax -= 1; }
  if (key("up arrow") || key("w")) { ay += 1; } if (key("down arrow") || key("s")) { ay -= 1; }
  if (mouseDown) { ax = (mouseX - shipX) / 60; ay = (mouseY - shipY) / 60; if (ax > 1) { ax = 1; } if (ax < -1) { ax = -1; } if (ay > 1) { ay = 1; } if (ay < -1) { ay = -1; } }
  grip = 1.02 - cargo * 0.055;
  vx = (vx + ax * grip) * 0.88; vy = (vy + ay * grip) * 0.88;
  if (tap == 1 && runT > 10) {
    if (energy >= 30 && boost == 0) { energy -= 30; boost = 26; vx += 9; push(Sfx, "boost"); shake = 5; push(FxK, "boost"); push(FxX, shipX); push(FxY, shipY); push(FxN, 10); }
    else if (boost == 0) { push(Sfx, "empty"); }
  }
  shipX += vx; shipY += vy;
  if (shipX < -430) { shipX = -430; vx = 0; } if (shipX > 330) { shipX = 330; vx = 0; }
  if (shipY > 214) { shipY = 214; vy = 0; } if (shipY < -232) { shipY = -232; vy = 0; }
  tilt += (0 - vy * 2.6 - tilt) * 0.25;
}`,

Rock: `
local timer1, beltT, gap, px, py, r, spin, a, sp, dy, myRun, seen, d, i;
on flag {
  hide(); timer1 = 60; beltT = 700;
  forever {
    if (state == 1) {
      timer1 -= 1; beltT -= 1;
      if (runT < 5) { timer1 = 110; beltT = 800; }
      if (timer1 < 0) { timer1 = random(34, 66) - sector * 3; if (timer1 < 16) { timer1 = 16; } py = random(-240, 230); r = random(38, 84) / 100; spawn(random(0, 22) / 10, random(-7, 7) / 10); }
      if (beltT < 0 && sector > 2) {
        beltT = random(620, 820); gap = random(-120, 120); i = 0;
        repeat (9) { py = -240 + i * 60; if (abs(py - gap) > 88) { r = random(48, 66) / 100; spawn(0.4, 0); } i += 1; }
      }
    }
    }
}
def spawn(s, v) { sp = s; dy = v; px = 560; a = random(0, 360); spin = random(-20, 20) / 10; myRun = run; seen = 0; costume(join("rock", random(1, 4))); clone(); }
def fx(k, n) { push(FxK, k); push(FxX, px); push(FxY, py); push(FxN, n); }
def pop(s) { push(PopT, s); push(PopX, px); push(PopY, py + 26); }
on clone {
  size(r * 100); goto(px, py); show();
  forever {
    if (myRun != run || state == 3 || px < -570) { die(); }
    if (state != 4) { step(); }
    goto(px + shx, py + shy); point(a); }
}
def step() {
  px -= ws + sp; py += dy; a += spin;
  if (abs(py) > 262) { dy = 0 - dy; }
  if (state == 1) {
    d = sqrt((shipX - px) * (shipX - px) * 0.62 + (shipY - py) * (shipY - py));
    if (d < r * 44 + 15) {
      if (boost > 0) { score += 50 * combo; pop(join("+", 50 * combo)); push(Sfx, "smash"); fx("rock", 10); shake = 9; die(); }
      else if (inv == 0) { damage(); fx("rock", 8); die(); }
    }
    if (seen == 0 && px < shipX && d < r * 44 + 44 && inv == 0) { seen = 1; near += 1; score += 25 * combo; pop("CLOSE"); push(Sfx, "near"); if (near == 10) { unlock("paint_scraper"); } }
    if (px < shipX - 60) { seen = 1; }
  }
}
def damage() { hull -= 1; hits += 1; inv = 110; combo = 1; shake = 17; hurt = 90; push(Sfx, "hit"); if (cargo > 0) { cargo -= 1; if (gold > cargo) { gold = cargo; } } }`,

Drone: `
local timer1, px, py, age, d, myRun, sway;
on flag {
  hide(); timer1 = 300;
  forever {
    if (state == 1 && sector > 1) {
      timer1 -= 1;
      if (timer1 < 0 && droneN < 1 + floor(sector / 4)) { timer1 = 560 - sector * 25; if (timer1 < 240) { timer1 = 240; } px = 560; py = random(-160, 160); age = 0; sway = random(0, 360); myRun = run; droneN += 1; clone(); }
    }
    if (runT < 5) { timer1 = 200; }
    }
}
def fx(k, n) { push(FxK, k); push(FxX, px); push(FxY, py); push(FxN, n); }
on clone {
  size(88); show();
  forever {
    if (myRun != run || state == 3) { die(); }
    if (state != 4) { step(); }
    costume(join("drone", floor(age / 14) % 2 + 1)); goto(px + shx, py + shy); }
}
def step() {
  age += 1;
  if (age < 640) { px += (365 - px) * 0.03; py += (shipY - py) * 0.012 + sin(age * 3 + sway) * 1.3; if (age % 100 == 80 && state == 1) { push(BoltX, px - 40); push(BoltY, py); push(Sfx, "shot"); } }
  else { px += 7; if (px > 580) { droneN -= 1; die(); } }
  if (state == 1) {
    d = sqrt((shipX - px) * (shipX - px) * 0.7 + (shipY - py) * (shipY - py));
    if (d < 50) {
      if (boost > 0) { score += 300 * combo; push(PopT, join("+", 300 * combo)); push(PopX, px); push(PopY, py + 30); push(Sfx, "smash"); push(Sfx, "boom"); fx("drone", 1); shake = 14; droneN -= 1; unlock("return_to_sender"); die(); }
      else if (inv == 0) { hull -= 1; hits += 1; inv = 110; combo = 1; shake = 17; hurt = 90; push(Sfx, "hit"); vx = -14; }
    }
  }
}`,

Bolt: `
local px, py, sx, sy, d, myRun;
on flag { hide(); costume("bolt"); forever {
  while (BoltX.length > 0) {
    px = BoltX[1]; py = BoltY[1]; removeFirst(BoltX); removeFirst(BoltY);
    d = sqrt((shipX - px) * (shipX - px) + (shipY - py) * (shipY - py)) + 1; sx = (shipX - px) / d * 8.5; sy = (shipY - py) / d * 8.5; myRun = run;
    if (shipX > px) { sx = -8.5; sy = 0; }
    point(-90 - atan(sy / (0 - sx - 0.01)) * -1); clone();
  }
  } }
on clone {
  goto(px, py); show();
  forever {
    if (myRun != run || state == 3 || px < -520 || abs(py) > 300) { die(); }
    if (state != 4) {
      px += sx; py += sy;
      if (state == 1 && inv == 0) {
        d = sqrt((shipX - px) * (shipX - px) * 0.45 + (shipY - py) * (shipY - py));
        if (d < 24) {
          if (boost == 0) { hull -= 1; hits += 1; inv = 110; combo = 1; shake = 15; hurt = 90; push(Sfx, "hit"); if (cargo > 0) { cargo -= 1; if (gold > cargo) { gold = cargo; } } }
          push(FxK, "ember"); push(FxX, px); push(FxY, py); push(FxN, 8); die();
        }
      }
    }
    goto(px + shx, py + shy); }
}`,

Aura: `
on flag { forever { if (state == 1 && boost > 0) { costume(join("aura", floor(t / 2) % 2 + 1)); goto(shipX + 6 + shx, shipY + shy); point(90 + tilt); ghost(70 - boost * 2.6); size(88); show(); } else { hide(); } } }`,

Fx: `
local k, px, py, n, sx, sy, life, full, s0, grow, a, spin, drag;
on flag { hide(); forever {
  while (FxK.length > 0) {
    k = FxK[1]; px = FxX[1]; py = FxY[1]; n = FxN[1]; removeFirst(FxK); removeFirst(FxX); removeFirst(FxY); removeFirst(FxN);
    if (k == "spark") { burst("spark", n, 5, 24, 70); }
    if (k == "mint") { burst("mint", n, 5, 28, 80); }
    if (k == "ember") { burst("ember", n, 6, 24, 80); }
    if (k == "boost") { burst("spark", n, 7, 26, 60); one("ringBlue", 24, 20, 5); }
    if (k == "rock") { burst("shard1", n * 0.6, 7, 46, 90); burst("shard2", n * 0.4, 6, 46, 80); burst("ember", 6, 8, 20, 90); one("blast", 14, 20, 5); }
    if (k == "gate") { burst("ember", 22, 9, 44, 100); one("ring", 34, 30, 7); one("ring", 48, 10, 4); }
    if (k == "drone") { burst("ember", 18, 10, 40, 120); burst("shard2", 6, 7, 50, 100); one("blast", 26, 40, 6); one("ring", 30, 20, 7); }
    if (k == "wreck") { burst("ember", 30, 12, 70, 130); burst("shard1", 10, 8, 80, 120); one("blast", 50, 60, 6); one("ring", 50, 20, 9); one("ringBlue", 70, 10, 6); }
  }
  } }
def burst(c, m, sp, lf, sz) { costume(c); repeat (m) { a = random(0, 360); s0 = sz * random(60, 120) / 100; full = lf * random(60, 110) / 100; life = full; drag = random(20, 100) / 100 * sp; sx = cos(a) * drag; sy = sin(a) * drag; grow = 0 - s0 / full * 0.7; spin = random(-12, 12); clone(); } }
def one(c, lf, sz, g) { costume(c); a = 90; s0 = sz; full = lf; life = lf; sx = 0; sy = 0; grow = g; spin = 0; clone(); }
on clone {
  goto(px, py); size(s0); show();
  forever {
    life -= 1; if (life < 0) { die(); }
    px += sx - ws * 0.25; py += sy; sx *= 0.95; sy *= 0.95; s0 += grow; a += spin;
    size(s0); point(a); goto(px + shx, py + shy); ghost(100 - life / full * 100); }
}`,

Text: `
local mode, slot, i, ch, px, py, w, s, n, age;
on flag { hide(); mode = 1; slot = 0; repeat (8) { slot += 1; i = 0; repeat (12) { i += 1; clone(); } }
  forever {
    while (PopT.length > 0) {
      mode = 2; s = PopT[1]; px = PopX[1]; py = PopY[1]; n = len(s); removeFirst(PopT); removeFirst(PopX); removeFirst(PopY);
      px -= (n - 1) * 11; i = 0; repeat (n) { i += 1; costume(join("c", letter(i, s))); clone(); px += 22; }
    }
    }
}
on clone {
  if (mode == 2) {
    size(52); age = 0; goto(px, py); show();
    repeat (46) { age += 1; if (age < 8) { size(30 + age * 4); } py += 1.6 - age * 0.02; ghost((age - 26) * 5); goto(px + shx, py + shy); }
    die();
  }
  while (HudS.length < 8) { wait(0); }
  size(HudS[slot]);
  forever {
    s = HudT[slot]; n = len(s);
    if (i > n) { hide(); } else {
      ch = letter(i, s); w = HudS[slot] * 0.39;
      if (ch == " ") { hide(); } else {
        costume(join("c", ch));
        if (HudA[slot] == 1) { px = HudX[slot] - (n - i) * w - w / 2; } else { px = HudX[slot] + (i - (n + 1) / 2) * w; }
        goto(px, HudY[slot]); show();
      }
    }
    }
}`,

UI: `
local part;
on flag { hide(); part = 0; repeat (9) { part += 1; clone(); } }
on clone {
  if (part == 1) { goto(-462, 242); forever { if (state == 1 || state == 2 || state == 4) { costume(join("hull", hull)); show(); } else { hide(); } } }
  if (part == 2) { goto(-322, 242); forever { if (state == 1 || state == 2 || state == 4) { costume(join("energy", floor(energy / 5))); show(); } else { hide(); } } }
  if (part == 3) { costume("logo"); goto(0, 118); forever { if (state == 0) { show(); } else { hide(); } } }
  if (part == 4) { costume("prompt"); goto(0, -128); forever { if (state == 0) { ghost(abs(sin(t * 2.4)) * 55); show(); } else { hide(); } } }
  if (part == 5) { costume("controls"); goto(0, -228); forever { if (state == 0) { show(); } else { hide(); } } }
  if (part == 6) { goto(0, 132); forever { if (state == 1 && banner > 0) { costume(join("sector", (sector - 1) % 5 + 1)); ghost(100 - banner * 3); show(); } else { hide(); } } }
  if (part == 7) { costume("over"); goto(0, 0); forever { if (state == 3) { show(); } else { hide(); } } }
  if (part == 8) { costume("best"); goto(120, 170); forever { if (state == 3 && newBest == 1) { show(); } else { hide(); } } }
  if (part == 9) { costume("paused"); goto(0, 0); forever {
    if (key("p") && (state == 1 || state == 4)) { state = 5 - state; if (state == 4) { presence("Paused"); } while (key("p")) { if (state == 4) { show(); } else { hide(); } wait(0); } }
    if (state == 4) { show(); } else { hide(); } } }
}`,

Flash: `
on flag { goto(0, 0); forever { if (hurt > 2) { costume("hurt"); ghost(100 - hurt); show(); } else if (flashA > 2) { costume("flash"); ghost(100 - flashA); show(); } else { hide(); } } }`,
};
