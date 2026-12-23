# ================= SUNKEN CROWN v0.8: NPCs, portraits, shop stands, dialog + shop interface art =================
import math, re
from lib import svg, txt, shade, SCR_W, SCR_HH, ck_cel, ck_ball, ck_limb, ck_fist, ck_head, ck_shadow
from art_world import parchment, coin, ICONS, wrap, hair_cap, cloth_cap, beard, fist_icon

# ---------------------------------------------------------------- top-down NPC kit (64x64, facing right, centre 32,32)
# Same build as the player (ck_* kit, head at 34,32 r10) but every character gets its own torso width, real forearms,
# open or closed hands, cloth creases and shoes that show while walking. Arms are (shoulder, elbow, hand) points;
# "left" is the top of the image. Idle sheets: 3 poses (i1 rest, i2/i3 a gesture). Walkers: 4 stride frames.

TORSO_SRC="M24 14.6 C28 11.6 35.6 12 38.8 15.6 C41.4 19.6 42 26 42 32 C42 38 41.4 44.4 38.8 48.4 C35.6 52 28 52.4 24 49.4 C20.2 45.6 19.6 38 19.6 32 C19.6 26 20.2 18.4 24 14.6 Z"
def _torso(tw=1.0,td=1.0):
    """the kit torso widened across the shoulders (tw) and deepened front to back (td) around (31,32)"""
    return re.sub(r'(-?[\d.]+) (-?[\d.]+)',lambda m: "%.2f %.2f"%(31+(float(m.group(1))-31)*td,32+(float(m.group(2))-32)*tw),TORSO_SRC)
def mir(p): return (p[0],64-p[1])
def hand_open(cx,cy,skin,a=0,side=1,line=None,point=False):
    """a relaxed open hand from above: palm and fingers toward angle a, thumb on the side given by side (point: index finger out)"""
    ln=line or shade(skin,0.5)
    g='<g transform="translate(%.2f %.2f) rotate(%g)">'%(cx,cy,a)+ck_limb(-6.2,0,-2.6,0,4.6,skin,ln)
    g+=ck_cel("M-3.4 -3.3 Q0.6 -4.3 4.6 -3.3 Q7.4 -2.4 7.4 0 Q7.4 2.4 4.6 3.3 Q0.6 4.3 -3.4 3.3 Q-4.6 0 -3.4 -3.3 Z",skin,-1.4,-1.8,k=0.84,line=ln)
    if point: g+=ck_limb(5.4,-2.2,9.8,-2.4,2.2,skin,ln)
    g+='<path d="M3.4 -1.3 H6.6 M3.4 1.3 H6.6" stroke="%s" stroke-width="0.7" stroke-linecap="round"/>'%ln
    return g+ck_limb(-0.8,3.2*side,2.8,5.6*side,2.3,skin,ln)+'</g>'
def _shoe(x,y,col):
    return ck_cel("M%g %g Q%g %g %g %g Q%g %g %g %g Q%g %g %g %g Q%g %g %g %g Z"%(x-4.4,y,x-4.4,y-2.8,x,y-2.8,x+4.8,y-2.8,x+4.8,y,x+4.8,y+2.8,x,y+2.8,x-4.4,y+2.8,x-4.4,y),
                  col,x-1.4,y-1.2,k=0.8,line=shade(col,0.45),sw=1.2)
def _ang(e,h): return math.degrees(math.atan2(h[1]-e[1],h[0]-e[0]))
def _toward(e,h,d):   # point d px before h on the segment e->h
    L=math.hypot(h[0]-e[0],h[1]-e[1]) or 1
    return (h[0]-(h[0]-e[0])/L*d,h[1]-(h[1]-e[1])/L*d)
def crease(pts,col,w=0.9,op=0.8):
    """a cloth fold: one soft quadratic stroke through three points"""
    (x1,y1),(x2,y2),(x3,y3)=pts
    return '<path d="M%g %g Q%g %g %g %g" stroke="%s" stroke-width="%g" fill="none" stroke-linecap="round" opacity="%g"/>'%(x1,y1,x2,y2,x3,y3,col,w,op)
def fig(body,dark,skin,arms,hands=None,head="",top="",under="",item="",held="",over="",sleeve=None,fore=None,sleeve_w=7.2,fore_w=5.8,
        tw=1.0,td=1.0,eye="#2b1a12",brow=None,feet=None,shoe="#4a2e1a",folds="",kid=False,lean=0):
    """under: behind everything (capes, tails); item: under the body; held: props gripped by the hands (drawn before them);
    over: on the torso and arms (straps, collars); top: hats over the head; feet: ((x,y),(x,y)) shoe spots on stride frames"""
    b=ck_shadow(rx=14*td,ry=20.5*tw)
    if feet: b+=''.join(_shoe(x,y,shoe) for x,y in feet)
    b+=under+item+ck_cel(_torso(tw,td),body,25,20,k=0.88,line=dark)+folds
    sl=sleeve or body; fc=fore or sl
    for s,e,h in arms:
        b+=ck_limb(s[0],s[1],e[0],e[1],sleeve_w,sl,dark if sleeve is None else None)
        w=_toward(e,h,3.4); b+=ck_limb(e[0],e[1],w[0],w[1],fore_w,fc,dark if fore is None and sleeve is None else None)
    b+=held+over
    if hands is None:
        (s1,e1,h1),(s2,e2,h2)=arms
        hands=ck_fist(h1[0],h1[1],skin,_ang(e1,h1),side=1)+ck_fist(h2[0],h2[1],skin,_ang(e2,h2),side=-1)
    b+=hands+'<g transform="translate(%g 0)">'%lean+ck_head(skin,eye=eye,brow=brow)+head+top+'</g>'
    if kid: b='<g transform="translate(32 32) scale(0.8) translate(-32 -32)">%s</g>'%b
    return svg(64,64,b)
ARMS0=(((28.5,15.6),(36.4,15.6),(42.6,16.6)),((28.5,48.4),(36.4,48.4),(42.6,47.4)))
def stride(p):
    """walk phase 0-3 -> (arm swing for the left arm, shoe spots); the right arm swings the other way"""
    s=(1,0,-1,0)[p]
    feet=None if s==0 else ((31+12.4*s,24.8),(31-12.4*s,39.2))
    return -3.2*s,feet
def swing(arms,dl,dr):
    (s1,e1,h1),(s2,e2,h2)=arms
    return ((s1,(e1[0]+dl*0.4,e1[1]),(h1[0]+dl,h1[1])),(s2,(e2[0]+dr*0.4,e2[1]),(h2[0]+dr,h2[1])))
def blade(x1,y1,x2,y2,steel="#e6ebf0",guard="#e3b74a"):
    """a cutlass from the grip (x1,y1) to the tip, with a slight curve and a brass guard"""
    a=math.atan2(y2-y1,x2-x1); L=math.hypot(x2-x1,y2-y1); nx,ny=-math.sin(a),math.cos(a)
    gx,gy=x1+math.cos(a)*2.4,y1+math.sin(a)*2.4
    p=lambda t,o: (x1+math.cos(a)*L*t+nx*o,y1+math.sin(a)*L*t+ny*o)
    d="M%.2f %.2f Q%.2f %.2f %.2f %.2f Q%.2f %.2f %.2f %.2f Z"%(*p(0.12,-1.3),*p(0.6,-2.8),*p(1,0),*p(0.62,0.6),*p(0.12,1.3))
    b='<path d="%s" fill="%s" stroke="#25303c" stroke-width="0.9" stroke-linejoin="round"/>'%(d,steel)
    b+='<path d="M%.2f %.2f Q%.2f %.2f %.2f %.2f" stroke="#ffffff" stroke-width="0.7" fill="none"/>'%(*p(0.2,-0.6),*p(0.6,-1.7),*p(0.92,-0.3))
    b+='<path d="M%.2f %.2f L%.2f %.2f" stroke="%s" stroke-width="3" stroke-linecap="round"/>'%(gx+nx*3.2,gy+ny*3.2,gx-nx*3.2,gy-ny*3.2,shade(guard,0.5))
    b+='<path d="M%.2f %.2f L%.2f %.2f" stroke="%s" stroke-width="1.5" stroke-linecap="round"/>'%(gx+nx*3.2,gy+ny*3.2,gx-nx*3.2,gy-ny*3.2,guard)
    return b

