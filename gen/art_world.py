# Art for Open Seas: Driftwood Cay map, NPCs, enemies, fx, HUD, panels, glyph font. All original vector art.
import math, random, re
from lib import svg, txt, esc, shade, SCR_W, SCR_H

# ---------- characters (64x64 facing right, like the player) ----------
def person(body,dark,skin,head="",hands="",item="",scale=1.0,shoulders=None):
    sk=shade(skin,0.7)
    b=item
    b+='<ellipse cx="32" cy="32" rx="12" ry="19" fill="%s" stroke="%s" stroke-width="1.6"/>'%(body,dark)
    if shoulders: b+=shoulders
    b+='<circle cx="43" cy="16" r="4.6" fill="%s" stroke="%s" stroke-width="1.2"/><circle cx="43" cy="48" r="4.6" fill="%s" stroke="%s" stroke-width="1.2"/>'%(skin,sk,skin,sk)
    b+=hands
    b+='<circle cx="34" cy="32" r="10" fill="%s" stroke="%s" stroke-width="1.4"/>'%(skin,sk)
    b+='<circle cx="41.8" cy="28.6" r="1.3" fill="#2b1a12"/><circle cx="41.8" cy="35.4" r="1.3" fill="#2b1a12"/>'
    b+=head
    if scale!=1.0:
        n=64*scale
        return '<svg xmlns="http://www.w3.org/2000/svg" width="%.0f" height="%.0f" viewBox="0 0 64 64">%s</svg>'%(n,n,b)
    return svg(64,64,b)
def club(): return '<path d="M44 49 L60 56" stroke="#6b3e1e" stroke-width="5" stroke-linecap="round"/><circle cx="60" cy="56" r="4.5" fill="#7a4a22" stroke="#3a1e0a"/>'
def cutlass(): return '<path d="M44 48 L58 60" stroke="#d9dee6" stroke-width="3.2" stroke-linecap="round"/><path d="M42 45 L47 50" stroke="#e8b54a" stroke-width="3" stroke-linecap="round"/>'
def axe(): return ('<path d="M44 50 L62 62" stroke="#5a3a1a" stroke-width="4" stroke-linecap="round"/>'
                   '<path d="M56 52 Q66 50 64 60 Q60 66 54 62 Z" fill="#b8c0ca" stroke="#4a4f58" stroke-width="1.5"/>')
def bandit():
    head='<path d="M25 32 Q25 22 33 22 Q36 24 30 32 Q36 40 33 42 Q25 42 25 32 Z" fill="#c8312f" stroke="#7a1a17" stroke-width="1.2"/><path d="M24 30 L16 26 M24 34 L16 37" stroke="#c8312f" stroke-width="3" stroke-linecap="round"/>'
    return person("#8a5a32","#4a2c12","#d39b6a",head,item=club())
def raider():
    sh=''.join('<path d="M%d 16 Q%d 32 %d 48" stroke="#ffffff" stroke-width="2.4" fill="none" opacity="0.85"/>'%(x,x-5,x) for x in (26,32,38))
    head='<path d="M24 28 Q34 20 38 26" stroke="#1f8f8a" stroke-width="4" fill="none" stroke-linecap="round"/><path d="M24 28 L14 24" stroke="#1f8f8a" stroke-width="3" stroke-linecap="round"/>'
    return person("#2a5db0","#14305a","#8a5a3a",head,item=cutlass(),shoulders=sh)
def chief():
    cape='<path d="M30 10 Q6 12 6 32 Q6 52 30 54 Q20 32 30 10 Z" fill="#6e4a2a" stroke="#3a2412" stroke-width="2"/>'
    for y in (14,22,30,38,46): cape+='<path d="M%d %d l-6 2" stroke="#e8d8b0" stroke-width="2" stroke-linecap="round"/>'%(14,y)
    head=('<path d="M25 32 Q25 21 34 21 Q43 22 43 32 Q43 42 34 43 Q25 43 25 32 Z" fill="#7d838c" stroke="#3a3f48" stroke-width="1.6"/>'
          '<path d="M30 22 Q24 12 32 6 M30 42 Q24 52 32 58" stroke="#efe6cf" stroke-width="4" fill="none" stroke-linecap="round"/>'
          '<rect x="38" y="27" width="5" height="10" fill="#2b2b33"/>')
    return person("#a33a2a","#4a140a","#c48a5a",head,item=axe()+cape,scale=1.55)
