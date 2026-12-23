# ================= GRAND SEAS: combat effects (Haki, Fruits, status, cast flares) + their HUD art =================
# Hand-inked look: every effect is built from a few bold filled shapes (brush ribbons, comic bursts, flame licks,
# cel-shaded stones, puff clouds) with one outline in a dark shade of the shape's own colour, light from the top left.
# Frame sequences read as anticipation -> impact -> dissipate. No filters, masks or clip-paths (Chromebook/TurboWarp).
# Element palette: Observation #48b8ff, Armament #222831 + crimson rim, Conqueror #b62042,
# Gust #40d7d1, Ember #ff8a27 (yellow core), Volt #ffe34d, Pebble #9aabbb.
# Every directional costume faces RIGHT (Scratch direction 90); the game points it.
import math, random
from lib import svg, txt, shade, ck_ink, ck_fist, SCR_W, SCR_H, TORSO_D, FIST_L, FIST_R

OBS="#48b8ff"; OBS_L="#bfe6ff"; ARM="#222831"; ARM_R="#e0283c"; CONQ="#b62042"; CONQ_D="#3a0612"
GUST="#40d7d1"; GUST_L="#c8fbf6"; EMB="#ff8a27"; EMB_Y="#ffd84a"; EMB_D="#c2410c"
VOLT="#ffe34d"; VOLT_W="#fffbe0"; VOLT_D="#b8860b"; PEB="#9aabbb"; PEB_M="#7d8a96"; PEB_D="#4a5560"; DUST="#d9cfb8"
FRUIT_COL={1:GUST,2:EMB,3:VOLT,4:PEB}
HOT="#fff6cf"; SMOKE="#6a5a52"; SCORCH="#3a1c0c"; ARM_HI="#3a4250"; ARM_INK="#0b0d11"

def P(x,y,a,r): return (x+r*math.cos(math.radians(a)), y+r*math.sin(math.radians(a)))
def circ(cx,cy,r,fill="none",stroke=None,sw=0,op=1,extra=""):
    s='<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s"'%(cx,cy,r,fill)
    if stroke: s+=' stroke="%s" stroke-width="%.1f"'%(stroke,sw)
    return s+' opacity="%.2f" %s/>'%(op,extra)
def path(d,fill="none",stroke=None,sw=0,op=1,extra=""):
    s='<path d="%s" fill="%s"'%(d,fill)
    if stroke: s+=' stroke="%s" stroke-width="%.1f" stroke-linecap="round" stroke-linejoin="round"'%(stroke,sw)
    return s+' opacity="%.2f" %s/>'%(op,extra)
def poly(pts,fill,stroke=None,sw=0,op=1):
    s='<polygon points="%s" fill="%s"'%(" ".join("%.1f,%.1f"%p for p in pts),fill)
    if stroke: s+=' stroke="%s" stroke-width="%.1f" stroke-linejoin="round"'%(stroke,sw)
    return s+' opacity="%.2f"/>'%op
def zig(x1,y1,x2,y2,n,amp,rnd):
    """jagged lightning polyline between two points"""
    pts=[(x1,y1)]; dx,dy=x2-x1,y2-y1; L=math.hypot(dx,dy) or 1; nx,ny=-dy/L,dx/L
    for i in range(1,n):
        t=i/n; o=rnd.uniform(-amp,amp)
        pts.append((x1+dx*t+nx*o,y1+dy*t+ny*o))
    pts.append((x2,y2))
    return "M"+" L".join("%.1f %.1f"%p for p in pts)
def tongue(cx,cy,ang,ln,w):
    """flame tongue from (cx,cy) outward along ang"""
    b1=P(cx,cy,ang-90,w); b2=P(cx,cy,ang+90,w); tip=P(cx,cy,ang,ln)
    c1=P(*P(cx,cy,ang,ln*0.55),ang-90,w*1.1); c2=P(*P(cx,cy,ang,ln*0.55),ang+90,w*0.5)
    return "M%.1f %.1f Q%.1f %.1f %.1f %.1f Q%.1f %.1f %.1f %.1fZ"%(b1+c1+tip+c2+b2)
def rock(cx,cy,r,seed,n=7):
    rr=random.Random(seed); pts=[]
    for i in range(n):
        a=i*360/n+rr.uniform(-14,14); pts.append(P(cx,cy,a,r*rr.uniform(0.72,1.05)))
    return pts

# ---------------------------------------------------------------- the ink kit (shared with the sword trails and hit sparks)
def D(pts,close=True): return "M"+" L".join("%.1f %.1f"%p for p in pts)+("Z" if close else "")
def shape(d,fill,line=None,lw=0,op=1,evenodd=False):
    """one filled shape with an optional round-joined outline"""
    s='<path d="%s" fill="%s"'%(d,fill)
    if line: s+=' stroke="%s" stroke-width="%.1f" stroke-linejoin="round" stroke-linecap="round"'%(line,lw)
    if evenodd: s+=' fill-rule="evenodd"'
    return s+(' opacity="%.2f"/>'%max(0,op) if op<1 else '/>')
def line(pts,col,w,op=1):
    return '<path d="%s" fill="none" stroke="%s" stroke-width="%.1f" stroke-linecap="round" stroke-linejoin="round"%s/>'%(
        D(pts,False),col,w,' opacity="%.2f"'%max(0,op) if op<1 else '')
def grp(body,op=1): return body if op>=1 else '<g opacity="%.2f">%s</g>'%(max(0,op),body)
def ringd(cx,cy,r): return "M%.1f %.1f a%.1f %.1f 0 1 0 %.1f 0 a%.1f %.1f 0 1 0 %.1f 0Z"%(cx-r,cy,r,r,2*r,r,r,-2*r)
def ribbon(pl,wf):
    """brush stroke along polyline pl; wf(t) gives the full width at t in 0..1 (0 = pointed)"""
    n=len(pl); L=[]; R=[]
    for i,(x,y) in enumerate(pl):
        a=pl[max(0,i-1)]; b=pl[min(n-1,i+1)]; tx,ty=b[0]-a[0],b[1]-a[1]; l=math.hypot(tx,ty) or 1
        nx,ny=-ty/l,tx/l; w=wf(i/(n-1))/2
        L.append((x+nx*w,y+ny*w)); R.append((x-nx*w,y-ny*w))
    return L+R[::-1]
def arcpts(cx,cy,r,a0,a1,n=12,r1=None):
    """points from angle a0 to a1; radius eases from r to r1 (spirals)"""
    r1=r if r1 is None else r1
    return [P(cx,cy,a0+(a1-a0)*k/n,r+(r1-r)*k/n) for k in range(n+1)]
def lens(t): return math.sin(math.pi*t)**0.7            # pointed at both ends, full in the middle
def head(t): return (1-t)**1.15*min(1,t*7+0.35)          # blunt head at t=0 tapering to a point
def wedge(p1,p2,w):
    """speed line: base w wide at p1, point at p2"""
    dx,dy=p2[0]-p1[0],p2[1]-p1[1]; l=math.hypot(dx,dy) or 1; nx,ny=-dy/l*w/2,dx/l*w/2
    return [(p1[0]+nx,p1[1]+ny),p2,(p1[0]-nx,p1[1]-ny)]
def burst(cx,cy,ro,ri,n,rot=0,seed=0,jit=0.22):
    """comic impact star with hand-made unevenness"""
    rr=random.Random(seed); out=[]
    for k in range(2*n):
        a=rot+k*180/n+rr.uniform(-1,1)*60/n*jit*2
        out.append(P(cx,cy,a,(ro if k%2==0 else ri)*(1+rr.uniform(-jit,jit))))
    return out
def star4(cx,cy,r,w=0.22,rot=0): return [P(cx,cy,rot+k*45,r if k%2==0 else r*w) for k in range(8)]
def zigpts(x1,y1,x2,y2,n,amp,rnd):
    """lightning path: alternating kinks so it reads as a bolt, not a wobble"""
    dx,dy=x2-x1,y2-y1; L=math.hypot(dx,dy) or 1; nx,ny=-dy/L,dx/L; out=[(x1,y1)]; s=1 if rnd.random()<0.5 else -1
    for i in range(1,n):
        t=(i+rnd.uniform(-0.25,0.25))/n; o=s*amp*rnd.uniform(0.35,1); s=-s
        out.append((x1+dx*t+nx*o,y1+dy*t+ny*o))
    return out+[(x2,y2)]