# ---- Captain Rook: navy greatcoat with split tails, gold epaulettes and cuffs, white beard, bicorne worn side to side,
#      left hand resting on his sabre hilt, a brass spyglass in the right (i2/i3: raised to his eye, sweeping the sea)
def rook(pose="i1"):
    C,D="#22305a","#0b1430"
    tails=ck_cel("M25 18.4 L10.4 21 Q7.6 32 10.4 43 L25 45.6 Z","#1b2748",20,24,k=0.9,line="#0a1024")
    tails+='<path d="M10.6 32 H22" stroke="#0a1024" stroke-width="1.2"/>'+crease(((22,23),(16,24.6),(11.6,27)),"#34477a")+crease(((22,41),(16,39.4),(11.6,37)),"#34477a")
    scab=ck_limb(31,10.4,9.4,8.2,3.2,"#2a1a0e","#120a04")+'<path d="M11.4 8.4 l-2.4 -0.3" stroke="#d9b04a" stroke-width="3.4" stroke-linecap="round"/>'
    hilt=('<path d="M32.6 7.8 Q35.6 9.6 34.4 13.4" stroke="#7a5414" stroke-width="2.6" fill="none" stroke-linecap="round"/>'
          '<path d="M32.6 7.8 Q35.6 9.6 34.4 13.4" stroke="#e9c24f" stroke-width="1.2" fill="none" stroke-linecap="round"/>')
    ep=''.join(ck_cel("M24.2 %g Q30.5 %g 35.6 %g Q30.5 %g 24.2 %g Z"%(y,y-3.8*s,y,y+3.8*s,y),"#e9c24f",27,y-1.5*s,k=0.82,line="#7a5414",sw=1.2)+
               ''.join('<path d="M%g %g v%g" stroke="#b8902a" stroke-width="0.8"/>'%(x,y+1.6*s,2.2*s) for x in (26.4,28.6,30.8,33)) for y,s in ((14.4,1),(49.6,-1)))
    btn_=''.join('<circle cx="%g" cy="%g" r="1.05" fill="#e9c24f" stroke="#7a5414" stroke-width="0.5"/>'%p for p in ((38.6,22.6),(40.6,27.4),(40.6,36.6),(38.6,41.4)))
    folds=crease(((24,24),(28,22.4),(33,23.4)),"#3a4c80")+crease(((24,40),(28,41.6),(33,40.6)),"#3a4c80")+crease(((21.4,30),(22.6,32),(21.4,34)),"#0b1430",0.8,0.6)
    L=((28.5,15.6),(27.6,8.4),(33.6,10.6))
    if pose=="i1":
        R=((28.5,48.4),(36.2,49.4),(42.4,48.6)); scope=ck_limb(39.4,51.8,50.4,53.6,3.4,"#c9a24a","#5c4310")+'<path d="M44 52.4 l0.6 -3 M47.4 53 l0.6 -3" stroke="#7a5414" stroke-width="0.9"/>'
    elif pose=="i2":
        R=((28.5,48.4),(38.4,51.6),(45.4,40.6)); scope=ck_limb(42.4,35.8,57.2,35.8,3.6,"#c9a24a","#5c4310")+'<path d="M49.4 33.8 v4 M53.4 33.6 v4.4" stroke="#7a5414" stroke-width="0.9"/><circle cx="57.4" cy="35.8" r="1.7" fill="#9fd8f0" stroke="#5c4310" stroke-width="0.8"/>'
    else:
        R=((28.5,48.4),(38.4,51.6),(45.6,39.6)); scope=ck_limb(42.4,35.6,56.4,31.2,3.6,"#c9a24a","#5c4310")+'<circle cx="56.6" cy="31.1" r="1.7" fill="#9fd8f0" stroke="#5c4310" stroke-width="0.8"/>'
    cuff=lambda s,e,h: ck_limb(*_toward(e,h,5.6),*_toward(e,h,3.8),6.6,"#e3b74a","#7a5414")
    hat=hair_cap("#d8d6d0",37)+ck_cel("M30 11.6 Q36.4 19 36.8 32 Q36.4 45 30 52.4 Q25.6 45 25.4 32 Q25.6 19 30 11.6 Z","#1c1c26",28,24,k=0.88,line="#06060a")
    hat+='<path d="M31.2 14.6 Q35.4 21 35.6 32 Q35.4 43 31.2 49.4" stroke="#e0b84a" stroke-width="1.3" fill="none"/>'
    hat+='<circle cx="34.6" cy="32" r="2.4" fill="#f4f1e8" stroke="#8a8478" stroke-width="0.8"/><circle cx="34.6" cy="32" r="0.9" fill="#c8312f"/>'
    hands=ck_fist(*L[2],"#f1c08e",40,side=1)+ck_fist(*R[2],"#f1c08e",_ang(R[1],R[2]),side=-1)
    return fig(C,D,"#f1c08e",(L,R),hands=hands,head=beard("#ecebe6"),top=hat,under=tails+scab,held=hilt+scope,over=ep+btn_+cuff(*L)+cuff(*R),
               tw=1.06,folds=folds,brow="#8a8478")

# ---- Mara: blade smith - red polka bandana and ponytail, blue work shirt with rolled sleeves, leather apron and straps,
#      left fist on her hip; i2/i3 she lifts a fresh cutlass and runs her fingers along the edge
def mara(pose="i1",step=None):
    skin="#c98c5e"
    tail=ck_limb(24.4,32,12.4,34.4,5.2,"#2b1a12","#0e0806")+ck_limb(13.4,34.2,8.6,36.4,3.6,"#2b1a12","#0e0806")+'<path d="M15.6 31.4 v5.6" stroke="#c8312f" stroke-width="2"/>'
    head=cloth_cap("#c8312f","#5a1210",tails=(26,30),front=39.2)
    apron=ck_cel("M36.6 18.6 Q41.8 24 42.2 32 Q41.8 40 36.6 45.4 L34.6 44 Q39 38 39.2 32 Q39 26 34.6 20 Z","#6b4024",37,22,k=0.86,line="#2a160a",sw=1.1)
    straps=''.join(ck_limb(23.6,y1,36,y2,2.6,"#6b4024","#2a160a")+'<rect x="33.4" y="%g" width="2.6" height="2.8" rx="0.6" fill="#d9b04a" stroke="#5c4310" stroke-width="0.6"/>'%(y2-1.4) for y1,y2 in ((22.4,19),(41.6,45)))
    ham=ck_limb(21.6,47.6,26.6,53.6,2.2,"#6b4424","#2a180a")+ck_cel("M24.4 53.4 L29.6 51.4 L31 54.8 L25.8 56.8 Z","#7d838c",26,53,k=0.84,line="#2e3238",sw=1)
    folds=crease(((24.6,26),(27.6,24.4),(31,25)),"#2a4670")+crease(((24.6,38),(27.6,39.6),(31,39)),"#2a4670")
    L=((28.5,15.6),(27.4,8.6),(33.4,11.8))
    if pose=="i1":
        R=((28.5,48.4),(36.6,49),(42.6,47.6)); held=blade(43.6,48.6,58.4,59.6)
        hands=ck_fist(*L[2],skin,150,side=-1)+ck_fist(*R[2],skin,10,side=-1)
    else:
        R=((28.5,48.4),(38,50.4),(44.4,41.2)); L=((28.5,15.6),(37.4,13.6),(49.6,25.4) if pose=="i2" else (51,28.4))
        held=blade(45.2,40,57.4,18.6) if pose=="i2" else blade(45.2,40,60.2,24.6)
        hands=hand_open(*L[2],skin,_ang(L[1],L[2])+40,side=1)+ck_fist(*R[2],skin,-60,side=-1)
    return fig("#3c5c8a","#16243e",skin,(L,R),hands=hands,head=head,under=tail,item=ham,held=held,over=apron+straps,fore=skin,fore_w=5.2,
               sleeve_w=7.6,tw=0.96,folds=folds,brow="#2b1a12")

# ---- Brin: style master - white gi with crossed lapels and a black belt, red headband tails, wrapped fists.
#      Rests with his arms folded; i2 guard, i3 a snapping jab
def _wrap(cx,cy,a,side):
    return ck_fist(cx,cy,"#efe8da",a,side=side,line="#7a7366")+'<g transform="translate(%g %g) rotate(%g)"><path d="M-1.6 -4.4 v8.8 M1.2 -4.4 v8.8" stroke="#bdb5a4" stroke-width="0.8"/></g>'%(cx,cy,a)
def brin(pose="i1"):
    belt=ck_limb(20.4,30,10.4,25.4,2.6,"#1d1d1d","#000")+ck_limb(20.4,34,10.8,39.6,2.6,"#1d1d1d","#000")
    lap='<path d="M25.6 15.2 Q32 19.6 40.6 25.4 M25.6 48.8 Q32 44.4 40.6 38.6" stroke="#c9c2b2" stroke-width="2.8" fill="none" stroke-linecap="round"/>'
    lap+='<path d="M21 31.2 H25 M21 32.8 H25" stroke="#1d1d1d" stroke-width="1.2"/>'
    folds=crease(((23,22),(26,20.6),(29.6,22)),"#bfb8a8")+crease(((23,42),(26,43.4),(29.6,42)),"#bfb8a8")+crease(((21.6,27),(23,29),(22.4,31)),"#bfb8a8")
    head=hair_cap("#1d1d1d",38.4)+'<path d="M26 22.6 Q24.4 32 26 41.4" stroke="#e0463a" stroke-width="3" fill="none"/>'
    head+=ck_limb(23.6,31,12.4,26.4,2.2,"#e0463a","#6e1a12")+ck_limb(23.6,33,13,38.6,2.2,"#e0463a","#6e1a12")
    if pose=="i1":   # arms folded: each forearm crosses the chest to the far side
        R=((28.5,48.4),(39.4,48),(44.6,26.4)); L=((28.5,15.6),(39.4,16),(43.4,38.6))
    elif pose=="i2":
        L=((28.5,15.6),(37,12),(50.4,22.4)); R=((28.5,48.4),(37.6,51.4),(45.2,40.4))
    else:
        L=((28.5,15.6),(42.4,17.4),(57.4,24.6)); R=((28.5,48.4),(37.6,51.4),(45.2,40.4))
    hands=_wrap(*L[2],_ang(L[1],L[2]),1)+_wrap(*R[2],_ang(R[1],R[2]),-1)
    if pose=="i1": hands=_wrap(*R[2],_ang(R[1],R[2]),-1)+_wrap(*L[2],_ang(L[1],L[2]),1)
    arms=(R,L) if pose=="i1" else (L,R)   # draw order: the left forearm lies on top when folded
    return fig("#f2ede2","#7f796c","#8a5a3a",arms,hands=hands,head=head,under=belt,over=lap,tw=1.05,sleeve_w=8,fore_w=6.6,folds=folds,brow="#1d1d1d")

# ---- Venn: fruit dealer - a violet hooded cloak that hides the arms, gold trim, a wicker basket of strange fruit.
#      One hand comes out of the cloak to toss a glowing fruit (i2/i3: in the air, higher, with its shadow left on the ground)
def _odd_fruit(x,y,r,col="#ff8a27",line="#8a3a08"):
    return (ck_ball(x,y,r,col,line=line,sw=1)+'<path d="M%g %g q%g %g %g %g"  stroke="%s" stroke-width="0.8" fill="none"/>'%(x-r*0.6,y-r*0.2,r*0.6,r*0.9,r*1.2,0,shade(col,0.6))+
            '<path d="M%g %g q%g %g %g %g" stroke="#3a7a2a" stroke-width="1.3" fill="none" stroke-linecap="round"/>'%(x,y-r,r*0.5,-r*0.9,r*1.2,-r*0.6))
