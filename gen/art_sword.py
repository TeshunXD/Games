# ================= SUNKEN CROWN v0.12: sword overhaul art (original designs) =================
# Four blades with their own silhouettes, held-pose frames for every swing angle, per-sword trails + impacts,
# ability effects, and the hidden quest (Kade's house interior, the Captain's Seal, quest cards).
# Every directional costume faces RIGHT (Scratch direction 90); the game points it.
import math, random
from lib import svg, txt, shade
from art_world import person, ICONS
from art_npc import _bust
from art_quest import _card, _bar, _chips, GOLD

def P(x,y,a,r): return (x+r*math.cos(math.radians(a)), y+r*math.sin(math.radians(a)))
def pts(l): return " ".join("%.1f,%.1f"%p for p in l)

# ---------------------------------------------------------------- the blades (hand/grip centre at 0,0, tip toward +x)
# key: (name, colour scheme for trails/impacts, blade length)
SW_KEYS=["rusty","sailor","saber","shusui"]
SW_COL={"rusty":("#c98a4a","#ffd39a","#6b3a14"),"sailor":("#4fb0ff","#d8f0ff","#1a4a8a"),
        "saber":("#e8f0ff","#ffffff","#7a8aa8"),"shusui":("#2b1838","#7fe0d8","#0c0612")}   # main, light, dark
SW_LEN={"rusty":31,"sailor":37,"saber":48,"shusui":53}

def blade(k,glow=False):
    if k=="rusty":   # short scrappy cutlass: dull curved blade, rust blooms, chipped edge, small shell guard
        b='<circle cx="-9" cy="0" r="2.3" fill="#8a6a30" stroke="#3a2a14" stroke-width="0.8"/>'
        b+='<rect x="-8" y="-2.2" width="8" height="4.4" rx="1.5" fill="#5a3a22" stroke="#2a1a0e" stroke-width="0.8"/>'
        b+=''.join('<path d="M%.1f -2 l1.4 4" stroke="#2a1a0e" stroke-width="0.7"/>'%x for x in (-6.5,-4.2,-1.9))
        b+='<path d="M0.5 -5 Q4.5 0 0.5 5 L2.5 5 Q5.5 0 2.5 -5 Z" fill="#a88440" stroke="#4a3414" stroke-width="0.8"/>'
        b+='<path d="M3 -2 Q17 -3.2 31 -7.5 L29.5 -4 Q17 2.6 3 2.2 Z" fill="#a9a49a" stroke="#3a2a1e" stroke-width="1"/>'
        b+='<path d="M5 -1.2 Q17 -2 27 -5" stroke="#d8d2c4" stroke-width="0.9" fill="none" opacity="0.8"/>'
        b+=''.join('<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="1.2" fill="#9a4a1e" opacity="0.75"/>'%(x,y,r) for x,y,r in ((9,0.6,2.2),(16,-0.4,1.6),(23,-2.6,1.8)))
        b+=''.join('<path d="M%.1f %.1f l1.2 -1.6 l1.2 1.4 Z" fill="#3a2a1e"/>'%(x,y) for x,y in ((12,2.4),(20,0.9)))
        return b
    if k=="sailor":  # balanced cutlass: brass knuckle bow (D-guard), red grip, bright curved blade with a blue fuller
        b='<path d="M2 -4.6 Q-4 -10 -10 -4" stroke="#e0b84a" stroke-width="2.2" fill="none" stroke-linecap="round"/>'
        b+='<rect x="-9" y="-2.3" width="9" height="4.6" rx="1.6" fill="#b8322a" stroke="#5a1410" stroke-width="0.8"/>'
        b+='<rect x="-6.5" y="-2.4" width="1.4" height="4.8" fill="#e0b84a"/><rect x="-3" y="-2.4" width="1.4" height="4.8" fill="#e0b84a"/>'
        b+='<circle cx="-10" cy="0" r="2.2" fill="#e0b84a" stroke="#7a5a14" stroke-width="0.8"/>'
        b+='<ellipse cx="1.6" cy="0" rx="2" ry="5.6" fill="#e0b84a" stroke="#7a5a14" stroke-width="0.8"/>'
        b+='<path d="M3.5 -2.3 Q20 -3 37 -9 L35.5 -5 Q21 3 3.5 2.4 Z" fill="#eef3f8" stroke="#2a3440" stroke-width="1"/>'
        b+='<path d="M6 -0.6 Q19 -1.3 31 -5.4" stroke="#7aa8d8" stroke-width="1.1" fill="none"/>'
        return b
    if k=="saber":   # duelist's saber: ivory grip with silver wire, bell cup guard with blue enamel, long straight point
        b='<circle cx="-10" cy="0" r="2" fill="#c9d2de" stroke="#4a5568" stroke-width="0.8"/>'
        b+='<rect x="-9" y="-2" width="9" height="4" rx="1.6" fill="#ece5d2" stroke="#6b6250" stroke-width="0.8"/>'
        b+=''.join('<path d="M%.1f -2 l1.3 4" stroke="#9aa6b8" stroke-width="0.8"/>'%x for x in (-8,-6,-4,-2))
        b+='<path d="M0 -6.5 Q5 -6 5 0 Q5 6 0 6.5 Q2 0 0 -6.5 Z" fill="#c9d2de" stroke="#4a5568" stroke-width="0.9"/>'
        b+='<path d="M0.8 -5.8 Q3.6 -5 3.8 0 Q3.6 5 0.8 5.8" stroke="#4a6ad0" stroke-width="1.1" fill="none"/>'
        b+='<path d="M5 -1.6 L46 -0.4 L50 0 L46 0.5 L5 1.6 Z" fill="#e8eef6" stroke="#5a6478" stroke-width="0.9"/>'
        b+='<path d="M7 0 L42 0" stroke="#a8b8cc" stroke-width="0.7"/><path d="M30 -1 L38 -0.7" stroke="#ffffff" stroke-width="0.9" opacity="0.9"/>'
        return b
    # shusui ("Autumn Water"): long dark katana, hexagonal iron guard with a silver wave inlay, navy wrap,
    # a pale-teal ripple line running along the edge. Original to Sunken Crown.
    b=''
    if glow: b+='<path d="M3 -3.6 Q28 -5 53 -9.5 L52 -5.4 Q28 4.2 3 3.6 Z" fill="none" stroke="#7fe0d8" stroke-width="5" opacity="0.35"/>'
    b+='<rect x="-14.5" y="-2.4" width="2.4" height="4.8" rx="1" fill="#c9d2de" stroke="#3a4050" stroke-width="0.7"/>'
    b+='<rect x="-12.5" y="-2.4" width="12" height="4.8" rx="1.4" fill="#1c2440" stroke="#0a0e1c" stroke-width="0.8"/>'
    b+=''.join('<path d="M%.1f -2.2 l1.5 2.2 l-1.5 2.2 l-1.5 -2.2 Z" fill="#9fb0c8"/>'%x for x in (-10,-6.6,-3.2))
    hexs=[P(1,0,a,5.6) for a in range(30,390,60)]
    b+='<polygon points="%s" fill="#24242c" stroke="#7fe0d8" stroke-width="0.9"/>'%pts(hexs)
    b+='<path d="M-1 -3 Q1 -1.5 -0.5 0 Q-2 1.5 0 3" stroke="#c9d2de" stroke-width="0.9" fill="none"/>'
    b+='<rect x="1.8" y="-2.4" width="2" height="4.8" fill="#c9a24a"/>'
    b+='<path d="M3.8 -2.6 Q28 -3.8 53 -9 L51 -5 Q28 3.4 3.8 2.6 Z" fill="#1b1724" stroke="#08060c" stroke-width="1"/>'
    b+='<path d="M5 -2 Q28 -3 50 -8" stroke="#4a4258" stroke-width="0.9" fill="none"/>'
    rip="M5 1.4 "+" ".join("Q%.1f %.1f %.1f %.1f"%(5+i*4+2,1.4-0.27*(i*4+2)*0.2+(-1 if i%2 else 1)*0.9,5+i*4+4,1.4-0.27*(i*4+4)*0.2) for i in range(11))
    b+='<path d="%s" stroke="#7fe0d8" stroke-width="0.9" fill="none" opacity="0.9"/>'%rip
    return b

