# ================= SUNKEN CROWN v0.7: Haki + fruit animation frames (original vector art) =================
# Palette from the reference pack: Observation #48b8ff, Armament #222831 + crimson rim, Conqueror #b62042,
# Gust #40d7d1, Ember #ff8a27 (yellow core), Volt #ffe34d, Pebble #9aabbb.
# Every directional costume faces RIGHT (Scratch direction 90); the game points it.
import math, random
from lib import svg, txt, SCR_W, SCR_H

OBS="#48b8ff"; OBS_L="#bfe6ff"; ARM="#222831"; ARM_R="#e0283c"; CONQ="#b62042"; CONQ_D="#3a0612"
GUST="#40d7d1"; GUST_L="#c8fbf6"; EMB="#ff8a27"; EMB_Y="#ffd84a"; EMB_D="#c2410c"
VOLT="#ffe34d"; VOLT_W="#fffbe0"; VOLT_D="#b8860b"; PEB="#9aabbb"; PEB_M="#7d8a96"; PEB_D="#4a5560"; DUST="#d9cfb8"
FRUIT_COL={1:GUST,2:EMB,3:VOLT,4:PEB}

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
def ring_ticks(cx,cy,r,n,ln,rot,col,sw,op):
    return "".join(path("M%.1f %.1f L%.1f %.1f"%(P(cx,cy,rot+i*360/n,r)+P(cx,cy,rot+i*360/n,r+ln)),stroke=col,sw=sw,op=op) for i in range(n))

# ---------------------------------------------------------------- OBSERVATION HAKI (blue pulse / afterimage / dodge)
def obs_pulse(i):          # 8 frames, 320x320, activation ring
    t=i/8; r=20+t*140; b=""
    b+=circ(160,160,r,stroke=OBS,sw=12*(1-t)+2,op=0.9*(1-t)+0.1)
    b+=circ(160,160,r*0.72,stroke=OBS_L,sw=4*(1-t)+1,op=0.7*(1-t))
    b+=ring_ticks(160,160,r+6,16,8+6*(1-t),i*7,OBS_L,2,0.8*(1-t)+0.1)
    if i<=4:   # opening eye sigil
        o=1-(i-1)/4; e=14+i*3
        b+=path("M%.1f 160 Q160 %.1f %.1f 160 Q160 %.1f %.1f 160Z"%(160-e*1.8,160-e,160+e*1.8,160+e,160-e*1.8),fill=OBS,op=0.55*o)
        b+=circ(160,160,e*0.45,fill="#ffffff",op=0.9*o)+circ(160,160,e*0.22,fill="#0b3f66",op=o)
    return svg(320,320,b)
def obs_aura(i):           # 4 loop frames on the avatar (128x128): rotating sense ring + glowing eyes
    b=circ(64,64,40,stroke=OBS,sw=2.2,op=0.55,extra='stroke-dasharray="10 7" transform="rotate(%d 64 64)"'%(i*22))
    b+=circ(64,64,46,stroke=OBS_L,sw=1,op=0.25+0.1*(i%2))
    g=[2.4,3.0,3.6,3.0][i-1]
    for ey in (60.6,67.4): b+=circ(73.8,ey,g+1.6,fill=OBS,op=0.45)+circ(73.8,ey,g*0.55,fill="#ffffff",op=0.95)
    return svg(128,128,b)
def afterimage(i):         # 4 frames: blue ghost of the player silhouette
    o=[0.75,0.55,0.35,0.18][i-1]; b=""
    b+='<ellipse cx="32" cy="32" rx="12" ry="19" fill="%s" opacity="%.2f"/>'%(OBS,o)
    b+=circ(34,32,10,fill=OBS_L,op=o)+circ(43,17,5,fill=OBS_L,op=o)+circ(43,47,5,fill=OBS_L,op=o)
    b+='<ellipse cx="32" cy="32" rx="14" ry="21" fill="none" stroke="#ffffff" stroke-width="1.5" opacity="%.2f"/>'%(o*0.8)
    return svg(64,64,b)