def venn(pose="i1"):
    tail=ck_cel("M24 15 Q10.6 18 8.4 32 Q10.6 46 24 49 Z","#5a2a88",14,26,k=0.9,line="#2e1248")+crease(((20,22),(13.6,26),(11,32)),"#7b3fb3")+crease(((20,42),(13.6,38),(11,32)),"#7b3fb3")
    cloak=ck_cel("M30 8.4 Q45 10 45.4 32 Q45 54 30 55.6 Q16 54 15 32 Q16 10 30 8.4 Z","#7b3fb3",24,20,k=0.9,line="#2e1248")
    cloak+='<path d="M37.4 10.6 Q44.6 16.6 44.4 32 Q44.6 47.4 37.4 53.4" stroke="#e9c24f" stroke-width="1.5" fill="none"/>'
    cloak+=crease(((22,16),(26,22),(25,28)),"#5a2a88",1)+crease(((22,48),(26,42),(25,36)),"#5a2a88",1)+crease(((31,10.6),(33,17),(32,22)),"#9a62d0",0.9,0.7)
    basket='<g transform="translate(0 3.6)">'+(ck_cel("M37 3.6 Q44.6 0.4 52 4 Q52.4 12 44.6 13 Q37 12 37 3.6 Z","#b07a3a",41,4,k=0.86,line="#4e3014")+
            '<path d="M38 7 Q44.6 9.4 51.2 7 M38.8 10 Q44.6 11.8 50.4 10" stroke="#7a5022" stroke-width="0.8" fill="none"/>'+
            ck_ball(41.4,4.4,2.6,"#ffe34d",line="#8a6a0a",sw=1)+ck_ball(46.6,3.4,2.6,"#40d7d1",line="#16706c",sw=1)+ck_ball(48.6,7.4,2.2,"#e0463a",line="#7a1a17",sw=1))+'</g>'
    hood=ck_cel("M20.6 32 Q20.6 19.4 33 19.2 Q42 20 43 26.6 Q38.4 25 37.6 32 Q38.4 39 43 37.4 Q42 44 33 44.8 Q20.6 44.6 20.6 32 Z","#6a3399",26,25,k=0.88,line="#2e1248")
    hood+='<path d="M41.6 24 Q37.2 25.6 36.6 32 Q37.2 38.4 41.6 40" stroke="#e9c24f" stroke-width="1.4" fill="none"/>'+crease(((24,26),(28,22.6),(33,22)),"#8a4ac0",1,0.8)
    skin="#d9a77a"
    hl=ck_limb(36,11,41.4,13.6,5.4,"#6a3399","#2e1248")+ck_fist(42.8,14.4,skin,10,side=1)          # hand on the basket handle
    if pose=="i1": hr=ck_limb(38,50,43.8,47.6,5.6,"#6a3399","#2e1248")+ck_fist(45.6,46.6,skin,-25,side=-1); fr=_odd_fruit(49.4,44.4,3)
    else:
        hr=ck_limb(38,50,43.4,48.6,5.6,"#6a3399","#2e1248")+hand_open(45.4,47.8,skin,-15,side=-1)
        up=(4,4.2) if pose=="i2" else (8,5)
        fr='<ellipse cx="51" cy="47.4" rx="%g" ry="%g" fill="#000" opacity="0.18"/>'%(3-up[0]*0.15,2.2-up[0]*0.1)+_odd_fruit(51+up[0]*0.3,46.4-up[0],up[1])
        fr+='<path d="M%g %g q-2.4 2 -1.4 4.6" stroke="#ffe08a" stroke-width="0.9" fill="none" opacity="0.8"/>'%(48.6+up[0]*0.3,49-up[0])
    b=ck_shadow(rx=15.4,ry=23)+tail+basket+cloak+hl+hr+ck_head(skin,eye="#4a1a6a")+hood+fr
    return svg(64,64,b)

# ---- Sera: island guide - cream tunic with a satchel strap, teal scarf whose tail flies behind, long braid,
#      a rolled map. i2 opens the map in both hands, i3 points the way; four stride frames for her stroll
def sera(pose="i1"):
    skin="#f1c08e"; walk=pose.startswith("w"); p=int(pose[1])-1 if walk else 0
    dl,feet=stride(p) if walk else (0,None); sway=(0,1.6,0,-1.6)[p] if walk else 0
    braid=''.join(ck_ball(x,33.2+0.12*(24-x)+sway*(24-x)/14,2.5,"#6b3a1e",line="#2e1708",hl=False) for x in (21,17.4,13.8,10.2))
    braid+=ck_ball(7.6,34.4+sway*1.2,1.8,"#3fae95",line="#14584a",hl=False)
    scarf_tail=ck_limb(23,22,14.6,15.4-sway,3.4,"#3fae95","#14584a")+ck_limb(14.6,15.4-sway,9.6,13.6-sway*1.4,2.6,"#36997f","#14584a")
    scarf=ck_limb(24,20,38.6,24,4.2,"#3fae95","#14584a")+ck_limb(24,44,38.6,40,4.2,"#3fae95","#14584a")
    strap=ck_limb(25.4,17,36.6,44.6,2.2,"#8a5a2e","#3a220e")
    bag=ck_cel("M17.6 44.6 L26.4 47 L25 54.4 L16.6 52.4 Z","#9a6a36",19,46,k=0.86,line="#3a220e",sw=1.2)+'<path d="M18.4 47 L25.6 49" stroke="#6b4424" stroke-width="1"/>'
    folds=crease(((24.4,25),(27,23.4),(30.4,24.4)),"#c9c2a8")+crease(((24.4,38.6),(27,40.4),(30.4,39.4)),"#c9c2a8")
    roll=lambda x1,y1,x2,y2: ck_limb(x1,y1,x2,y2,4.6,"#f2ead2","#7a6a42")+'<path d="M%g %g l-1.6 3" stroke="#c8312f" stroke-width="1.2"/>'%((x1+x2)/2,(y1+y2)/2-1.4)
    if walk:
        arms=swing(ARMS0,dl,-dl); L,R=arms; held=roll(R[2][0]+1,R[2][1]+3,R[2][0]+10,R[2][1]+8)
        hands=hand_open(*L[2],skin,8,side=1)+ck_fist(*R[2],skin,0,side=-1)
    elif pose=="i2":
        L=((28.5,15.6),(37.6,14.6),(44.8,21.4)); R=((28.5,48.4),(37.6,49.4),(44.8,42.6))
        held=ck_cel("M45.2 19.6 Q50.4 18 54.6 19.4 L54.6 44.6 Q50.4 46 45.2 44.4 Z","#f2ead2",47,22,k=0.9,line="#7a6a42",sw=1.1)
        held+='<path d="M48 24 Q50.4 27 49.4 31 T51.4 39" stroke="#c8312f" stroke-width="0.9" fill="none" stroke-dasharray="1.6 1.2"/><path d="M50.6 38 l1.6 1.6 M52.2 38 l-1.6 1.6" stroke="#c8312f" stroke-width="0.9"/>'
        held+=ck_limb(45.2,19.2,45.2,45,2.4,"#e2d6b4","#7a6a42")+ck_limb(54.8,19.4,54.8,44.6,2.4,"#e2d6b4","#7a6a42")
        hands=ck_fist(*L[2],skin,30,side=1)+ck_fist(*R[2],skin,-30,side=-1)
    else:
        R=((28.5,48.4),(36.4,48.4),(42.6,47.4)); held=roll(43.6,50.4,52.6,55.4)
        L=((28.5,15.6),(36.6,12.6),(46.4,10.6)) if pose=="i3" else ARMS0[0]
        hands=hand_open(*L[2],skin,-12 if pose=="i3" else 8,side=1,point=(pose=="i3"))+ck_fist(*R[2],skin,0,side=-1)
    return fig("#f2efe2","#7f7a64",skin,(L,R) if not walk else arms,hands=hands,head=hair_cap("#6b3a1e",38.6)+braid,under=scarf_tail,item=bag,held=held,
               over=strap+scarf,feet=feet,shoe="#7a4a24",tw=0.92,folds=folds,brow="#4a2a12")

