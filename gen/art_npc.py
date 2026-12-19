# ================= SUNKEN CROWN v0.8: NPCs, portraits, shop stands, dialog + shop interface art =================
import math
from lib import svg, txt, shade, SCR_W, SCR_H, SCR_HW, SCR_HH
from art_world import person, parchment, coin, ICONS, btn, wrap

# ---------------------------------------------------------------- top-down NPC sprites (64x64, facing right)
def mara():      # blade smith: red bandana, leather apron, cutlass on the hip
    sh='<rect x="23" y="21" width="13" height="22" rx="3" fill="#6b4024" stroke="#3a1e0a"/>'
    head=('<circle cx="34" cy="32" r="10" fill="#c98c5e" stroke="#7a5034" stroke-width="1.3"/>'
          '<path d="M26 26 Q34 19 41 25 L40 28 Q33 23 27 29 Z" fill="#c8312f" stroke="#7a1a17"/>'
          '<path d="M24 28 L15 24 M24 31 L16 33" stroke="#c8312f" stroke-width="2.6" stroke-linecap="round"/>'
          '<path d="M25 34 Q23 40 28 43" stroke="#2b1a12" stroke-width="3" fill="none" stroke-linecap="round"/>')
    item='<path d="M44 48 L60 58" stroke="#e1e6ee" stroke-width="3.4" stroke-linecap="round"/><path d="M42 45 L47 51" stroke="#e8b54a" stroke-width="3" stroke-linecap="round"/>'
    return person("#3c5c8a","#1d2f4a","#c98c5e",head,item=item,shoulders=sh)
def brin():      # martial artist: white gi, black belt, headband, wrapped fists
    sh='<path d="M24 20 L38 44 M38 20 L24 44" stroke="#e8e4d8" stroke-width="3"/><path d="M22 33 H42" stroke="#1d1d1d" stroke-width="4"/>'
    head=('<circle cx="34" cy="32" r="10.5" fill="#8a5a3a" stroke="#5a3824" stroke-width="1.4"/>'
          '<path d="M25 29 Q34 26 43 29" stroke="#e0463a" stroke-width="3" fill="none"/><path d="M25 29 L16 25 M25 30 L17 34" stroke="#e0463a" stroke-width="2.2" stroke-linecap="round"/>'
          '<path d="M27 24 Q33 20 39 23" stroke="#1d1d1d" stroke-width="3" fill="none"/>')
    hands='<circle cx="43" cy="16" r="5.6" fill="#f2ece0" stroke="#9a9488" stroke-width="1.5"/><circle cx="43" cy="48" r="5.6" fill="#f2ece0" stroke="#9a9488" stroke-width="1.5"/>'
    return person("#f2ede2","#9a9488","#8a5a3a",head,hands,shoulders=sh)
def venn():      # fruit merchant: hooded violet cloak, gold trim, basket of strange fruit
    item=('<ellipse cx="50" cy="54" rx="10" ry="7" fill="#b07a3a" stroke="#5a3a1a"/>'
          '<circle cx="46" cy="52" r="3.2" fill="#ffe34d"/><circle cx="51" cy="51" r="3.2" fill="#ff8a27"/><circle cx="55" cy="54" r="3" fill="#40d7d1"/>')
    head=('<path d="M22 32 Q22 18 36 20 Q44 22 44 32 Q44 42 36 44 Q22 46 22 32 Z" fill="#5b2a8a" stroke="#2e1248" stroke-width="1.6"/>'
          '<path d="M40 22 Q46 32 40 42" stroke="#e9c24f" stroke-width="2" fill="none"/>'
          '<circle cx="39" cy="32" r="6.5" fill="#d9a77a"/><circle cx="42" cy="29.8" r="1.2" fill="#2b1a12"/><circle cx="42" cy="34.2" r="1.2" fill="#2b1a12"/>')
    return person("#7b3fb3","#3a1a5a","#d9a77a",head,item=item)