def sheath(k):
    """sword sheathed on the back (128x128, body centre 64,64; back = left side when facing right)"""
    L=SW_LEN[k]+4
    if k=="shusui":
        body='<rect x="-4" y="-3" width="%d" height="6" rx="3" fill="#141826" stroke="#05060c" stroke-width="1"/>'%L
        body+=''.join('<rect x="%.1f" y="-3" width="2.2" height="6" fill="#c9d2de"/>'%x for x in (8,22,36))
        body+='<path d="M8 3 q4 6 9 2" stroke="#3fb8b0" stroke-width="1.4" fill="none"/>'
    else:
        col={"rusty":"#6b4024","sailor":"#2c3e5c","saber":"#3a3a44"}[k]
        body='<rect x="-4" y="-2.6" width="%d" height="5.2" rx="2.6" fill="%s" stroke="#14100c" stroke-width="1"/>'%(L-6,col)
        body+='<rect x="%d" y="-2.8" width="4" height="5.6" rx="1.5" fill="#c9a24a"/>'%(L-10)
    grip='<g transform="translate(-6 0) rotate(180)">%s</g>'%blade(k).split('<path d="M3')[0] if k!="saber" else ''
    return svg(128,128,'<g transform="translate(52 82) rotate(-145)">%s%s</g>'%(body,grip))

# ---------------------------------------------------------------- held frames (128x128, rotation centre = body centre 64,64)
SWING_ANGLES=list(range(-120,121,15))      # 17 frames: s1 = -120 (left side) ... s17 = +120 (right side)
def held(k,th,reach=14,glow=False,empty=False):
    sx,sy=64,75                            # sword-arm shoulder (right side of a right-facing body)
    hx,hy=P(64,64,th,reach)
    b='<path d="M%.1f %.1f L%.1f %.1f" stroke="#3a2a1e" stroke-width="4.2" stroke-linecap="round"/>'%(sx,sy,hx,hy)
    if not empty: b+='<g transform="translate(%.1f %.1f) rotate(%.1f)">%s</g>'%(hx,hy,th,blade(k,glow))
    b+='<circle cx="%.1f" cy="%.1f" r="4.1" fill="#4a3424" stroke="#1e140c" stroke-width="1"/><circle cx="%.1f" cy="%.1f" r="1.4" fill="#7a5a3e"/>'%(hx,hy,hx-1,hy-1)
    return svg(128,128,b)