def cloud(cs,fill,lw,op=1):
    """puff cloud from overlapping circles (x,y,r): one shared outline, shadow tone, then the lit tone nudged to the
    top left so a single cel shadow runs along the cloud's lower right"""
    o='<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s"/>'
    b="".join(o%(x,y,r+lw*0.5,ck_ink(fill)) for x,y,r in cs)+"".join(o%(x,y,r-lw*0.5,shade(fill,0.82)) for x,y,r in cs)
    b+="".join(o%(x-r*0.14,y-r*0.17,r*0.8,fill) for x,y,r in cs)
    return grp(b,op)
def lick(cx,cy,ang,ln,w,bend=0):
    """one flame lick: round base at (cx,cy), tip out along ang, bent sideways by bend"""
    u=P(0,0,ang,1); n=(-u[1],u[0])
    def at(a,b): return (cx+u[0]*a+n[0]*b, cy+u[1]*a+n[1]*b)
    b1=at(0,w); b2=at(0,-w); tip=at(ln,bend)
    c=at(ln*0.22,w*1.3)+at(ln*0.62,w*0.42+bend*0.8)+tip+at(ln*0.5,-w*0.3+bend*0.9)+at(ln*0.18,-w*1.25)+b2
    return "M%.1f %.1f C%.1f %.1f %.1f %.1f %.1f %.1f C%.1f %.1f %.1f %.1f %.1f %.1f Q%.1f %.1f %.1f %.1fZ"%(b1+c+at(-w*1.25,0)+b1)
def fire(licks,lw=1.6,op=1,cols=(EMB,EMB_Y,HOT)):
    """layered flames: all outer licks (outlined) first, then the yellow and hot cores, so the cluster reads as one fire"""
    o,m,c=cols; b="".join(shape(lick(*l),o,ck_ink(o),lw) for l in licks)
    b+="".join(shape(lick(l[0],l[1],l[2],l[3]*0.62,l[4]*0.58,l[5]*0.5 if len(l)>5 else 0),m) for l in licks)
    b+="".join(shape(lick(l[0],l[1],l[2],l[3]*0.3,l[4]*0.3),c) for l in licks if l[3]>9)
    return grp(b,op)
def bolt(pl,wf,lw=1.6,col=VOLT,core="#ffffff",op=1):
    """lightning: tapered yellow body, dark gold outline, white-hot core line"""
    return grp(shape(D(ribbon(pl,wf)),col,ck_ink(col),lw)+(shape(D(ribbon(pl,lambda t:wf(t)*0.34)),core) if core else ""),op)
def stone(cx,cy,r,seed,rot=0,col=PEB_M,lw=2,n=7,crack=True):
    """cel-shaded stone: shadow tone, light tone pulled toward its top left, own-colour outline, one crack"""
    pts=[P(cx,cy,math.degrees(math.atan2(p[1]-cy,p[0]-cx))+rot,math.hypot(p[0]-cx,p[1]-cy)) for p in rock(cx,cy,r,seed,n)]
    ax,ay=cx-r*0.3,cy-r*0.32; lit=[(ax+(x-ax)*0.74,ay+(y-ay)*0.74) for x,y in pts]
    b=shape(D(pts),shade(col,0.8))+shape(D(lit),shade(col,1.12))+shape(D(pts),"none",ck_ink(col),lw)
    if crack and r>6:
        rr=random.Random(seed*3+1); a=rr.uniform(0,360)
        b+=line([P(cx,cy,a,r*0.75),P(cx,cy,a+25,r*0.25),P(cx,cy,a-10,r*0.05)],ck_ink(col),lw*0.6)
    return b
def ringseg(cx,cy,r,w,n,span,rot,fill,lw=0,op=1):
    """broken ring of n brush arcs (span degrees each)"""
    return grp("".join(shape(D(ribbon(arcpts(cx,cy,r,rot+k*360/n,rot+k*360/n+span,10),lambda t:w*lens(t))),fill,ck_ink(fill) if lw else None,lw) for k in range(n)),op)

# ---------------------------------------------------------------- OBSERVATION HAKI (blue: the eye opens, a sensing ripple spreads)
def _eye(cx,cy,e,op=1):
    d="M%.1f %.1f Q%.1f %.1f %.1f %.1f Q%.1f %.1f %.1f %.1fZ"%(cx-e*1.9,cy,cx,cy-e*1.3,cx+e*1.9,cy,cx,cy+e*1.3,cx-e*1.9,cy)
    b=shape(d,OBS_L,ck_ink(OBS),max(1.5,e*0.16))+circ(cx,cy,e*0.62,fill=OBS)+circ(cx,cy,e*0.3,fill="#0b3f66")
    return grp(b+circ(cx-e*0.22,cy-e*0.24,e*0.14,fill="#ffffff"),op)
def obs_pulse(i):          # 8 frames, 320x320: eye opens (1-2), snap (3), ripple spreads and thins (4-8)
    c=160; b=""
    if i<=2:
        e=[14,22][i-1]; rr=[96,72][i-1]
        b+=shape(" ".join(D(wedge(P(c,c,a,rr+22),P(c,c,a,rr-10),10)) for a in range(22,360,45)),OBS,ck_ink(OBS),1.5)
        b+=_eye(c,c,e,[0.6,1][i-1])
    elif i==3:
        b+=shape(D(burst(c,c,64,26,8,22.5,3,0.12)),"#ffffff",OBS,3)+_eye(c,c,22)
        b+=ringseg(c,c,58,12,4,72,10,OBS,2)
    else:
        t=(i-3)/5; r=58+100*t; w=15*(1-t)+3
        b+=ringseg(c,c,r,w,4,74,10+i*6,OBS,2.2,1-t*0.55)
        b+=ringseg(c,c,r-w*0.18,w*0.32,4,50,22+i*6,OBS_L,0,1-t*0.55)
        b+=ringseg(c,c,r*0.7,w*0.4,6,36,-i*8,OBS_L,0,0.8*(1-t))
        ch=""
        for a in (55,145,235,325):   # sensing chevrons riding the ripple
            p0=P(c,c,a+i*6,r+w*0.9); ch+=D([P(*p0,a+i*6+140,9),p0,P(*p0,a+i*6-140,9)],False)+" "
        b+='<path d="%s" fill="none" stroke="%s" stroke-width="%.1f" stroke-linecap="round" stroke-linejoin="round" opacity="%.2f"/>'%(ch,OBS_L,3.5*(1-t)+1,1-t*0.7)
    return svg(320,320,b)
def obs_aura(i):           # 4 loop frames on the avatar (128x128): three sensing arcs circle the player, eyes glow
    b=ringseg(64,64,43,4,3,62,i*22,OBS,0.9,0.7)
    g=[2.4,3.0,3.6,3.0][i-1]
    for ey in (60.6,67.4):
        tail=[(74.6,ey),(68,ey+(ey-64)*0.35),(58-g*2,ey+(ey-64)*0.9)]
        b+=shape(D(ribbon(tail,lambda t:(g*1.5)*(1-t))),OBS,op=0.75)+circ(73.8,ey,g+1.4,fill=OBS,op=0.5)+circ(73.8,ey,g*0.6,fill="#ffffff",op=0.95)
    return svg(128,128,b)
def afterimage(i):         # 4 frames, 64x64: a flat blue ghost of the player's silhouette with speed streaks
    o=[0.8,0.6,0.4,0.2][i-1]; b=""
    b+=shape(" ".join(D(wedge((22,y),(2+i*3,y),3)) for y in (22,32,42)),OBS_L)
    b+=shape(TORSO_D,OBS,OBS_L,1.6)
    for fx_,fy_ in (FIST_L,FIST_R): b+=circ(fx_,fy_,4.6,fill=OBS,stroke=OBS_L,sw=1.4)
    b+=circ(34,32,10,fill=OBS_L,stroke="#ffffff",sw=1.4)
    return svg(64,64,grp(b,o))