def sera():      # island guide: teal scarf, long braid, map scroll
    sh='<path d="M26 18 Q20 32 26 46" stroke="#3fae95" stroke-width="5" fill="none" stroke-linecap="round"/>'
    head=('<circle cx="34" cy="32" r="10" fill="#f1c08e" stroke="#a9805a" stroke-width="1.3"/>'
          '<path d="M24 32 Q24 21 35 22 Q30 26 29 32 Q30 38 35 42 Q24 43 24 32 Z" fill="#6b3a1e"/>'
          '<path d="M24 34 Q14 38 10 46" stroke="#6b3a1e" stroke-width="4" fill="none" stroke-linecap="round"/><circle cx="10" cy="46" r="2.4" fill="#3fae95"/>')
    item='<rect x="46" y="50" width="16" height="6" rx="3" fill="#f2ead2" stroke="#8a7a52" transform="rotate(25 54 53)"/>'
    return person("#f2efe2","#9a9480","#f1c08e",head,item=item,shoulders=sh)
def hale():      # dockmaster: navy pea coat, flat cap, grey beard, lantern
    sh='<ellipse cx="31" cy="15" rx="4.5" ry="3" fill="#c9cdd4"/><ellipse cx="31" cy="49" rx="4.5" ry="3" fill="#c9cdd4"/>'
    head=('<circle cx="34" cy="32" r="10" fill="#e2b48a" stroke="#9a7452" stroke-width="1.3"/>'
          '<path d="M38 26 Q46 32 38 38 Q41 32 38 26 Z" fill="#cfcfcf" stroke="#9a9a9a"/>'
          '<path d="M23 32 Q23 21 34 21 Q40 22 41 27 L36 27 Q30 25 27 32 Q30 39 36 37 L41 37 Q40 42 34 43 Q23 43 23 32 Z" fill="#2c3e5c" stroke="#162236" stroke-width="1.3"/>')
    item='<path d="M44 49 L52 56" stroke="#3a2a14" stroke-width="2"/><rect x="50" y="53" width="9" height="11" rx="2" fill="#ffd34d" stroke="#6b4a10" stroke-width="1.5"/>'
    return person("#2c3e5c","#162236","#e2b48a",head,item=item,shoulders=sh)

# ---------------------------------------------------------------- front-facing bust portraits (100x100) for dialogs and shops
def _bust(skin,outfit,hair_back="",hair_front="",extra="",eye="#2b1a12",mouth="smile",accent=None):
    sk=shade(skin,0.72); od=shade(outfit,0.6)
    b='<circle cx="50" cy="50" r="48" fill="#123063"/><circle cx="50" cy="50" r="48" fill="url(#pg)"/>'
    b+=hair_back
    # shoulders: the bottom edge follows the frame circle (r 48), so the body never spills out of the ring
    # (TurboWarp's renderer doesn't honour clip paths in costumes, so the shape itself has to fit)
    b+='<path d="M18.3 86 Q19 72 50 70 Q81 72 81.7 86 A48 48 0 0 1 18.3 86 Z" fill="%s" stroke="%s" stroke-width="2"/>'%(outfit,od)
    if accent: b+=accent
    b+='<rect x="43" y="58" width="14" height="14" fill="%s"/>'%sk
    b+='<ellipse cx="50" cy="44" rx="19" ry="22" fill="%s" stroke="%s" stroke-width="1.8"/>'%(skin,sk)
    b+='<ellipse cx="31" cy="46" rx="3.5" ry="5" fill="%s"/><ellipse cx="69" cy="46" rx="3.5" ry="5" fill="%s"/>'%(skin,skin)
    b+='<ellipse cx="42.5" cy="45" rx="2.6" ry="3.2" fill="%s"/><ellipse cx="57.5" cy="45" rx="2.6" ry="3.2" fill="%s"/>'%(eye,eye)
    b+='<circle cx="43.4" cy="44" r="0.9" fill="#fff"/><circle cx="58.4" cy="44" r="0.9" fill="#fff"/>'
    if mouth=="smile": b+='<path d="M44 56 Q50 61 56 56" stroke="#6b2a1a" stroke-width="2" fill="none" stroke-linecap="round"/>'
    elif mouth=="grin": b+='<path d="M43 55 Q50 63 57 55 Z" fill="#fff" stroke="#6b2a1a" stroke-width="1.6"/>'
    else: b+='<path d="M45 57 H55" stroke="#6b2a1a" stroke-width="2" stroke-linecap="round"/>'
    b+=hair_front+extra
    return svg(100,100,b,'<radialGradient id="pg" cx="50%" cy="35%" r="65%"><stop offset="0" stop-color="#2d5a9a"/><stop offset="1" stop-color="#0e2246"/></radialGradient>')