def held_frames(k):
    """name -> svg for one sword: idle, walk 1-4, run, swing s1-s17, thrust t1-t4, heavy wind-up (+glow), empty hand"""
    out={"i":held(k,52,12)}
    for f in range(4): out["w%d"%(f+1)]=held(k,52+9*math.sin(f*math.pi/2),12+math.cos(f*math.pi/2))
    out["r"]=held(k,128,11)
    for i,a in enumerate(SWING_ANGLES): out["s%d"%(i+1)]=held(k,a,15)
    for i,r in enumerate((8,17,26,21)): out["t%d"%(i+1)]=held(k,0,r)
    out["hw"]=held(k,150,13); out["hg"]=held(k,150,13,glow=True); out["e"]=held(k,52,12,empty=True)
    return out

# ---------------------------------------------------------------- trails (Fx, centred on the player, 5 frames each)
def _crescent(cx,cy,R,a_lead,a_tail,w,col,op,rim=None):
    n=14; outer=[]; inner=[]
    for i in range(n+1):
        t=i/n; a=a_lead+(a_tail-a_lead)*t; ww=w*(1-t)**1.2+0.6
        outer.append(P(cx,cy,a,R+ww/2)); inner.append(P(cx,cy,a,R-ww/2))
    s='<polygon points="%s" fill="%s" opacity="%.2f"/>'%(pts(outer+inner[::-1]),col,op)
    if rim: s+='<polyline points="%s" fill="none" stroke="%s" stroke-width="1.4" opacity="%.2f"/>'%(pts(outer[:9]),rim,min(1,op+0.15))
    return s
TR_R={"rusty":34,"sailor":40,"saber":46,"shusui":54}
def trail(k,kind,f):
    """kind A (right->left), B (left->right), W wide, H heavy cleave, T thrust. f 1..5"""
    main,light,dark=SW_COL[k]; R=TR_R[k]; S=200
    if kind=="T":
        ln=[0.45,0.9,1.0,1.0,1.0][f-1]; op=[0.9,0.9,0.75,0.45,0.2][f-1]; L=R+18
        b='<polygon points="%s" fill="%s" opacity="%.2f"/>'%(pts([(110,96),(100+L*ln,100),(110,104)]),main if k!="shusui" else "#3a2450",op)
        b+='<path d="M112 100 L%.1f 100" stroke="%s" stroke-width="1.6" opacity="%.2f"/>'%(100+L*ln,light,op)
        return svg(S,S,b)
    span={"A":(100,-100),"B":(-100,100),"W":(130,-130),"H":(155,-115)}[kind]
    p=min(1,f/3.4); lead=span[0]+(span[1]-span[0])*p; tail=span[0]+(span[1]-span[0])*max(0,p-0.6)
    if f>=4: tail=span[0]+(span[1]-span[0])*min(1,(f-3)*0.45)
    w={"A":9,"B":9,"W":12,"H":17}[kind]; op=[0.85,0.9,0.85,0.55,0.25][f-1]
    Rk=R+(8 if kind=="W" else 14 if kind=="H" else 0)
    fill=main if k!="shusui" else "#2b1838"
    b=_crescent(100,100,Rk,lead,tail,w,fill,op,rim=light)
    if kind=="H" and k=="shusui": b+=_crescent(100,100,Rk+7,lead,tail,4,"#7fe0d8",op*0.7)
    return svg(S,S,b)
def impact(k,f):
    """per-sword hit effect, 64x64, 5 frames"""
    main,light,dark=SW_COL[k]; rnd=random.Random(7); t=f/5; b=''
    if k=="rusty":      # dull sparks + rust flakes
        for i in range(7):
            a=rnd.uniform(0,360); r=6+22*t; l=5*(1-t)+1
            x,y=P(32,32,a,r); x2,y2=P(32,32,a,r+l)
            b+='<path d="M%.1f %.1f L%.1f %.1f" stroke="%s" stroke-width="2.2" stroke-linecap="round" opacity="%.2f"/>'%(x,y,x2,y2,"#ffc46b" if i%2 else "#9a4a1e",1-t*0.8)
        b+='<circle cx="32" cy="32" r="%.1f" fill="#ffd39a" opacity="%.2f"/>'%(7*(1-t)+1,0.8*(1-t))
    elif k=="sailor":   # water splash
        b+='<circle cx="32" cy="32" r="%.1f" fill="none" stroke="#9fd8ff" stroke-width="%.1f" opacity="%.2f"/>'%(6+20*t,3*(1-t)+0.6,1-t)
        for i in range(6):
            a=i*60+15; x,y=P(32,32,a,8+18*t)
            b+='<ellipse cx="%.1f" cy="%.1f" rx="2.6" ry="1.8" fill="#4fb0ff" opacity="%.2f" transform="rotate(%d %.1f %.1f)"/>'%(x,y,1-t*0.8,a,x,y)
    elif k=="saber":    # sharp star glint
        s=12*(1-abs(t-0.4))+4
        b+='<path d="M32 %.1f L34 30 L%.1f 32 L34 34 L32 %.1f L30 34 L%.1f 32 L30 30 Z" fill="#ffffff" opacity="%.2f"/>'%(32-s,32+s,32+s,32-s,1-t*0.7)
        b+='<circle cx="32" cy="32" r="%.1f" fill="none" stroke="#c9d8ff" stroke-width="1.4" opacity="%.2f"/>'%(4+16*t,1-t)
    else:               # shusui: dark cross-cut with a pale-teal rim, ink motes
        L=26*min(1,t*2)
        for a in (35,-35):
            x1,y1=P(32,32,a+180,L/2); x2,y2=P(32,32,a,L/2)
            b+='<path d="M%.1f %.1f L%.1f %.1f" stroke="#7fe0d8" stroke-width="%.1f" stroke-linecap="round" opacity="%.2f"/>'%(x1,y1,x2,y2,5*(1-t)+1.5,1-t*0.6)
            b+='<path d="M%.1f %.1f L%.1f %.1f" stroke="#1b1724" stroke-width="%.1f" stroke-linecap="round" opacity="%.2f"/>'%(x1,y1,x2,y2,3*(1-t)+1,1-t*0.5)
        for i in range(5):
            x,y=P(32,32,i*72+20,10+14*t); b+='<circle cx="%.1f" cy="%.1f" r="1.8" fill="#2b1838" opacity="%.2f"/>'%(x,y,1-t)
    return svg(64,64,b)

