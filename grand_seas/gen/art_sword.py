# ================= SUNKEN CROWN v0.12: sword overhaul art (original designs) =================
# Four blades with their own silhouettes, held-pose frames for every swing angle, per-sword trails + impacts,
# ability effects, and the hidden quest (Kade's house interior, the Captain's Seal, quest cards).
# Every directional costume faces RIGHT (Scratch direction 90); the game points it.
import math, random
from lib import svg, txt, shade, ck_cel, ck_ball, ck_limb, ck_fist
from art_fx import shape, line, grp, D, ribbon, arcpts, head, lens, wedge, burst, star4
from art_world import person, ICONS, hair_cap, beard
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

def _grip(x0,x1,w,col,wrap,n):
    """wrapped grip from x0 to x1 (x0 < x1), half-width w: base, diagonal wrap bands, outline"""
    g='<rect x="%g" y="%g" width="%g" height="%g" rx="%g" fill="%s"/>'%(x0,-w,x1-x0,2*w,w*0.7,col)
    st=(x1-x0)/n
    g+=''.join('<path d="M%.2f %g L%.2f %g" stroke="%s" stroke-width="%.2f" stroke-linecap="round"/>'%(x0+st*(i+0.25),-w+0.4,x0+st*(i+0.75),w-0.4,wrap,st*0.42) for i in range(n))
    return g+'<rect x="%g" y="%g" width="%g" height="%g" rx="%g" fill="none" stroke="%s" stroke-width="0.9"/>'%(x0,-w,x1-x0,2*w,w*0.7,shade(col,0.4))
def _steel(body,bevel,spine,fill,bev,line):
    """a blade: steel body, a brighter honed bevel along the cutting edge, a dark line down the spine, one outline"""
    return ('<path d="%s" fill="%s"/>'%(body,fill)+'<path d="%s" fill="%s"/>'%(bevel,bev)+
            '<path d="%s" stroke="%s" stroke-width="0.8" fill="none" stroke-linecap="round"/>'%(spine,shade(fill,0.62))+
            '<path d="%s" fill="none" stroke="%s" stroke-width="1" stroke-linejoin="round"/>'%(body,line))