def bust_rook():
    hat=('<path d="M22 32 Q50 6 78 32 Q50 26 22 32 Z" fill="#1f2a44" stroke="#e0b84a" stroke-width="2"/>'
         '<path d="M14 34 Q50 20 86 34 Q50 30 14 34 Z" fill="#1f2a44" stroke="#e0b84a" stroke-width="2"/>'
         '<circle cx="50" cy="22" r="5" fill="#f2efe6"/><path d="M47 20 l6 4 M53 20 l-6 4" stroke="#1f2a44" stroke-width="1.4"/>')
    beard='<path d="M33 52 Q50 76 67 52 Q60 62 50 62 Q40 62 33 52 Z" fill="#e8e4dc" stroke="#b8b4aa"/>'
    epa='<ellipse cx="24" cy="80" rx="9" ry="4" fill="#e9c24f" stroke="#9a7420"/><ellipse cx="76" cy="80" rx="9" ry="4" fill="#e9c24f" stroke="#9a7420"/>'
    return _bust("#f1c08e","#22305a",hair_front=hat+beard,accent=epa,mouth="flat")
def bust_mara():
    hb='<path d="M28 40 Q24 70 34 74 L36 50 Z M72 40 Q76 70 66 74 L64 50 Z" fill="#2b1a12"/>'
    band='<path d="M30 32 Q50 14 70 32 L70 36 Q50 24 30 36 Z" fill="#c8312f" stroke="#7a1a17" stroke-width="1.5"/><path d="M70 34 L82 30 L80 40 Z" fill="#c8312f"/>'
    apron='<path d="M34 100 L36 78 H64 L66 100 Z" fill="#6b4024" stroke="#3a1e0a"/>'
    return _bust("#c98c5e","#3c5c8a",hair_back=hb,hair_front=band,accent=apron,mouth="grin")
def bust_brin():
    hair='<path d="M31 34 Q34 18 50 18 Q66 18 69 34 Q60 26 50 26 Q40 26 31 34 Z" fill="#1d1d1d"/>'
    band='<path d="M30 33 Q50 27 70 33 L70 37 Q50 31 30 37 Z" fill="#e0463a"/><path d="M70 35 L84 40 L82 46 Z" fill="#e0463a"/>'
    gi='<path d="M38 72 L50 92 L62 72" fill="none" stroke="#cfc9bb" stroke-width="3"/><rect x="26" y="92" width="48" height="5" fill="#1d1d1d"/>'
    return _bust("#8a5a3a","#f2ede2",hair_front=hair+band,accent=gi,mouth="smile")
def bust_venn():
    hood='<path d="M24 50 Q20 14 50 12 Q80 14 76 50 Q72 30 50 28 Q28 30 24 50 Z" fill="#5b2a8a" stroke="#2e1248" stroke-width="2"/><path d="M28 44 Q30 24 50 22" stroke="#e9c24f" stroke-width="2" fill="none"/>'
    cloak='<path d="M14 100 Q14 66 30 62 L50 80 L70 62 Q86 66 86 100 Z" fill="#5b2a8a" stroke="#2e1248" stroke-width="2"/><circle cx="50" cy="80" r="4" fill="#e9c24f"/>'
    fruit='<circle cx="80" cy="84" r="7" fill="#ff8a27" stroke="#c2410c"/><path d="M80 77 q3 -4 6 -3" stroke="#3a7a2a" stroke-width="2" fill="none"/>'
    return _bust("#d9a77a","#7b3fb3",hair_front=hood,accent=cloak+fruit,mouth="smile",eye="#6b2a8a")
def bust_sera():
    hb='<path d="M28 42 Q22 80 30 92 L38 60 Z M72 42 Q80 70 74 80 L62 60 Z" fill="#6b3a1e"/>'
    hf='<path d="M30 40 Q30 18 50 18 Q70 18 70 40 Q64 26 50 28 Q38 28 30 40 Z" fill="#6b3a1e"/>'
    scarf='<path d="M30 70 Q50 82 70 70 L72 78 Q50 90 28 78 Z" fill="#3fae95" stroke="#1f6e5c"/><path d="M60 80 L64 98 L56 98 Z" fill="#3fae95"/>'
    return _bust("#f1c08e","#f2efe2",hair_back=hb,hair_front=hf,accent=scarf,mouth="smile")