# ---------------------------------------------------------------- ability effects
def toss(f):          # Rusty Cutlass "Cutlass Toss": the blade spinning flat (70x70)
    a=f*90; b='<circle cx="35" cy="35" r="27" fill="none" stroke="#c98a4a" stroke-width="3" opacity="0.35" stroke-dasharray="20 12"/>'
    return svg(70,70,b+'<g transform="translate(35 35) rotate(%d) translate(-11 0)">%s</g>'%(a,blade("rusty")))
def flurry(f):        # Rusty "Scrap Flurry" crossing slashes (90x90)
    b=''
    for i,(a,c) in enumerate(((20,"#ffd39a"),(-25,"#c98a4a"),(60,"#ffc46b"))):
        if i<f: b+='<path d="%s" stroke="%s" stroke-width="%d" fill="none" stroke-linecap="round" opacity="%.2f"/>'%(
            "M%.1f %.1f L%.1f %.1f"%(*P(45,45,a+180,34),*P(45,45,a,34)),c,4-(f-i-1),0.9-0.25*(f-i-1))
    return svg(90,90,b)
def wave(k,f):        # crescent wave projectile (sailor: water / shusui: dark). 100x140 facing right
    main,light,dark=SW_COL[k]; s=0.7+0.1*f; op=[0.9,0.95,0.9,0.7][f-1]
    fill="#3a8fe0" if k=="sailor" else "#2b1838"; rim="#d8f0ff" if k=="sailor" else "#7fe0d8"
    b=_crescent(20,70,52*s,-62,62,22*s,fill,op,rim=rim)+_crescent(20,70,52*s,62,-62,22*s,fill,op*0.6)
    if k=="sailor": b+=''.join('<circle cx="%.1f" cy="%.1f" r="2.2" fill="#d8f0ff" opacity="%.2f"/>'%(*P(20,70,a,52*s+8),op) for a in (-40,-10,25,50))
    else: b+=_crescent(20,70,52*s-9,-50,50,4,"#7fe0d8",op*0.6)
    return svg(100,140,b)
def whirl(f):         # Sailor "Anchor Whirl": ring of blue sweeps (160x160)
    b=''.join(_crescent(80,80,52,a+f*25,a+f*25+80,10,"#4fb0ff",0.75,rim="#d8f0ff") for a in (0,120,240))
    return svg(160,160,b)
def lunge(f):         # Saber "Piercing Lunge" streak (180x30, centre at the left end)
    L=[60,140,175,175][f-1]; op=[0.9,0.9,0.6,0.3][f-1]
    b='<polygon points="%s" fill="#e8f0ff" opacity="%.2f"/>'%(pts([(0,9),(L,15),(0,21)]),op)
    b+='<path d="M0 15 L%d 15" stroke="#ffffff" stroke-width="2" opacity="%.2f"/>'%(L,op)
    return svg(180,30,b)
def point_flash(f):   # Saber "Hundred Points" single thrust flash (60x30, centre left)
    L=[24,52,58,58][f-1]; op=[0.95,0.9,0.55,0.2][f-1]
    return svg(60,30,'<polygon points="%s" fill="#ffffff" opacity="%.2f"/><circle cx="%d" cy="15" r="3" fill="#c9d8ff" opacity="%.2f"/>'%(pts([(0,12),(L,15),(0,18)]),op,L,op))
def riposte(f):       # Saber "Riposte" guard glint (80x80)
    op=[0.5,0.9,0.7,0.4][f-1]; r=16+6*f
    return svg(80,80,'<circle cx="40" cy="40" r="%d" fill="none" stroke="#c9d8ff" stroke-width="3" stroke-dasharray="6 5" opacity="%.2f"/><path d="M40 %d L42 38 L%d 40 L42 42 L40 %d L38 42 L%d 40 L38 38 Z" fill="#fff" opacity="%.2f"/>'%(r,op,40-r*0.6,40+r*0.6,40+r*0.6,40-r*0.6,op))