def dodge_streak(i):       # 4 frames, 90x50, speed wedges trailing behind the dodge (point of origin at the right)
    o=1-(i-1)/4; b=""
    for k,(y,ln,w) in enumerate(((13,50,6),(25,74,9),(37,46,6))):
        x0=86-(i-1)*5; b+=shape(D(wedge((x0,y),(x0-ln*(1-(i-1)*0.16),y),w)),"#ffffff" if k==1 else OBS,ck_ink(OBS),1.2)
    return svg(90,50,grp(b,o))
def dodge_txt():
    rt='transform="rotate(-4 55 17)"'
    return svg(110,34,txt(57,27,"DODGE!",22,OBS,font="Marker",stroke=OBS,sw=6,extra=rt)+txt(55,25,"DODGE!",22,"#ffffff",font="Marker",stroke="#0b3f66",sw=6,extra=rt))
def obs_mark(i):           # 4 frames, 36x28: inked sensing chevron bobbing over a sensed enemy
    dy=[0,-2,-3,-2][i-1]
    v=[(5,6+dy),(18,16+dy),(31,6+dy),(31,12+dy),(18,23+dy),(5,12+dy)]
    return svg(36,28,shape(D(v),OBS,ck_ink(OBS),1.6)+line([(8,9.5+dy),(18,18.5+dy)],OBS_L,1.6))

# ---------------------------------------------------------------- ARMAMENT HAKI (glossy black coat, crimson rim light)
def _twinkle(x,y,r): return shape(D(star4(x,y,r)),"#ffffff",ARM_R,0.9)
def _coat_arm(prog,sword=False,glint=None,flash=0.0):
    """prog 0..1 coats shoulders -> forearms -> fists (-> blade)."""
    b=""
    for sy,(fx_,fy_) in ((15.8,FIST_L),(48.2,FIST_R)):
        p=min(1,prog*1.6); ex=29+(fx_-4-29)*p; ey=sy+(fy_-sy)*p
        if prog>0:
            b+=line([(29,sy),(ex,ey)],ARM_INK,7.4)+line([(29,sy),(ex,ey)],ARM,5.4)+line([(29,sy-1),(ex,ey-1)],ARM_HI,2.2)
        if prog>0.55:
            s=min(1,(prog-0.55)/0.45)
            b+='<g transform="translate(%.1f %.1f) scale(%.2f) translate(%.1f %.1f)">'%(fx_,fy_,s,-fx_,-fy_)
            b+=ck_fist(fx_,fy_,ARM_HI,line=ARM_INK,wrist=False)
            b+=line([(fx_-2.6,fy_-3.2),(fx_+0.2,fy_-4.1),(fx_+2.6,fy_-3.4)],"#a9b4c6",1.1)
            b+=line([(fx_+5.2,fy_+0.6),(fx_+4.4,fy_+3.9),(fx_+1,fy_+4.7)],ARM_R,1.1)+'</g>'
    if sword and prog>0.8:
        q=min(1,(prog-0.8)/0.2); tip=(44+18*q,49+9*q)
        b+=shape(D(ribbon([(44,49),tip],lambda t:4.6*(1-t*0.7))),ARM,ARM_INK,1.2)+line([(45,48),(tip[0]-1,tip[1]-1.2)],ARM_R,1)
    if glint is not None:  # a small crimson-rimmed twinkle travelling over the coat
        gx,gy=[(36,15.9),FIST_L,(36,48.1),FIST_R][glint]
        if sword and glint==3: gx,gy=(56,55)
        b+=_twinkle(gx-1,gy-2,4.2)
    if flash>0:
        for fx_,fy_ in (FIST_L,FIST_R): b+=shape(D(burst(fx_,fy_,10,7,8,0,int(fy_))),"none",ARM_R,1.6,flash)
    return svg(64,64,b)
def arm_activate(i,sword): return _coat_arm(i/5,sword,flash=0.9 if i==5 else 0)   # 5 frames
def arm_loop(i,sword): return _coat_arm(1,sword,glint=i-1)                        # 4 loop frames
def arm_burst(i):          # 6 frames, 180x180: dark pressure crushes inward (1-4), snaps (5), crimson shards (6)
    c=90; b=""
    if i<=4:
        r=[66,54,42,30][i-1]
        d=D(burst(c,c,r+9,r+2,18,i*9,i,0.3))+" "+ringd(c,c,max(6,r-7+i))
        b+=shape(d,ARM,ARM_R,1.6,0.88,evenodd=True)
        b+=shape(" ".join(D(wedge(P(c,c,a+i*11,r+21),P(c,c,a+i*11,r+7),6)) for a in range(0,360,45)),ARM_R,ck_ink(ARM_R),1)
    elif i==5:
        b+=shape(D(burst(c,c,40,15,10,8,5)),ARM,ARM_R,3)+shape(D(star4(c,c,18,0.2,45)),"#ffffff",ARM_R,1.2)
    else:
        b+=shape(" ".join(D(wedge(P(c,c,a,34),P(c,c,a,58),7)) for a in range(22,360,45)),ARM_R,ck_ink(ARM_R),1,0.7)
        b+=circ(c,c,30,stroke=ARM,sw=3,op=0.5)
    return svg(180,180,b)
def _shards(cx,cy,ro,ri,n,push,rot,seed):
    rr=random.Random(seed); s=""
    for k in range(n):
        a=rot+k*360/n+rr.uniform(-6,6); o=P(0,0,a,push)
        s+=D([(x+o[0],y+o[1]) for x,y in (P(cx,cy,a-150/n,ri),P(cx,cy,a,ro*rr.uniform(0.8,1.1)),P(cx,cy,a+150/n,ri))])+" "
    return s
def arm_spark(i):          # 4 frames, 70x70: coated hit: white flash, black comic burst, burst shatters
    c=35; b=""
    if i==1: b+=shape(D(burst(c,c,17,6,8,0,1)),"#ffffff",ARM_R,2)
    elif i==2: b+=shape(D(burst(c,c,27,11,10,9,2,0.15)),ARM,ARM_R,2.4)+shape(D(star4(c,c,11,0.25,20)),"#ffffff",ARM_R,1)
    else: b+=shape(_shards(c,c,[0,0,26,25][i-1],11,10,[0,0,4,10][i-1],9,2),ARM,ARM_R,1.8,[0,0,0.85,0.45][i-1])
    return svg(70,70,b)

# ---------------------------------------------------------------- CONQUEROR'S HAKI (dark red shockwave, black lightning)
def _crackle(cx,cy,a,r0,r1,w,rr,core="#ff4a6a",op=1):
    x1,y1=P(cx,cy,a,r0); x2,y2=P(cx,cy,a+rr.uniform(-6,6),r1)
    pl=zigpts(x1,y1,x2,y2,5,max(4,(r1-r0)*0.13),rr)
    return grp(shape(D(ribbon(pl,lambda t:w*(1-t)+0.6)),"#12000a")+line(pl[:-1],core,max(1,w*0.22)),op)
def conq_wave(i):          # 8 frames, 500x500
    t=i/8; c=250; r=30+210*t; rr=random.Random(i*31); b=""
    if i<=2:
        b+=shape(D(burst(c,c,90-18*i,40,12,i*7,i,0.3)),CONQ,CONQ_D,5,1-0.3*(i-1))+circ(c,c,26-6*i,fill="#ffd0d8",op=0.9)
    w=44*(1-t)+8
    d=D(burst(c,c,r+w*0.5+6,r+w*0.5-3,44,i*5,i+40,0.06))+" "+ringd(c,c,max(4,r-w*0.5))
    b+=shape(d,CONQ_D,op=0.7*(1-t)+0.2,evenodd=True)
    b+=ringseg(c,c,r,w*0.45,6,48,i*9,CONQ,0,0.9*(1-t)+0.1)
    for k in range(9): b+=_crackle(c,c,k*40+rr.uniform(-10,10),r*0.5,r+16,7*(1-t)+2.5,rr,op=0.9*(1-t)+0.1)
    return svg(500,500,b)