def bust_hale():
    cap='<path d="M28 34 Q30 16 50 16 Q70 16 72 34 Z" fill="#2c3e5c" stroke="#162236" stroke-width="2"/><path d="M26 34 Q50 40 76 32 L80 36 Q50 44 24 38 Z" fill="#162236"/>'
    beard='<path d="M31 50 Q34 74 50 74 Q66 74 69 50 Q62 60 50 60 Q38 60 31 50 Z" fill="#b9b9b9" stroke="#8a8a8a"/>'
    coat='<circle cx="44" cy="86" r="2" fill="#c9cdd4"/><circle cx="56" cy="86" r="2" fill="#c9cdd4"/><circle cx="44" cy="95" r="2" fill="#c9cdd4"/><circle cx="56" cy="95" r="2" fill="#c9cdd4"/>'
    return _bust("#e2b48a","#2c3e5c",hair_front=cap+beard,accent=coat,mouth="flat")
def bust_ship():
    s='<circle cx="50" cy="50" r="48" fill="#1d6fb8"/><path d="M18 62 Q50 80 82 62 L76 72 Q50 84 24 72 Z" fill="#7a4a22" stroke="#3c1f0d" stroke-width="2"/>'
    s+='<path d="M50 20 V64" stroke="#4a2a12" stroke-width="3"/><path d="M52 22 Q74 40 52 58 Z" fill="#f3ead7" stroke="#8a7a5a"/><path d="M48 26 Q32 42 48 56 Z" fill="#f3ead7" stroke="#8a7a5a"/>'
    return svg(100,100,s)

# ---------------------------------------------------------------- shop stands (clickable sprites drawn over the map)
def stand_sword(hover=False):
    """weapon-rack booth, 96x70: blue awning, crossed blades on a rack, price board"""
    g='<ellipse cx="50" cy="62" rx="44" ry="7" fill="#0b2a10" opacity="0.25"/>'
    g+='<rect x="10" y="30" width="76" height="28" rx="3" fill="#8a5a2a" stroke="#4a2c12" stroke-width="2"/>'
    for k in range(5): g+='<path d="M%d 30 V58" stroke="#6b4020" stroke-width="1.4"/>'%(22+k*13)
    for k,c in enumerate(("#e1e6ee","#c9b9a0","#f2f6fa")):   # blades leaning in the rack
        x=24+k*22; g+='<path d="M%d 50 L%d 14" stroke="%s" stroke-width="4" stroke-linecap="round"/><path d="M%d 48 h10" stroke="#e0b84a" stroke-width="3" stroke-linecap="round"/>'%(x,x+8,c,x-4)
    for k in range(6): g+='<path d="M%d 4 h16 v10 q-8 6 -16 0 Z" fill="%s"/>'%(2+k*16,"#3c5c8a" if k%2==0 else "#f2efe6")
    g+='<rect x="2" y="2" width="96" height="4" fill="#24395a"/>'
    if hover: g+='<rect x="1" y="1" width="98" height="66" rx="6" fill="none" stroke="#ffd34d" stroke-width="3"/>'
    return svg(100,70,g)
def stand_style(hover=False):
    """sparring board, 96x80: banner with fist emblem, weapon/glove rack, sandbag"""
    g='<ellipse cx="48" cy="72" rx="42" ry="7" fill="#3a2a14" opacity="0.28"/>'
    g+='<path d="M12 70 V14 M84 70 V14" stroke="#6b3e1e" stroke-width="5" stroke-linecap="round"/><path d="M8 14 H88" stroke="#6b3e1e" stroke-width="6" stroke-linecap="round"/>'
    g+='<path d="M22 18 H74 V52 L48 62 L22 52 Z" fill="#c23a2a" stroke="#5a1408" stroke-width="2"/>'
    g+='<circle cx="48" cy="36" r="11" fill="#f2ece0" stroke="#5a1408" stroke-width="2"/><path d="M41 33 h14 M41 38 h14" stroke="#5a1408" stroke-width="1.6"/>'
    g+='<ellipse cx="20" cy="62" rx="6" ry="8" fill="#e8822a" stroke="#8a3e0a"/><ellipse cx="76" cy="62" rx="6" ry="8" fill="#e8822a" stroke="#8a3e0a"/>'
    if hover: g+='<rect x="2" y="6" width="92" height="70" rx="6" fill="none" stroke="#ffd34d" stroke-width="3"/>'
    return svg(96,80,g)