def charge(f):        # Shusui wind-up: dark motes drawn in (100x100)
    b=''
    for i in range(8):
        a=i*45+f*12; r=40-f*7
        b+='<circle cx="%.1f" cy="%.1f" r="2.4" fill="%s" opacity="%.2f"/>'%(*P(50,50,a,r),"#7fe0d8" if i%2 else "#2b1838",0.5+0.12*f)
    b+='<circle cx="50" cy="50" r="%d" fill="none" stroke="#2b1838" stroke-width="2" opacity="%.2f"/>'%(44-f*6,0.3+0.1*f)
    return svg(100,100,b)
def black_flash(f):   # Shusui "Black Flash": dark dash streak (200x40, centre at the left end)
    L=[80,170,200,200][f-1]; op=[0.9,0.9,0.6,0.3][f-1]
    b='<polygon points="%s" fill="#1b1724" opacity="%.2f"/>'%(pts([(0,12),(L,20),(0,28)]),op)
    b+='<path d="M0 17 L%d 20" stroke="#7fe0d8" stroke-width="1.6" opacity="%.2f"/>'%(L,op)
    return svg(200,40,b)
def cut_mark(f):      # Shusui delayed cut on an enemy: thin line appears (1-3), then bursts (4-6). 80x80
    b=''
    if f<=3:
        L=[20,46,52][f-1]
        b+='<path d="M%.1f %.1f L%.1f %.1f" stroke="#7fe0d8" stroke-width="2" stroke-linecap="round"/>'%(*P(40,40,215,L/2),*P(40,40,35,L/2))
    else:
        t=(f-3)/3
        for a in (35,-35,80):
            b+='<path d="M%.1f %.1f L%.1f %.1f" stroke="#1b1724" stroke-width="%.1f" stroke-linecap="round" opacity="%.2f"/>'%(*P(40,40,a+180,30),*P(40,40,a,30),7*(1-t)+2,1-t*0.7)
        b+='<circle cx="40" cy="40" r="%.1f" fill="none" stroke="#7fe0d8" stroke-width="2.5" opacity="%.2f"/>'%(10+26*t,1-t)
    return svg(80,80,b)
def ripple(f):        # Shusui "Ripple Ring": dark water ring growing out (280x280), 8 frames
    t=f/8; r=24+108*t; b=''
    b+='<circle cx="140" cy="140" r="%.1f" fill="none" stroke="#2b1838" stroke-width="%.1f" opacity="%.2f"/>'%(r,14*(1-t)+3,0.85-0.5*t)
    b+='<circle cx="140" cy="140" r="%.1f" fill="none" stroke="#7fe0d8" stroke-width="2" opacity="%.2f"/>'%(r+6,0.9-0.6*t)
    b+='<circle cx="140" cy="140" r="%.1f" fill="none" stroke="#7fe0d8" stroke-width="1.2" opacity="%.2f" stroke-dasharray="8 10"/>'%(r*0.7,0.6-0.4*t)
    return svg(280,280,b)
def moon(f):          # Shusui "Moonfall" landing: crescent-moon slash + shockwave (260x260), 8 frames
    t=f/8; b=''
    b+='<circle cx="130" cy="130" r="%.1f" fill="none" stroke="#2b1838" stroke-width="%.1f" opacity="%.2f"/>'%(20+90*t,10*(1-t)+2,0.9-0.6*t)
    if f<=6:
        s=min(1,f/2.5); op=1 if f<5 else 0.5
        b+=_crescent(160,130,70*s,-70,70,26*s,"#1b1724",op,rim="#7fe0d8")+_crescent(160,130,70*s,70,-70,26*s,"#1b1724",op*0.8)
    for i in range(8):
        x,y=P(130,130,i*45,30+80*t); b+='<circle cx="%.1f" cy="%.1f" r="3" fill="#7fe0d8" opacity="%.2f"/>'%(x,y,1-t)
    return svg(260,260,b)
def small_crescent(f):  # Moonfall shards (50x60 facing right)
    return svg(50,60,_crescent(8,30,22,-60,60,10,"#2b1838",0.9-0.2*(f-1),rim="#7fe0d8")+_crescent(8,30,22,60,-60,10,"#2b1838",0.6))
def leap_shadow():
    return svg(60,30,'<ellipse cx="30" cy="15" rx="22" ry="9" fill="#000" opacity="0.35"/>')
def gift(f):          # Shusui reward burst (220x220), 6 frames
    t=f/6; b=''
    b+='<circle cx="110" cy="110" r="%.1f" fill="none" stroke="#7fe0d8" stroke-width="%.1f" opacity="%.2f"/>'%(20+85*t,6*(1-t)+1,1-t*0.8)
    b+='<circle cx="110" cy="110" r="%.1f" fill="none" stroke="#2b1838" stroke-width="3" opacity="%.2f"/>'%(12+60*t,1-t)
    for i in range(10):
        x,y=P(110,110,i*36+f*7,30+70*t)
        b+='<path d="M%.1f %.1f l2 -5 l2 5 l5 2 l-5 2 l-2 5 l-2 -5 l-5 -2 Z" fill="%s" opacity="%.2f"/>'%(x-2,y,"#ffe9a8" if i%2 else "#7fe0d8",1-t*0.7)
    return svg(220,220,b)