# ---- Dockmaster Hale: big and broad - navy pea coat with a raised collar and two rows of buttons, flat cap,
#      grey beard, a coil of rope on the left shoulder; brass lantern at his side (i2 raised to look out, i3 swung)
def hale(pose="i1"):
    skin="#e2b48a"
    coll=ck_cel("M25.4 20.6 Q21.8 32 25.4 43.4 L28.6 42 Q25.8 32 28.6 22 Z","#1b2a42",25,26,k=0.86,line="#0e1828",sw=1.1)
    btn_=''.join('<circle cx="%g" cy="%g" r="1.15" fill="#c9cdd4" stroke="#5a6070" stroke-width="0.6"/>'%p for p in ((40.4,24.6),(41.8,28.6),(41.8,35.4),(40.4,39.4)))
    rope=''.join('<ellipse cx="29.4" cy="13.6" rx="%g" ry="%g" fill="none" stroke="%s" stroke-width="%g"/>'%(r,r*0.7,c,w) for r,c,w in ((7.4,"#5a4220",3.6),(7.4,"#c9a86a",2),(5.2,"#5a4220",3),(5.2,"#d9bc84",1.6)))
    folds=crease(((24,26),(27.6,24),(32,24.6)),"#3c5280",1)+crease(((24,38),(27.6,40),(32,39.4)),"#3c5280",1)+crease(((33,20),(35.6,24),(35,28)),"#0e1828",0.9,0.5)
    cap=ck_cel("M23.6 32 Q23.6 21.4 33.4 21.2 Q40.4 22 41 32 Q40.4 42 33.4 42.8 Q23.6 42.6 23.6 32 Z","#2c3e5c",28,26,k=0.86,line="#0e1828")
    cap+=ck_cel("M39.2 26 Q45.4 32 39.2 38 Q41.2 32 39.2 26 Z","#1b2a42",40,30,k=0.8,line="#0e1828",sw=1.2)
    cap+='<circle cx="32" cy="32" r="1.2" fill="#0e1828"/><path d="M26.4 26 Q29 23.6 33 23.4" stroke="#5a6e90" stroke-width="1.1" fill="none" stroke-linecap="round"/>'
    def lantern(x,y,glow):
        g='<circle cx="%g" cy="%g" r="9" fill="#ffe08a" opacity="%g"/>'%(x,y,glow) if glow else ''
        return g+ck_cel("M%g %g H%g V%g H%g Z"%(x-4.2,y-5,x+4.2,y+5,x-4.2),"#c9a24a",x-2,y-3,k=0.84,line="#5c4310",sw=1.2)+\
            '<rect x="%g" y="%g" width="4.8" height="6.4" rx="1" fill="#ffe08a" stroke="#8a6a14" stroke-width="0.7"/>'%(x-2.4,y-3.2)+'<path d="M%g %g h5.2" stroke="#5c4310" stroke-width="1.4"/>'%(x-2.6,y-5.6)
    L=((28.5,15.6),(35.4,12.4),(38.4,17.6))   # left hand in the coat pocket
    pocket=ck_cel("M35.4 15.2 L41.4 17.4 L40.2 21.4 L34.4 19.4 Z","#1b2a42",36,16,k=0.86,line="#0e1828",sw=1)
    if pose=="i1": R=((28.5,48.4),(36,50),(41.6,50.4)); held=ck_limb(43.4,51.6,47.6,55.6,1.2,"#3a2a14","#1a1208")+lantern(50.4,58,0)
    elif pose=="i2": R=((28.5,48.4),(39.4,50.6),(49,44.6)); held=lantern(54.8,42.4,0.22)
    else: R=((28.5,48.4),(39.4,50.6),(48.6,46.4)); held=lantern(53.8,48.8,0.16)
    hands=pocket+ck_fist(*R[2],skin,_ang(R[1],R[2]),side=-1)
    return fig("#2c3e5c","#0e1828",skin,(L,R),hands=hands,head=beard("#bdbdbd",True),top=cap,held=held,over=coll+btn_+rope,tw=1.12,td=1.04,
               sleeve_w=8.2,fore_w=7,folds=folds,brow="#8a8a8a")
NPC_ART=(rook,mara,brin,venn,sera,hale)    # actor order 1..6
IDLE_POSES=("i1","i2","i3")
SERA_WALK=("w1","w2","w3","w4")

# ---- villagers: five distinct islanders (idle + 4 stride frames each)
VILLAGERS=[  # body, dark, skin, hair, role
 ("#d0644a","#7a2a1a","#f1c08e","#4a2a14","basket"),   # market woman: long skirt, apron, headscarf, basket of produce
 ("#5a9a5a","#2a5a2a","#8a5a3a","#1d1d1d","farmer"),   # farmer: wide straw hat, hoe on the shoulder
 ("#7a8fc8","#3a4a7a","#e2b48a","#c8a050","fisher"),   # fisherman: knit cap, red neckerchief, a fish by the tail
 ("#c89a3a","#6a4a14","#d9a77a","#6b3a1e","bucket"),   # water carrier: rolled sleeves, a full bucket
 ("#a05aa0","#5a2a5a","#f1c08e","#2b1a12","kid")]      # a village kid with a hair bun and a wooden toy sword
def villager(k,step):
    """step 0 = standing, 1-4 = walk cycle"""
    body,dark,skin,hair,role=VILLAGERS[k]
    dl,feet=stride(step-1) if step else (0,None)
    arms=swing(ARMS0,dl,-dl); L,R=arms
    head=hair_cap(hair,38.4); top=""; under=item=held=over=folds=""; hands=None; fore=None
    folds=crease(((24.4,25),(27,23.4),(30.4,24.4)),shade(body,0.72))+crease(((24.4,39),(27,40.6),(30.4,39.6)),shade(body,0.72))
    if role=="basket":
        under=ck_cel("M24 12 Q8.6 14 7.4 32 Q8.6 50 24 52 Z",shade(body,0.86),16,22,k=0.9,line=dark)+crease(((19,18),(13,24),(11,32)),dark,0.9,0.5)+crease(((19,46),(13,40),(11,32)),dark,0.9,0.5)
        over=ck_cel("M36.8 20 Q41.4 26 41.6 32 Q41.4 38 36.8 44 L35 42.6 Q38.6 37 38.8 32 Q38.6 27 35 21.4 Z","#f4efe2",37,23,k=0.88,line="#9a907a",sw=1)
        head+='<path d="M29.4 22.6 Q26 32 29.4 41.4" stroke="#7a5a10" stroke-width="3.4" fill="none"/><path d="M29.4 22.6 Q26 32 29.4 41.4" stroke="#e9c24f" stroke-width="2" fill="none"/>'
        L=(L[0],(L[1][0],L[1][1]-1.4),(L[2][0]-dl*0.6,L[2][1]-1.6))     # the basket arm barely swings
        held=(ck_cel("M%g %g Q%g %g %g %g Q%g %g %g %g Q%g %g %g %g Z"%(L[2][0]-5,L[2][1]-6,L[2][0]+1,L[2][1]-10,L[2][0]+7,L[2][1]-6,L[2][0]+7,L[2][1]+1,L[2][0]+1,L[2][1]+2,L[2][0]-5,L[2][1]+1,L[2][0]-5,L[2][1]-6),
                     "#b07a3a",L[2][0]-2,L[2][1]-6,k=0.86,line="#4e3014")+ck_ball(L[2][0]-1.4,L[2][1]-5.4,2.4,"#e0463a",line="#6e1a12",sw=1)+ck_ball(L[2][0]+3,L[2][1]-4.4,2.4,"#7be08a",line="#2a6a3a",sw=1))
    elif role=="farmer":
        top=ck_ball(33,32,14,"#e8cf7a",line="#8a6a1e",k=0.86)+'<circle cx="33" cy="32" r="10.4" fill="none" stroke="#c9ac52" stroke-width="1"/>'
        top+=''.join('<path d="M%.1f %.1f L%.1f %.1f" stroke="#c9ac52" stroke-width="0.7"/>'%(33+10.6*math.cos(a),32+10.6*math.sin(a),33+13.4*math.cos(a),32+13.4*math.sin(a)) for a in [i*math.pi/8 for i in range(16)])
        top+=ck_ball(32,32,7.2,"#dcbf5e",line="#8a6a1e",hl=False)+'<path d="M24.6 32 a7.4 7.4 0 0 1 14.8 0" stroke="#c8312f" stroke-width="1.6" fill="none"/>'
        R=(R[0],(R[1][0]-1.6,R[1][1]),(R[2][0]-2-dl*0.7,R[2][1]-0.6))
        held=ck_limb(R[2][0]+5,R[2][1]+3,R[2][0]-34,R[2][1]-6,2.4,"#8a5a2e","#3a220e")+ck_cel("M%g %g l-1 -7 l4 -1 l1 7 Z"%(R[2][0]-34,R[2][1]-4),"#7d838c",R[2][0]-34,R[2][1]-8,k=0.84,line="#2e3238",sw=1)
    elif role=="fisher":
        head=ck_cel("M24 32 Q24 21.4 33.4 21.2 Q39.6 22 39.8 32 Q39.6 42 33.4 42.8 Q24 42.6 24 32 Z","#e0a030",28,26,k=0.86,line="#7a5210")
        head+=''.join('<path d="M%g 23.6 Q%g 32 %g 40.4" stroke="#b07a1a" stroke-width="0.9" fill="none"/>'%(x,x-2.4,x) for x in (28,31.6,35.2))+ck_ball(27.4,32,2.6,"#e0463a",line="#6e1a12",hl=False)
        over=ck_limb(24,20.6,37.6,23.4,4,"#e0463a","#6e1a12")+ck_limb(24,43.4,37.6,40.6,4,"#e0463a","#6e1a12")+ck_cel("M24 30 L15.6 28 L16.6 34.6 Z","#c8312f",19,30,k=0.86,line="#6e1a12",sw=1)
        fx,fy=R[2][0]+2,R[2][1]+4
        held=(ck_cel("M%g %g Q%g %g %g %g Q%g %g %g %g Q%g %g %g %g Z"%(fx,fy,fx+4,fy+1,fx+12,fy+4.2,fx+5,fy+8,fx,fy+3,fx-1.6,fy+1.4,fx,fy),"#9fb8c8",fx+3,fy+2,k=0.86,line="#3a5060",sw=1)+
              '<circle cx="%g" cy="%g" r="0.7" fill="#14110c"/>'%(fx+9.4,fy+4.4)+'<path d="M%g %g l-3 -2 l0.8 3.6 Z" fill="#7a96a8" stroke="#3a5060" stroke-width="0.8"/>'%(fx+0.4,fy+1.4))
    elif role=="bucket":
        fore=skin
        R=(R[0],(R[1][0]-1,R[1][1]+1.6),(R[2][0]-dl*0.4,R[2][1]+2.4))     # the full bucket keeps that arm low and steady
        bx,by=R[2][0]+5,R[2][1]+5
        held=ck_cel("M%g %g H%g L%g %g H%g Z"%(bx-5.4,by-5.4,bx+5.4,bx+4.4,by+5.6,bx-4.4),"#8a8f96",bx-3,by-3,k=0.86,line="#3a3f46")+'<ellipse cx="%g" cy="%g" rx="4.8" ry="1.6" fill="#5ab8e8" stroke="#2a6a94" stroke-width="0.7"/>'%(bx,by-4.4)
        held+='<path d="M%g %g Q%g %g %g %g" stroke="#3a3f46" stroke-width="1" fill="none"/>'%(bx-5,by-5,bx,by-10,bx+5,by-5)
    elif role=="kid":
        head+=ck_ball(22.4,32,4.4,hair,line=shade(hair,0.45),k=0.8)+'<path d="M24.6 30 v4" stroke="#e9c24f" stroke-width="1.4"/>'
        held='<path d="M%g %g L%g %g" stroke="#5a3a1a" stroke-width="3.6" stroke-linecap="round"/><path d="M%g %g L%g %g" stroke="#c9945a" stroke-width="2" stroke-linecap="round"/>'%(R[2][0]+2,R[2][1]+1,R[2][0]+15,R[2][1]+5,R[2][0]+2,R[2][1]+1,R[2][0]+15,R[2][1]+5)
        held+='<path d="M%g %g L%g %g" stroke="#5a3a1a" stroke-width="2.4" stroke-linecap="round"/>'%(R[2][0]+3.6,R[2][1]-2.6,R[2][0]+2,R[2][1]+4.8)
    return fig(body,dark,skin,(L,R),hands=hands,head=head,top=top,under=under,item=item,held=held,over=over,fore=fore,feet=feet,folds=folds,kid=(role=="kid"))
