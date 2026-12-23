# Art for the MainMenu sprite (main menu + options). All original vector art.
import math, random
from lib import svg, txt, SCR_W, SCR_H

def _k(w,h,body,k,defs=""):
    """Scale a w x h drawing by k (vector, so it stays sharp); costumes keep their layout in unscaled units."""
    if k==1: return svg(w,h,body,defs)
    return svg(round(w*k,1),round(h*k,1),'<g transform="scale(%s)">%s</g>'%(k,body),defs)

def blob(cx,cy,r,seed,pts=70,rough=0.28):
    rnd=random.Random(seed); ph=[rnd.random()*6.28 for _ in range(6)]; amp=[rnd.uniform(.3,1) for _ in range(6)]
    out=[]
    for i in range(pts):
        a=2*math.pi*i/pts
        k=1+rough*sum(amp[j]*math.sin((j+2)*a+ph[j])/(j+1) for j in range(6))
        k*=1+rnd.uniform(-0.04,0.04)
        out.append("%.1f,%.1f"%(cx+r*k*math.cos(a),cy+r*0.8*k*math.sin(a)))
    return " ".join(out)

def map_bg():
    """Full-screen parchment sea chart (SCR_W x SCR_H). The left third sits under the logo and ribbons; the islands,
    labels and compass rose fill the open right side."""
    W,H=SCR_W,SCR_H; rnd=random.Random(7)
    sx,sy=W/640,H/480                       # the chart was drawn on a 640x480 sheet; spread it over the widescreen
    defs=('<radialGradient id="vig" cx="0.5" cy="0.5" r="0.75"><stop offset="0.6" stop-color="#000" stop-opacity="0"/>'
          '<stop offset="1" stop-color="#4a3a18" stop-opacity="0.35"/></radialGradient>')
    b='<rect width="%d" height="%d" fill="#c8cdae"/>'%(W,H)
    for x in range(0,W+1,40): b+='<line x1="%d" y1="0" x2="%d" y2="%d" stroke="#a9b190" stroke-width="0.6" opacity="0.6"/>'%(x,x,H)
    for y in range(0,H+1,40): b+='<line x1="0" y1="%d" x2="%d" y2="%d" stroke="#a9b190" stroke-width="0.6" opacity="0.6"/>'%(y,W,y)
    cx,cy=590*sx,300*sy
    for a in range(0,360,22):
        r=math.radians(a); b+='<line x1="%.0f" y1="%.0f" x2="%.0f" y2="%.0f" stroke="#a9b190" stroke-width="0.6" opacity="0.5"/>'%(cx,cy,cx+1400*math.cos(r),cy+1400*math.sin(r))
    lands=[(570,70,170,1),(70,440,170,2),(570,470,140,3),(410,190,50,4),(470,330,42,6),(30,200,70,7),(400,40,55,8)]
    for (x,y,r,s) in lands:
        x*=sx; y*=sy; r*=sy
        p=blob(x,y,r,s)
        b+='<polygon points="%s" fill="#b9a35d" transform="translate(1.5 2)"/>'%p
        b+='<polygon points="%s" fill="#ecd48c" stroke="#a88f45" stroke-width="1.4"/>'%p
        b+='<polygon points="%s" fill="#f3e3a6" opacity="0.7" transform="translate(%.1f %.1f) scale(0.62) translate(%.1f %.1f)"/>'%(blob(x,y,r,s+50),x,y,-x,-y)
        for k in range(int(r/12)):
            mx=x+rnd.uniform(-r*.5,r*.5); my=y+rnd.uniform(-r*.35,r*.35)
            b+='<path d="M%.0f %.0f l4 -6 l4 6" fill="none" stroke="#b49a52" stroke-width="1" opacity="0.6"/>'%(mx,my)
    for i in range(34):
        x=rnd.uniform(360,580)*sx; y=rnd.uniform(110,420)*sy; r=rnd.uniform(3,8)
        b+='<polygon points="%s" fill="#ecd48c" stroke="#a88f45" stroke-width="1"/>'%blob(x,y,r,100+i,20,0.4)
    for (t,x,y,s) in (("East Shallows",470,262,20),("Crown Route",505,382,16)):
        b+=txt(round(x*sx),round(y*sy),t,s,"#8f977a",font="Serif",extra='font-style="italic" opacity="0.8"')
    b+='<g opacity="0.55"><circle cx="%.0f" cy="%.0f" r="40" fill="none" stroke="#a88f45" stroke-width="1.5"/>'%(cx,cy)
    b+='<circle cx="%.0f" cy="%.0f" r="32" fill="none" stroke="#a88f45" stroke-width="0.8"/>'%(cx,cy)
    b+='<polygon points="%.0f,%.0f %.0f,%.0f %.0f,%.0f %.0f,%.0f" fill="#c2a659"/>'%(cx,cy-47,cx+7,cy,cx,cy+47,cx-7,cy)
    b+='<polygon points="%.0f,%.0f %.0f,%.0f %.0f,%.0f %.0f,%.0f" fill="#c2a659"/>'%(cx-47,cy,cx,cy+7,cx+47,cy,cx,cy-7)
    b+=txt(round(cx),round(cy-52),"N",15,"#a88f45",font="Serif")+'</g>'
    for i in range(int(400*sx*sy)):
        b+='<circle cx="%.0f" cy="%.0f" r="%.1f" fill="#6b5a2a" opacity="0.06"/>'%(rnd.uniform(0,W),rnd.uniform(0,H),rnd.uniform(.5,2))
    b+='<rect width="%d" height="%d" fill="url(#vig)"/>'%(W,H)
    return svg(W,H,b,defs)