def rook():
    sh='<ellipse cx="31" cy="14" rx="5" ry="3.5" fill="#e9c24f" stroke="#9a7420"/><ellipse cx="31" cy="50" rx="5" ry="3.5" fill="#e9c24f" stroke="#9a7420"/>'
    head=('<path d="M42 27 Q48 32 42 37" fill="#f4f4f4" stroke="#bdbdbd" stroke-width="1"/>'
          '<path d="M44 32 L18 14 Q14 32 18 50 Z" fill="#1f2a44" stroke="#e0b84a" stroke-width="2" stroke-linejoin="round"/>'
          '<circle cx="28" cy="32" r="6.5" fill="#2b3554" stroke="#151c2e"/><path d="M26 30 l4 4 M30 30 l-4 4" stroke="#fff" stroke-width="1.4"/>')
    return person("#22305a","#0f1730","#f1c08e",head,shoulders=sh)
def ship_svg(locked):
    b='<ellipse cx="100" cy="46" rx="98" ry="40" fill="#000" opacity="0.2"/>'
    b+='<path d="M8 40 Q30 6 120 8 Q178 10 196 40 Q178 70 120 72 Q30 74 8 40 Z" fill="#6b3b1d" stroke="#3c1f0d" stroke-width="3"/>'
    b+='<path d="M20 40 Q38 16 118 17 Q168 19 182 40 Q168 61 118 63 Q38 64 20 40 Z" fill="#b07a42"/>'
    for y in range(22,62,7): b+='<line x1="30" y1="%d" x2="176" y2="%d" stroke="#8a5a2a" stroke-width="1.2"/>'%(y,y)
    b+='<rect x="34" y="28" width="24" height="24" rx="3" fill="#7a4a22" stroke="#3c1f0d" stroke-width="2"/>'
    b+='<circle cx="104" cy="40" r="9" fill="#5a3418" stroke="#2a1608" stroke-width="2"/>'
    b+='<path d="M104 10 Q122 40 104 70" stroke="#f3ead7" stroke-width="9" fill="none" stroke-linecap="round"/>'
    b+='<path d="M104 10 Q122 40 104 70" stroke="#c8312f" stroke-width="3" fill="none" stroke-dasharray="6 6"/>'
    b+='<path d="M196 40 L216 38" stroke="#4a2a12" stroke-width="4" stroke-linecap="round"/>'
    if locked:
        b+='<rect x="140" y="26" width="34" height="28" rx="5" fill="#2b2b33" stroke="#f2c14e" stroke-width="2"/>'
        b+='<path d="M149 27 v-6 a8 8 0 0 1 16 0 v6" fill="none" stroke="#f2c14e" stroke-width="3"/><circle cx="157" cy="40" r="4" fill="#f2c14e"/>'
    return svg(220,84,b)

# ---------- gear layers for the player ----------
def gear_fist():
    return svg(64,64,'<circle cx="43" cy="16" r="5" fill="none" stroke="#f6f2e6" stroke-width="2.4"/><circle cx="43" cy="48" r="5" fill="none" stroke="#f6f2e6" stroke-width="2.4"/>')
def gear_fruit(col):
    return svg(64,64,'<circle cx="32" cy="32" r="25" fill="%s" opacity="0.13"/><circle cx="32" cy="32" r="27" fill="none" stroke="%s" stroke-width="2" stroke-dasharray="5 4" opacity="0.75"/>'%(col,col))

# ---------- fx ----------
def fx_slash(col="#ffffff"):
    return svg(80,80,'<path d="M40 6 A34 34 0 0 1 40 74" fill="none" stroke="%s" stroke-width="7" stroke-linecap="round" opacity="0.9"/><path d="M46 14 A26 26 0 0 1 46 66" fill="none" stroke="%s" stroke-width="3" stroke-linecap="round" opacity="0.6"/>'%(col,col))
def fx_punch():
    b=''.join('<path d="M30 30 L%.1f %.1f" stroke="#fff4c9" stroke-width="3" stroke-linecap="round"/>'%(30+20*math.cos(math.radians(a)),30+20*math.sin(math.radians(a))) for a in range(-60,61,30))
    return svg(60,60,'<circle cx="30" cy="30" r="12" fill="#ffd34d" opacity="0.8"/>'+b)
def fx_spark():
    b=''.join('<path d="M20 20 L%.1f %.1f" stroke="#ffe680" stroke-width="2.5" stroke-linecap="round"/>'%(20+16*math.cos(math.radians(a)),20+16*math.sin(math.radians(a))) for a in range(0,360,45))
    return svg(40,40,b+'<circle cx="20" cy="20" r="5" fill="#fff"/>')