# ---------------------------------------------------------------- front-facing bust portraits (100x100) for dialogs and shops
FACE_D="M31.4 41 Q31.4 22.4 50 21.6 Q68.6 22.4 68.6 41 Q68.6 52.6 63 59.4 Q57.2 66.2 50 66.4 Q42.8 66.2 37 59.4 Q31.4 52.6 31.4 41 Z"
SHOULDER_D="M18.3 86 Q19 71.6 50 70 Q81 71.6 81.7 86 A48 48 0 0 1 18.3 86 Z"     # the bottom follows the frame circle (r 48)
def _eye(x,y,col,lid,look=0.4):
    return ('<ellipse cx="%g" cy="%g" rx="3.7" ry="3.1" fill="#fbf8f2"/>'%(x,y)+
            '<circle cx="%g" cy="%g" r="2.5" fill="%s"/><circle cx="%g" cy="%g" r="1.15" fill="#120a06"/>'%(x+look,y+0.3,col,x+look,y+0.3)+
            '<circle cx="%g" cy="%g" r="0.8" fill="#ffffff"/>'%(x+look-0.9,y-0.7)+
            '<path d="M%g %g Q%g %g %g %g" stroke="%s" stroke-width="1.7" fill="none" stroke-linecap="round"/>'%(x-4,y+0.2,x,y-4.2,x+4,y+0.2,lid))
BROWS={"calm":((-5,-0.6),(5,0.6)),"stern":((-5,1.6),(5,-0.4)),"raised":((-5,-1.4),(5,-0.8)),"sad":((-5,-1),(5,1.2))}
def _bust(skin,outfit,hair_back="",hair_front="",extra="",eye="#2b1a12",mouth="smile",accent=None,brow="#3a2414",brows="calm",lid=None,cheek="",front=""):
    """front-facing bust portrait (100x100) inside a circle r 48 at (50,50); light from the top left"""
    sk=shade(skin,0.55); od=shade(outfit,0.42); lid=lid or shade(skin,0.3)
    b='<circle cx="50" cy="50" r="48" fill="#123063"/><circle cx="50" cy="50" r="48" fill="url(#pg)"/>'
    b+=hair_back
    b+=ck_cel(SHOULDER_D,outfit,30,76,k=0.9,line=od,sw=1.8,dark=0.74)
    fd=shade(outfit,0.68)   # cloth folds where the shoulders meet the arms
    b+=''.join('<path d="M%g 77 Q%g 83 %g 91 M%g 74.4 Q%g 77 %g 80" stroke="%s" stroke-width="1.3" fill="none" stroke-linecap="round" opacity="0.75"/>'%(x,x+3*sg,x+1*sg,x+7*sg,x+10*sg,x+12*sg,fd) for x,sg in ((25,1),(75,-1)))
    if accent: b+=accent
    b+='<path d="M43 56 H57 V72 Q50 75 43 72 Z" fill="%s" stroke="%s" stroke-width="1.4"/>'%(skin,sk)
    b+='<path d="M43.7 60 Q50 67.4 56.3 60 V65 Q50 70 43.7 65 Z" fill="%s"/>'%shade(skin,0.76)
    for ex,sg in ((31.6,-1),(68.4,1)):
        b+='<ellipse cx="%g" cy="45.6" rx="3.8" ry="5.6" fill="%s" stroke="%s" stroke-width="1.4"/>'%(ex,skin,sk)
        b+='<path d="M%g 42.4 Q%g 45.6 %g 48.8" stroke="%s" stroke-width="1.1" fill="none"/>'%(ex-0.4*sg,ex+1.6*sg,ex-0.4*sg,sk)
    b+=ck_cel(FACE_D,skin,40,32,k=0.9,line=sk,sw=1.8,dark=0.82)
    b+=cheek
    for x,sg in ((42.4,-1),(57.6,1)): b+=_eye(x,45.4,eye,lid)
    (l1,l2),(r1,r2)=BROWS[brows][0],BROWS[brows][1]
    b+='<path d="M37.6 %g Q42.4 %g 47 %g M53 %g Q57.6 %g 62.4 %g" stroke="%s" stroke-width="2.3" fill="none" stroke-linecap="round"/>'%(
        39.4+l2,37+min(l1,l2)*0.6,39.4-l2*0.2+(0 if brows!="stern" else 1.6),39.4-r2*0.2+(0 if brows!="stern" else 1.6),37+min(r1,r2)*0.6,39.4+r2*(-1 if brows=="sad" else 1),brow)
    b+='<path d="M51.2 47.2 Q53.8 52.6 50.4 53.8 Q48.6 54 47.6 53" stroke="%s" stroke-width="1.4" fill="none" stroke-linecap="round"/>'%shade(skin,0.6)
    mc="#6b2a1a"
    if mouth=="smile": b+='<path d="M44.2 57.4 Q50 61.8 55.8 57.4" stroke="%s" stroke-width="1.9" fill="none" stroke-linecap="round"/><path d="M43.4 56.6 l1.2 1 M56.6 56.6 l-1.2 1" stroke="%s" stroke-width="1.2" stroke-linecap="round"/>'%(mc,mc)
    elif mouth=="grin": b+='<path d="M43.6 56.4 Q50 64.4 56.4 56.4 Q50 58 43.6 56.4 Z" fill="#fffaf0" stroke="%s" stroke-width="1.6" stroke-linejoin="round"/>'%mc
    elif mouth=="smirk": b+='<path d="M45 58.4 Q51 60 56 56.4" stroke="%s" stroke-width="1.9" fill="none" stroke-linecap="round"/>'%mc
    else: b+='<path d="M45.4 58.2 Q50 59 54.6 58.2" stroke="%s" stroke-width="1.9" fill="none" stroke-linecap="round"/>'%mc
    b+=hair_front+extra+front
    return svg(100,100,b,'<radialGradient id="pg" cx="50%" cy="35%" r="65%"><stop offset="0" stop-color="#2d5a9a"/><stop offset="1" stop-color="#0e2246"/></radialGradient>')
def _beard(col,long=False,mous=True):
    ln=shade(col,0.6); end=86 if long else 72
    d="M33.6 50 Q34 %g 50 %g Q66 %g 66.4 50 Q64 59.6 57.4 60.6 Q50 57.8 42.6 60.6 Q36 59.6 33.6 50 Z"%(end-6,end,end-6)
    b=ck_cel(d,col,42,58,k=0.9,line=ln,sw=1.4)
    b+='<path d="M44 %g Q46 %g 45 %g M55 %g Q54 %g 55.6 %g" stroke="%s" stroke-width="1" fill="none"/>'%(64,end-10,end-4,64,end-10,end-4,ln)
    if mous: b+=ck_cel("M41 57 Q45 52.6 50 55.2 Q55 52.6 59 57 Q55 56.6 50 58 Q45 56.6 41 57 Z",col,46,55,k=0.86,line=ln,sw=1.2)
    return b
def bust_grip(x,y,skin,a=0):
    """a front-view hand closed around a handle running through (x,y) at angle a (0 = vertical): knuckles, thumb on top"""
    ln=shade(skin,0.55)
    g='<g transform="translate(%g %g) rotate(%g)">'%(x,y,a)
    g+=ck_cel("M-5.6 -4.2 Q0 -6 5.6 -4.2 Q7 0 5.6 4.6 Q0 6.2 -5.6 4.6 Q-7 0 -5.6 -4.2 Z",skin,-2,-2.4,k=0.86,line=ln,sw=1.3)
    g+='<path d="M-5.4 -1.4 H3.6 M-5.4 1.6 H3.6" stroke="%s" stroke-width="1" stroke-linecap="round"/>'%ln
    return g+ck_cel("M2 -5.6 Q7.6 -5.4 7.4 -1 Q5.6 0.4 3 -1.4 Z",skin,4,-4,k=0.84,line=ln,sw=1.1)+'</g>'
def _rod(x1,y1,x2,y2,w,col):
    return ('<path d="M%g %g L%g %g" stroke="%s" stroke-width="%g" stroke-linecap="round"/>'%(x1,y1,x2,y2,shade(col,0.45),w+2.4)+
            '<path d="M%g %g L%g %g" stroke="%s" stroke-width="%g" stroke-linecap="round"/>'%(x1,y1,x2,y2,col,w)+
            '<path d="M%g %g L%g %g" stroke="%s" stroke-width="%g" stroke-linecap="round" opacity="0.8"/>'%(x1-w*0.25,y1,x2-w*0.25,y2,shade(col,1.35),w*0.3))