def dodge_streak(i):       # 4 frames, 90x50, speed lines behind the dodge
    o=1-(i-1)/4; b=""
    for k,(y,ln) in enumerate(((14,60),(25,80),(36,56))):
        x0=8+(i-1)*10; b+=path("M%d %d L%d %d"%(x0,y,x0+ln-(i-1)*12,y),stroke=OBS if k!=1 else "#ffffff",sw=4-k%2*1.5,op=o)
    return svg(90,50,b)
def dodge_txt():
    return svg(110,34,txt(55,25,"DODGE!",22,"#ffffff",font="Marker",stroke="#0b3f66",sw=6))
def obs_mark(i):           # 4 frames: blue sensing chevron floating above a sensed enemy
    dy=[0,-2,-3,-2][i-1]; b=""
    b+=path("M8 %.1f L18 %.1f L28 %.1f"%(10+dy,20+dy,10+dy),stroke=OBS,sw=4.5,op=0.95)
    b+=path("M11 %.1f L18 %.1f L25 %.1f"%(4+dy,11+dy,4+dy),stroke=OBS_L,sw=2.4,op=0.7)
    return svg(36,28,b)

# ---------------------------------------------------------------- ARMAMENT HAKI (charcoal coat + restrained crimson glint)
def _coat_arm(prog,sword=False,glint=None,flash=0.0):
    """prog 0..1 coats shoulders -> forearms -> fists (-> blade)."""
    b=""
    for sy,fy in ((15,17),(49,47)):
        # forearm streak from shoulder to fist
        p=min(1,prog*1.6); ex=32+(43-32)*p; ey=sy+(fy-sy)*p
        if prog>0: b+=path("M32 %d L%.1f %.1f"%(sy,ex,ey),stroke=ARM,sw=6,op=0.92)
        if prog>0.55:
            r=5.6*min(1,(prog-0.55)/0.45)
            b+=circ(43,fy,r,fill=ARM,op=0.97)
            b+=path("M%.1f %.1f A%.1f %.1f 0 0 1 %.1f %.1f"%(43-r*0.7,fy-r*0.7,r,r,43+r*0.7,fy-r*0.7+0.01),stroke=ARM_R,sw=1.3,op=0.85)
    if sword and prog>0.8:
        q=min(1,(prog-0.8)/0.2)
        b+=path("M44 49 L%.1f %.1f"%(44+18*q,49+9*q),stroke=ARM,sw=4.6,op=0.95)
        b+=path("M45 48 L%.1f %.1f"%(44+17*q,48+8.5*q),stroke=ARM_R,sw=1.1,op=0.8)
    if glint is not None:  # a small crimson highlight travelling over the coat
        gx,gy=[(36,16),(43,17),(36,48),(43,47)][glint]
        if sword and glint==3: gx,gy=(56,55)
        b+=circ(gx,gy,2.6,fill=ARM_R,op=0.9)+circ(gx,gy,1.1,fill="#ffd0d6",op=0.9)
    if flash>0: b+=circ(43,17,9,stroke=ARM_R,sw=2,op=flash)+circ(43,47,9,stroke=ARM_R,sw=2,op=flash)
    return svg(64,64,b)
def arm_activate(i,sword): return _coat_arm(i/5,sword,flash=0.9 if i==5 else 0)   # 5 frames
def arm_loop(i,sword): return _coat_arm(1,sword,glint=i-1)                        # 4 loop frames
def arm_burst(i):          # 6 frames, 180x180: dark pressure converging on the player, crimson sparks
    t=i/6; r=80-62*t; b=""
    b+=circ(90,90,r,stroke=ARM,sw=10*(1-t)+3,op=0.75)
    b+=circ(90,90,r+10,stroke="#4a5160",sw=2,op=0.5*(1-t))
    for k in range(8):
        a=k*45+i*11; p1=P(90,90,a,r+4); p2=P(90,90,a,r+16-8*t)
        b+=path("M%.1f %.1f L%.1f %.1f"%(p1+p2),stroke=ARM_R,sw=2.2,op=0.9 if (k+i)%2 else 0.4)
    if i>=5: b+=circ(90,90,22,stroke=ARM_R,sw=3,op=0.8)
    return svg(180,180,b)