def conq_aura(i):          # 4 loop frames for the avatar (128x128)
    rr=random.Random(i*7); b=circ(64,64,34,fill=CONQ,op=0.13)
    for k in range(7): b+=_crackle(64,64,k*51+rr.uniform(-12,12),24,45+rr.uniform(-3,6),5,rr,core="#ff3a5c",op=0.95)
    return svg(128,128,b)
def conq_flash():          # full-screen vignette with inked focus lines, stage-sized (rotation centre = stage centre)
    cx,cy=SCR_W/2,SCR_H/2; rr=random.Random(5); d=""
    for k in range(30):
        a=k*12+rr.uniform(-4,4); u=P(0,0,a,1); far=(cx+u[0]*cx*1.6,cy+u[1]*cy*1.6); near=(cx+u[0]*cx*rr.uniform(0.62,0.8),cy+u[1]*cy*rr.uniform(0.62,0.8))
        d+=D(wedge(far,near,rr.uniform(26,58)))+" "
    return svg(SCR_W,SCR_H,'<defs><radialGradient id="cf" cx="50%%" cy="50%%" r="70%%"><stop offset="35%%" stop-color="%s" stop-opacity="0"/><stop offset="100%%" stop-color="%s" stop-opacity="0.85"/></radialGradient></defs><rect width="%d" height="%d" fill="url(#cf)"/>'%(CONQ,CONQ_D,SCR_W,SCR_H)+shape(d,CONQ_D,op=0.55))
def resist_txt():
    rt='transform="rotate(-4 65 17)"'
    return svg(130,34,txt(67,27,"RESISTS!",22,CONQ,font="Marker",stroke=CONQ,sw=6,extra=rt)+txt(65,25,"RESISTS!",22,"#ffd0d8",font="Marker",stroke=CONQ_D,sw=6,extra=rt))

# ---------------------------------------------------------------- status: stun / fear / burn
def stun_fx(i,red=False):  # 4 loop frames, 60x40: stars orbiting above the head (red shivers when it's Conqueror's fear)
    b='<ellipse cx="30" cy="20" rx="20" ry="8" fill="none" stroke="%s" stroke-width="1.4" opacity="0.45"/>'%("#ff4a6a" if red else "#ffe680")
    its=sorted(((math.radians(i*30+k*120)) for k in range(3)),key=lambda a:math.sin(a))
    for a in its:
        x=30+20*math.cos(a); y=20+8*math.sin(a); s=1+0.22*math.sin(a)
        if red:
            rr=random.Random(int(a*100)); pl=zigpts(x-5*s,y-5*s,x+5*s,y+5*s,3,3,rr)
            b+=shape(D(ribbon(pl,lambda t:3.4*s*lens(t)+0.4)),"#ff3a5c",CONQ_D,1)
        else:
            b+=shape(D([P(x,y,-90+j*36,(5.8 if j%2==0 else 2.5)*s) for j in range(10)]),"#ffe34d",ck_ink("#ffe34d"),1.1)+circ(x-1.2*s,y-1.4*s,1.1*s,fill="#ffffff")
    return svg(60,40,b)
def burn_fx(i):            # 4 loop frames, 44x44: small flames clinging to a burning enemy
    rr=random.Random(i*13)
    ls=[(x+rr.uniform(-1.5,1.5),36,-90+rr.uniform(-14,14),ln+rr.uniform(0,7),4.4,rr.choice((-1,1))*rr.uniform(2,5)) for x,ln in ((13,13),(22,19),(31,14))]
    b=fire(ls,1.2)
    for k in range(2): b+=circ(10+rr.uniform(0,24),8+rr.uniform(0,12),1.4,fill=EMB_Y)
    return svg(44,44,b)

# ---------------------------------------------------------------- GUST FRUIT (teal brush ribbons, crescent blade, cyclone)
def _curl(x0,y0,ln,amp,ph,w,hook=1):
    """a wind curl running left from (x0,y0), ending in a small hook"""
    pl=[(x0-ln*k/10,y0+amp*math.sin(ph+k*0.6)) for k in range(11)]
    ex,ey=pl[-1]; pl+=[P(ex,ey-4*hook,90*hook+180+a*hook,4) for a in (40,110,180)]
    return D(ribbon(pl,lambda t:w*(1-t)**0.8+0.3))
def gust_crescent(i):      # 4 loop frames, 72x72 crescent blade facing right
    w=[0,1.6,-1,0.8][i-1]
    out=arcpts(27,36,31,-80,80,14); inn=[(27+19*math.cos(math.radians(a)),36+29*math.sin(math.radians(a))) for a in (80-160*k/14 for k in range(15))]
    b=""
    for k,y in enumerate((20,36,52)):
        b+=shape(_curl(20-k*2,y,16+(k==1)*4,2.2+w*(1 if k%2 else -1),i*0.7+k,3.4),GUST_L if k==1 else GUST,ck_ink(GUST),1,0.85)
    b+=shape(D(out+inn),GUST,ck_ink(GUST),2)
    b+=shape(D(ribbon(arcpts(27,36,27,-72,8,8),lambda t:4.2*lens(t))),GUST_L)+shape(D(star4(48,16,3.4)),"#ffffff")
    return svg(72,72,b)
def gust_ribbon(i):        # 4 frames, 60x24 fading trail ribbon (head at the right)
    o=1-(i-1)/4; pl=[(56-52*k/12,12+(5-i)*math.sin(k*0.75)) for k in range(13)]
    b=shape(D(ribbon(pl,lambda t:(6.5-i)*(1-t)**0.9+0.3)),GUST,ck_ink(GUST),1.1)+shape(D(ribbon(pl[:8],lambda t:1.8*(1-t))),GUST_L)
    return svg(60,24,grp(b,0.9*o))
def gust_puff(i):          # 5 frames, 100x100: impact pop (1), swirls fling out (2-5)
    c=50; b=""
    if i==1: b+=shape(D(burst(c,c,20,8,7,10,4)),GUST_L,ck_ink(GUST),2)+circ(c,c,5,fill="#ffffff")
    else:
        t=(i-1)/4
        b+=cloud([(x,y,6*(1-t)+3) for x,y in (P(c,c,a,18+22*t) for a in (40,160,280))],GUST_L,1.4,0.8*(1-t)+0.1)
        for k in range(3):
            a0=i*35+k*120; pl=arcpts(c,c,8+18*t,a0,a0+210,12,18+26*t)
            b+=shape(D(ribbon(pl[::-1],lambda u:(6*(1-t)+1.6)*head(u))),GUST if k!=1 else GUST_L,ck_ink(GUST),1.3,1-t*0.75)
    return svg(100,100,b)
def gust_wrap(i):          # 4 loop frames, 100x100: wind wrapped around the dashing player
    b=""
    for k in range(3):
        a0=i*40+k*120; r=30+k*4; pl=arcpts(50,50,r,a0+120,a0,12)
        b+=shape(D(ribbon(pl,lambda t:5.6*head(t))),GUST if k%2==0 else GUST_L,ck_ink(GUST),1.3,0.9)
    return svg(100,100,b)
def _leaf(x,y,a,s):
    tip=P(x,y,a,7*s); bk=P(x,y,a+180,5*s); l=P(x,y,a+90,3*s); r=P(x,y,a-90,3*s)
    return "M%.1f %.1f Q%.1f %.1f %.1f %.1f Q%.1f %.1f %.1f %.1fZ"%(bk+l+tip+r+bk)