def bust_rook():
    hat=ck_cel("M14.6 33.6 Q20 24 30 22.4 Q40 12.6 50 12.4 Q60 12.6 70 22.4 Q80 24 85.4 33.6 Q74 30 66 31.4 Q50 28 34 31.4 Q26 30 14.6 33.6 Z","#1c1c26",34,22,k=0.9,line="#06060a",sw=1.8)
    hat+='<path d="M17.6 31.6 Q30 27 50 27.4 Q70 27 82.4 31.6" stroke="#e0b84a" stroke-width="1.8" fill="none" stroke-linecap="round"/>'
    hat+=ck_ball(50,22.6,4.4,"#f4f1e8",line="#8a8478",sw=1.2,hl=False)+'<circle cx="50" cy="22.6" r="1.6" fill="#c8312f"/>'
    side='<path d="M31.6 34 Q30.6 42 32.6 47 L35 46 Q34.2 38 35.4 34 Z M68.4 34 Q69.4 42 67.4 47 L65 46 Q65.8 38 64.6 34 Z" fill="#d8d6d0" stroke="#8a8478" stroke-width="1"/>'
    epa=''.join(ck_cel("M%g 78 Q%g 72.6 %g 75 Q%g 80 %g 82.6 Z"%(x,x+9*sg,x+17*sg,x+15*sg,x+3*sg),"#e9c24f",x+4*sg,76,k=0.84,line="#7a5414",sw=1.2) for x,sg in ((22,1),(78,-1)))
    lap='<path d="M43 72 L50 86 L57 72" fill="none" stroke="#e0b84a" stroke-width="1.6"/><path d="M38.6 73 L44 88 M61.4 73 L56 88" stroke="#0b1430" stroke-width="1.4"/>'
    scope=_rod(22.6,74,37.4,90.6,4.6,"#c9a24a")+'<path d="M26.6 78.6 l3 -2.6 M33 85.8 l3 -2.6" stroke="#7a5414" stroke-width="1.2"/>'+ck_ball(22.6,74,2.8,"#9fd8f0",line="#5c4310",sw=1)
    front=scope+bust_grip(30.6,83,"#f1c08e",-42)+'<path d="M25.4 87.4 L34.6 79" stroke="#e3b74a" stroke-width="2.6" stroke-linecap="round"/>'
    return _bust("#f1c08e","#22305a",front=front,hair_front=side+_beard("#ecebe6")+hat,accent=epa+lap,mouth="flat",brow="#d8d6d0",brows="stern")
def bust_mara():
    hb='<path d="M29.6 40 Q25.6 62 31 74 L37 60 Z M70.4 40 Q74.4 62 69 74 L63 60 Z" fill="#2b1a12" stroke="#120a06" stroke-width="1.2"/>'
    band=ck_cel("M30.2 37 Q32 20 50 19.4 Q68 20 69.8 37 Q60 30.6 50 30.6 Q40 30.6 30.2 37 Z","#c8312f",40,25,k=0.9,line="#5a1210",sw=1.6)
    band+=''.join('<circle cx="%g" cy="%g" r="1.1" fill="#f6ddd6"/>'%p for p in ((40,26),(50,23.6),(60,26),(45,29),(55,29)))
    band+=ck_cel("M68.6 31 L80.6 25.4 Q82.6 30 79.6 33 L84 37.6 Q80 40.4 76.8 37 Z","#b02a26",74,31,k=0.86,line="#5a1210",sw=1.3)
    fringe='<path d="M33 37.2 Q36 33.6 41 34 Q38 36 37.6 40 Z" fill="#2b1a12"/>'
    smudge='<path d="M61 51.2 q2.4 -0.6 3.6 0.8" stroke="#4a3a30" stroke-width="1.4" opacity="0.55" stroke-linecap="round"/>'
    hoop='<circle cx="68.8" cy="52.4" r="2" fill="none" stroke="#e3b74a" stroke-width="1.1"/>'
    apron=ck_cel("M34.8 95.5 L36 77.6 H64 L65.2 95.5 A48 48 0 0 1 34.8 95.5 Z","#6b4024",40,80,k=0.88,line="#2a160a",sw=1.4)
    apron+='<path d="M36.4 77.6 L33 70.8 M63.6 77.6 L67 70.8" stroke="#6b4024" stroke-width="3" stroke-linecap="round"/><path d="M42 85 H58" stroke="#8a5a34" stroke-width="1.2"/>'
    hammer=_rod(66,93.4,77.6,62,3.6,"#8a5a2e")+ck_cel("M70.4 56.6 L84.4 61.4 L82 68.6 L68 63.8 Z","#7d838c",73,59,k=0.86,line="#2e3238",sw=1.4)
    hammer+='<path d="M71.6 58.6 L82.6 62.4" stroke="#c4cad2" stroke-width="1.1" stroke-linecap="round"/>'
    return _bust("#c98c5e","#3c5c8a",front=hammer+bust_grip(71.6,80.4,"#c98c5e",20),hair_back=hb,hair_front=fringe+band+smudge+hoop,accent=apron,mouth="grin",brow="#2b1a12",brows="raised")
def bust_brin():
    hair=ck_cel("M31.4 37.6 Q31 19.4 50 18.6 Q69 19.4 68.6 37.6 Q64 30 57 31 L53 27.6 L49 31 L44 27.6 L40 31 Q34 31 31.4 37.6 Z","#1d1d1d",40,24,k=0.9,line="#000",sw=1.4)
    hair+='<path d="M38 24 Q44 21 51 21.4" stroke="#55555c" stroke-width="1.2" fill="none" stroke-linecap="round"/>'
    band='<path d="M31.4 35 Q50 29 68.6 35 L68.6 39.4 Q50 33.4 31.4 39.4 Z" fill="#e0463a" stroke="#6e1a12" stroke-width="1.2"/>'
    band+=ck_cel("M68 36.4 L83.6 40 L81 44 Z","#d23c31",74,40,k=0.84,line="#6e1a12",sw=1.1)+ck_cel("M68 38 L80 47.6 L76.4 49.8 Z","#b8332a",72,43,k=0.84,line="#6e1a12",sw=1.1)
    gi='<path d="M40 71.6 L52.4 92 M60 71.6 L47.6 92" stroke="#c9c2b2" stroke-width="3.4" stroke-linecap="round"/><path d="M41.6 71 L50 84.6 L58.4 71" fill="%s"/>'%"#8a5a3a"
    gi+='<path d="M30.6 89.6 Q50 91.4 69.4 89.6 L68 94 Q50 95.6 32 94 Z" fill="#1d1d1d"/>'
    fist=bust_grip(72.6,79.4,"#8a5a3a",8)+'<path d="M66.6 76.4 L78.4 78.6 M66.4 80.6 L78.2 82.8" stroke="#efe8da" stroke-width="2.4" stroke-linecap="round"/>'
    fist+='<path d="M67.6 85.6 Q73 88.4 78 86.2 L77.4 92.6 Q72 94 67.4 92.2 Z" fill="#efe8da" stroke="#7a7366" stroke-width="1.2"/>'
    return _bust("#8a5a3a","#f2ede2",front=fist,hair_front=hair+band,accent=gi,mouth="smile",brow="#1d1d1d",brows="stern")
def bust_venn():
    hood=ck_cel("M22.6 52 Q18.6 13.4 50 11.6 Q81.4 13.4 77.4 52 Q72 30.4 50 29 Q28 30.4 22.6 52 Z","#6a3399",36,20,k=0.9,line="#2e1248",sw=1.8)
    hood+='<path d="M27 46 Q29.6 26 50 23.4 Q70.4 26 73 46" stroke="#e9c24f" stroke-width="1.8" fill="none"/>'
    shadow='<path d="M33 34.6 Q50 27.6 67 34.6 Q60 33.6 50 34 Q40 33.6 33 34.6 Z" fill="#2a1638" opacity="0.5"/>'
    cloak=ck_cel("M20.7 88 Q16 66 30 61 L50 80 L70 61 Q84 66 79.3 88 A48 48 0 0 1 20.7 88 Z","#6a3399",28,72,k=0.9,line="#2e1248",sw=1.8)
    cloak+='<path d="M30 61 L50 80 L70 61" stroke="#e9c24f" stroke-width="1.8" fill="none"/>'+ck_ball(50,80,3.6,"#e9c24f",line="#7a5414",sw=1)
    fruit=ck_ball(73.6,77.6,6.4,"#ff8a27",line="#8a3a08",sw=1.4)+'<path d="M73.6 71.4 q3 -4.4 6.4 -3.2" stroke="#3a7a2a" stroke-width="2" fill="none" stroke-linecap="round"/><path d="M70.4 76 Q73.6 79.4 76.8 76" stroke="#c2410c" stroke-width="1" fill="none"/>'
    palm='<path d="M65.6 83.6 Q73.6 88.6 81.4 83 Q81 89.4 73.6 90.6 Q66.6 89.6 65.6 83.6 Z" fill="#d9a77a" stroke="#8a5a3a" stroke-width="1.3"/><path d="M69 86.6 Q73.6 88.6 78.6 86.2" stroke="#8a5a3a" stroke-width="0.9" fill="none"/>'
    return _bust("#d9a77a","#7b3fb3",front=palm,hair_front=shadow+hood,accent=cloak+fruit,mouth="smirk",eye="#6b2a8a",brow="#3a2414",brows="raised")