def arm_spark(i):          # 4 frames, 70x70: coated-hit impact (black burst with crimson rim)
    t=i/4; r1=10+18*t; b=""
    pts=[]
    for k in range(16):
        pts.append(P(35,35,k*22.5+i*6,r1*(1.0 if k%2==0 else 0.45)))
    b+=poly(pts,ARM,stroke=ARM_R,sw=2.2,op=1-t*0.6)
    b+=circ(35,35,5*(1-t)+1,fill="#ffffff",op=0.9*(1-t))
    return svg(70,70,b)

# ---------------------------------------------------------------- CONQUEROR'S HAKI (dark red shockwave)
def conq_wave(i):          # 8 frames, 500x500
    t=i/8; r=30+215*t; rr=random.Random(i*31); b=""
    b+=circ(250,250,r,stroke=CONQ_D,sw=22*(1-t)+4,op=0.65*(1-t)+0.15)
    b+=circ(250,250,r,stroke=CONQ,sw=8*(1-t)+2,op=0.9*(1-t)+0.1)
    b+=circ(250,250,r*0.8,stroke=CONQ,sw=2,op=0.5*(1-t))
    for k in range(10):   # black-red crackles riding the wave
        a=k*36+rr.uniform(-8,8); x1,y1=P(250,250,a,r*0.55); x2,y2=P(250,250,a+rr.uniform(-6,6),r+14)
        d=zig(x1,y1,x2,y2,5,9,rr)
        b+=path(d,stroke="#0a0004",sw=5,op=0.85*(1-t)+0.1)+path(d,stroke="#ff4a6a",sw=1.6,op=0.9*(1-t)+0.1)
    if i<=2: b+=circ(250,250,40,fill=CONQ,op=0.5-0.2*i)
    return svg(500,500,b)
def conq_aura(i):          # 4 loop frames for the avatar (128x128)
    rr=random.Random(i*7); b=circ(64,64,34,fill=CONQ,op=0.12)
    for k in range(9):
        a=k*40+rr.uniform(-10,10); x1,y1=P(64,64,a,26); x2,y2=P(64,64,a+rr.uniform(-10,10),46+rr.uniform(-4,8))
        d=zig(x1,y1,x2,y2,3,5,rr)
        b+=path(d,stroke="#14000a",sw=3.6,op=0.8)+path(d,stroke="#ff3a5c",sw=1.3,op=0.9)
    return svg(128,128,b)
def conq_flash():          # full-screen vignette, stage-sized (rotation centre = stage centre)
    return svg(SCR_W,SCR_H,'<defs><radialGradient id="cf" cx="50%%" cy="50%%" r="70%%"><stop offset="35%%" stop-color="%s" stop-opacity="0"/><stop offset="100%%" stop-color="%s" stop-opacity="0.85"/></radialGradient></defs><rect width="%d" height="%d" fill="url(#cf)"/>'%(CONQ,CONQ_D,SCR_W,SCR_H))
def resist_txt():
    return svg(130,34,txt(65,25,"RESISTS!",22,"#ffb0bf",font="Marker",stroke="#3a0612",sw=6))

# ---------------------------------------------------------------- status: stun / fear / burn
def stun_fx(i,red=False):  # 4 loop frames, 60x40: stars orbiting above the head (red crackle when it's Conqueror's fear)
    b='<ellipse cx="30" cy="20" rx="20" ry="8" fill="none" stroke="%s" stroke-width="1.4" opacity="0.5"/>'%("#ff4a6a" if red else "#ffe680")
    for k in range(3):
        a=math.radians(i*30+k*120); x=30+20*math.cos(a); y=20+8*math.sin(a)
        if red:
            rr=random.Random(i*10+k); b+=path(zig(x-5,y-5,x+5,y+5,3,3,rr),stroke="#ff3a5c",sw=2.4)
        else:
            pts=[P(x,y,-90+j*36,5.5 if j%2==0 else 2.4) for j in range(10)]
            b+=poly(pts,"#ffe34d",stroke="#8a6a10",sw=1)
    return svg(60,40,b)