def gust_cyclone(i):       # 6 loop frames, 170x170 top-down tornado with whirling leaves
    c=85; b=circ(c,c,64,fill=GUST,op=0.13)
    b+=ringseg(c,c,64,3,8,26,-i*14,GUST,0,0.45)
    for k in range(4):
        a0=i*-30+k*90; pl=arcpts(c,c,4,a0,a0+290,14,62)
        b+=shape(D(ribbon(pl,lambda t:10*math.sin(math.pi*min(1,t*1.05))**0.9*t**0.3+0.4)),GUST if k%2==0 else GUST_L,ck_ink(GUST),1.6,0.92)
    for k in range(3):
        a=i*-50+k*120+20; x,y=P(c,c,a,48+k*5); b+=shape(_leaf(x,y,a-80+i*25,1.1),"#7cbf4a",ck_ink("#7cbf4a"),1)
    b+=circ(c,c,8,fill="#ffffff",stroke=GUST_L,sw=2,op=0.75)
    return svg(170,170,b)
def gust_tempest(i):       # 8 frames, 360x360: wind sucked in (1-2), burst (3), ring of blades flies out and spins (4-8)
    c=180; b=""
    if i<=2:
        rr=[86,56][i-1]
        for k in range(8):
            a0=k*45+i*20; b+=shape(D(ribbon(arcpts(c,c,rr+30,a0,a0+70,8,rr),lambda t:7*lens(t))),GUST_L if k%2 else GUST,ck_ink(GUST),1.4)
        b+=circ(c,c,16+8*i,fill=GUST_L,stroke=ck_ink(GUST),sw=2.5)+circ(c,c,7+3*i,fill="#ffffff")
    elif i==3:
        b+=shape(D(burst(c,c,78,34,10,0,7,0.15)),GUST_L,ck_ink(GUST),3)+circ(c,c,22,fill="#ffffff")
        b+=ringseg(c,c,66,14,4,70,0,GUST,2)
    else:
        t=(i-3)/5; r=66+108*t
        b+=ringseg(c,c,r,16*(1-t)+3,4,70,i*12,GUST,2,0.85*(1-t)+0.15)
        for k in range(10):
            a0=k*36+i*14; b+=shape(D(ribbon(arcpts(c,c,r-18,a0,a0+26,8,r-6),lambda u:(9*(1-t)+3)*lens(u))),GUST_L if k%2 else GUST,ck_ink(GUST),1.6,1-t*0.85)
    return svg(360,360,b)

# ---------------------------------------------------------------- EMBER FRUIT (outlined flame licks, hot cores, smoke)
def _embers(cx,cy,r0,r1,n,seed,op=1):
    rr=random.Random(seed); s=""
    for k in range(n):
        a=rr.uniform(0,360); x,y=P(cx,cy,a,rr.uniform(r0,r1)); q=rr.uniform(1.6,2.8)
        s+=shape(D([(x,y-q*1.4),(x+q,y),(x,y+q*1.4),(x-q,y)]),EMB_Y,EMB_D,0.8)
    return grp(s,op)
def ember_ball(i):         # 4 loop frames, 76x44 fireball facing right
    rr=random.Random(i*5)
    ls=[(52,22+o,180+rr.uniform(-10,10)+o*2.2,ln+rr.uniform(0,8),w,rr.uniform(-4,4)) for o,ln,w in ((-6,24,6),(6,24,6),(0,34,8.5))]
    b=fire(ls,1.5)
    b+=circ(52,22,13.5,fill=EMB,stroke=ck_ink(EMB),sw=1.6)+circ(53.5,21,9.5,fill=EMB_Y)+circ(56,20,4.5,fill=HOT)
    b+=_embers(20,22,0,12,2,i)
    return svg(76,44,b)
def ember_blast(i):        # 6 frames, 130x130 explosion: flash, fireball, breaks to smoke, smoke clears
    c=65; b=""
    if i==1: b+=shape(D(burst(c,c,30,13,8,10,1)),HOT,EMB,2.5)
    elif i<=3:
        ro=[0,0,48,60][i]; b+=shape(D(burst(c,c,ro,ro*0.66,12,i*9,i,0.25)),EMB,ck_ink(EMB),2.2)
        b+=shape(D(burst(c,c,ro*0.7,ro*0.48,10,i*13,i+5,0.25)),EMB_Y)+circ(c,c,[0,0,15,9][i],fill=HOT)
        b+=_embers(c,c,ro*0.9,ro+8,6,i)
    else:
        t=(i-3)/3; rr=random.Random(12)
        cs=[(x,y,(17-3*t)+rr.uniform(-2,3)) for x,y in (P(c,c,a+rr.uniform(-12,12),18+16*t) for a in range(0,360,45))]
        b+=cloud(cs,shade(SMOKE,1.25+0.2*t),2,0.95-0.35*t)
        if i==4: b+=fire([(c+dx,c+dy,a,14,5) for dx,dy,a in ((-8,4,-120),(9,-3,-60),(0,9,-90))],1.4)
        b+=_embers(c,c,30,50+10*t,5,i,1-t*0.6)
    return svg(130,130,b)
def ember_patch(i):        # 4 loop frames, 56x56 burning ground patch
    rr=random.Random(i*17)
    b='<ellipse cx="28" cy="34" rx="22" ry="13" fill="%s" opacity="0.45"/><ellipse cx="28" cy="35" rx="15" ry="8" fill="%s" opacity="0.35"/>'%(SCORCH,EMB_D)
    b+=fire([(x+rr.uniform(-2,2),39+abs(x-28)*-0.15,-90+rr.uniform(-16,16),ln+rr.uniform(0,9),4.6,rr.choice((-1,1))*rr.uniform(2,5)) for x,ln in ((15,13),(24,20),(33,17),(41,11))],1.3)
    return svg(56,56,b+_embers(28,22,4,18,2,i))
def ember_wrap(i):         # 4 loop frames, 100x100 flame aura during Flame Step
    rr=random.Random(i*23)
    return svg(100,100,fire([(*P(50,50,a,16),a,24+rr.uniform(0,10),6,rr.uniform(5,10)) for a in (k*45+rr.uniform(-8,8)+i*9 for k in range(8))],1.4,0.8))
def ember_ring(i):         # 7 frames, 270x270 expanding flame ring
    t=i/7; c=135; r=28+100*t; rr=random.Random(i*29)
    b=circ(c,c,r*0.92,stroke=SCORCH,sw=14*(1-t)+4,op=0.22)
    ls=[]
    for k in range(20):
        a=k*18+rr.uniform(-4,4); x,y=P(c,c,a,r); ls.append((x,y,a+16,20+18*(1-t)+rr.uniform(0,6),9*(1-t)+3.6,rr.uniform(4,9)))
    b+=fire(ls,1.8,0.95*(1-t*0.7)+0.05)
    return svg(270,270,b)
def ember_warn(i):         # 4 loop frames, 200x200 eruption telegraph: glowing cracks under a turning ring
    c=100; rr=random.Random(3)
    b=circ(c,c,86,fill=EMB,op=0.08+0.05*(i%2))+ringseg(c,c,86,5,10,26,i*12,EMB,1,0.9)
    for k in range(5):
        pl=zigpts(c,c,*P(c,c,k*72+18,40+i*8),4,6,random.Random(k)); b+=line(pl,EMB_D,4.5,0.7)+line(pl,EMB_Y,1.6,0.6+0.1*i)
    b+=circ(c,c,20+i*14,stroke=EMB_Y,sw=2.4,op=0.7)
    return svg(200,200,b)
def ember_pillar(i):       # 8 frames, 230x230 eruption seen from above
    c=115; t=i/8; rr=random.Random(i*41); b=""
    if i==1:
        for k in range(6):
            pl=zigpts(c,c,*P(c,c,k*60+10,62),4,8,random.Random(k+9)); b+=line(pl,EMB_D,5)+line(pl,EMB_Y,2)
        b+=circ(c,c,18,fill=EMB_Y,stroke=EMB_D,sw=2)
    elif i==2: b+=shape(D(burst(c,c,52,22,10,0,2)),HOT,EMB,3)
    elif i<=6:
        g=[0,0,0,0.75,1,1,0.85][i]; ro=96*g
        b+=fire([(*P(c,c,a,26*g),a+rr.uniform(-6,6),ro*0.72+rr.uniform(0,16),11*g+3,rr.uniform(-8,8)) for a in range(0,360,30)],2.6)
        b+=shape(D(burst(c,c,ro*0.6,ro*0.42,12,i*11,i,0.25)),EMB_Y)+circ(c,c,30*(1-t)+10,fill=HOT)
        b+=_embers(c,c,ro*0.9,ro+12,7,i)
    else:
        q=(i-6)/2
        b+=circ(c,c,64+22*q,stroke=SCORCH,sw=12,op=0.4)
        b+=cloud([(*P(c,c,a+rr.uniform(-8,8),54+22*q),22-4*q) for a in range(0,360,30)],shade(SMOKE,1.3+0.2*q),2.2,0.85-0.3*q)
        b+=_embers(c,c,20,70,6,i,1-q*0.5)
    return svg(230,230,b)