def stand_fruit(hover=False):
    """fruit stall, 130x64 (same footprint as the old map stall): violet awning, crates of strange fruit, glowing jar"""
    g='<rect x="10" y="12" width="120" height="52" fill="#0b2a10" opacity="0.2"/>'
    for k in range(8): g+='<rect x="%.1f" y="2" width="15" height="34" fill="%s"/>'%(4+k*15,"#7b3fb3" if k%2==0 else "#f4ecff")
    g+='<path d="M4 36 %s" fill="#7b3fb3"/>'%" ".join("q7.5 8 15 0" for _ in range(8))
    g+='<rect x="4" y="2" width="120" height="5" fill="#e9c24f"/>'
    g+='<rect x="8" y="42" width="112" height="18" rx="2" fill="#a0703a" stroke="#5a3a1a" stroke-width="2"/>'
    for k,(c,s) in enumerate((("#ffe34d","#b8860b"),("#ff8a27","#c2410c"),("#9aabbb","#4a5560"),("#40d7d1","#1a7a76"),("#e0463a","#7a1a17"),("#7be08a","#2a8a4a"))):
        x=18+k*18; g+='<circle cx="%d" cy="50" r="6" fill="%s" stroke="%s" stroke-width="1.5"/><path d="M%d 44 q2 -4 5 -3" stroke="#3a7a2a" stroke-width="1.6" fill="none"/>'%(x,c,s,x)
        g+='<path d="M%d 48 q2 2 0 4" stroke="#fff" stroke-width="1" fill="none" opacity="0.7"/>'%(x-2)
    if hover: g+='<rect x="2" y="1" width="124" height="62" rx="6" fill="none" stroke="#ffd34d" stroke-width="3"/>'
    return svg(128,64,g)

# ---------------------------------------------------------------- interaction indicators
def indicator(kind,f):
    """floating badge above a stand (4 bob frames): icon + 'CLICK' tab"""
    icon={"sword":'<path d="M11 25 L25 9" stroke="#e8eef6" stroke-width="3.4" stroke-linecap="round"/><path d="M10 19 L17 26" stroke="#e0b84a" stroke-width="3" stroke-linecap="round"/>',
          "style":'<circle cx="18" cy="18" r="8" fill="#f1c08e" stroke="#8a5a32" stroke-width="2"/><path d="M12 15 h12 M12 20 h12" stroke="#8a5a32" stroke-width="1.4"/>',
          "fruit":'<circle cx="18" cy="19" r="8" fill="#ff8a27" stroke="#c2410c" stroke-width="2"/><path d="M18 11 q4 -5 8 -3" stroke="#3a7a2a" stroke-width="2.4" fill="none"/><path d="M14 17 q2 3 0 5" stroke="#fff" stroke-width="1.2" fill="none"/>'}[kind]
    dy=[0,-2,-3,-2][f-1]
    g='<g transform="translate(0 %d)">'%dy
    g+='<path d="M18 46 L12 36 H24 Z" fill="#14110c" stroke="#ffd34d" stroke-width="2"/>'
    g+='<circle cx="18" cy="18" r="16" fill="#14110c" stroke="#ffd34d" stroke-width="2.5"/>'+icon
    g+='<rect x="30" y="8" width="40" height="18" rx="5" fill="#ffd34d" stroke="#5a3a08" stroke-width="1.5"/>'+txt(50,21,"CLICK",10,"#14110c",extra='font-weight="bold"')
    g+='</g>'
    return svg(72,52,g)
def nameplate(name,title,col):
    w=max(len(name)*8,len(title)*5.6)+20
    g='<rect x="1" y="1" width="%.0f" height="30" rx="7" fill="#14110c" opacity="0.82" stroke="%s" stroke-width="1.8"/>'%(w-2,col)
    g+=txt(w/2,14,name,12,"#ffffff",extra='font-weight="bold"')+txt(w/2,26,title,9,col)
    return svg(int(w),32,g)