def burn_fx(i):            # 4 loop frames, 44x44: small flames clinging to a burning enemy
    rr=random.Random(i*13); b=""
    for k in range(4):
        cx=10+k*8+rr.uniform(-2,2); ln=12+rr.uniform(0,9)
        b+=path(tongue(cx,34,-90+rr.uniform(-15,15),ln,4.2),fill=EMB,op=0.85)
        b+=path(tongue(cx,34,-90+rr.uniform(-10,10),ln*0.55,2.2),fill=EMB_Y,op=0.95)
    return svg(44,44,b)

# ---------------------------------------------------------------- GUST FRUIT (teal ribbons, crescent, cyclone)
def gust_crescent(i):      # 4 loop frames, 72x72 crescent blade facing right
    w=[0,2,-1,1][i-1]; b=""
    b+=path("M30 6 A32 32 0 0 1 30 66 A22 30 0 0 0 30 6Z",fill=GUST,op=0.9)
    b+=path("M36 12 A26 26 0 0 1 36 60",stroke=GUST_L,sw=3,op=0.9)
    for k,y in enumerate((20,36,52)):
        b+=path("M%d %d q-8 %d -18 0 t-14 0"%(22-k*2,y,-4-w if k%2 else 4+w),stroke=GUST_L if k==1 else GUST,sw=2.4,op=0.7)
    return svg(72,72,b)
def gust_ribbon(i):        # 4 frames, 60x24 fading trail ribbon
    o=1-(i-1)/4; b=path("M4 12 q12 -%d 26 0 t26 0"%(8-i),stroke=GUST,sw=4-(i-1)*0.7,op=0.8*o)
    b+=path("M10 14 q10 -5 22 0 t20 0",stroke=GUST_L,sw=1.5,op=0.8*o)
    return svg(60,24,b)
def gust_puff(i):          # 5 frames, 100x100 impact swirl
    t=i/5; b=""
    for k in range(3):
        r=10+26*t+k*6; a0=i*35+k*120
        b+=path("M%.1f %.1f A%.1f %.1f 0 0 1 %.1f %.1f"%(P(50,50,a0,r)+(r,r)+P(50,50,a0+200,r)),stroke=GUST if k!=1 else GUST_L,sw=5*(1-t)+1,op=1-t*0.8)
    return svg(100,100,b)
def gust_wrap(i):          # 4 loop frames, 100x100: wind wrapped around the dashing player
    b=""
    for k in range(3):
        a0=i*40+k*120; r=30+k*4
        b+=path("M%.1f %.1f A%.1f %.1f 0 0 1 %.1f %.1f"%(P(50,50,a0,r)+(r,r)+P(50,50,a0+110,r)),stroke=GUST if k%2==0 else GUST_L,sw=3,op=0.85)
    return svg(100,100,b)
def gust_cyclone(i):       # 6 loop frames, 170x170 top-down tornado
    b=circ(85,85,62,fill=GUST,op=0.12)+circ(85,85,62,stroke=GUST,sw=2,op=0.35,extra='stroke-dasharray="6 8"')
    for k in range(4):
        a0=i*-30+k*90; d="M85 85"
        for s in range(1,13):
            x,y=P(85,85,a0+s*24,4+s*4.8); d+=" L%.1f %.1f"%(x,y)
        b+=path(d,stroke=GUST if k%2==0 else GUST_L,sw=4.2-0.4*k,op=0.9)
    b+=circ(85,85,9,fill="#ffffff",op=0.6)
    return svg(170,170,b)
def gust_tempest(i):       # 8 frames, 360x360 expanding ribbon burst
    t=i/8; r=24+150*t; b=circ(180,180,r,stroke=GUST,sw=14*(1-t)+2,op=0.75*(1-t)+0.15)
    for k in range(12):
        a0=k*30+i*12; r1=r-14
        b+=path("M%.1f %.1f A%.1f %.1f 0 0 1 %.1f %.1f"%(P(180,180,a0,r1)+(r1,r1)+P(180,180,a0+20,r1+8)),stroke=GUST_L if k%2 else GUST,sw=5*(1-t)+1.5,op=0.95*(1-t)+0.05)
    if i<=3: b+=circ(180,180,34-8*i,fill="#ffffff",op=0.5)
    return svg(360,360,b)