def banner(x0,y0):
    """Carved wooden banner running from (x0,y0) (screen px) off the right edge, behind the logo."""
    L=(SCR_W-x0)/math.cos(math.radians(6.6))+40
    b='<g transform="translate(%d %d) rotate(-6.6)">'%(x0,y0)
    b+='<rect x="0" y="-17" width="%d" height="34" fill="#3b2412"/>'%L
    b+='<rect x="0" y="-13" width="%d" height="24" fill="#6e4a26"/>'%L
    for x in range(4,int(L),20):
        b+='<path d="M%d 7 q2 -14 12 -12 q8 2 4 8 q-3 4 -7 1" fill="none" stroke="#d4ac6c" stroke-width="2" stroke-linecap="round"/>'%x
    b+='<rect x="0" y="19" width="%d" height="5" fill="#2a180a"/>'%L
    b+='<rect x="0" y="27" width="%d" height="3" fill="#2a180a" opacity="0.5"/></g>'%L
    return svg(SCR_W,SCR_H,b)

def _skull():
    b=''
    for flip in (1,-1):
        b+='<g transform="translate(70 84) scale(%.2f 1.45) rotate(42)">'%(flip*1.45)
        b+='<path d="M-6 -62 Q8 -20 4 40 L-4 40 Q-2 -20 -14 -60 Z" fill="url(#sw)" stroke="#5a2a0a" stroke-width="2.5" stroke-linejoin="round"/>'
        b+='<path d="M-14 40 L14 40" stroke="#5a2a0a" stroke-width="7" stroke-linecap="round"/><path d="M-14 40 L14 40" stroke="#e8a33a" stroke-width="3.5" stroke-linecap="round"/>'
        b+='<path d="M0 42 L0 60" stroke="#5a2a0a" stroke-width="7" stroke-linecap="round"/>'
        b+='<path d="M14 40 Q24 50 12 62" fill="none" stroke="#e8a33a" stroke-width="3" stroke-linecap="round"/></g>'
    b+='<path d="M42 70 Q42 30 70 28 Q98 30 98 70 Q98 88 86 92 L86 104 L54 104 L54 92 Q42 88 42 70 Z" fill="#f3dca0" stroke="#5a2a0a" stroke-width="3" stroke-linejoin="round"/>'
    b+='<ellipse cx="58" cy="68" rx="9" ry="10" fill="#4a2a10"/><ellipse cx="82" cy="68" rx="9" ry="10" fill="#4a2a10"/>'
    b+='<circle cx="60" cy="65" r="2.5" fill="#fff" opacity="0.7"/><circle cx="84" cy="65" r="2.5" fill="#fff" opacity="0.7"/>'
    b+='<path d="M70 78 L66 86 L74 86 Z" fill="#4a2a10"/>'
    for x in range(58,86,6): b+='<rect x="%d" y="94" width="5" height="9" rx="1.5" fill="#fff8e0" stroke="#5a2a0a" stroke-width="1.2"/>'%x
    b+='<path d="M50 34 L52 14 L61 24 L70 8 L79 24 L88 14 L90 34 Z" fill="#ffcc33" stroke="#5a2a0a" stroke-width="2.5" stroke-linejoin="round"/>'
    for x,y in ((52,14),(70,8),(88,14)): b+='<circle cx="%d" cy="%d" r="3.5" fill="#e4461a" stroke="#5a2a0a" stroke-width="1.5"/>'%(x,y)
    return b
_LDEFS=('<linearGradient id="tg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffd23a"/>'
        '<stop offset="0.55" stop-color="#ff8a1e"/><stop offset="1" stop-color="#e4461a"/></linearGradient>'
        '<linearGradient id="sw" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffcf6a"/><stop offset="1" stop-color="#c9651a"/></linearGradient>')