def quest_mark(kind):
    """above Captain Rook: new (gold !), busy (grey ...), ready (gold ?)"""
    if kind=="new":
        g='<circle cx="16" cy="18" r="15" fill="#14110c" stroke="#ffd34d" stroke-width="2.5"/>'+txt(16,27,"!",24,"#ffd34d",font="Marker")
    elif kind=="busy":
        g='<circle cx="16" cy="18" r="15" fill="#14110c" stroke="#9a9aa0" stroke-width="2.5"/>'+''.join('<circle cx="%d" cy="19" r="2.6" fill="#c9c9cf"/>'%x for x in (9,16,23))
    else:
        g='<circle cx="16" cy="18" r="15" fill="#ffd34d" stroke="#5a3a08" stroke-width="2.5"/>'+txt(16,27,"?",24,"#14110c",font="Marker")
    g+='<path d="M11 32 L16 40 L21 32 Z" fill="%s"/>'%("#9a9aa0" if kind=="busy" else "#ffd34d")
    return svg(32,42,g)
def sail_mark():
    return svg(32,42,'<circle cx="16" cy="18" r="15" fill="#1d6fb8" stroke="#ffffff" stroke-width="2.5"/><path d="M16 8 V27 M18 10 Q26 18 18 25 Z" stroke="#fff" fill="#fff" stroke-width="2"/><path d="M8 26 Q16 31 24 26" stroke="#fff" stroke-width="2" fill="none"/><path d="M11 32 L16 40 L21 32 Z" fill="#1d6fb8"/>')