def ember_spark(i):        # 4 frames, 16x30 rising ember particle
    o=1-(i-1)/4; q=4.2-(i-1)*0.7
    b=shape(D(wedge((8,13),(8,27-i),3)),EMB,op=0.6*o)+circ(8,10,q+2.4,fill=EMB,op=0.35*o)
    return svg(16,30,b+shape(D([(8,10-q*1.3),(8+q,10),(8,10+q*1.3),(8-q,10)]),EMB_Y,EMB_D,0.9,o))

# ---------------------------------------------------------------- VOLT FRUIT (tapered bolts, white-hot cores, scorch)
def volt_bolt(i):          # 3 loop frames, 76x30 projectile facing right
    rr=random.Random(i*3); pl=zigpts(4,15,66,15,6,7,rr)
    b=bolt(pl,lambda t:2.4+5.6*t,1.2)
    k=rr.randint(2,4); x,y=pl[k]; b+=bolt([(x,y),P(x,y,rr.choice((150,210)),12)],lambda t:2.6*(1-t)+0.3,1,core=None)
    return svg(76,30,b+shape(D(burst(67,15,9,3.6,6,i*20,i)),VOLT_W,VOLT_D,1.2))
def volt_burst(i):         # 4 frames, 80x80 spark burst
    c=40; rr=random.Random(i*11); b=""
    if i==1: return svg(80,80,shape(D(burst(c,c,19,6,8,0,1,0.15)),"#ffffff",VOLT,2))
    t=(i-1)/3
    if i==2: b+=shape(D(burst(c,c,22,9,8,22,2)),VOLT,ck_ink(VOLT),1.8)+circ(c,c,6,fill="#ffffff")
    for k in range(6):
        a=k*60+rr.uniform(-12,12); r0=8+10*t
        b+=bolt(zigpts(*P(c,c,a,r0),*P(c,c,a,r0+16+6*t),3,3.5,rr),lambda u:3.6*(1-u)+0.4,1,core=None,op=1-t*0.6)
    return svg(80,80,b)
def volt_flash(i):         # 5 frames, 130x130 flash-step burst
    c=65; t=(i-1)/4; rr=random.Random(i*5); b=""
    if i==1: b+=shape(D(star4(c,c,54,0.16))+" "+D(star4(c,c,32,0.2,22.5)),VOLT_W,VOLT,2.6)+circ(c,c,12,fill="#ffffff")
    else:
        r=30+26*t
        b+=ringseg(c,c,r,10*(1-t)+2,5,56,i*17,VOLT,1.4,1-t*0.7)
        if i==2: b+=shape(D(star4(c,c,34,0.2,10)),VOLT_W,VOLT,2)
        for k in range(5):
            a=k*72+i*9; b+=bolt(zigpts(*P(c,c,a,r-4),*P(c,c,a+8,r+16),3,4,rr),lambda u:3.4*(1-u)+0.4,1,core=None,op=1-t*0.8)
    return svg(130,130,b)
def volt_segment(i):       # 4 frames, 100x30, left end at (0,15): stretched to the target distance
    o=[1,1,0.7,0.35][i-1]; rr=random.Random(i*19); pl=zigpts(0,15,100,15,7,9,rr)
    return svg(100,30,bolt(pl,lambda t:(6 if i<3 else 3.8)*lens(t)+1.4,1.2,op=o))
def volt_strike(i):        # 6 frames, 120x320, impact point at (60,280): reticle (1-2), bolt (3-4), scorch + sparks (5-6)
    rr=random.Random(i*7); c=(60,280); b=""
    if i<=2:
        r=18+7*i; b+=ringseg(*c,r,3.4,4,60,i*20,VOLT,1,0.9)
        b+=shape(" ".join(D(wedge(P(*c,a,r+12),P(*c,a,r+2),5)) for a in (45,135,225,315)),VOLT,ck_ink(VOLT),1)+circ(*c,4,fill=VOLT_W,stroke=VOLT_D,sw=1)
    elif i<=4:
        pl=zigpts(60+rr.uniform(-18,18),0,60,280,9,15,rr)
        b+='<ellipse cx="60" cy="280" rx="34" ry="22" fill="%s" opacity="0.5"/>'%VOLT
        for k in (3,6):
            x,y=pl[k]; b+=bolt(zigpts(x,y,x+rr.choice((-1,1))*rr.uniform(22,36),y+rr.uniform(20,40),3,5,rr),lambda u:4*(1-u)+0.4,1.2,core=None)
        b+=bolt(pl,lambda t:(4+10*t)*(1 if i==3 else 0.7),2.2)
        b+=shape(D(burst(*c,40 if i==3 else 30,16,8,i*10,i)),VOLT_W,VOLT,2.5)
    else:
        q=(i-4)/2
        b+='<ellipse cx="60" cy="282" rx="%.1f" ry="%.1f" fill="#2a2418" opacity="%.2f"/>'%(22+8*q,14+5*q,0.45-0.15*q)
        b+=ringseg(*c,30+20*q,5*(1-q)+1.5,5,50,i*30,VOLT,1,0.9-0.4*q)
        for k in range(6):
            a=k*60+rr.uniform(-10,10); b+=bolt(zigpts(*P(*c,a,14+8*q),*P(*c,a,32+16*q),3,4,rr),lambda u:3*(1-u)+0.4,1,core=None,op=1-0.5*q)
        b+=cloud([(48,272-10*q,6+2*q),(62,266-12*q,7+2*q),(74,274-9*q,5+2*q)],"#8a8478",1.4,0.55-0.2*q)
    return svg(120,320,b)
def volt_aura(i):          # 4 loop frames, 100x100 crackle around the player during Thunder Judgment
    rr=random.Random(i*37); b=""
    for k in range(5):
        a=k*72+rr.uniform(-20,20); b+=bolt(zigpts(*P(50,50,a,22),*P(50,50,a+rr.uniform(-15,15),42),3,5,rr),lambda t:3.4*lens(t)+0.5,1.1,core=None)
    return svg(100,100,b)

# ---------------------------------------------------------------- PEBBLE FRUIT (cel-shaded stone, dust clouds, cracked earth)
def _slab(cx,cy,sx,sy,col,rr,lw=2):
    pts=[(cx-sx+rr.uniform(-2,2),cy-sy),(cx+sx+rr.uniform(-2,2),cy-sy-2),(cx+sx+3,cy+sy),(cx-sx-2,cy+sy+1)]
    ax,ay=cx-sx*0.5,cy-sy*0.6; lit=[(ax+(x-ax)*0.72,ay+(y-ay)*0.72) for x,y in pts]
    return shape(D(pts),shade(col,0.8))+shape(D(lit),shade(col,1.1))+shape(D(pts),"none",ck_ink(col),lw)
def pebble_shot(i):        # 4 loop frames, 60x44 tumbling rock + dust speed wedges
    b=shape(" ".join(D(wedge((24,y),(3,y),w)) for y,w in ((14,3.4),(22,5),(30,3.4))),DUST,ck_ink(DUST),1,0.85)
    return svg(60,44,b+stone(38,22,14,5,rot=i*90))