# ---------------------------------------------------------------- EMBER FRUIT (yellow core, orange flame, embers)
def ember_ball(i):         # 4 loop frames, 76x44 fireball facing right
    rr=random.Random(i*5); b=""
    for k in range(5):
        b+=path(tongue(52,22,180+rr.uniform(-28,28),26+rr.uniform(0,16),8),fill=EMB if k%2 else EMB_D,op=0.85)
    b+=circ(52,22,15,fill=EMB,op=0.95)+circ(55,22,9.5,fill=EMB_Y)+circ(57,21,4.5,fill="#fffbe0")
    return svg(76,44,b)
def ember_blast(i):        # 6 frames, 130x130 explosion
    t=i/6; rr=random.Random(i*9); b=""
    if i<=4:
        for k in range(10):
            b+=path(tongue(65,65,k*36+rr.uniform(-10,10),20+40*t+rr.uniform(0,10),9*(1-t)+3),fill=EMB,op=0.9-0.15*i)
        b+=circ(65,65,26*(1-t)+8,fill=EMB_Y,op=0.95-0.2*t)
    b+=circ(65,65,20+42*t,stroke="#5a2a14" if i>3 else EMB_D,sw=8*(1-t)+2,op=0.6*(1-t)+0.2)
    return svg(130,130,b)
def ember_patch(i):        # 4 loop frames, 56x56 burning ground patch
    rr=random.Random(i*17); b='<ellipse cx="28" cy="30" rx="22" ry="16" fill="#5a2a14" opacity="0.35"/>'
    for k in range(5):
        cx=12+k*8+rr.uniform(-2,2)
        b+=path(tongue(cx,38,-90+rr.uniform(-18,18),14+rr.uniform(0,12),4.6),fill=EMB,op=0.9)
        b+=path(tongue(cx,38,-90+rr.uniform(-10,10),8+rr.uniform(0,5),2.4),fill=EMB_Y,op=0.95)
    return svg(56,56,b)
def ember_wrap(i):         # 4 loop frames, 100x100 flame aura during Flame Step
    rr=random.Random(i*23); b=""
    for k in range(9):
        b+=path(tongue(50,50,k*40+rr.uniform(-10,10)+i*9,30+rr.uniform(0,10),6),fill=EMB if k%2 else EMB_Y,op=0.55)
    return svg(100,100,b)
def ember_ring(i):         # 7 frames, 270x270 expanding flame ring
    t=i/7; r=28+100*t; rr=random.Random(i*29); b=circ(135,135,r,stroke=EMB_D,sw=12*(1-t)+3,op=0.75*(1-t)+0.2)
    for k in range(18):
        a=k*20+rr.uniform(-5,5); x,y=P(135,135,a,r)
        b+=path(tongue(x,y,a+rr.uniform(-15,15),16+12*(1-t),5.2),fill=EMB if k%2 else EMB_Y,op=0.95*(1-t)+0.05)
    return svg(270,270,b)
def ember_warn(i):         # 4 loop frames, 200x200 eruption telegraph
    b=circ(100,100,86,fill=EMB,op=0.08+0.05*(i%2))+circ(100,100,86,stroke=EMB,sw=3.5,op=0.9,extra='stroke-dasharray="12 7" transform="rotate(%d 100 100)"'%(i*12))
    b+=circ(100,100,20+i*14,stroke=EMB_Y,sw=2,op=0.7)
    return svg(200,200,b)
def ember_pillar(i):       # 8 frames, 230x230 eruption seen from above
    t=i/8; rr=random.Random(i*41); b=""
    if i<=6:
        for k in range(14):
            b+=path(tongue(115,115,k*26+rr.uniform(-8,8),35+70*min(1,t*1.6)+rr.uniform(0,20),12*(1-t)+4),fill=EMB if k%3 else EMB_D,op=0.92)
        for k in range(8):
            b+=path(tongue(115,115,k*45+rr.uniform(-10,10),22+40*min(1,t*1.6),7),fill=EMB_Y,op=0.95)
        b+=circ(115,115,34*(1-t)+12,fill="#fffbe0",op=0.9*(1-t)+0.1)
    b+=circ(115,115,40+60*t,stroke="#3a2a22",sw=10*(1-t)+2,op=0.25+0.45*t if i>5 else 0.25)
    return svg(230,230,b)