# ---------------------------------------------------------------- HUD move slots (50x50) + shop icons
MOVE_NAMES={"rusty":["Scrap Flurry","Cutlass Toss"],"sailor":["Tide Cleave","Anchor Whirl"],
            "saber":["Piercing Lunge","Hundred Points"],"shusui":["Black Flash","Ripple Ring","Moonfall"]}
def _move_icon(k,m):
    main,light,dark=SW_COL[k]; c=light if k=="shusui" else main
    if k=="rusty": g=['<path d="M12 36 L38 14 M14 18 L36 38 M25 12 L25 40" stroke="%s" stroke-width="3" stroke-linecap="round"/>'%c,
                      '<g transform="translate(25 27) rotate(35) translate(-12 0)">%s</g><circle cx="25" cy="27" r="14" fill="none" stroke="%s" stroke-dasharray="6 5" stroke-width="2"/>'%(blade("rusty"),c)]
    elif k=="sailor": g=[_crescent(14,27,17,-55,55,9,"#3a8fe0",1,rim="#d8f0ff"),
                      ''.join(_crescent(25,27,13,a,a+80,6,"#4fb0ff",0.9) for a in (0,120,240))]
    elif k=="saber": g=['<polygon points="8,24 42,27 8,30" fill="#e8f0ff"/><path d="M8 27 H42" stroke="#fff" stroke-width="1.2"/>',
                      ''.join('<polygon points="%d,%d %d,%d %d,%d" fill="#e8f0ff"/>'%(10,y-2,40,y,10,y+2) for y in (17,27,37))]
    else: g=['<polygon points="6,24 44,27 6,30" fill="#1b1724" stroke="#7fe0d8" stroke-width="1"/><path d="M30 18 L38 36" stroke="#7fe0d8" stroke-width="2"/>',
             '<circle cx="25" cy="27" r="14" fill="none" stroke="#2b1838" stroke-width="5"/><circle cx="25" cy="27" r="17" fill="none" stroke="#7fe0d8" stroke-width="1.6"/>',
             _crescent(18,27,16,-60,60,9,"#1b1724",1,rim="#7fe0d8")+'<circle cx="34" cy="14" r="4" fill="#ffe9a8"/>']
    return g[m-1]
def move_slot(k,m,ready):
    key="ZXCV"[m-1]; col=SW_COL[k][1] if k=="shusui" else SW_COL[k][0]
    b='<rect x="2" y="2" width="46" height="46" rx="8" fill="%s" stroke="%s" stroke-width="%s"/>'%("#1c1a16" if ready else "#14110c",col if ready else "#5a5040",2.6 if ready else 2)
    b+='<g opacity="%s">%s</g>'%("1" if ready else "0.45",_move_icon(k,m))
    b+='<rect x="2" y="2" width="15" height="15" rx="4" fill="#000" opacity="0.7"/>'+txt(9.5,14,key,11,"#ffffff",extra='font-weight="bold"')
    return svg(50,50,b)
def icon(k):      # 50x50 item tile art (shop rows, weapon slots)
    sc={"rusty":0.95,"sailor":0.85,"saber":0.68,"shusui":0.6}[k]
    return '<g transform="translate(%.1f 40) rotate(-45) scale(%.2f)">%s</g>'%(10+4*(1-sc),sc,blade(k))
for _k in SW_KEYS: ICONS[_k]=icon(_k)
def heavy_box(ready,label):
    b='<rect x="2" y="2" width="56" height="26" rx="7" fill="%s" stroke="%s" stroke-width="2"/>'%("#3a1a2a" if ready else "#2b2b33","#ff9ab8" if ready else "#6b6b70")
    return svg(60,30,b+txt(30,20,label,10.5,"#ffffff" if ready else "#9a9aa0",extra='font-weight="bold"'))

# ---------------------------------------------------------------- hidden quest: Kade, his house, the Captain's Seal
def kade():           # top-down old man: grey topknot, white beard, faded indigo robe, walking stick
    sh='<ellipse cx="31" cy="15" rx="4.5" ry="3" fill="#3a4466"/><ellipse cx="31" cy="49" rx="4.5" ry="3" fill="#3a4466"/>'
    head=('<circle cx="34" cy="32" r="10" fill="#d9a77a" stroke="#8a6a4a" stroke-width="1.3"/>'
          '<path d="M25 30 Q26 22 34 22 Q41 23 42 28 Q36 25 30 27 Q27 30 28 35 Q25 34 25 30 Z" fill="#c9c9c9" stroke="#8a8a8a"/>'
          '<circle cx="27" cy="32" r="4" fill="#d6d6d6" stroke="#8a8a8a"/>'
          '<path d="M38 27 Q47 32 38 38 Q42 32 38 27 Z" fill="#f2f2f2" stroke="#b0b0b0"/>')
    item='<path d="M40 50 L58 58" stroke="#6b4a2a" stroke-width="2.6" stroke-linecap="round"/>'
    return person("#3a4466","#1e2440","#d9a77a",head,item=item,shoulders=sh)