def logo(k=1):
    b=_skull()
    b+=txt(115,64,"SUNKEN",40,"url(#tg)",font="Marker",anchor="start",stroke="#4a1a06",sw=9)
    b+=txt(128,112,"CROWN",52,"url(#tg)",font="Marker",anchor="start",stroke="#4a1a06",sw=10)
    b+=txt(130,128,"THE TREASURE IS REAL",11,"#fff6d8",anchor="start",stroke="#4a1a06",sw=3,extra='letter-spacing="2"')
    return _k(340,140,b,k,_LDEFS)
def options_logo(subtitle,k=1):
    b=_skull()
    b+=txt(112,80,"OPTIONS",46,"url(#tg)",font="Marker",anchor="start",stroke="#4a1a06",sw=10)
    if subtitle: b+=txt(118,114,subtitle,22,"#ffffff",anchor="start",stroke="#3a2a14",sw=6)
    return _k(340,140,b,k,_LDEFS)

GOLD=[("0","#e3cf55"),("0.5","#a99331"),("1","#5d4a18")]
ORANGE=[("0","#ffb347"),("0.45","#f0642c"),("1","#a3261f")]
def _grad(gid,stops):
    return '<linearGradient id="%s" x1="0" y1="0" x2="1" y2="0">%s</linearGradient>'%(gid,"".join('<stop offset="%s" stop-color="%s"/>'%s for s in stops))
def ribbon(label,on,w=300,size=22,k=1):
    """Main-menu banner ribbon: forked left end, speed lines and folded tail on the right."""
    if on: stops=ORANGE; tf="#ff5a9e"; ts="#ffffff"; tail="#6e1712"
    else:  stops=GOLD;   tf="#fffbe8"; ts="#3a2a08"; tail="#3e2f0e"
    b='<polygon points="%d,36 %d,36 %d,46 %d,46" fill="%s"/>'%(w-64,w-8,w-2,w-54,tail)
    b+='<polygon points="16,4 %d,4 %d,20 %d,36 16,36 2,20" fill="url(#g)" stroke="#2a1d06" stroke-width="2" stroke-linejoin="round"/>'%(w-14,w-4,w-14)
    b+='<rect x="18" y="7" width="%d" height="9" fill="#fff" opacity="0.18"/>'%(w-38)
    for i,y in enumerate((10,15,20,25,30)):
        b+='<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="#000" stroke-width="1.2" opacity="0.18"/>'%(w-100+i*8,y,w-18,y)
    b+=txt(48,29,label,size,tf,font="Marker",anchor="start",stroke=ts,sw=5)
    return _k(w,48,b,k,_grad("g",stops))
def row_label(label,on,w=210,k=1):
    """Options row label: arrow-shaped plate."""
    stops=ORANGE if on else GOLD
    b='<polygon points="12,2 %d,2 %d,17 %d,32 12,32 2,17" fill="url(#g)" stroke="#2a1d06" stroke-width="2" stroke-linejoin="round"/>'%(w-14,w-2,w-14)
    b+='<rect x="14" y="5" width="%d" height="7" fill="#fff" opacity="0.2"/>'%(w-32)
    b+=txt(24,23,label,15,"#ffffff",font="Marker",anchor="start",stroke="#5a1408" if on else "#2e2306",sw=4)
    return _k(w,34,b,k,_grad("g",stops))
def _band(sel):
    fill="#fffdf6" if sel else "#d7d3c8"
    b='<polygon points="1,1 326,1 339,16 326,31 1,31" fill="%s" stroke="#5b4a2a" stroke-width="2" stroke-linejoin="round"/>'%fill
    if sel:
        b+=txt(12,22,"«",22,"#ff3d8b")+txt(322,22,"»",22,"#ff3d8b")
    return b
BAR_SEGS=16
def bar_band(v,sel,k=1):
    b=_band(sel)
    for i in range(BAR_SEGS):
        t=i/(BAR_SEGS-1)
        col='#%02x%02x%02x'%(int(0xf6+(0xff-0xf6)*t),int(0xa5+(0x3b-0xa5)*t),int(0x6d+(0x8c-0x6d)*t)) if i<v else "#8d8a82"
        b+='<rect x="%.1f" y="9" width="14" height="14" rx="3" fill="%s" stroke="#5b4a2a" stroke-width="1"/>'%(38+i*16.5,col)
    return _k(340,32,b,k)
def choice_band(opts,v,sel,k=1):
    b=_band(sel); slot=300/len(opts)
    for j,o in enumerate(opts):
        cx=20+slot*(j+0.5)
        if j+1==v:
            b+=txt(cx,22,o,15,"#ff3d8b")
            tw=len(o)*8.6
            b+='<path d="M%.1f 15 l4 6 l9 -12" fill="none" stroke="#f08a1c" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>'%(cx-tw/2-16)
        else:
            b+=txt(cx,22,o,15,"#3a3328")
    return _k(340,32,b,k)