def ember_spark(i):        # 4 frames, 16x30 rising ember particle
    o=1-(i-1)/4
    return svg(16,30,path("M8 24 L8 %d"%(28-i),stroke=EMB_D,sw=2,op=0.5*o)+circ(8,10,4-(i-1)*0.6,fill=EMB_Y,op=o)+circ(8,10,6-(i-1)*0.6,fill=EMB,op=0.4*o))

# ---------------------------------------------------------------- VOLT FRUIT (sharp zig-zag, white-yellow flash)
def volt_bolt(i):          # 3 loop frames, 76x30 projectile facing right
    rr=random.Random(i*3); d=zig(4,15,70,15,6,8,rr)
    return svg(76,30,path(d,stroke=VOLT_D,sw=7,op=0.6)+path(d,stroke=VOLT,sw=4.2)+path(d,stroke="#ffffff",sw=1.6)+circ(70,15,5,fill=VOLT_W))
def volt_burst(i):         # 4 frames, 80x80 spark burst
    t=i/4; rr=random.Random(i*11); b=circ(40,40,6+20*t,stroke=VOLT,sw=3*(1-t)+1,op=1-t*0.7)
    for k in range(7):
        a=k*51+rr.uniform(-10,10); x1,y1=P(40,40,a,6); x2,y2=P(40,40,a,14+22*t)
        b+=path(zig(x1,y1,x2,y2,3,3,rr),stroke=VOLT if k%2 else "#ffffff",sw=2.4,op=1-t*0.8)
    if i<=2: b+=circ(40,40,10-3*i,fill="#ffffff",op=0.9)
    return svg(80,80,b)
def volt_flash(i):         # 5 frames, 130x130 flash-step burst
    t=i/5; b=circ(65,65,14+48*t,stroke=VOLT,sw=8*(1-t)+1,op=1-t*0.85)
    star=[P(65,65,k*22.5,(40 if k%2==0 else 12)*(1-t*0.6)) for k in range(16)]
    b+=poly(star,VOLT_W,op=0.95*(1-t)+0.05)+circ(65,65,18*(1-t)+3,fill="#ffffff",op=0.95*(1-t))
    return svg(130,130,b)
def volt_segment(i):       # 4 frames, 100x30, left end at (0,15): stretched to the target distance
    o=[1,1,0.7,0.35][i-1]; rr=random.Random(i*19); d=zig(0,15,100,15,7,9,rr)
    return svg(100,30,path(d,stroke=VOLT_D,sw=6,op=0.5*o)+path(d,stroke=VOLT,sw=3.6,op=o)+path(d,stroke="#ffffff",sw=1.3,op=o))
def volt_strike(i):        # 6 frames, 120x320, impact point at (60,280)
    rr=random.Random(i*7); b=""
    if i<=2: b+=circ(60,280,18+6*i,stroke=VOLT,sw=3,op=0.8,extra='stroke-dasharray="6 5"')+circ(60,280,5,fill=VOLT,op=0.8)
    elif i<=4:
        d=zig(60+rr.uniform(-20,20),0,60,280,9,16,rr)
        b+=path(d,stroke=VOLT_D,sw=14,op=0.45)+path(d,stroke=VOLT,sw=8)+path(d,stroke="#ffffff",sw=3)
        b+=circ(60,280,30,fill=VOLT_W,op=0.8)+circ(60,280,46,stroke=VOLT,sw=4,op=0.8)
    else:
        t=(i-4)/2; b+=circ(60,280,30+22*t,stroke=VOLT,sw=5*(1-t)+1,op=0.9-0.4*t)
        for k in range(6):
            a=k*60+rr.uniform(-10,10); x1,y1=P(60,280,a,14); x2,y2=P(60,280,a,34+18*t)
            b+=path(zig(x1,y1,x2,y2,3,4,rr),stroke="#ffffff" if k%2 else VOLT,sw=2.2,op=1-0.5*t)
    return svg(120,320,b)