def blade(k,glow=False,hilt_only=False):
    if k=="rusty":   # short scrappy cutlass: broad dull blade with a clipped tip, rust blooms and chips, plain shell guard
        b=ck_ball(-9.6,0,2.2,"#8a6a30",line="#33240f",sw=0.9,hl=False)
        b+=_grip(-8.4,-0.6,2.1,"#5a3a22","#3a2414",4)
        b+=ck_cel("M0.4 -5.2 Q4.6 -4.4 3.6 0 Q4.6 4.4 0.4 5.2 Q1.8 0 0.4 -5.2 Z","#a3813f",1.2,-2,k=0.8,line="#3a2a10",sw=0.9)
        if hilt_only: return b
        body="M3 -2.4 Q15 -3.2 26.4 -6.4 L31.4 -7.6 Q31 -4.2 28.2 -2.2 Q16 3.4 3 2.4 Z"
        b+=_steel(body,"M4 1.2 Q16 2 27.4 -2.8 L28.2 -2.2 Q16 3.4 3.6 2.4 Z","M5 -1.6 Q16 -2.2 26 -5.2","#a8a294","#d6d0c2","#33281e")
        b+=''.join('<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="%.1f" fill="#8f4318" opacity="0.85" transform="rotate(-8 %.1f %.1f)"/>'%(x,y,rx,ry,x,y) for x,y,rx,ry in ((8.4,-0.4,2.4,1.3),(15.6,-1.2,1.6,1),(22.6,-3.2,1.8,1.1)))
        b+=''.join('<path d="M%.1f %.1f l1.1 -1.5 l1.1 1.3 Z" fill="#33281e"/>'%(x,y) for x,y in ((11.6,2.6),(19.6,1.2)))
        return b
    if k=="sailor":  # navy cutlass: brass knuckle bow (D-guard), red grip bound in brass wire, bright curved blade, blued fuller
        b='<path d="M2.2 -4.8 Q-3.6 -10.4 -10.6 -4.4 L-10.6 -2.4" stroke="#5c4310" stroke-width="3.2" fill="none" stroke-linecap="round"/>'
        b+='<path d="M2.2 -4.8 Q-3.6 -10.4 -10.6 -4.4 L-10.6 -2.4" stroke="#e3b74a" stroke-width="1.6" fill="none" stroke-linecap="round"/>'
        b+=_grip(-9.4,-0.4,2.3,"#b8322a","#e0b84a",4)
        b+=ck_ball(-10.4,0,2.2,"#e3b74a",line="#5c4310",sw=0.9,hl=False)
        b+=ck_cel("M0.2 -5.8 Q4.2 -5 3.6 0 Q4.2 5 0.2 5.8 Q1.6 0 0.2 -5.8 Z","#e3b74a",1.2,-2.4,k=0.78,line="#5c4310",sw=0.9)
        if hilt_only: return b
        body="M3.4 -2.4 Q20 -3 33.6 -7.8 L37.4 -9.2 Q36.6 -5.6 34 -4 Q21 3.2 3.4 2.4 Z"
        b+=_steel(body,"M4.4 1.3 Q21 2 33.2 -4.6 L34 -4 Q21 3.2 3.8 2.4 Z","M5.6 -1.7 Q20 -2.3 33 -6.6","#e9eef4","#ffffff","#25303c")
        b+='<path d="M6.4 -0.4 Q19 -1.1 30.6 -5" stroke="#5f8fc4" stroke-width="1.1" fill="none" stroke-linecap="round"/>'
        return b
    if k=="saber":   # duelist's saber: ivory grip with silver wire, bell guard with a blue enamel ring, long straight point
        b=ck_ball(-10.2,0,2,"#c9d2de",line="#3e4758",sw=0.9,hl=False)
        b+=_grip(-9.2,-0.4,2,"#ece5d2","#a8b2c2",4)
        b+=ck_cel("M0 -6.6 Q5.4 -6 5.4 0 Q5.4 6 0 6.6 Q2.2 0 0 -6.6 Z","#cdd5e0",1.6,-2.6,k=0.8,line="#3e4758",sw=0.9)
        b+='<path d="M1 -5.6 Q4 -4.8 4.2 0 Q4 4.8 1 5.6" stroke="#3f63c8" stroke-width="1.2" fill="none"/>'
        if hilt_only: return b
        body="M5.2 -1.7 L45 -0.6 L50.2 0 L45 0.7 L5.2 1.7 Z"
        b+=_steel(body,"M5.6 0.2 L45 0.1 L50.2 0 L45 0.7 L5.6 1.6 Z","M7 -0.9 L43 -0.3","#e6ecf4","#ffffff","#3e4758")
        b+='<path d="M28 -0.9 L37 -0.6" stroke="#ffffff" stroke-width="0.8" stroke-linecap="round"/>'
        return b
    # shusui ("Autumn Water"): long dark katana, hexagonal iron guard with a pale-teal wave inlay, navy wrap over pale
    # ray skin, a teal ripple temper line along the edge. Original to Grand Seas.
    b=''
    if glow and not hilt_only: b+='<path d="M3 -3.8 Q28 -5 53.6 -9.8 L52.4 -5.2 Q28 4.4 3 3.8 Z" fill="none" stroke="#7fe0d8" stroke-width="4.4" opacity="0.4" stroke-linejoin="round"/>'
    b+='<rect x="-15" y="-2.5" width="2.6" height="5" rx="1" fill="#c9d2de" stroke="#2e3442" stroke-width="0.8"/>'
    b+='<rect x="-12.6" y="-2.5" width="12" height="5" rx="1.2" fill="#e8e2cf"/>'
    b+=''.join('<path d="M%.1f -2.5 L%.1f 0 L%.1f 2.5 L%.1f 0 Z" fill="#1c2440"/>'%(x,x+1.7,x,x-1.7) for x in (-11,-7.6,-4.2,-0.9))
    b+='<rect x="-12.6" y="-2.5" width="12" height="5" rx="1.2" fill="none" stroke="#0a0e1c" stroke-width="0.8"/>'
    hexs=[P(0.8,0,a,5.8) for a in range(30,390,60)]
    b+='<polygon points="%s" fill="#2a2a33" stroke="#0a0a10" stroke-width="0.9" stroke-linejoin="round"/>'%pts(hexs)
    b+='<path d="M-1.2 -3.2 Q1.4 -1.6 -0.6 0 Q-2.4 1.6 0.2 3.2" stroke="#7fe0d8" stroke-width="0.9" fill="none"/>'
    b+='<rect x="1.9" y="-2.5" width="2.1" height="5" rx="0.6" fill="#d9b04a" stroke="#6b4a10" stroke-width="0.6"/>'
    if hilt_only: return b
    body="M4 -2.6 Q28 -3.8 53.2 -9.2 L51.4 -5.2 Q28 3.6 4 2.6 Z"
    b+='<path d="%s" fill="#1d1928"/>'%body
    b+='<path d="M4.4 1.2 Q28 1.6 51.8 -6.1 L51.4 -5.2 Q28 3.6 4.4 2.6 Z" fill="#3b3550"/>'
    q=lambda a,c,d,t: (1-t)**2*a+2*(1-t)*t*c+t*t*d          # temper line: 35% of the way from the edge to the spine, wavy
    hp=[]
    for i in range(23):
        t=0.03+0.88*i/22; ex,ey=q(4,28,51.4,t),q(2.6,3.6,-5.2,t); sx_,sy_=q(4,28,53.2,t),q(-2.6,-3.8,-9.2,t)
        hp.append((ex+0.35*(sx_-ex),ey+0.35*(sy_-ey)+(0.55 if i%2 else -0.55)))
    mid=lambda a,c: ((a[0]+c[0])/2,(a[1]+c[1])/2)
    hd="M%.2f %.2f"%hp[0]+"".join(" Q%.2f %.2f %.2f %.2f"%(*hp[i],*mid(hp[i],hp[i+1])) for i in range(1,len(hp)-1))
    b+='<path d="%s" stroke="#7fe0d8" stroke-width="0.9" fill="none" stroke-linejoin="round" opacity="0.95"/>'%hd
    b+='<path d="M5.4 -1.9 Q28 -3 50 -7.8" stroke="#4d4660" stroke-width="0.8" fill="none"/>'
    b+='<path d="%s" fill="none" stroke="#06050a" stroke-width="1" stroke-linejoin="round"/>'%body
    return b