def bust_sera():
    hb='<path d="M29.6 42 Q25 70 31 86 L38 62 Z" fill="#6b3a1e" stroke="#2e1708" stroke-width="1.2"/>'
    braid=''.join(ck_ball(x,y,3.6,"#6b3a1e",line="#2e1708",sw=1.1,hl=False) for x,y in ((69,56),(70.6,63),(71.4,70),(71.6,77)))+ck_ball(71.6,82.4,2.2,"#3fae95",line="#14584a",sw=1)
    hf=ck_cel("M30.4 42 Q29.6 18.6 50 18 Q70.4 18.6 69.6 42 Q66 31 58 29.4 Q48 34 36.4 31 Q32.6 34 30.4 42 Z","#6b3a1e",40,24,k=0.9,line="#2e1708",sw=1.4)
    hf+='<path d="M38.6 23 Q45 20 52 20.6" stroke="#a8683a" stroke-width="1.3" fill="none" stroke-linecap="round"/>'
    freckles=''.join('<circle cx="%g" cy="%g" r="0.65" fill="#b86e3e"/>'%p for p in ((37.6,52),(40,53.2),(38.6,54.6),(62.4,52),(60,53.2),(61.4,54.6)))
    scarf=ck_cel("M30 69.6 Q50 81.6 70 69.6 L72 77.6 Q50 90 28 77.6 Z","#3fae95",36,73,k=0.88,line="#14584a",sw=1.4)+ck_cel("M57 80 L61.4 94.6 L53.6 95.4 Z","#36997f",58,84,k=0.84,line="#14584a",sw=1.2)
    mp=_rod(22.4,82.6,40.4,71.6,5.6,"#f2ead2")+'<path d="M30.4 74.6 l2.6 4.4" stroke="#c8312f" stroke-width="1.5"/>'+ck_ball(22.4,82.6,2.8,"#e2d6b4",line="#7a6a42",sw=1,hl=False)
    return _bust("#f1c08e","#f2efe2",front=mp+bust_grip(33.6,77.4,"#f1c08e",-58),hair_back=hb,hair_front=hf+braid,accent=scarf,mouth="smile",brow="#5a2e14",cheek=freckles)
def bust_hale():
    cap=ck_cel("M28.6 36 Q29 15.6 50 15.2 Q71 15.6 71.4 36 Z","#2c3e5c",38,22,k=0.9,line="#0e1828",sw=1.6)
    cap+=ck_cel("M26 36 Q50 42.6 78 34 L81 38.4 Q50 46.6 24 40 Z","#1b2a42",36,38,k=0.86,line="#0e1828",sw=1.4)
    cap+='<path d="M36 22 Q43 18.6 52 18.6" stroke="#5a6e90" stroke-width="1.3" fill="none" stroke-linecap="round"/>'
    coat=''.join('<circle cx="%g" cy="%g" r="2" fill="#c9cdd4" stroke="#5a6070" stroke-width="0.8"/>'%p for p in ((43,84),(57,84),(43,93),(57,93)))
    coat+='<path d="M41 71 L50 80 L59 71" fill="none" stroke="#0e1828" stroke-width="1.6"/>'+ck_cel("M40 71 L50 80 L36 85 Q34 76 40 71 Z M60 71 L50 80 L64 85 Q66 76 60 71 Z","#34496c",42,74,k=0.9,line="#0e1828",sw=1.2)
    lan='<path d="M25.4 66 Q25.4 61 29.6 61 Q33.8 61 33.8 66" stroke="#5c4310" stroke-width="1.6" fill="none"/>'
    lan+='<circle cx="29.6" cy="80" r="13" fill="#ffe08a" opacity="0.22"/>'+ck_cel("M22.6 70 H36.6 L35.4 90 H23.8 Z","#c9a24a",25,73,k=0.86,line="#5c4310",sw=1.4)
    lan+='<rect x="25.6" y="73" width="8" height="13" rx="1.6" fill="#ffe08a" stroke="#8a6a14" stroke-width="1"/><path d="M29.6 76 q-2 3 0 6 q2 -3 0 -6 Z" fill="#ff9a2a"/>'
    return _bust("#e2b48a","#2c3e5c",front=lan+bust_grip(29.6,66.4,"#e2b48a",90),hair_front=_beard("#bdbdbd")+cap,accent=coat,mouth="flat",brow="#8a8a8a",brows="stern")
def bust_ship():   # the sloop under sail, seen from the side, inside the r 48 frame
    s='<circle cx="50" cy="50" r="48" fill="#1d6fb8"/>'
    s+='<path d="M2.6 62 Q14 58 26 62 T50 62 T74 62 T97.4 62 A48 48 0 0 1 2.6 62 Z" fill="#165a98"/>'
    s+=ck_cel("M16 60 Q50 64 84 58 L77 72 Q50 77 23 72 Z","#6b3b1d",30,64,k=0.9,line="#2a160a",sw=1.8)
    s+='<path d="M19 63 Q50 66.6 81 61" stroke="#b07a42" stroke-width="1.6" fill="none"/>'
    s+='<path d="M50 16 V62" stroke="#2a160a" stroke-width="4"/><path d="M50 16 V62" stroke="#6b3e1e" stroke-width="2"/>'
    s+=ck_cel("M52.6 19 Q73 36 70 57 H52.6 Z","#f3ead7",56,28,k=0.9,line="#8a7a5a",sw=1.4)+'<path d="M53 36 Q64 38 69.6 44" stroke="#c8312f" stroke-width="2.6" fill="none"/>'
    s+=ck_cel("M47.4 24 Q32 40 30 57 H47.4 Z","#efe6d0",40,34,k=0.9,line="#8a7a5a",sw=1.4)
    s+='<path d="M50 16 l9 3 l-9 3 Z" fill="#c8312f" stroke="#5a1210" stroke-width="0.8"/>'
    s+='<path d="M12 74 q6 -3 12 0 M70 78 q6 -3 12 0" stroke="#9fd0f4" stroke-width="1.6" fill="none" stroke-linecap="round"/>'
    return svg(100,100,s)

# ---------------------------------------------------------------- shop stands (clickable sprites drawn over the map)
def _awning(x0,y0,n,sw,depth,cols,line,trim,flap=6):
    """striped market awning seen from above-front: stripes with a lit back edge and a shaded front fold, a trim
    band with rivets, and a scalloped valance (one flap per stripe, a tassel on every other one)"""
    w=n*sw; g=''
    for k in range(n): g+='<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"/>'%(x0+k*sw,y0,sw,depth,cols[k%2])
    g+='<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#ffffff" opacity="0.2"/>'%(x0,y0,w,depth*0.28)
    g+='<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#1a0c22" opacity="0.14"/>'%(x0,y0+depth*0.68,w,depth*0.32)
    g+='<path d="%s" stroke="#1a0c22" stroke-width="1" opacity="0.22"/>'%"".join("M%.1f %.1fv%.1f"%(x0+k*sw,y0,depth) for k in range(1,n))
    g+='<path d="%s" stroke="#ffffff" stroke-width="1" opacity="0.3" fill="none"/>'%"".join("M%.1f %.1fq%.1f 2 %.1f 0"%(x0+k*sw+2,y0+depth*0.5,sw/2-2,sw-4) for k in range(n))
    g+='<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="none" stroke="%s" stroke-width="1.6"/>'%(x0,y0,w,depth,line)
    for k in range(n):
        x=x0+k*sw; c=shade(cols[k%2],0.86)
        g+='<path d="M%.1f %.1fh%.1fv%.1fq%.1f %.1f %.1f 0Z" fill="%s" stroke="%s" stroke-width="1.2" stroke-linejoin="round"/>'%(x,y0+depth,sw,flap*0.4,-sw/2,flap*1.2,-sw,c,line)
        if k%2: g+='<circle cx="%.1f" cy="%.1f" r="1.6" fill="%s" stroke="%s" stroke-width="0.8"/>'%(x+sw/2,y0+depth+flap*1.05,trim,shade(trim,0.5))
    g+='<rect x="%.1f" y="%.1f" width="%.1f" height="4" rx="1" fill="%s" stroke="%s" stroke-width="1"/>'%(x0-1,y0-1.5,w+2,trim,shade(trim,0.45))
    g+='<path d="%s" fill="%s"/>'%("".join("M%.1f %.1fa.9 .9 0 1 0 1.8 0a.9 .9 0 1 0 -1.8 0"%(x0+4+k*(w-8)/7,y0+0.5) for k in range(8)),shade(trim,1.4))
    return g
def _post(x,y0,y1):
    return ('<rect x="%.1f" y="%.1f" width="5" height="%.1f" rx="1" fill="#7a4c24" stroke="#3a2210" stroke-width="1.2"/>'%(x,y0,y1-y0)+
            '<path d="M%.1f %.1fV%.1f" stroke="#a8743f" stroke-width="1.4"/>'%(x+1.6,y0+1,y1-1))
def _counter(x,y,w,h,top=6):
    """wooden counter: lit top board with a front lip, plank front with end boards and nail heads"""
    g='<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#94602f" stroke="#40240c" stroke-width="1.5"/>'%(x+2,y+top,w-4,h)
    g+='<path d="%s" stroke="#6a4018" stroke-width="1"/>'%"".join("M%.1f %.1fh%.1f"%(x+3,y+top+h*k/3,w-6) for k in (1,2))
    g+='<rect x="%.1f" y="%.1f" width="6" height="%.1f" fill="#7a4c22" stroke="#40240c" stroke-width="1"/><rect x="%.1f" y="%.1f" width="6" height="%.1f" fill="#7a4c22" stroke="#40240c" stroke-width="1"/>'%(x+2,y+top,h,x+w-8,y+top,h)
    g+='<path d="%s" fill="#3a2210"/>'%"".join("M%.1f %.1fa.8 .8 0 1 0 1.6 0a.8 .8 0 1 0 -1.6 0"%(x+5,y+top+h*k/3-1.5) for k in (1,2,3))
    g+='<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="1.5" fill="#c48c50" stroke="#40240c" stroke-width="1.5"/>'%(x,y,w,top+1)
    g+='<path d="M%.1f %.1fh%.1f" stroke="#e6b47a" stroke-width="1.2" stroke-linecap="round"/>'%(x+3,y+1.8,w-6)
    return g
def _heap(xs,y,r,col,line=None):
    """a heap of round fruit: back row then front row, each ck-shaded"""
    g=''
    for k,x in enumerate(xs): g+=ck_ball(x,y-r*0.9 if k%2 else y,r,col,line=line,sw=1)
    return g