def pebble_dust(i):        # 5 frames, 110x110 dust cloud + flying chips
    t=i/5; rr=random.Random(3); c=55
    b=cloud([(*P(c,c,k*60+rr.uniform(-10,10),8+24*t),12*(1-t)+9) for k in range(6)],DUST,1.8,0.9*(1-t)+0.15)
    for k in range(5):
        x,y=P(c,c,k*72+20,10+38*t); b+=stone(x,y,4.2,k,i*30,lw=1.2,n=5,crack=False)
    return svg(110,110,grp(b,1-t*0.5))
def pebble_wall(i):        # 6 rise frames, 70x140: wall perpendicular to the cast direction (long along costume Y)
    h=[0.15,0.35,0.6,0.85,1.0,1.0][i-1]; rr=random.Random(77)
    b='<ellipse cx="35" cy="70" rx="%.1f" ry="%.1f" fill="#3a2a1a" opacity="0.3"/>'%(18+6*h,52+12*h)
    for k in range(5):     # stacked slabs rising out of the ground
        cy=22+k*24; b+=_slab(35,cy,12*h+4,11*h+2,PEB if k%2 else PEB_M,rr)
        if h>0.6:
            x0=35+rr.uniform(-6,6); b+=line([(x0,cy-9),(x0+rr.uniform(-4,4),cy-2),(x0+rr.uniform(-5,5),cy+4)],ck_ink(PEB_M),1.3)
    if i<=4: b+=cloud([(*P(35,70,k*60+i*15,34+i*8),6-i*0.5) for k in range(6)],DUST,1.4,0.8-0.12*i)
    return svg(70,140,b)
def pebble_crumble(i):     # 4 frames, 70x140
    t=i/4; rr=random.Random(i*5); b=""
    b+=cloud([(35+rr.uniform(-14,14),20+k*20+10*t,10+4*t) for k in range(6)],DUST,1.6,0.55*(1-t)+0.05)
    for k in range(9):
        b+=stone(35+rr.uniform(-20,20),18+k*13+rr.uniform(-3,3)+16*t,7*(1-t*0.5),k+i,rr.uniform(0,360),PEB_M if k%2 else PEB,1.4,5,False)
    return svg(70,140,grp(b,1-t*0.55))
def _cracks(cx,cy,r,n,w,seed,op,col="#2e2418"):
    rr=random.Random(seed); s=""
    for k in range(n):
        a=k*360/n+rr.uniform(-8,8); s+=D(ribbon(zigpts(cx,cy,*P(cx,cy,a,r*rr.uniform(0.8,1.05)),5,6,random.Random(k+seed)),lambda t:w*(1-t)+0.4))+" "
    return shape(s,col,op=op)
def pebble_quake(i):       # 7 frames, 290x290 cracked earth radial slam
    t=i/7; c=145; r=24+110*min(1,t*1.4)
    b=shape(D(burst(c,c,r,r*0.9,14,0,11,0.12)),"#5a4a32",op=0.28*(1-t)+0.06)
    b+=_cracks(c,c,r,12,6*(1-t)+2.2,11,0.9-0.5*t)
    b+=ringseg(c,c,r,9*(1-t)+3,7,44,i*5,DUST,1.6,0.85*(1-t)+0.1)
    for k in range(8):
        a=k*45+i*4; x,y=P(c,c,a,r*0.84); b+=grp(stone(x,y-10*math.sin(t*math.pi),8*(1-t*0.6),k,i*25,lw=1.6,n=6,crack=False),1-t*0.6)
    return svg(290,290,b)
def pebble_shadow(i):      # 4 frames, 200x200 slam target shadow (grows as the fist falls)
    r=30+12*i
    b='<ellipse cx="100" cy="100" rx="%d" ry="%d" fill="#1a140c" opacity="%.2f"/>'%(r,r,0.18+0.06*i)+ringseg(100,100,85,3.4,8,30,i*8,PEB_D,0,0.85)
    return svg(200,200,b+shape(" ".join(D(wedge(P(100,100,a,98),P(100,100,a,86-2*i),7)) for a in (0,90,180,270)),PEB,ck_ink(PEB),1.2))
def _fist(c=120):
    """giant stone fist seen from above, knuckles toward +x"""
    b=stone(106,c,42,9,0,PEB_M,3,9,False)
    rr=random.Random(4)
    for k in range(4): b+=_slab(141+abs(k-1.5)*-2,c-28+k*18.5,10,8,PEB,rr,2.2)
    b+=_slab(120,c+40,16,6,PEB_M,rr,2.2)                        # thumb folded along the side
    return b+line([(88,c-6),(104,c-14),(118,c-8)],ck_ink(PEB_M),2.2)+line([(84,c+14),(98,c+20)],ck_ink(PEB_M),2)
def pebble_fist(i):        # 7 frames, 240x240: giant stone fist slams down (top-down), then crater
    c=120; b=""
    if i<=3:               # falling: big fist shrinking toward the ground + zoom lines
        s=[1.6,1.3,1.08][i-1]
        b+=shape(" ".join(D(wedge(P(c,c,a,119),P(c,c,a,84+6*i),7)) for a in range(15,360,30)),"#ffffff",op=0.5)
        b+='<g transform="translate(%d %d) scale(%.2f) translate(-%d -%d)">%s</g>'%(c,c,s,c,c,_fist())
    else:
        t=(i-4)/3
        b+=shape(D(burst(c,c,62+28*t,52+24*t,12,0,4,0.1)),"#3a2e20",op=0.45*(1-t)+0.15)
        b+=_cracks(c,c,64+40*t,10,5,20,0.95-0.4*t,"#2a2014")
        b+=cloud([(*P(c,c,k*36+10,52+44*t),17*(1-t)+11) for k in range(10)],DUST,2,0.7*(1-t)+0.12)
        if i==4: b+=shape(D(burst(c,c,96,58,12,15,8,0.15)),"none","#ffffff",4,0.8)+_fist()
        else:
            for k in range(6):
                x,y=P(c,c,k*60+15,14+30*t); b+=grp(stone(x,y,16*(1-t*0.4),k+30,k*40,PEB_M if k%2 else PEB,2,6),1-t*0.7)
    return svg(240,240,b)
def pebble_chunk(i):       # 4 frames, 24x24 flying debris
    return svg(24,24,stone(12,12,8,6,i*40,lw=1.4,n=6,crack=False))

# ---------------------------------------------------------------- casting flare on the avatar (6 frames, 128x128, per fruit)
def _glyph(f,x,y,s,i):
    """small element sign gathered in the casting hand"""
    rr=random.Random(i*7+f)
    if f==1: return "".join(shape(D(ribbon(arcpts(x,y,3*s,a,a+200,8,8*s),lambda t:2.6*s*head(1-t))),GUST if a else GUST_L,ck_ink(GUST),1) for a in (0,180))
    if f==2: return fire([(x+dx*s,y,-90+dx*8,9*s+rr.uniform(0,3),3*s,rr.uniform(-2,2)) for dx in (-4,0,4)],1)
    if f==3: return "".join(bolt(zigpts(x,y,*P(x,y,a+rr.uniform(-15,15),11*s),3,2.4,rr),lambda t:2.4*(1-t)+0.3,0.9,core=None) for a in (-40,40,180))
    return "".join(stone(*P(x,y,a+i*30,8*s),2.8*s,k,i*40,lw=1,n=5,crack=False) for k,a in enumerate((0,120,240)))+circ(x,y,4*s,fill=DUST,op=0.6)
def cast_flare(f,i):
    col=FRUIT_COL[f]; t=i/6; s=[0.6,0.85,1.05,1.15,1.05,0.9][i-1]; o=[0.8,1,1,1,0.65,0.3][i-1]; b=""
    for hy in (49,81):     # both hands (avatar hands at (43,17)/(43,47) in 64 space -> +32 offset)
        b+=circ(75,hy,7*s+2,fill=col,op=0.35)+_glyph(f,75,hy,s,i)
    b+=ringseg(64,64,30+18*t,3*(1-t)+1,3,80,i*25,col,0,0.8*(1-t))
    return svg(128,128,grp(b,o))