def sheath(k):
    """sword sheathed on the back (128x128, body centre 64,64; back = left side when facing right)"""
    L=SW_LEN[k]+4
    if k=="shusui":
        body=ck_cel("M-4 -3.1 L%g -3.1 Q%g 0 %g 3.1 L-4 3.1 Z"%(L-2,L+1.4,L-2),"#1a2036",0,-2,k=0.8,line="#05060c",sw=1)
        body+=''.join('<rect x="%.1f" y="-3.2" width="2.2" height="6.4" rx="0.6" fill="#c9d2de" stroke="#2e3442" stroke-width="0.6"/>'%x for x in (8,22,36))
        body+='<path d="M8 3.4 q4 5.4 9 1.8" stroke="#3fb8b0" stroke-width="1.4" fill="none" stroke-linecap="round"/>'
    else:
        col={"rusty":"#6b4024","sailor":"#2c3e5c","saber":"#3a3a44"}[k]
        body=ck_cel("M-4 -2.7 L%g -2.7 Q%g 0 %g 2.7 L-4 2.7 Z"%(L-8,L-5,L-8),col,0,-1.6,k=0.8,line=shade(col,0.35),sw=1)
        body+=ck_cel("M%g -2.9 L%g -2.9 Q%g 0 %g 2.9 L%g 2.9 Z"%(L-12,L-8,L-4.6,L-8,L-12),"#c9a24a",L-10,-1.6,k=0.8,line="#5c4310",sw=0.8)
        body+='<rect x="-4.4" y="-3" width="3.6" height="6" rx="1" fill="#c9a24a" stroke="#5c4310" stroke-width="0.8"/>'
    grip='<g transform="translate(-6 0) rotate(180)">%s</g>'%blade(k,hilt_only=True)
    return svg(128,128,'<g transform="translate(52 82) rotate(-145)">%s%s</g>'%(body,grip))

# ---------------------------------------------------------------- held frames (160x160, rotation centre = body centre 80,80:
# big enough that the longest blade at full thrust reach stays on the canvas)
HC=80
SWING_ANGLES=list(range(-120,121,15))      # 17 frames: s1 = -120 (left side) ... s17 = +120 (right side)
GLOVE="#7a5434"; BRACER="#5a3b25"
def held(k,th,reach=14,glow=False,empty=False):
    """sword arm: leather bracer from the right shoulder, the blade, and a gloved fist wrapped round the grip"""
    sx,sy=HC-1,HC+12                       # sword-arm shoulder (right side of a right-facing body)
    hx,hy=P(HC,HC,th,reach)
    b=ck_limb(sx,sy,hx,hy,5.2,BRACER,"#22160c")
    b+='<g transform="translate(%.2f %.2f) rotate(%.1f)">'%(hx,hy,th)
    if not empty: b+=blade(k,glow)
    b+=ck_fist(-4,0,GLOVE,a=90,side=-1,line="#22160c",wrist=False)+'</g>'
    return svg(2*HC,2*HC,b)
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
def _brush(cx,cy,R,a_lead,a_tail,w,col,light,ink,op,hair=True):
    """an inked brush crescent: blunt at the leading edge, tapering to a point at the tail, a light edge along the outside"""
    if abs(a_lead-a_tail)<2: return ""
    b=shape(D(ribbon(arcpts(cx,cy,R,a_lead,a_tail,16),lambda t:w*head(t))),col,ink,1.5)
    b+=shape(D(ribbon(arcpts(cx,cy,R+w*0.2,a_lead,a_lead+(a_tail-a_lead)*0.6,9),lambda t:w*0.32*head(t))),light)
    if hair:   # two thin speed hairs riding the stroke
        for o,s0,s1 in ((-w*0.95,0.12,0.6),(w*0.85,0.2,0.75)):
            b+=line(arcpts(cx,cy,R+o,a_lead+(a_tail-a_lead)*s0,a_lead+(a_tail-a_lead)*s1,8),light,1.2,0.7)
    return grp(b,op)