def bust_kade():
    hair='<path d="M31 36 Q30 20 50 19 Q70 20 69 36 Q62 27 50 27 Q38 27 31 36 Z" fill="#d0d0d0" stroke="#9a9a9a"/><circle cx="50" cy="16" r="6" fill="#d6d6d6" stroke="#9a9a9a"/>'
    beard='<path d="M33 52 Q36 80 50 84 Q64 80 67 52 Q60 62 50 62 Q40 62 33 52 Z" fill="#eeeeee" stroke="#b5b5b5"/>'
    brows='<path d="M38 39 L47 41 M53 41 L62 39" stroke="#9a9a9a" stroke-width="2.4" stroke-linecap="round"/>'
    scar='<path d="M60 30 L64 48" stroke="#a8644a" stroke-width="1.6" opacity="0.8"/>'
    robe='<path d="M38 72 L50 92 L62 72" fill="none" stroke="#1e2440" stroke-width="3"/>'
    return _bust("#d9a77a","#3a4466",hair_front=hair+beard+brows+scar,accent=robe,mouth="flat")
ROOM_W,ROOM_H=300,200
def room():
    """Kade's house interior, drawn at the room centre; a dark surround covers the rest of the view (900x700)."""
    W,H=900,700; x0,y0=(W-ROOM_W)/2,(H-ROOM_H)/2
    b='<rect x="0" y="0" width="%d" height="%d" fill="#0c0a08"/>'%(W,H)
    b+='<rect x="%.0f" y="%.0f" width="%d" height="%d" fill="#4a3424" stroke="#2a1a0e" stroke-width="14"/>'%(x0-14,y0-34,ROOM_W+28,ROOM_H+48)
    b+='<rect x="%.0f" y="%.0f" width="%d" height="26" fill="#7a5a3a"/>'%(x0,y0-26,ROOM_W)     # back wall
    for i in range(0,ROOM_W,25): b+='<line x1="%.0f" y1="%.0f" x2="%.0f" y2="%.0f" stroke="#5a3e24" stroke-width="1.2"/>'%(x0+i,y0-26,x0+i,y0)
    b+='<rect x="%.0f" y="%.0f" width="%d" height="%d" fill="#a8855a"/>'%(x0,y0,ROOM_W,ROOM_H)                 # plank floor
    for j in range(0,ROOM_H,18): b+='<line x1="%.0f" y1="%.0f" x2="%.0f" y2="%.0f" stroke="#8a6a44" stroke-width="1.4"/>'%(x0,y0+j,x0+ROOM_W,y0+j)
    rr=random.Random(3)
    for j in range(0,ROOM_H,18):
        for i in range(2): x=x0+rr.uniform(10,ROOM_W-10); b+='<line x1="%.0f" y1="%.0f" x2="%.0f" y2="%.0f" stroke="#8a6a44" stroke-width="1.2"/>'%(x,y0+j,x,y0+j+18)
    b+='<rect x="%.0f" y="%.0f" width="120" height="60" rx="6" fill="#7a3a2a" stroke="#4a2014" stroke-width="2"/><rect x="%.0f" y="%.0f" width="108" height="48" rx="4" fill="none" stroke="#d9a24a" stroke-width="1.5" stroke-dasharray="5 4"/>'%(x0+90,y0+70,x0+96,y0+76)
    # table with tea, a bed, a weapon rack with one EMPTY hook (where his old crew's sword hung) and a sea chest
    b+='<rect x="%.0f" y="%.0f" width="56" height="38" rx="4" fill="#6b4a2a" stroke="#3a2414" stroke-width="2"/><circle cx="%.0f" cy="%.0f" r="5" fill="#e8e2d0" stroke="#8a8270"/>'%(x0+200,y0+40,x0+215,y0+56)
    b+='<rect x="%.0f" y="%.0f" width="60" height="44" rx="4" fill="#d6cdb8" stroke="#6b5a3a" stroke-width="2"/><rect x="%.0f" y="%.0f" width="18" height="40" rx="3" fill="#f2ede2"/>'%(x0+12,y0+12,x0+14,y0+14)
    b+='<rect x="%.0f" y="%.0f" width="70" height="8" rx="2" fill="#5a3e24"/>'%(x0+110,y0-22)
    b+='<path d="M%.0f %.0f l0 8 M%.0f %.0f l0 8" stroke="#2a1a0e" stroke-width="2"/>'%(x0+130,y0-14,x0+160,y0-14)
    b+='<path d="M%.0f %.0f L%.0f %.0f" stroke="#1b1724" stroke-width="3.5"/>'%(x0+126,y0-10,x0+190,y0-6)   # Shusui on the rack
    b+='<rect x="%.0f" y="%.0f" width="40" height="26" rx="3" fill="#5a3a22" stroke="#2a1a0e" stroke-width="2"/><rect x="%.0f" y="%.0f" width="40" height="5" fill="#c9a24a"/>'%(x0+250,y0+150,x0+250,y0+158)
    b+='<rect x="%.0f" y="%.0f" width="34" height="10" fill="#2a1a0e"/>'%(x0+ROOM_W/2-17,y0+ROOM_H-4)   # doorway (south)
    return svg(W,H,b)