def fx_arc():
    """Heavy Swing telegraph: red wedge (radius 80) in front of the Chief; rotation center at its tip."""
    b='<path d="M0 90 L%.1f %.1f A80 80 0 0 1 %.1f %.1f Z" fill="#ff2a2a" fill-opacity="0.45" stroke="#ff1a1a" stroke-width="4" stroke-dasharray="10 5"/>'%(
        80*math.cos(math.radians(-55)),90+80*math.sin(math.radians(-55)),80*math.cos(math.radians(55)),90+80*math.sin(math.radians(55)))
    return svg(90,180,b)
def fx_line():
    return svg(200,40,'<rect x="0" y="6" width="200" height="28" rx="14" fill="#ff3b3b" opacity="0.2" stroke="#ff3b3b" stroke-width="2" stroke-dasharray="8 5"/><path d="M170 10 L194 20 L170 30" fill="none" stroke="#ff3b3b" stroke-width="3"/>')
def fx_digit(ch,col):
    return svg(14,22,txt(7,18,ch,20,col,font="Marker",stroke="#2a0a0a",sw=4))

# ---------- bars ----------
def bar(frac,w,h,col,bg="#2b2b33"):
    b='<rect x="1" y="1" width="%d" height="%d" rx="%d" fill="%s" stroke="#111" stroke-width="1.5"/>'%(w-2,h-2,h//2,bg)
    if frac>0: b+='<rect x="2" y="2" width="%.1f" height="%d" rx="%d" fill="%s"/>'%((w-4)*frac,h-4,(h-4)//2,col)
    b+='<rect x="3" y="2.5" width="%.1f" height="%.1f" rx="2" fill="#fff" opacity="0.25"/>'%(max(0,(w-6)*frac),(h-4)*0.4)
    return svg(w,h,b)

# ---------- glyph font ----------
GLYPHS=[chr(c) for c in range(32,127)]
def glyph(ch,col="#ffffff"):
    if ch==" ": return svg(11,20,'')
    return svg(11,20,txt(5.5,15,ch,14,col,stroke="#1a1208",sw=3.2,extra='font-weight="bold"'))

# ---------- HUD + panels ----------
def frame_tl():
    b='<rect x="2" y="2" width="246" height="86" rx="10" fill="#14110c" opacity="0.72" stroke="#c99a3e" stroke-width="2"/>'
    b+=txt(14,38,"HP",12,"#ff8a8a",anchor="start",extra='font-weight="bold"')+txt(14,58,"XP",12,"#8ad0ff",anchor="start",extra='font-weight="bold"')
    b+=txt(14,78,"EN",12,"#c8a8ff",anchor="start",extra='font-weight="bold"')
    return svg(250,90,b)
def coin(): return '<circle cx="16" cy="17" r="10" fill="#ffd34d" stroke="#9a7420" stroke-width="2"/><circle cx="16" cy="17" r="5.5" fill="none" stroke="#e0a82a" stroke-width="1.8"/>'
def frame_gold():
    return svg(150,34,'<rect x="1" y="1" width="148" height="32" rx="8" fill="#14110c" opacity="0.72" stroke="#c99a3e" stroke-width="2"/>'+coin())
def wslot(icon,active,key):
    b='<rect x="2" y="2" width="46" height="46" rx="8" fill="%s" stroke="%s" stroke-width="%s"/>'%("#3a2a14" if active else "#14110c", "#ffd34d" if active else "#6b5a3a", 3 if active else 2)
    b+=icon
    b+='<rect x="2" y="2" width="15" height="15" rx="4" fill="#000" opacity="0.7"/>'+txt(9.5,14,key,11,"#ffffff",extra='font-weight="bold"')
    return svg(50,50,b)
ICONS={   # sword tiles are added by art_sword (rusty, sailor, saber, shusui)
 "none":'',
 "fist":'<circle cx="25" cy="27" r="11" fill="#f1c08e" stroke="#8a5a32" stroke-width="2"/><path d="M17 23 h16 M17 28 h16" stroke="#8a5a32" stroke-width="1.5"/>',
 "brawl":'<circle cx="25" cy="27" r="11" fill="#e8822a" stroke="#8a3e0a" stroke-width="2"/><path d="M17 23 h16 M17 28 h16" stroke="#8a3e0a" stroke-width="1.5"/>',
 "tide":'<circle cx="25" cy="27" r="11" fill="#3fa8e0" stroke="#14507a" stroke-width="2"/><path d="M15 30 q5 -5 10 0 t10 0" stroke="#fff" stroke-width="2" fill="none"/>',
 "volt":'<circle cx="25" cy="27" r="12" fill="#ffe34d" stroke="#b8860b" stroke-width="2"/><path d="M27 17 L21 28 H27 L23 37" stroke="#fff" stroke-width="2.4" fill="none" stroke-linejoin="round"/>',
 "gust":'<circle cx="25" cy="27" r="12" fill="#40d7d1" stroke="#1a7a76" stroke-width="2"/><path d="M17 24 h12 a3 3 0 1 0 -3 -3 M17 30 h15 a3 3 0 1 1 -3 3" stroke="#fff" stroke-width="2" fill="none"/>',
 "ember":'<circle cx="25" cy="27" r="12" fill="#ff8a27" stroke="#c2410c" stroke-width="2"/><path d="M25 18 Q31 25 28 30 Q27 26 25 28 Q22 25 25 18Z M20 30 Q25 40 30 30" fill="#ffd84a" stroke="#fff" stroke-width="1.2"/>',
 "pebble":'<circle cx="25" cy="27" r="12" fill="#9aabbb" stroke="#4a5560" stroke-width="2"/><path d="M18 30 L21 21 L29 19 L33 26 L29 33 L21 34Z" fill="#7d8a96" stroke="#fff" stroke-width="1.4"/>',
}
def skill_box(ready,label=None):
    b='<rect x="2" y="2" width="56" height="26" rx="7" fill="%s" stroke="%s" stroke-width="2"/>'%("#2a4a1a" if ready else "#2b2b33","#7be08a" if ready else "#6b6b70")
    b+=txt(30,20,label or ("K: SKILL" if ready else "K: ..."),11,"#ffffff" if ready else "#9a9aa0",extra='font-weight="bold"')
    return svg(60,30,b)
def prompt(label):
    b='<rect x="1" y="1" width="%d" height="24" rx="7" fill="#14110c" opacity="0.85" stroke="#ffd34d" stroke-width="1.5"/>'%(32+len(label)*7)
    b+='<rect x="5" y="4" width="18" height="18" rx="4" fill="#ffd34d"/>'+txt(14,18,"E",13,"#14110c",extra='font-weight="bold"')
    b+=txt(29,18,label,12,"#ffffff",anchor="start")
    return svg(34+len(label)*7,26,b)
def toast(msg,col="#ffd34d"):
    w=max(220,len(msg)*11+40)
    b='<rect x="2" y="4" width="%d" height="40" rx="10" fill="#000" opacity="0.3"/><rect x="2" y="1" width="%d" height="40" rx="10" fill="#1d1a16" stroke="%s" stroke-width="2.5"/>'%(w-4,w-4,col)
    b+=txt(w/2,28,msg,17,col,font="Marker")
    return svg(w,46,b)
def wrap(s,n):
    out=[]; line=""
    for wd in s.split():
        if len(line)+len(wd)+1>n: out.append(line); line=wd
        else: line=(line+" "+wd).strip()
    out.append(line); return out
def parchment(w,h,seed=3):
    rnd=random.Random(seed); pts=[]
    for x in range(0,w+1,30): pts.append((x,rnd.uniform(0,4)))
    for y in range(0,h+1,30): pts.append((w-rnd.uniform(0,4),y))
    for x in range(w,-1,-30): pts.append((x,h-rnd.uniform(0,4)))
    for y in range(h,-1,-30): pts.append((rnd.uniform(0,4),y))
    p=" ".join("%.1f,%.1f"%q for q in pts)
    return ('<polygon points="%s" fill="#000" opacity="0.3" transform="translate(4 5)"/>'%p+
            '<polygon points="%s" fill="#f2ead2" stroke="#6b5a3a" stroke-width="3" stroke-linejoin="round"/>'%p+
            '<rect x="9" y="9" width="%d" height="%d" fill="none" stroke="#d8ccaa" stroke-width="2"/>'%(w-18,h-18))
def panel(w,h,title,sub=None):
    b=parchment(w,h,w+h)
    b+='<polygon points="20,10 %d,10 %d,30 %d,50 20,50 10,30" fill="#c8571f" stroke="#5a1408" stroke-width="2"/>'%(len(title)*16+60,len(title)*16+70,len(title)*16+60)
    b+=txt(34,40,title,24,"#ffffff",font="Marker",anchor="start",stroke="#5a1408",sw=5)
    if sub: b+=txt(w-18,h-14,sub,12,"#6b5a3a",anchor="end",extra='font-weight="bold"')
    return svg(w,h,b)
def row_box(w,h,sel):
    return svg(w,h,'<rect x="2" y="2" width="%d" height="%d" rx="8" fill="%s" stroke="%s" stroke-width="%s"/>'%(w-4,h-4,"#fffdf6" if sel else "#e6dfc8","#f08a1c" if sel else "#b8a878",3 if sel else 1.5))
def btn(label,fill,txtcol="#ffffff",w=110,h=32):
    d=shade(fill,0.55)
    b='<rect x="2" y="4" width="%d" height="%d" rx="8" fill="#000" opacity="0.3"/><rect x="2" y="2" width="%d" height="%d" rx="8" fill="%s" stroke="%s" stroke-width="2"/>'%(w-4,h-4,w-4,h-6,fill,d)
    b+=txt(w/2,h/2+5,label,14,txtcol,font="Marker")
    return svg(w,h,b)
def plus_btn(on):
    return svg(30,30,'<circle cx="15" cy="15" r="13" fill="%s" stroke="#1d4a14" stroke-width="2"/><path d="M15 8 v14 M8 15 h14" stroke="#fff" stroke-width="3.5" stroke-linecap="round"/>'%("#58c04a" if on else "#8a9a86"))
def sail_scene():
    """full-screen (SCR_W x SCR_H) open-sea card shown when sailing from the harbor"""
    W,H=SCR_W,SCR_H; cx=W/2
    b='<rect width="%d" height="%d" fill="#1d6fb8"/>'%(W,H)
    for i in range(H//30+1):
        y=14+i*30; off=(i%2)*40
        b+='<path d="M%d %d %s" fill="none" stroke="#5fb0e6" stroke-width="2" opacity="0.35"/>'%(-40+off,y," q20 -6 40 0 t40 0"*(W//80+2))
    cw,ch=600,300; x0,y0=cx-cw/2,H/2-ch/2-24
    b+='<rect x="%g" y="%g" width="%d" height="%d" rx="18" fill="#14110c" opacity="0.8" stroke="#c99a3e" stroke-width="3"/>'%(x0,y0,cw,ch)
    b+=txt(cx,y0+70,"SETTING SAIL...",40,"#ffd34d",font="Marker",stroke="#3a1d0a",sw=8)
    b+='<path d="M%g %g H%g" stroke="#c99a3e" stroke-width="2" opacity="0.6"/>'%(cx-150,y0+96,cx+150)
    b+=txt(cx,y0+138,"Next stop: CORAL FANG REEF",24,"#ffffff",font="Marker")
    b+=txt(cx,y0+170,"Recommended level 15+",17,"#9fc3ff")
    b+=txt(cx,y0+222,"The next island arrives in a future update.",17,"#ffffff")
    b+=txt(cx,y0+250,"Keep training on Driftwood Cay until then!",17,"#ffffff")
    return svg(W,H,b)

# ---------- panel layout helpers (v0.13 960x540 stage) ----------
PK=1.15   # panel scale: Panel costumes, clone positions and the panel Glyph text are all drawn PK x their 640x480 design size
def pk(*v): return tuple(round(a*PK,1) for a in v) if len(v)>1 else round(v[0]*PK,1)
_HEAD=re.compile(r'<svg[^>]*?width="([\d.]+)" height="([\d.]+)"[^>]*>')
def svg_parts(s):
    m=_HEAD.match(s); return float(m[1]),float(m[2]),s[m.end():-len('</svg>')]
def scaled(s,k=PK):
    """the same costume drawn k times bigger (vector, so it stays sharp)"""
    w,h,b=svg_parts(s)
    return svg(round(w*k,2),round(h*k,2),'<g transform="scale(%g)">%s</g>'%(k,b))
def on_dim(s):
    """a panel centred on a full-screen dim; the costume's rotation centre is the screen centre"""
    w,h,b=svg_parts(s)
    return svg(SCR_W,SCR_H,'<rect width="%d" height="%d" fill="#05070c" opacity="0.5"/><g transform="translate(%g %g)">%s</g>'%(SCR_W,SCR_H,(SCR_W-w)/2,(SCR_H-h)/2,b))