TR_R={"rusty":34,"sailor":40,"saber":46,"shusui":54}
def trail(k,kind,f):
    """kind A (right->left), B (left->right), W wide, H heavy cleave, T thrust. f 1..5"""
    main,light,dark=SW_COL[k]; R=TR_R[k]; S=200
    fill=main if k!="shusui" else "#2b1838"
    if kind=="T":
        ln=[0.45,0.9,1.0,1.0,1.0][f-1]; op=[0.95,0.95,0.75,0.45,0.2][f-1]; L=R+18; tip=(100+L*ln,100)
        b=shape(D(wedge((108,100),tip,11)),fill,dark,1.5)+line([(112,100),(tip[0]-6,100)],light,1.6)
        if f in (2,3): b+=shape(D(star4(tip[0],100,9 if f==2 else 6,0.24)),"#ffffff",dark,1)
        return svg(S,S,grp(b,op))
    span={"A":(100,-100),"B":(-100,100),"W":(130,-130),"H":(155,-115)}[kind]
    p=min(1,f/3.4); lead=span[0]+(span[1]-span[0])*p; tail=span[0]+(span[1]-span[0])*max(0,p-0.6)
    if f>=4: tail=span[0]+(span[1]-span[0])*min(1,(f-3)*0.45)
    w={"A":11,"B":11,"W":14,"H":20}[kind]; op=[0.9,0.95,0.9,0.6,0.28][f-1]
    Rk=R+(8 if kind=="W" else 14 if kind=="H" else 0)
    b=""
    if kind=="H" and k=="shusui": b+=_brush(100,100,Rk+8,lead,tail,6,"#7fe0d8","#e6fffb","#1f5f5a",op*0.8,False)
    b+=_brush(100,100,Rk,lead,tail,w,fill,light,dark,op)
    return svg(S,S,b)
def impact(k,f):
    """per-sword hit effect, 64x64, 5 frames: a bright pop, then the sword's own debris flies out and fades"""
    main,light,dark=SW_COL[k]; rnd=random.Random(7); t=f/5; c=32; b=''
    if k=="rusty":      # dull orange sparks + rust flakes
        if f==1: b+=shape(D(burst(c,c,13,5,7,0,3)),"#ffe2b0",dark,1.5)
        sp=" ".join(D(wedge(P(c,c,a,4+18*t),P(c,c,a,12+22*t-6*t*t),3.4*(1-t)+1)) for a in (rnd.uniform(0,360) for _ in range(7)))
        b+=shape(sp,"#ffc46b",dark,0.8,1-t*0.7)
        b+=shape(" ".join(D([P(x,y,a,2.2) for a in (20,110,200,290)]) for x,y in (P(c,c,rnd.uniform(0,360),8+20*t) for _ in range(4))),"#9a4a1e",op=1-t)
    elif k=="sailor":   # water splash: ring and flung droplets
        if f==1: b+=shape(D(burst(c,c,13,6,8,10,4)),"#ffffff",dark,1.5)
        b+=circ_ring(c,c,6+20*t,3.4*(1-t)+0.8,light,1-t)
        for i in range(6):
            a=i*60+15; x,y=P(c,c,a,8+18*t); r=3.2*(1-t*0.5)
            d="M%.1f %.1f Q%.1f %.1f %.1f %.1f A%.1f %.1f 0 1 1 %.1f %.1f Z"%(P(x,y,a,r*2.4)+P(x,y,a+40,r*1.1)+P(x,y,a+90,r)+(r,r)+P(x,y,a-90,r))
            b+=shape(d,main,dark,1,1-t*0.7)
    elif k=="saber":    # sharp star glint
        s=13*(1-abs(t-0.4))+4
        b+=shape(D(star4(c,c,s,0.2)),"#ffffff",dark,1.3,1-t*0.6)+shape(D(star4(c+9*t,c-9*t,s*0.45,0.2,45)),"#ffffff",dark,1,1-t)
        b+=circ_ring(c,c,4+16*t,1.6,"#c9d8ff",1-t)
    else:               # shusui: dark cross-cut rimmed in pale teal, ink droplets
        L=30*min(1,t*2)
        for a in (35,-35):
            pl=[P(c,c,a+180,L/2),P(c,c,a,L/2)]
            b+=shape(D(ribbon(pl,lambda u:(6*(1-t)+2.4)*lens(u)+0.3)),"#1b1724","#7fe0d8",1.4,1-t*0.5)
        for i in range(5):
            x,y=P(c,c,i*72+20,10+14*t); b+=shape(D(burst(x,y,2.6,1.4,4,i*20,i)),"#2b1838",op=1-t)
    return svg(64,64,b)