# ---------------------------------------------------------------- dialog window: portrait, name + title ribbon, text, option column
# Bottom of the screen, nearly full width. Option buttons are separate clones (DLG_OPT_X, DLG_OPT_Y0 - DLG_OPT_DY*(k-1)).
DLG_W,DLG_H=SCR_W-16,220; DLG_CY=-SCR_HH+4+DLG_H//2          # card size and its centre y on the stage
DLG_COL=DLG_W-276                                               # x of the divider; the option column is right of it
DLG_OPT_X=-DLG_W//2+(DLG_COL+DLG_W)//2                          # stage x of the option buttons
DLG_OPT_Y0=DLG_CY+DLG_H//2-60; DLG_OPT_DY=42                    # stage y of option 1, step between options
DLG_TX=200                                                      # left edge of the name / title / text column
DLG_PROG=(-DLG_W//2+DLG_TX+84,DLG_CY+DLG_H//2-181)              # stage x,y of the live progress counter (left-aligned Glyph text)
OPT_BW,OPT_BH=250,38
def dialog_card(name,title,portrait_svg,text,progress=False):
    import re
    w,h=DLG_W,DLG_H; tx=DLG_TX
    b=parchment(w,h,len(text)+len(name))
    inner=re.sub(r'^<svg[^>]*>','',portrait_svg); inner=re.sub(r'</svg>$','',inner)
    defs=re.findall(r'<defs>.*?</defs>',portrait_svg)
    inner=re.sub(r'<defs>.*?</defs>','',inner)
    b+='<g transform="translate(24 36) scale(1.5)">%s<circle cx="50" cy="50" r="48" fill="none" stroke="#f2c14e" stroke-width="3"/></g>'%inner
    rw=tx+28+len(name)*15
    b+='<polygon points="%d,18 %d,18 %d,37 %d,56 %d,56" fill="#c8571f" stroke="#5a1408" stroke-width="2"/>'%(tx-8,rw,rw+14,rw,tx-8)
    b+=txt(tx+6,47,name,24,"#ffffff",font="Marker",anchor="start",stroke="#5a1408",sw=4.5)
    b+=txt(tx,80,title.upper(),12.5,"#8a4a1a",anchor="start",extra='font-weight="bold" letter-spacing="1"')
    for i,l in enumerate(wrap(text,42)): b+=txt(tx,108+i*23,l,16.5,"#2b2210",anchor="start")
    if progress: b+=txt(tx,186,"PROGRESS",12.5,"#6b5a3a",anchor="start",extra='font-weight="bold" letter-spacing="1"')
    b+='<path d="M%d 24 V%d" stroke="#d8ccaa" stroke-width="2"/>'%(DLG_COL,h-24)
    b+=txt((DLG_COL+w)/2,32,"WHAT DO YOU DO?",12,"#8a7a52",extra='font-weight="bold" letter-spacing="1.5"')
    return svg(w,h,b,''.join(d[6:-7] for d in defs))
def option_btn(label,kind,sel):
    """OPT_BW x OPT_BH dialog option; kind sets the colour: accept/collect green, shop/sail/service blue, talk tan, leave red"""
    base={"go":"#58a84a","svc":"#3f8fd2","talk":"#b8963a","leave":"#b8473a"}[kind]
    fill=base if sel else shade(base,0.72); w,h=OPT_BW,OPT_BH
    g='<rect x="2" y="5" width="%d" height="%d" rx="9" fill="#000" opacity="0.25"/>'%(w-4,h-7)
    g+='<rect x="2" y="2" width="%d" height="%d" rx="9" fill="%s" stroke="%s" stroke-width="%s"/>'%(w-4,h-7,fill,"#ffd34d" if sel else shade(base,0.45),3 if sel else 2)
    if sel: g+=txt(20,h/2+4,"▸",15,"#ffd34d")
    g+=txt(w/2,h/2+4.5,label,16,"#ffffff",font="Marker")
    return svg(w,h,g)

# ---------------------------------------------------------------- shop interface pieces
def shop_bg(title,keeper,portrait_svg,sub):
    import re
    from art_world import panel
    b=panel(540,430,title,sub)
    inner=re.sub(r'^<svg[^>]*>','',portrait_svg); inner=re.sub(r'</svg>$','',inner)
    defs=re.findall(r'<defs>.*?</defs>',portrait_svg); inner=re.sub(r'<defs>.*?</defs>','',inner)
    b=b.replace('</svg>','<g transform="translate(482 9) scale(0.42)">%s<circle cx="50" cy="50" r="48" fill="none" stroke="#f2c14e" stroke-width="5"/></g>'%inner+
        txt(472,27,keeper,14,"#5a1408",anchor="end",font="Marker")+
        coin().replace('cx="16" cy="17"','cx="322" cy="48"')+txt(338,54,"Gold",12,"#5a4a2a",anchor="start",extra='font-weight="bold"')+'</svg>')
    if defs: b=b.replace('<svg xmlns="http://www.w3.org/2000/svg" width="540" height="430" viewBox="0 0 540 430">','<svg xmlns="http://www.w3.org/2000/svg" width="540" height="430" viewBox="0 0 540 430"><defs>%s</defs>'%''.join(d[6:-7] for d in defs),1)
    return b
def shop_row(icon,name,desc,price,stats):
    """480x62: icon tile, name, description, stat chips, price"""
    b='<rect x="6" y="6" width="50" height="50" rx="8" fill="#14110c"/>'+'<g transform="translate(6 4)">%s</g>'%ICONS[icon]
    b+=txt(66,24,name,16,"#2b2210",anchor="start",font="Marker")+txt(66,41,desc,10.5,"#5a4a2a",anchor="start")
    x=66
    for s,c in stats:
        w=len(s)*6.2+12
        b+='<rect x="%.0f" y="46" width="%.0f" height="13" rx="4" fill="%s"/>'%(x,w,c)+txt(x+w/2,56,s,9,"#ffffff",extra='font-weight="bold"')
        x+=w+5
    b+=coin().replace('cx="16" cy="17"','cx="298" cy="18"')+txt(312,24,price,14,"#2b2210",anchor="start",extra='font-weight="bold"')
    return svg(480,62,b)
BADGES={"owned":("OWNED","#3f8fd2"),"equipped":("EQUIPPED","#58a84a"),"soldout":("SOLD OUT","#b8473a"),"instock":("IN STOCK","#8a7a52"),
        "teach":("TEACHES","#8a7a52"),"stock1":("STOCK: 1","#c8571f"),"stock2":("STOCK: 2","#c8571f"),"stock3":("STOCK: 3","#c8571f")}
def badge(k):
    t,c=BADGES[k]; w=78
    return svg(w,18,'<rect x="1" y="1" width="%d" height="16" rx="5" fill="%s"/>'%(w-2,c)+txt(w/2,13,t,10,"#ffffff",extra='font-weight="bold"'))