def stand_sword(hover=False):
    """blade stall, 100x70: striped blue awning, pegboard with three hung blades (broadsword, saber, cleaver),
    counter with a crate of hilts, a whetstone and an oil flask"""
    g='<ellipse cx="54" cy="63" rx="46" ry="6.5" fill="#0b2a10" opacity="0.25"/><path d="M16 22H96V64H18Z" fill="#0b2a10" opacity="0.14"/>'
    g+='<rect x="12" y="12" width="76" height="32" fill="#6e4422" stroke="#3a2210" stroke-width="1.5"/>'
    g+='<path d="%s" stroke="#56331a" stroke-width="1"/>'%"".join("M%d 13V43"%(12+k*12.6) for k in range(1,6))
    g+='<path d="%s" fill="#3a2210"/>'%"".join("M%d %da.9 .9 0 1 0 1.8 0a.9 .9 0 1 0 -1.8 0"%(x,y) for x in range(18,86,10) for y in (17,38))
    # broadsword
    g+='<g transform="rotate(-12 30 28)"><path d="M27 15h6v24l-3 4l-3 -4Z" fill="#dfe6ee" stroke="#4a5562" stroke-width="1.2" stroke-linejoin="round"/><path d="M28.6 16v22" stroke="#ffffff" stroke-width="1"/><path d="M23 14h14" stroke="#c9a040" stroke-width="3" stroke-linecap="round"/><path d="M30 13V7" stroke="#5a3418" stroke-width="3" stroke-linecap="round"/><circle cx="30" cy="6" r="2" fill="#c9a040" stroke="#6b4a10" stroke-width="0.8"/></g>'
    # curved saber
    g+='<path d="M50 14Q58 26 52 42Q50 36 48 30Q50 22 48 14Z" fill="#d4dce6" stroke="#4a5562" stroke-width="1.2" stroke-linejoin="round"/><path d="M49.6 16Q52 24 50 32" stroke="#ffffff" stroke-width="1" fill="none"/>'
    g+='<path d="M44 13.5Q49 16 55 13" stroke="#b07a2a" stroke-width="2.6" fill="none" stroke-linecap="round"/><path d="M49 12V6" stroke="#2a3a5a" stroke-width="3" stroke-linecap="round"/>'
    # cleaver
    g+='<g transform="rotate(10 70 28)"><path d="M65 16h11v18q-5 5 -11 2Z" fill="#c4ccd6" stroke="#4a5562" stroke-width="1.2" stroke-linejoin="round"/><path d="M66.5 18v14" stroke="#eef2f6" stroke-width="1.2"/><circle cx="73" cy="19" r="1.4" fill="#6e7884"/><path d="M70.5 15V8" stroke="#5a3418" stroke-width="3.2" stroke-linecap="round"/></g>'
    g+=_post(7,8,62)+_post(88,8,62)
    g+=_counter(6,42,88,12)
    # crate of hilts on the counter, whetstone, oil flask
    g+='<rect x="12" y="34" width="20" height="10" fill="#a8743a" stroke="#4a2c12" stroke-width="1.2"/><path d="M12 39h20" stroke="#6b4422" stroke-width="1"/>'
    g+='<path d="M16 34l-2 -7M21 34l1 -8M27 34l3 -6" stroke="#5a3418" stroke-width="2.4" stroke-linecap="round"/><path d="M12.6 27h3M20.4 26h3.4M28.6 28h3" stroke="#c9a040" stroke-width="1.8" stroke-linecap="round"/>'
    g+='<rect x="56" y="38" width="14" height="5" rx="1.5" fill="#8c8f96" stroke="#3e4248" stroke-width="1"/><path d="M58 39.4h9" stroke="#b6bac0" stroke-width="1"/>'
    g+='<path d="M76 43v-5q0 -2 2 -3v-2h2v2q2 1 2 3v5Z" fill="#6a8a3a" stroke="#2e3e1a" stroke-width="1"/><path d="M77.4 41v-3" stroke="#a8c86a" stroke-width="0.9"/>'
    g+=_awning(2,2,6,16,9,("#3c5c8a","#f2efe6"),"#1c2c48","#c9a040",flap=5)
    if hover: g+='<rect x="1" y="1" width="98" height="66" rx="6" fill="none" stroke="#ffd34d" stroke-width="3"/>'
    return svg(100,70,g)
def stand_style(hover=False):
    """sparring board, 96x80: banner with fist emblem, weapon/glove rack, sandbag"""
    g='<ellipse cx="48" cy="72" rx="42" ry="7" fill="#3a2a14" opacity="0.28"/>'
    g+='<path d="M12 70 V14 M84 70 V14" stroke="#6b3e1e" stroke-width="5" stroke-linecap="round"/><path d="M8 14 H88" stroke="#6b3e1e" stroke-width="6" stroke-linecap="round"/>'
    g+='<path d="M22 18 H74 V52 L48 62 L22 52 Z" fill="#c23a2a" stroke="#5a1408" stroke-width="2"/>'
    g+='<circle cx="48" cy="36" r="12" fill="#f2ece0" stroke="#5a1408" stroke-width="2"/>'+fist_icon(48,35.6,0.72,"#f1c08e")
    g+='<ellipse cx="20" cy="62" rx="6" ry="8" fill="#e8822a" stroke="#8a3e0a"/><ellipse cx="76" cy="62" rx="6" ry="8" fill="#e8822a" stroke="#8a3e0a"/>'
    if hover: g+='<rect x="2" y="6" width="92" height="70" rx="6" fill="none" stroke="#ffd34d" stroke-width="3"/>'
    return svg(96,80,g)
def stand_fruit(hover=False):
    """fruit stall, 130x64 (same footprint as the old map stall): violet striped awning on posts, plank counter,
    a crate of spark-yellow fruit, a basket of ember-orange, a glowing jar, a pyramid of red, a crate of green and
    grey stone-fruit, price cards"""
    g='<path d="M12 14H127L126 63H14Z" fill="#0b2a10" opacity="0.2"/>'
    g+=_post(3,10,62)+_post(119,10,62)
    g+=_counter(5,37,118,15)
    # crate of yellow fruit (left)
    g+='<rect x="11" y="33" width="28" height="11" fill="#b07a3e" stroke="#4a2c12" stroke-width="1.3"/><path d="M11 38.5h28M25 33v11" stroke="#7a4c22" stroke-width="1"/>'
    g+=_heap((15,19,23,27,31,35),33,4,"#ffd84a")
    g+='<rect x="30" y="38" width="9" height="6" fill="#fffaea" stroke="#8a7a52" stroke-width="0.8"/><path d="M32 40.4h5M32 42h3" stroke="#5a4a2a" stroke-width="0.8"/>'
    # woven basket of orange fruit
    g+='<path d="M43 34Q54 30 65 34L63 44H45Z" fill="#c8954a" stroke="#5a3a14" stroke-width="1.3" stroke-linejoin="round"/><path d="M45 37h19M46 40.5h17" stroke="#8a5e24" stroke-width="1" stroke-dasharray="2 1.4"/>'
    g+=_heap((47,51,55,59,62),33,4,"#ff8a27")
    # glowing jar with a swirled teal fruit
    g+='<circle cx="74" cy="33" r="11" fill="#40d7d1" opacity="0.18"/><rect x="68" y="25" width="12" height="18" rx="4" fill="#d8f4f2" opacity="0.55" stroke="#4a8a88" stroke-width="1.2"/>'
    g+=ck_ball(74,35,4.6,"#40d7d1",line="#1a7a76",sw=1)+'<path d="M71.6 34.4q2.4 -3 4.6 0q-2 2.6 -4.6 0" stroke="#e8fffd" stroke-width="0.9" fill="none"/>'
    g+='<rect x="67.5" y="23" width="13" height="3.4" rx="1" fill="#8a5a2a" stroke="#40240c" stroke-width="1"/><path d="M70 28v10" stroke="#ffffff" stroke-width="1.2" opacity="0.6"/>'
    # pyramid of red fruit on a cloth
    g+='<path d="M84 43L86 36H104L106 43Z" fill="#e8dcc0" stroke="#8a7a52" stroke-width="1"/>'
    g+=_heap((88,93,98,103),40,3.6,"#e0463a")+_heap((90.5,95.5,100.5),35,3.6,"#e8584a")+ck_ball(95.5,30.6,3.6,"#f06a5a",sw=1)
    # crate of green fruit with two grey stone-fruit on top
    g+='<rect x="108" y="33" width="13" height="11" fill="#b07a3e" stroke="#4a2c12" stroke-width="1.3"/><path d="M108 38.5h13" stroke="#7a4c22" stroke-width="1"/>'
    g+=_heap((111,115,118.5),33,3.4,"#7be08a")+ck_ball(113,28.6,3.4,"#9aabbb",sw=1)
    g+='<path d="%s" stroke="#3a7a2a" stroke-width="1.3" fill="none" stroke-linecap="round"/>'%"".join("M%.1f %.1fq1.5 -2.6 3.6 -2"%(x,y) for x,y in ((19,28.4),(27,28.4),(51,28.4),(59,28.4),(93,30.6),(115,28.8)))
    g+=_awning(4,2,8,15,22,("#7b3fb3","#f4ecff"),"#3a1f5a","#e9c24f",flap=6)
    if hover: g+='<rect x="2" y="1" width="124" height="62" rx="6" fill="none" stroke="#ffd34d" stroke-width="3"/>'
    return svg(128,64,g)

# ---------------------------------------------------------------- interaction indicators
def indicator(kind,f):
    """floating badge above a stand (4 bob frames): icon + 'CLICK' tab"""
    icon={"sword":'<path d="M11 25 L25 9" stroke="#e8eef6" stroke-width="3.4" stroke-linecap="round"/><path d="M10 19 L17 26" stroke="#e0b84a" stroke-width="3" stroke-linecap="round"/>',
          "style":fist_icon(18,18.6,0.62,"#f1c08e"),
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