def panel(W,H):
    """Parchment sheet behind an Options page: W x H plus a 6px drop shadow."""
    rnd=random.Random(3); pts=[]
    for x in range(0,W+1,30): pts.append((x,rnd.uniform(0,4)))
    for y in range(0,H+1,30): pts.append((W-rnd.uniform(0,4),y))
    for x in range(W,-1,-30): pts.append((x,H-rnd.uniform(0,4)))
    for y in range(H,-1,-30): pts.append((rnd.uniform(0,4),y))
    p=" ".join("%.1f,%.1f"%q for q in pts)
    b='<polygon points="%s" fill="#000" opacity="0.25" transform="translate(4 5)"/>'%p
    b+='<polygon points="%s" fill="#f2ead2" stroke="#6b5a3a" stroke-width="3" stroke-linejoin="round"/>'%p
    b+='<rect x="10" y="10" width="%d" height="%d" fill="none" stroke="#d8ccaa" stroke-width="2"/>'%(W-20,H-20)
    return svg(W+6,H+6,b)
def marker(k=1):
    b='<circle cx="20" cy="20" r="16" fill="#e0463a" stroke="#ffffff" stroke-width="3"/>'
    for a in (45,-45):
        b+='<g transform="rotate(%d 20 20)"><rect x="8" y="17.5" width="24" height="5" rx="2" fill="#fff"/>'%a
        for (x,y) in ((8,16.5),(8,23.5),(32,16.5),(32,23.5)): b+='<circle cx="%s" cy="%s" r="3" fill="#fff"/>'%(x,y)
        b+='</g>'
    return _k(40,40,b,k)
DESC_W,DESC_H=440,32
def desc(t):
    """Description caption for the selected ribbon (fixed size, so it never jumps as the text changes)."""
    b='<polygon points="12,1 %d,1 %d,%d 12,%d 1,%d" fill="#1d1a16"/>'%(DESC_W-1,DESC_W-13,DESC_H-1,DESC_H-1,DESC_H//2)
    b+=txt(24,DESC_H//2+5.5,t,15,"#ffffff",anchor="start")
    return svg(DESC_W,DESC_H,b)
def scroll(keys,k=1):
    """Controls hint scroll. keys = [(icon, label), ...]"""
    b='<path d="M18 6 L300 6 L300 38 L18 38 Z" fill="#f1e5c3" stroke="#6b4a1e" stroke-width="2"/>'
    b+='<path d="M18 6 Q2 6 6 22 Q10 40 26 38 Q12 34 14 22 Q16 10 18 6 Z" fill="#e2d0a0" stroke="#6b4a1e" stroke-width="2"/>'
    x=34
    for icon,label in keys:
        b+='<rect x="%d" y="12" width="20" height="20" rx="4" fill="#3a3f48" stroke="#111" stroke-width="1"/>'%x+txt(x+10,27,icon,12,"#ffffff")
        b+=txt(x+26,28,label,14,"#2b2210",anchor="start")
        x+=26+len(label)*8+14
    return _k(304,44,b,k)
def bigcloud(k=1):
    C=((60,90,40),(110,70,50),(170,80,44),(220,95,36),(140,105,46),(90,110,34),(200,110,30),(255,105,26))
    b=''.join('<circle cx="%d" cy="%d" r="%d" fill="#c9bfa0" transform="translate(3 4)"/>'%c for c in C)
    b+=''.join('<circle cx="%d" cy="%d" r="%d" fill="#f7f1df" stroke="#d8ccaa" stroke-width="1.5"/>'%c for c in C)
    b+='<path d="M40 105 Q80 95 120 108 M150 92 Q190 84 230 100" fill="none" stroke="#e3d8b8" stroke-width="3"/>'
    return _k(300,150,b,k)
def toast(msg,w,k=1):
    b='<rect x="2" y="4" width="%d" height="44" rx="10" fill="#000" opacity="0.3"/><rect x="2" y="1" width="%d" height="44" rx="10" fill="#1d1a16" stroke="#f2c14e" stroke-width="2.5"/>'%(w-4,w-4)
    b+=txt(w/2,31,msg,20,"#ffd34d",font="Marker")
    return _k(w,50,b,k)
def credits(k=1):
    b='<rect x="2" y="2" width="336" height="176" rx="14" fill="#1d1a16" opacity="0.92" stroke="#f2c14e" stroke-width="3"/>'
    b+=txt(170,40,"SUNKEN CROWN",28,"#ffd34d",font="Marker")
    for i,l in enumerate(("A pirate adventure made in TurboWarp","Original art, story and code","Inspired by classic pirate adventures","Thanks for playing!")):
        b+=txt(170,76+i*24,l,14,"#ffffff")
    return _k(340,180,b,k)