def volt_aura(i):          # 4 loop frames, 100x100 crackle around the player during Thunder Judgment
    rr=random.Random(i*37); b=""
    for k in range(5):
        a=k*72+rr.uniform(-20,20); x1,y1=P(50,50,a,22); x2,y2=P(50,50,a+rr.uniform(-15,15),40)
        b+=path(zig(x1,y1,x2,y2,3,5,rr),stroke=VOLT,sw=2.4,op=0.9)
    return svg(100,100,b)

# ---------------------------------------------------------------- PEBBLE FRUIT (stone chunks, dust, cracked earth, wall)
def _stone(cx,cy,r,seed,rot=0):
    pts=rock(cx,cy,r,seed); c=(cx,cy)
    pts=[P(c[0],c[1],math.degrees(math.atan2(p[1]-cy,p[0]-cx))+rot,math.hypot(p[0]-cx,p[1]-cy)) for p in pts]
    hi=[(p[0]-r*0.12,p[1]-r*0.14) for p in pts[:4]]
    return poly(pts,PEB_M,stroke=PEB_D,sw=2.4)+path("M"+" L".join("%.1f %.1f"%p for p in hi),stroke=PEB,sw=2.2,op=0.8)
def pebble_shot(i):        # 4 loop frames, 60x44 tumbling rock + speed lines
    b="".join(path("M%d %d L%d %d"%(4,y,18,y),stroke=DUST,sw=2,op=0.6) for y in (14,22,30))
    return svg(60,44,b+_stone(38,22,15,5,rot=i*90))
def pebble_dust(i):        # 5 frames, 110x110 dust + chips
    t=i/5; rr=random.Random(3); b=""
    for k in range(7):
        a=k*51+rr.uniform(-10,10); x,y=P(55,55,a,10+30*t)
        b+=circ(x,y,9*(1-t)+5,fill=DUST,op=0.75*(1-t)+0.1)
    for k in range(5):
        a=k*72+20; x,y=P(55,55,a,8+40*t); b+=poly(rock(x,y,4,k,5),PEB_M,op=1-t)
    return svg(110,110,b)
def pebble_wall(i):        # 6 rise frames, 70x140: wall perpendicular to the cast direction (long along costume Y)
    h=[0.15,0.35,0.6,0.85,1.0,1.0][i-1]; b='<ellipse cx="35" cy="70" rx="%d" ry="%d" fill="#3a2a1a" opacity="0.3"/>'%(18+6*h,52+12*h)
    rr=random.Random(77)
    for k in range(5):     # stacked slabs rising out of the ground
        cy=22+k*24; sx=12*h+4; sy=11*h+2
        pts=[(35-sx+rr.uniform(-2,2),cy-sy),(35+sx+rr.uniform(-2,2),cy-sy-2),(35+sx+3,cy+sy),(35-sx-2,cy+sy+1)]
        b+=poly(pts,PEB_M if k%2 else PEB,stroke=PEB_D,sw=2.2)
        if h>0.6: b+=path("M%.1f %.1f l6 5 l-3 6"%(35-4+k%3*3,cy-sy+3),stroke=PEB_D,sw=1.4)
    if i<=4:
        for k in range(6): x,y=P(35,70,k*60+i*15,40+i*9); b+=circ(x,y,5,fill=DUST,op=0.7-0.12*i)
    if i==6: b+=path("M24 8 L46 6",stroke="#ffffff",sw=1.5,op=0.6)
    return svg(70,140,b)
def pebble_crumble(i):     # 4 frames, 70x140
    t=i/4; rr=random.Random(i*5); b=""
    for k in range(10):
        x=35+rr.uniform(-20,20); y=20+k*11+rr.uniform(-3,3)+16*t
        b+=poly(rock(x,y,7*(1-t*0.5),k+i,5),PEB_M if k%2 else PEB,stroke=PEB_D,sw=1.4,op=1-t*0.7)
    b+='<ellipse cx="35" cy="70" rx="30" ry="62" fill="%s" opacity="%.2f"/>'%(DUST,0.4*(1-t))
    return svg(70,140,b)