# ---------------------------------------------------------------- HUD art
FRUIT_ICON={  # 50x50 icon bodies, original glyphs per move
 (1,1):'<path d="M18 9 A18 18 0 0 1 18 41 A12 16 0 0 0 18 9Z" fill="%s"/><path d="M8 18 q6 -3 10 0 M6 32 q6 3 12 0" stroke="%s" stroke-width="2" fill="none"/>'%(GUST,GUST_L),
 (1,2):'<path d="M6 25 H34 M10 17 H30 M10 33 H28" stroke="%s" stroke-width="3" stroke-linecap="round"/><circle cx="38" cy="25" r="6" fill="%s"/>'%(GUST,GUST_L),
 (1,3):''.join('<path d="M25 25 %s" stroke="%s" stroke-width="2.6" fill="none"/>'%(" ".join("L%.1f %.1f"%P(25,25,k*120+s*30,2+s*2.4) for s in range(1,8)),GUST if k%2 else GUST_L) for k in range(3)),
 (1,4):'<circle cx="25" cy="25" r="15" fill="none" stroke="%s" stroke-width="4"/><circle cx="25" cy="25" r="8" fill="none" stroke="%s" stroke-width="2"/><path d="M25 4 v6 M25 40 v6 M4 25 h6 M40 25 h6" stroke="%s" stroke-width="2.4"/>'%(GUST,GUST_L,GUST),
 (2,1):'<path d="%s" fill="%s"/><circle cx="31" cy="25" r="9" fill="%s"/><circle cx="33" cy="25" r="4.5" fill="#fffbe0"/>'%(tongue(31,25,180,24,8),EMB,EMB_Y),
 (2,2):''.join('<path d="%s" fill="%s"/>'%(tongue(x,38,-90,14,4.5),EMB if x%2 else EMB_Y) for x in (11,19,27,35))+'<path d="M8 22 H40" stroke="%s" stroke-width="2.4" stroke-linecap="round"/>'%EMB_D,
 (2,3):'<circle cx="25" cy="25" r="13" fill="none" stroke="%s" stroke-width="4"/>'%EMB+''.join('<path d="%s" fill="%s"/>'%(tongue(*P(25,25,a,13),a,7,3),EMB_Y) for a in range(0,360,45)),
 (2,4):''.join('<path d="%s" fill="%s"/>'%(tongue(25,30,a,18,5.5),EMB if a%60 else EMB_D) for a in range(-150,-20,26))+'<circle cx="25" cy="30" r="7" fill="%s"/>'%EMB_Y,
 (3,1):'<path d="M6 25 L16 19 L22 27 L31 18 L38 25 L44 21" stroke="%s" stroke-width="3.6" fill="none" stroke-linejoin="round"/>'%VOLT,
 (3,2):'<path d="M27 7 L16 27 H25 L20 43 L35 20 H26 Z" fill="%s" stroke="%s" stroke-width="1.5"/>'%(VOLT,VOLT_D),
 (3,3):'<circle cx="10" cy="34" r="4" fill="%s"/><circle cx="25" cy="16" r="4" fill="%s"/><circle cx="40" cy="32" r="4" fill="%s"/><path d="M10 34 L15 26 L19 27 L25 16 L30 25 L34 23 L40 32" stroke="%s" stroke-width="2.4" fill="none"/>'%(VOLT_W,VOLT_W,VOLT_W,VOLT),
 (3,4):'<path d="M18 4 L13 20 L20 20 L15 34 M34 8 L29 22 L36 22 L31 36" stroke="%s" stroke-width="3" fill="none" stroke-linejoin="round"/><ellipse cx="25" cy="41" rx="15" ry="4" fill="none" stroke="%s" stroke-width="2"/>'%(VOLT,VOLT_W),
 (4,1):poly(rock(26,25,12,5),PEB_M,stroke=PEB_D,sw=2)+'<path d="M5 20 h8 M5 28 h6" stroke="%s" stroke-width="2"/>'%DUST,
 (4,2):''.join(poly([(14+k*0.6,8+k*11),(36,6+k*11),(37,16+k*11),(13,18+k*11)],PEB if k%2 else PEB_M,stroke=PEB_D,sw=1.6) for k in range(4)),
 (4,3):'<circle cx="25" cy="25" r="16" fill="none" stroke="%s" stroke-width="2.6"/>'%PEB_D+''.join(path(zig(25,25,*P(25,25,a,17),3,3,random.Random(a)),stroke="#2e2418",sw=2) for a in range(0,360,60))+poly(rock(25,25,6,2),PEB_M),
 (4,4):poly(rock(25,22,15,9,9),PEB_M,stroke=PEB_D,sw=2.4)+''.join(poly([(32,12+k*7),(40,13+k*7),(40,18+k*7),(32,17+k*7)],PEB,stroke=PEB_D,sw=1.2) for k in range(3))+'<path d="M8 44 L16 38 M42 44 L34 38" stroke="%s" stroke-width="2"/>'%PEB_D,
}
def move_slot(f,m,ready):
    """50x50 Z/X/C/V slot. f=0: no fruit eaten."""
    key="ZXCV"[m-1]; col=FRUIT_COL.get(f,"#6b5a3a")
    b='<rect x="2" y="2" width="46" height="46" rx="8" fill="%s" stroke="%s" stroke-width="%s"/>'%("#1c1a16" if ready else "#14110c",col if (ready and f) else "#5a5040",2.6 if ready else 2)
    if f: b+='<g opacity="%s">%s</g>'%("1" if ready else "0.45",FRUIT_ICON[(f,m)])
    b+='<rect x="2" y="2" width="15" height="15" rx="4" fill="#000" opacity="0.7"/>'+txt(9.5,14,key,11,"#ffffff" if f else "#777",extra='font-weight="bold"')
    return svg(50,50,b)
def cd_overlay(k):
    """cooldown shade, k = 0..10 tenths remaining (rect drains top-down)"""
    if k<=0: return svg(50,50,'')
    h=46*k/10
    return svg(50,50,'<rect x="2" y="%.1f" width="46" height="%.1f" rx="6" fill="#000" opacity="0.62"/>'%(48-h,h))
HAKI_COL={1:OBS,2:"#5a6270",3:CONQ}
def haki_icon(h,state,lock_label=""):
    """30x30 round Haki badge. h 1 Observation (Q), 2 Armament (F), 3 Conqueror's (R). state 0 locked, 1 ready, 2 active."""
    col=HAKI_COL[h]; key="QFR"[h-1]
    b=circ(15,15,13,fill="#14110c" if state!=2 else col,stroke=col if state else "#4a4438",sw=2.2,op=0.92)
    if h==1: g='<path d="M6 15 Q15 7 24 15 Q15 23 6 15Z" fill="%s"/><circle cx="15" cy="15" r="3.2" fill="%s"/>'%(OBS_L if state else "#555","#0b3f66" if state else "#333")
    elif h==2: g='<path d="M10 22 L10 12 Q10 8 14 8 L18 8 Q22 8 22 12 L22 22 Z" fill="%s" stroke="%s" stroke-width="1.6"/>'%(ARM if state else "#3a3a3a",ARM_R if state else "#555")
    else: g=path(zig(15,5,15,25,4,5,random.Random(2)),stroke="#ff6a84" if state else "#555",sw=2.6)+circ(15,15,8,stroke="#ff6a84" if state else "#555",sw=1.4)
    b+=g
    if state==0: b+='<rect x="0" y="19" width="30" height="11" rx="3" fill="#000" opacity="0.75"/>'+txt(15,28,lock_label,8.5,"#f2c14e",extra='font-weight="bold"')
    else: b+=circ(25,25,5.5,fill="#000",op=0.8)+txt(25,28.5,key,8.5,"#ffffff",extra='font-weight="bold"')
    return svg(30,30,b)
def haki_cd(k):
    if k<=0: return svg(30,30,'')
    a=360*k/10; x,y=P(15,15,-90+a,13)
    large=1 if a>180 else 0
    if k>=10: return svg(30,30,circ(15,15,13,fill="#000",op=0.6))
    return svg(30,30,'<path d="M15 15 L15 2 A13 13 0 %d 1 %.2f %.2f Z" fill="#000" opacity="0.6"/>'%(large,x,y))