def door_glint(hover):  # a slightly ajar front door laid over the baked one (outside)
    b='<rect x="2" y="2" width="22" height="34" rx="3" fill="#6b3e1e" stroke="%s" stroke-width="%s"/>'%("#ffd34d" if hover else "#3a1e0a","2.4" if hover else "1.8")
    b+='<path d="M20 4 L24 6 L24 34 L20 36 Z" fill="#1a0e06"/><circle cx="17" cy="20" r="1.8" fill="#e8c35a"/>'
    return svg(26,38,b)
def exit_mat():
    return svg(46,18,'<rect x="1" y="1" width="44" height="16" rx="3" fill="#6b3a2a" stroke="#3a1a0e" stroke-width="1.5"/><path d="M8 9 H38" stroke="#d9a24a" stroke-width="1.4" stroke-dasharray="4 3"/>')
def seal(f):          # the Captain's Seal half-buried in the sand, glinting (40x30)
    b='<ellipse cx="20" cy="20" rx="13" ry="5" fill="#c9b080" opacity="0.8"/>'
    b+='<circle cx="20" cy="15" r="7" fill="#c9a24a" stroke="#6b4a10" stroke-width="1.4"/><path d="M16 15 L20 11 L24 15 L20 19 Z" fill="#7a5a14"/>'
    if f==2: b+='<path d="M28 6 l1.5 -4 l1.5 4 l4 1.5 l-4 1.5 l-1.5 4 l-1.5 -4 l-4 -1.5 Z" fill="#fff8d0"/>'
    return svg(40,30,b)
def seal_icon(x,y,s=1):
    return '<g transform="translate(%.1f %.1f) scale(%.2f)"><circle cx="0" cy="0" r="9" fill="#c9a24a" stroke="#6b4a10" stroke-width="1.6"/><path d="M-5 0 L0 -5 L5 0 L0 5 Z" fill="#7a5a14"/><circle cx="0" cy="0" r="12" fill="none" stroke="#ffe9a8" stroke-width="1" opacity="0.7"/></g>'%(x,y,s)

SQ_TITLE="The Weight of the Past"
SQ_STEPS=[("Old Kade · Village","Find the Captain's Seal near the old wreck on the west beach","The tide carries things south-east of the wreck"),
          ("Old Kade · Village","Bring the Captain's Seal back to Kade","His house by the fields, south-west of the plaza")]
def note_side(kind):
    """side-quest cards (260x72; right edge = rotation x). kind: new / obj / done"""
    acc="#7fe0d8"; b=_card(260,72,acc)
    if kind=="new":
        b+=txt(18,18,"NEW SIDE QUEST",11,acc,anchor="start",extra='font-weight="bold" letter-spacing="1.5"')
        b+=txt(18,38,SQ_TITLE,16,"#ffffff",anchor="start",font="Marker")+txt(18,56,"Find the Captain's Seal near the old wreck",11,"#d9d2c0",anchor="start")
    elif kind=="obj":
        b+=seal_icon(232,36)
        b+=txt(18,18,"OBJECTIVE COMPLETE",11,acc,anchor="start",extra='font-weight="bold" letter-spacing="1.5"')
        b+=txt(18,38,"Captain's Seal found",16,"#ffffff",anchor="start",font="Marker")+txt(18,56,"Return it to Kade",11,"#d9d2c0",anchor="start")
    else:
        b+=txt(18,18,"SIDE QUEST COMPLETE",11,GOLD,anchor="start",extra='font-weight="bold" letter-spacing="1.5"')
        b+=txt(18,38,SQ_TITLE,15,"#ffffff",anchor="start",font="Marker")+_chips(18,50,["Shusui","+300 XP"])
    return svg(260,72,b)
def jcard_side(state):
    """journal card for the side quest (520x118 like the main quest cards): state 1 seal / 2 return / 3 done (520x64)"""
    if state==3:
        b='<rect x="2" y="2" width="516" height="60" rx="10" fill="#f6eedb" stroke="#8a7a52" stroke-width="2"/>'
        b+=txt(20,28,SQ_TITLE,16,"#2b2210",anchor="start",font="Marker")+txt(20,48,"Old Kade · Village   ·   Reward: Shusui",11,"#5a4a2a",anchor="start")
        b+='<rect x="410" y="18" width="96" height="26" rx="6" fill="#58c04a"/>'+txt(458,36,"COMPLETE",11,"#ffffff",extra='font-weight="bold"')
        return svg(520,64,b)
    giver,obj,hint=SQ_STEPS[state-1]
    b='<rect x="2" y="2" width="516" height="74" rx="10" fill="#f6eedb" stroke="#3fb8b0" stroke-width="2.5"/>'
    b+='<rect x="14" y="10" width="84" height="17" rx="5" fill="#3fb8b0"/>'+txt(56,22,"SIDE QUEST",9.5,"#ffffff",extra='font-weight="bold"')
    b+=txt(108,24,SQ_TITLE,16,"#2b2210",anchor="start",font="Marker")+txt(506,22,giver,10,"#5a4a2a",anchor="end")
    b+=txt(18,46,obj,11.5,"#2b2210",anchor="start",extra='font-weight="bold"')+txt(18,64,hint,10.5,"#5a4a2a",anchor="start",extra='font-style="italic"')
    b+=_chips(380,56,["Shusui","+300 XP"])
    if state==2: b+=seal_icon(492,26,0.9)
    return svg(520,78,b)