def circ_ring(cx,cy,r,w,col,op): return '<circle cx="%.1f" cy="%.1f" r="%.1f" fill="none" stroke="%s" stroke-width="%.1f" opacity="%.2f"/>'%(cx,cy,r,col,w,max(0,op))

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
    sc,m={"rusty":(1.1,9.7),"sailor":(0.98,12.3),"saber":(0.8,19),"shusui":(0.7,19.1)}[k]   # scale, middle of the sword along its length
    return '<g transform="translate(%.1f %.1f) rotate(-45) scale(%.2f)">%s</g>'%(25-sc*m*0.7071,26+sc*m*0.7071,sc,blade(k))
for _k in SW_KEYS: ICONS[_k]=icon(_k)
def heavy_box(ready,label):
    b='<rect x="2" y="2" width="56" height="26" rx="7" fill="%s" stroke="%s" stroke-width="2"/>'%("#3a1a2a" if ready else "#2b2b33","#ff9ab8" if ready else "#6b6b70")
    return svg(60,30,b+txt(30,20,label,10.5,"#ffffff" if ready else "#9a9aa0",extra='font-weight="bold"'))

# ---------------------------------------------------------------- hidden quest: Kade, his house, the Captain's Seal
def kade():           # top-down old man: grey hair ring and topknot, white beard, faded indigo robe with wide sleeves, walking stick
    item=ck_limb(42.4,48,59.6,58.4,2.6,"#6b4a2a","#2a1a0c")+'<circle cx="51" cy="53.2" r="1.4" fill="#4a3018"/>'
    sash='<path d="M24 21.6 Q32 26 39.6 27 M24 42.4 Q32 38 39.6 37" stroke="#5a6488" stroke-width="2.4" fill="none" stroke-linecap="round"/>'
    head=hair_cap("#cfcfcf",35.4)+ck_ball(30.6,32,3.6,"#d6d6d6",line="#7a7a7a")+'<path d="M33.4 30 V34" stroke="#3a4466" stroke-width="1.4"/>'+beard("#f2f2f2",True)
    return person("#3a4466","#161c34","#d9a77a",head,item=item,shoulders=sash,sleeve_w=9,brow="#a8a8a8")
def bust_kade():
    from art_npc import _beard
    hair=ck_cel("M31.4 36 Q31.6 22 50 21.4 Q68.4 22 68.6 36 Q64 28.6 58 29.6 Q50 26.4 42 29.6 Q36 28.6 31.4 36 Z","#cfcfcf",40,25,k=0.9,line="#7a7a7a",sw=1.3)
    hair+=ck_ball(50,16.4,5.6,"#d6d6d6",line="#7a7a7a",sw=1.3)+'<path d="M46 20.6 H54" stroke="#3a4466" stroke-width="2"/>'
    scar='<path d="M60.4 32 L64 47" stroke="#a8644a" stroke-width="1.6" opacity="0.85" stroke-linecap="round"/>'
    lines='<path d="M37 51 q1.6 1.6 3.6 1.6 M63 51 q-1.6 1.6 -3.6 1.6" stroke="#a87a56" stroke-width="1" fill="none"/>'
    robe='<path d="M38 71 L50 90 L62 71" fill="none" stroke="#1e2440" stroke-width="2.4"/>'+ck_cel("M37 71 L50 90 L31 92.6 Q28 78 37 71 Z M63 71 L50 90 L69 92.6 Q72 78 63 71 Z","#4a5478",36,76,k=0.9,line="#161c34",sw=1.2)
    return _bust("#d9a77a","#3a4466",hair_front=hair+_beard("#f0f0f0",long=True)+scar,accent=robe,mouth="flat",brow="#a8a8a8",brows="sad",cheek=lines)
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