def pebble_quake(i):       # 7 frames, 290x290 cracked earth radial slam
    t=i/7; r=24+110*min(1,t*1.4); rr=random.Random(11); b=""
    b+=circ(145,145,r,fill="#5a4a32",op=0.25*(1-t)+0.05)
    for k in range(12):    # radial cracks (fixed seed so they grow consistently)
        a=k*30+rr.uniform(-8,8); x2,y2=P(145,145,a,r)
        b+=path(zig(145,145,x2,y2,5,7,random.Random(k)),stroke="#2e2418",sw=4*(1-t)+1.5,op=0.9-0.5*t)
    b+=circ(145,145,r,stroke=PEB_D,sw=6*(1-t)+1,op=0.8*(1-t)+0.1)
    for k in range(9):     # rocks popping out of the ring
        a=k*40+i*4; x,y=P(145,145,a,r*0.85)
        b+=poly(rock(x,y-10*math.sin(t*math.pi),8*(1-t*0.6),k,6),PEB_M,stroke=PEB_D,sw=1.5,op=1-t*0.6)
        b+=circ(x,y+6,8,fill=DUST,op=0.5*(1-t))
    return svg(290,290,b)
def pebble_shadow(i):      # 4 frames, 200x200 slam target shadow (grows as the fist falls)
    r=30+12*i
    return svg(200,200,'<ellipse cx="100" cy="100" rx="%d" ry="%d" fill="#1a140c" opacity="%.2f"/>'%(r,r,0.18+0.06*i)+
               circ(100,100,85,stroke=PEB_D,sw=3,op=0.8,extra='stroke-dasharray="10 6"'))
def pebble_fist(i):        # 7 frames, 240x240: giant stone fist slams down (top-down), then crater
    b=""
    if i<=3:               # falling: big fist shrinking toward the ground + motion ring
        s=[1.6,1.3,1.08][i-1]; c=120
        b+='<g transform="translate(%d %d) scale(%.2f) translate(-%d -%d)">'%(c,c,s,c,c)
        b+=poly(rock(120,120,40,9,9),PEB_M,stroke=PEB_D,sw=3)
        for k in range(4): b+=poly([(140,88+k*16),(160,92+k*16),(160,104+k*16),(140,102+k*16)],PEB,stroke=PEB_D,sw=2)   # knuckles
        b+=path("M96 104 Q112 96 126 108",stroke=PEB_D,sw=2.4)+'</g>'
        b+=circ(120,120,70*s,stroke="#ffffff",sw=2,op=0.25)
    else:
        t=(i-3)/4; rr=random.Random(4)
        b+=circ(120,120,48+30*t,fill="#3a2e20",op=0.45*(1-t)+0.15)
        for k in range(10):
            a=k*36+rr.uniform(-8,8); x2,y2=P(120,120,a,60+44*t)
            b+=path(zig(120,120,x2,y2,4,6,random.Random(k+20)),stroke="#2a2014",sw=3.6,op=0.95-0.4*t)
        if i==4: b+=circ(120,120,60,fill="#ffffff",op=0.35)
        b+=poly(rock(120,120,34,9,9),PEB_M,stroke=PEB_D,sw=3,op=1-t*0.8)
        for k in range(8): x,y=P(120,120,k*45+10,50+50*t); b+=circ(x,y,14*(1-t)+6,fill=DUST,op=0.6*(1-t)+0.1)
    return svg(240,240,b)
def pebble_chunk(i):       # 4 frames, 24x24 flying debris
    return svg(24,24,poly([P(12,12,a+i*40,7 if k%2 else 9) for k,a in enumerate(range(0,360,60))],PEB_M,stroke=PEB_D,sw=1.5))

# ---------------------------------------------------------------- casting flare on the avatar (6 frames, 128x128, per fruit)
def cast_flare(f,i):
    col=FRUIT_COL[f]; t=i/6; b=""
    for hy in (49,81):     # both hands (avatar hands at (43,17)/(43,47) in 64 space -> +32 offset)
        b+=circ(75,hy,6+8*t,fill=col,op=0.75*(1-t)+0.1)+circ(75,hy,3,fill="#ffffff",op=0.9*(1-t))
    b+=circ(64,64,30+18*t,stroke=col,sw=3*(1-t)+0.5,op=0.8*(1-t))
    return svg(128,128,b)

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
