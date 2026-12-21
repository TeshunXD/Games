# Driftwood Cay v2 — 3200x2400 world, drawn as 12 vector tiles (800x800). All original art.
import math, random
from lib import txt, shade

WW,WH=3200,2400; HW,HH=WW//2,WH//2; TILE=800
COLS,ROWS=WW//TILE,WH//TILE
def S(x,y): return (x+HW, HH-y)
def RR(x1,y1,x2,y2): return (x1+HW, HH-y2, x2-x1, y2-y1)
ISLAND_RX,ISLAND_RY=1450,1050          # walkable island (sand edge)
GRASS_RX,GRASS_RY=1290,900

ITEMS=[]      # (wx1,wy1,wx2,wy2,layer,sortY,markup,over)  over: None, or the world rect where the player counts as under it
SOLIDS=[]     # collision rects (world); built in the COLLISION section from the layout (only tree trunks are added while placing)
WALK_RECTS=[] # extra walkable rects outside the island ellipse (quay, pier)
def add(x1,y1,x2,y2,layer,mk,sorty=None,over=None):
    """over: tall things (roofs, canopies, tents) are also drawn on the overhead layer, shown faded over the player inside that rect"""
    ITEMS.append((x1,y1,x2,y2,layer,(y1 if sorty is None else sorty),mk,over))

def wobble(cx,cy,rx,ry,seed,n=120,amt=0.035):
    rnd=random.Random(seed); ph=[rnd.random()*6.28 for _ in range(5)]
    pts=[]
    for i in range(n):
        a=2*math.pi*i/n
        k=1+amt*sum(math.sin((j+3)*a+ph[j])/(j+1) for j in range(5))+0.015
        pts.append("%.1f,%.1f"%(cx+rx*k*math.cos(a),cy+ry*k*math.sin(a)))
    return " ".join(pts)

# ======================= LAYOUT (world coords, y up) =======================
PLAZA=(-100,-250,135)
ROADS=[  # (points, width, kind) kind: cobble | dirt
 ([(-820,-250),(700,-250)],62,"cobble"),
 ([(-100,-250),(-100,-760)],54,"cobble"),
 ([(-100,-250),(-100,230)],50,"dirt"),
 ([(-720,-525),(420,-525)],44,"cobble"),
 ([(420,-525),(560,-640),(640,-870)],44,"dirt"),
 ([(-100,230),(250,330),(560,420),(760,455)],46,"dirt"),
 ([(-100,230),(-420,330),(-700,420),(-800,440)],46,"dirt"),
 ([(-820,-250),(-1000,-235),(-1160,-215)],40,"dirt"),
]
HOUSES=[  # x1,y1,x2,y2, roof, wall, kind
 (-735,-190,-585,-62,"#d9668a","#f2e3c4","house"),
 (-525,-190,-355,-50,"#4f6fc2","#e8d7b4","sword"),
 (-210,-112,10,48,"#e07a3a","#e6cf9e","tavern"),
 (150,-190,300,-62,"#3fae95","#f2e3c4","house"),
 (345,-190,495,-62,"#5a78c8","#efe0bf","house"),
 (-680,-462,-530,-334,"#3fae95","#efe0bf","house"),
 (-490,-462,-340,-334,"#d9668a","#f2e3c4","house"),
 (250,-462,400,-334,"#e07a3a","#efe0bf","house"),
 (430,-830,580,-712,"#5a78c8","#e8d7b4","harbor"),
 (-880,622,-720,740,"#c23a2a","#e6cf9e","dojo"),
]
FOUNTAIN=(-140,-290,-60,-210)
STALL=(60,-432,180,-380)
SWORD_STAND=(-412,-224,-332,-198); STYLE_STAND=(-920,395,-850,415)   # collision for the new stands (fruit stand reuses STALL)
WELL=(-275,-420,-235,-380)
LIGHTHOUSE=(875,-752,925,-692)
TRAINING=(-960,380,-640,600); DOJO_GATE=(-835,-765)   # x range of the gap in the yard's north fence
DUMMIES=[(-880,520),(-800,540),(-720,520)]
POND=(-250,520,190,115)          # cx,cy,rx,ry
FIELDS=[(-640,-760,-380,-600),(-340,-760,-160,-600)]
CAMP=(740,380,1060,680)
PALISADE=[(740,665,1060,680),(1045,380,1060,680),(740,380,1060,395),(740,520,755,680)]
TENTS=[(790,560,862,620),(930,578,1002,638),(950,420,1022,480)]; TENT_TOP=18   # walkable band behind each tent's peak
TOWER=(985,510,1035,560)
CAMPFIRE=(880,480)
QUAY=(560,-940,900,-860); PIER=(650,-1165,710,-930)
SHIP_POS=(835,-1090)
WRECK=(-1360,-400)
CAMP_CRATES=[(1015,440),(1020,415),(780,630),(800,410),(1010,630)]; CAMP_BARRELS=[(775,600),(1030,470)]; KEEP_OUT=(715,455)
BEACH_FIRE=(-1180,-200); BEACH_CRATE=(-1150,-170); BEACH_BARREL=(-1215,-175)
UMBRELLAS=[(-520,-860),(-260,-910),(120,-930),(-760,-800)]; TARGET=(-680,420)
LAMPS=[(-260,-215),(60,-215),(-260,-290),(60,-290),(-560,-215),(360,-215),(-140,-480),(-60,-480),(-400,-560),(200,-560)]
BARRELS=[(-560,-200),(-345,-200),(310,-200),(-525,-470),(410,-470),(190,-445),(45,-440)]; CRATES=[(205,-440),(-695,-470)]
SIGNS=[(-70,255),(-830,-215),(470,-215)]
ROCKS=[(150,700,215,750),(-640,180,-585,225),(1150,-200,1210,-150),(-1050,-650,-990,-605),(300,850,360,895),(-150,860,-95,900)]
WALK_RECTS+=[QUAY,PIER]
# collision + overhead shapes (3/4 view: a solid is the ground footprint of the thing, never its raised top)
UNDER_M=12   # player body margin: the overhead layer turns on as soon as the body (not just the centre) is under a top
def house_wall_h(y1,y2): return (y2-y1)*0.36          # front wall height in building()
def house_solid(x1,y1,x2,y2): return (x1+4,y1,x2-4,round(y2-house_wall_h(y1,y2)))   # footprint: front wall base back to the roof's far eave
def house_over(x1,y1,x2,y2): return (x1-4-UNDER_M,round(y1+house_wall_h(y1,y2))-2-UNDER_M,x2+4+UNDER_M,y2+2+UNDER_M)   # the roof
def tree_trunk(x,y,r):
    """trunk base under a canopy centred on (x,y): a small box just below the centre (canopy stays walkable)"""
    hw=max(6,r*0.18); return (round(x-hw),round(y-r*0.5),round(x+hw),round(y-r*0.1))
def tree_over(x,y,r): return (round(x-r-6),round(y-r-6),round(x+r+6),round(y+r+6))

# NPCs and spawns (used by game logic)
SPAWN_PT=(-100,-430)
# v0.8: NPCs and shop stands live in game_stage.ACTORS (clickable sprites). Their old spots stay in KEEP_CLEAR below
# so the generated trees/flowers keep exactly the same layout.
OLD_NPC_SPOTS=[(-5,-300),(-440,-228),(-800,412),(120,-352),SHIP_POS]
SPAWNS=[(1,800,450),(1,900,445),(1,1020,600),(1,840,520),(1,970,495),(1,660,430),(1,640,540),(1,700,330),
        (2,-1250,-150),(2,-1180,-300),(2,-1310,-250),(2,-1150,-110),(2,-1290,-40),(3,890,520)]
ZONES=[("Driftwood Village",-100,-330,560),("Bandit Camp",900,530,300),("Whispering Woods",420,180,330),
       ("Raider Beach",-1230,-190,300),("Training Grounds",-800,500,260),("Driftwood Harbor",700,-900,300),("Lily Pond",-250,520,230)]

# ======================= ART HELPERS (svg coords) =======================
def shadow_ellipse(X,Y,rx,ry,op=0.22): return '<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="%.1f" fill="#0b2a10" opacity="%.2f"/>'%(X,Y,rx,ry,op)
def broadleaf(x,y,r,seed,pal=0):
    rnd=random.Random(seed); X,Y=S(x,y)
    pals=[("#2f7d32","#43a047","#66bb6a","#9ccc65"),("#2e6b3a","#3f8f4f","#5fb36b","#a5d6a7"),("#4a7a22","#6a9e2a","#8fc13c","#c5e17a")]
    d,m,l,h=pals[pal]
    o=shadow_ellipse(X+r*0.35,Y+r*0.45,r*1.05,r*0.85,0.25)
    o+='<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="3" fill="#6b4422"/>'%(X-r*0.12,Y,r*0.24,r*0.55)
    blobs=[(rnd.uniform(0,6.28),rnd.uniform(0.45,0.62)) for _ in range(7)]
    for a,k in blobs: o+='<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s"/>'%(X+r*k*math.cos(a),Y+r*k*math.sin(a)*0.9,r*0.55,d)
    o+='<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s"/>'%(X,Y,r*0.78,d)
    for a,k in blobs: o+='<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s"/>'%(X+r*k*0.8*math.cos(a)-r*0.06,Y+r*k*0.8*math.sin(a)*0.9-r*0.08,r*0.45,m)
    for i in range(5):
        a=rnd.uniform(3.4,5.6); k=rnd.uniform(0.15,0.5)
        o+='<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s"/>'%(X+r*k*math.cos(a),Y+r*k*math.sin(a),r*rnd.uniform(0.22,0.32),l)
    for i in range(10):
        a=rnd.uniform(0,6.28); k=rnd.uniform(0.2,0.8); cx,cy=X+r*k*math.cos(a),Y+r*k*math.sin(a)
        o+='<path d="M%.1f %.1f q%.1f %.1f %.1f 0" fill="none" stroke="%s" stroke-width="1.6" stroke-linecap="round" opacity="0.8"/>'%(cx-3,cy,3,-3,6,d if k>0.5 else h)
    o+='<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" opacity="0.55"/>'%(X-r*0.3,Y-r*0.35,r*0.16,h)
    if pal==2:
        for i in range(4):
            a=rnd.uniform(0,6.28); k=rnd.uniform(0.2,0.6)
            o+='<circle cx="%.1f" cy="%.1f" r="3.2" fill="#e0463a" stroke="#7a1a10" stroke-width="0.8"/>'%(X+r*k*math.cos(a),Y+r*k*math.sin(a))
    return o
def pine(x,y,r,seed):
    rnd=random.Random(seed); X,Y=S(x,y)
    o=shadow_ellipse(X+r*0.3,Y+r*0.4,r*0.95,r*0.8,0.25)
    for lvl,(k,c) in enumerate(((1.0,"#1f5a33"),(0.78,"#2a7240"),(0.56,"#3b8c50"),(0.34,"#56a866"))):
        pts=[]; n=9; rot=rnd.uniform(0,6.28)
        for i in range(n*2):
            a=rot+math.pi*i/n; rr=r*k*(1 if i%2==0 else 0.62)
            pts.append("%.1f,%.1f"%(X+rr*math.cos(a),Y+rr*math.sin(a)))
        o+='<polygon points="%s" fill="%s" stroke="%s" stroke-width="1" stroke-linejoin="round"/>'%(" ".join(pts),c,shade(c,0.75))
    o+='<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#7fc98f"/>'%(X-r*0.05,Y-r*0.05,r*0.1)
    return o
def palm(x,y,s,seed):
    rnd=random.Random(seed); X,Y=S(x,y); o=''
    o+=shadow_ellipse(X+14*s,Y+16*s,34*s,26*s,0.22)
    lean=rnd.uniform(-0.6,0.6)
    o+='<path d="M%.1f %.1f Q%.1f %.1f %.1f %.1f" stroke="#8a5a2a" stroke-width="%.1f" fill="none" stroke-linecap="round"/>'%(X+lean*20*s,Y+22*s,X+lean*8*s,Y+10*s,X,Y,9*s)
    for k in range(3): o+='<path d="M%.1f %.1f h%.1f" stroke="#6b4422" stroke-width="1.4"/>'%(X+lean*(16-k*5)*s-4*s,Y+(18-k*5)*s,8*s)
    n=8
    for k in range(n):
        a=k*2*math.pi/n+rnd.uniform(-0.2,0.2); L=rnd.uniform(36,44)*s
        ex,ey=X+L*math.cos(a),Y+L*math.sin(a)*0.92
        bx,by=X+L*0.55*math.cos(a+0.25),Y+L*0.55*math.sin(a+0.25)*0.92
        nx,ny=-math.sin(a),math.cos(a)
        o+='<path d="M%.1f %.1f Q%.1f %.1f %.1f %.1f Q%.1f %.1f %.1f %.1f Z" fill="#2f8a3a"/>'%(X+nx*3,Y+ny*3,bx+nx*9*s,by+ny*9*s,ex,ey,bx-nx*9*s,by-ny*9*s,X-nx*3,Y-ny*3)
        for t in (0.3,0.45,0.6,0.75,0.88):
            px=X+(ex-X)*t+(bx-(X+ex)/2)*t*(1-t)*2; py=Y+(ey-Y)*t+(by-(Y+ey)/2)*t*(1-t)*2
            w=9*s*(1-t*0.6)
            o+='<path d="M%.1f %.1f L%.1f %.1f M%.1f %.1f L%.1f %.1f" stroke="#1f6b2a" stroke-width="1.2" stroke-linecap="round"/>'%(px,py,px+nx*w+math.cos(a)*5*s,py+ny*w+math.sin(a)*5*s,px,py,px-nx*w+math.cos(a)*5*s,py-ny*w+math.sin(a)*5*s)
        o+='<path d="M%.1f %.1f Q%.1f %.1f %.1f %.1f" stroke="#7cc75a" stroke-width="%.1f" fill="none" stroke-linecap="round"/>'%(X,Y,bx,by,ex,ey,2*s)
    for k in range(3):
        a=k*2.1+0.4; o+='<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#6b3e1a" stroke="#3a1e0a" stroke-width="1"/>'%(X+5*s*math.cos(a),Y+5*s*math.sin(a),4.2*s)
    return o
def bush(x,y,r,seed,berries=False):
    rnd=random.Random(seed); X,Y=S(x,y)
    o=shadow_ellipse(X+r*0.3,Y+r*0.4,r*1.05,r*0.7,0.2)
    for k in range(6):
        a=k*1.05+rnd.random()*0.4; o+='<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#3a8f3a"/>'%(X+r*0.5*math.cos(a),Y+r*0.42*math.sin(a),r*0.6)
    for k in range(4):
        a=rnd.uniform(3.6,5.6); o+='<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#5cb85c"/>'%(X+r*0.35*math.cos(a),Y+r*0.3*math.sin(a),r*0.38)
    if berries:
        for k in range(6):
            a=rnd.uniform(0,6.28); o+='<circle cx="%.1f" cy="%.1f" r="2.4" fill="%s"/>'%(X+r*0.6*math.cos(a),Y+r*0.5*math.sin(a),rnd.choice(["#e0463a","#ff7fb0","#ffd34d"]))
    return o
def flowers(x,y,seed,n=7,spread=26):
    rnd=random.Random(seed); X,Y=S(x,y); o=''
    for i in range(n):
        fx,fy=X+rnd.uniform(-spread,spread),Y+rnd.uniform(-spread*0.6,spread*0.6); c=rnd.choice(["#ffffff","#ffd34d","#ff7fb0","#b388ff","#ff8a65"])
        for k in range(5):
            a=k*1.2566; o+='<circle cx="%.1f" cy="%.1f" r="2.2" fill="%s"/>'%(fx+2.6*math.cos(a),fy+2.6*math.sin(a),c)
        o+='<circle cx="%.1f" cy="%.1f" r="1.5" fill="#e0a020"/>'%(fx,fy)
    return o
def tufts(x,y,seed,n=5):
    rnd=random.Random(seed); X,Y=S(x,y); o=''
    for i in range(n):
        tx,ty=X+rnd.uniform(-30,30),Y+rnd.uniform(-18,18)
        o+='<path d="M%.1f %.1f l-3 -8 M%.1f %.1f l0 -10 M%.1f %.1f l3 -8" stroke="#4e9a37" stroke-width="1.6" stroke-linecap="round"/>'%(tx,ty,tx,ty,tx,ty)
    return o
def rock(x1,y1,x2,y2,seed):
    X,Y,w,h=RR(x1,y1,x2,y2); cx,cy=X+w/2,Y+h/2
    o=shadow_ellipse(cx+6,cy+8,w/2,h/2.2,0.25)
    o+='<polygon points="%s" fill="#8c877d" stroke="#57524a" stroke-width="2.5"/>'%wobble(cx,cy,w/2,h/2,seed,14,0.12)
    o+='<polygon points="%s" fill="#a9a498"/>'%wobble(cx-w*0.1,cy-h*0.14,w*0.3,h*0.24,seed+1,10,0.1)
    o+='<path d="M%.1f %.1f l%.1f %.1f" stroke="#6e695f" stroke-width="1.5"/>'%(cx+w*0.05,cy,w*0.2,h*0.2)
    return o
def building(x1,y1,x2,y2,roof,wall,kind):
    """3/4 top-down building: roof on top, front wall with door + windows facing south (down the screen)."""
    X,Y,w,h=RR(x1,y1,x2,y2); fh=h*0.36; rh=h-fh; rd=shade(roof,0.68); rl=shade(roof,1.22)
    o='<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="4" fill="#0b2a10" opacity="0.25" transform="translate(10 9)"/>'%(X,Y,w,h)
    # front wall
    o+='<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" stroke="#5a3a1a" stroke-width="2"/>'%(X+4,Y+rh-2,w-8,fh+2,wall)
    for k in range(1,4): o+='<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1" opacity="0.6"/>'%(X+5,Y+rh+fh*k/4,X+w-5,Y+rh+fh*k/4,shade(wall,0.8))
    o+='<rect x="%.1f" y="%.1f" width="%.1f" height="5" fill="#7a5530"/>'%(X+4,Y+h-5,w-8)
    o+='<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" opacity="0.28"/>'%(X+5,Y+rh+1,w-10,fh*0.16,shade(roof,0.35))   # eave shadow
    for px_ in (X+4,X+w-11): o+='<rect x="%.1f" y="%.1f" width="7" height="%.1f" fill="#8a5e34" stroke="#5a3a1a" stroke-width="1.4"/>'%(px_,Y+rh-1,fh)   # corner posts
    dw=min(26,w*0.16); dx=X+w/2-dw/2
    o+='<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="4" fill="#8a5e34" stroke="#3a1e0a" stroke-width="1.4"/>'%(dx-3,Y+h-fh*0.86-3,dw+6,fh*0.86+3)   # door frame
    o+='<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="3" fill="#6b3e1e" stroke="#3a1e0a" stroke-width="1.8"/>'%(dx,Y+h-fh*0.86,dw,fh*0.86)
    o+='<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="1.5" fill="none" stroke="#56300f" stroke-width="1.1"/>'%(dx+3,Y+h-fh*0.78,dw/2-4.5,fh*0.3)
    o+='<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="1.5" fill="none" stroke="#56300f" stroke-width="1.1"/>'%(dx+dw/2+1.5,Y+h-fh*0.78,dw/2-4.5,fh*0.3)
    o+='<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#3a1e0a" stroke-width="1"/>'%(dx+dw/2,Y+h-fh*0.86,dx+dw/2,Y+h)
    o+='<circle cx="%.1f" cy="%.1f" r="1.8" fill="#e8c35a"/>'%(dx+dw*0.78,Y+h-fh*0.4)
    o+='<rect x="%.1f" y="%.1f" width="%.1f" height="6" rx="2" fill="#b8a27a" stroke="#6b5a3a"/>'%(dx-5,Y+h-1,dw+10)
    ww=min(22,w*0.13)
    for wx in (X+w*0.2-ww/2, X+w*0.8-ww/2):
        for sx_ in (wx-ww*0.42-1,wx+ww+1): o+='<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="1" fill="%s" stroke="%s" stroke-width="1.2"/>'%(sx_,Y+rh+fh*0.2,ww*0.42,fh*0.46,shade(roof,0.85),shade(roof,0.45))   # shutters
        o+='<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#9fd8f0" stroke="#5a3a1a" stroke-width="1.6"/>'%(wx,Y+rh+fh*0.22,ww,fh*0.42)
        o+='<path d="M%.1f %.1f l%.1f %.1f" stroke="#e8f8ff" stroke-width="2" opacity="0.8"/>'%(wx+2.5,Y+rh+fh*0.22+fh*0.3,ww*0.3,-fh*0.24)
        o+='<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#5a3a1a" stroke-width="1"/>'%(wx+ww/2,Y+rh+fh*0.22,wx+ww/2,Y+rh+fh*0.64)
        o+='<rect x="%.1f" y="%.1f" width="%.1f" height="5" fill="#6b3e1e"/>'%(wx-2,Y+rh+fh*0.64,ww+4)
        for k in range(3): o+='<circle cx="%.1f" cy="%.1f" r="2.3" fill="%s"/>'%(wx+3+k*(ww-6)/2,Y+rh+fh*0.64,["#ff7fb0","#ffd34d","#e0463a"][k])
    # hipped roof with shingles
    ov=8
    rx0,ry0,rw,rh2=X-ov/2,Y-2,w+ov,rh+4
    inset=min(rh2*0.45,rw*0.3)
    o+='<polygon points="%.1f,%.1f %.1f,%.1f %.1f,%.1f %.1f,%.1f" fill="%s"/>'%(rx0,ry0,rx0+rw,ry0,rx0+rw-inset,ry0+rh2*0.5,rx0+inset,ry0+rh2*0.5,rl)
    o+='<polygon points="%.1f,%.1f %.1f,%.1f %.1f,%.1f %.1f,%.1f" fill="%s"/>'%(rx0,ry0+rh2,rx0+rw,ry0+rh2,rx0+rw-inset,ry0+rh2*0.5,rx0+inset,ry0+rh2*0.5,roof)
    o+='<polygon points="%.1f,%.1f %.1f,%.1f %.1f,%.1f" fill="%s"/>'%(rx0,ry0,rx0+inset,ry0+rh2*0.5,rx0,ry0+rh2,shade(roof,1.08))
    o+='<polygon points="%.1f,%.1f %.1f,%.1f %.1f,%.1f" fill="%s"/>'%(rx0+rw,ry0,rx0+rw-inset,ry0+rh2*0.5,rx0+rw,ry0+rh2,shade(roof,0.85))
    rows=int(rh2/9)
    for k in range(1,rows):
        yy=ry0+k*rh2/rows; t=abs(yy-(ry0+rh2*0.5))/(rh2*0.5); xi=inset*(1-t)
        sc=rd if yy>ry0+rh2*0.5 else roof
        o+='<path d="M%.1f %.1f %s" fill="none" stroke="%s" stroke-width="1.2" opacity="0.75"/>'%(rx0+xi,yy," ".join("q%.1f 4 %.1f 0"%(4.5,9) for _ in range(int((rw-2*xi)/9))),sc)
    o+='<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="4" stroke-linecap="round"/>'%(rx0+inset,ry0+rh2*0.5,rx0+rw-inset,ry0+rh2*0.5,rd)
    o+='<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="none" stroke="%s" stroke-width="2.5"/>'%(rx0,ry0,rw,rh2,shade(roof,0.5))
    cxh=rx0+rw*0.74
    o+='<rect x="%.1f" y="%.1f" width="13" height="18" fill="#9a8f84" stroke="#55504a" stroke-width="1.5"/><rect x="%.1f" y="%.1f" width="17" height="4" fill="#6e665e"/>'%(cxh,ry0+rh2*0.12,cxh-2,ry0+rh2*0.12)
    if kind in ("sword","tavern","harbor","dojo"):
        lab={"sword":"BLADES","tavern":"TAVERN","harbor":"HARBOR","dojo":"DOJO"}[kind]
        sw=len(lab)*9+18; sx_=X+w/2-sw/2; sy_=Y+rh-14
        o+='<rect x="%.1f" y="%.1f" width="%.1f" height="20" rx="4" fill="#5a3a1a" stroke="#2a1608" stroke-width="2"/>'%(sx_,sy_,sw)
        o+=txt(X+w/2,sy_+15,lab,13,"#ffd34d",font="Marker")
    return o
def lamp(x,y):
    X,Y=S(x,y)
    return (shadow_ellipse(X+6,Y+4,7,4,0.25)+'<rect x="%.1f" y="%.1f" width="4" height="22" fill="#3a3f48"/>'%(X-2,Y-22)+
            '<circle cx="%.1f" cy="%.1f" r="6" fill="#ffe9a0" stroke="#3a3f48" stroke-width="2"/>'%(X,Y-26))
def bench(x,y):
    X,Y=S(x,y)
    return '<rect x="%.1f" y="%.1f" width="36" height="12" rx="2" fill="#a0703a" stroke="#5a3a1a" stroke-width="1.5"/><line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#5a3a1a"/>'%(X-18,Y-6,X-18,Y,X+18,Y)
def barrel(x,y):
    X,Y=S(x,y)
    return '<circle cx="%.1f" cy="%.1f" r="9" fill="#8a5a2a" stroke="#3a1e0a" stroke-width="2"/><circle cx="%.1f" cy="%.1f" r="5.5" fill="none" stroke="#c9a04a" stroke-width="1.5"/>'%(X,Y,X,Y)
def crate(x,y,s=20):
    X,Y=S(x,y)
    return '<rect x="%.1f" y="%.1f" width="%d" height="%d" fill="#a8743a" stroke="#4a2c12" stroke-width="2"/><path d="M%.1f %.1f l%d %d M%.1f %.1f l%d %d" stroke="#4a2c12" stroke-width="1.5"/>'%(X-s/2,Y-s/2,s,s,X-s/2,Y-s/2,s,s,X+s/2,Y-s/2,-s,s)
def fence_line(pts):
    o=''
    for (a,b) in zip(pts,pts[1:]):
        (x1,y1),(x2,y2)=S(*a),S(*b); L=math.hypot(x2-x1,y2-y1); n=max(1,int(L/22))
        o+='<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#7a4c24" stroke-width="3"/>'%(x1,y1,x2,y2)
        for k in range(n+1):
            px,py=x1+(x2-x1)*k/n,y1+(y2-y1)*k/n; o+='<rect x="%.1f" y="%.1f" width="6" height="6" fill="#5b3618"/>'%(px-3,py-3)
    return o

# ======================= BUILD THE ITEM LIST =======================
rnd=random.Random(2026)
# roads
def road_mk(pts,w,kind):
    d="M"+" L".join("%.1f %.1f"%S(*p) for p in pts)
    if kind=="cobble":
        return ('<path d="%s" fill="none" stroke="#9c9080" stroke-width="%d" stroke-linecap="round" stroke-linejoin="round"/>'%(d,w+8)+
                '<path d="%s" fill="none" stroke="url(#cobble)" stroke-width="%d" stroke-linecap="round" stroke-linejoin="round"/>'%(d,w))
    return ('<path d="%s" fill="none" stroke="#c9a96a" stroke-width="%d" stroke-linecap="round" stroke-linejoin="round"/>'%(d,w+8)+
            '<path d="%s" fill="none" stroke="url(#dirt)" stroke-width="%d" stroke-linecap="round" stroke-linejoin="round"/>'%(d,w))
for pts,w,kind in ROADS:
    xs=[p[0] for p in pts]; ys=[p[1] for p in pts]
    add(min(xs)-w,min(ys)-w,max(xs)+w,max(ys)+w,1,road_mk(pts,w,kind))
# plaza
px,py,pr=PLAZA; X,Y=S(px,py)
mk='<circle cx="%.1f" cy="%.1f" r="%d" fill="#b9b1a2" stroke="#857d70" stroke-width="4"/>'%(X,Y,pr)
for r_ in (110,85,62): mk+='<circle cx="%.1f" cy="%.1f" r="%d" fill="none" stroke="#a39b8c" stroke-width="2"/>'%(X,Y,r_)
for a in range(0,360,20):
    t=math.radians(a); mk+='<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#a39b8c" stroke-width="1.6"/>'%(X+62*math.cos(t),Y+62*math.sin(t),X+pr*math.cos(t),Y+pr*math.sin(t))
for a in (45,135,225,315):
    t=math.radians(a); bx,by=X+100*math.cos(t),Y+100*math.sin(t)
    mk+='<circle cx="%.1f" cy="%.1f" r="13" fill="#8a6a3a" stroke="#5a3a1a" stroke-width="2"/>'%(bx,by)+flowers(px+100*math.cos(t),py-100*math.sin(t),a,5,7)
mk+='<circle cx="%.1f" cy="%.1f" r="40" fill="#8f8a80" stroke="#5c574f" stroke-width="3"/><circle cx="%.1f" cy="%.1f" r="32" fill="#4fb6e0"/>'%(X,Y,X,Y)
mk+='<circle cx="%.1f" cy="%.1f" r="22" fill="none" stroke="#bfe7f5" stroke-width="2" opacity="0.8"/><circle cx="%.1f" cy="%.1f" r="11" fill="#d9e8ee" stroke="#8f8a80" stroke-width="3"/>'%(X,Y,X,Y)
mk+='<circle cx="%.1f" cy="%.1f" r="4" fill="#ffffff"/>'%(X,Y)
add(px-pr,py-pr,px+pr,py+pr,2,mk)
# fields
for i,(x1,y1,x2,y2) in enumerate(FIELDS):
    X,Y,w,h=RR(x1,y1,x2,y2)
    mk='<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="6" fill="#8a5a32" stroke="#5a3a1a" stroke-width="2"/>'%(X,Y,w,h)
    for k in range(int(h/18)):
        yy=Y+10+k*18; mk+='<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#6b4422" stroke-width="5"/>'%(X+8,yy,X+w-8,yy)
        for c in range(int((w-16)/16)): mk+='<circle cx="%.1f" cy="%.1f" r="5" fill="%s"/>'%(X+14+c*16,yy-1,["#58b84a","#7bc95a","#e8a33a"][(i+k)%3] if k%2==0 else "#58b84a")
    mk+=fence_line([(x1-12,y1-12),(x2+12,y1-12),(x2+12,y2+12),(x1-12,y2+12),(x1-12,y1+40)])
    add(x1-15,y1-15,x2+15,y2+15,2,mk)
# training yard
x1,y1,x2,y2=TRAINING; X,Y,w,h=RR(*TRAINING)
mk='<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="20" fill="#e3c98a" stroke="#b8975a" stroke-width="3"/>'%(X,Y,w,h)
mk+='<circle cx="%.1f" cy="%.1f" r="46" fill="none" stroke="#c9a96a" stroke-width="4" stroke-dasharray="10 6"/>'%(X+w*0.5,Y+h*0.55)
mk+=fence_line([(x1,y1+60),(x1,y2),(DOJO_GATE[0],y2)])+fence_line([(DOJO_GATE[1],y2),(x2,y2),(x2,y1+60)])   # gate in front of the dojo door
add(x1-10,y1-10,x2+10,y2+10,2,mk)
# pond
cx,cy,rx_,ry_=POND; X,Y=S(cx,cy)
mk='<polygon points="%s" fill="#cbb37a"/>'%wobble(X,Y,rx_+14,ry_+12,31,60,0.05)
mk+='<polygon points="%s" fill="#3f9fd0" stroke="#2a7aa8" stroke-width="3"/>'%wobble(X,Y,rx_,ry_,31,60,0.05)
mk+='<polygon points="%s" fill="#6cc0ea" opacity="0.6"/>'%wobble(X-18,Y-12,rx_*0.6,ry_*0.5,32,40,0.05)
for i in range(7):
    a=rnd.uniform(0,6.28); k=rnd.uniform(0.3,0.75); lx,ly=X+rx_*k*math.cos(a),Y+ry_*k*math.sin(a)
    mk+='<path d="M%.1f %.1f m-9 0 a9 7 0 1 0 18 0 a9 7 0 1 0 -18 0 M%.1f %.1f l8 -3" fill="#4caf50" stroke="#2e7d32" stroke-width="1"/>'%(lx,ly,lx,ly)
    if i%2==0: mk+='<circle cx="%.1f" cy="%.1f" r="3" fill="#ff9fc8"/>'%(lx+3,ly-2)
for i in range(16):
    a=i*6.28/16; mk+='<path d="M%.1f %.1f l-2 -12 M%.1f %.1f l3 -11" stroke="#3f7a2a" stroke-width="2"/>'%(X+(rx_+6)*math.cos(a),Y+(ry_+6)*math.sin(a),X+(rx_+8)*math.cos(a),Y+(ry_+8)*math.sin(a))
add(cx-rx_-20,cy-ry_-20,cx+rx_+20,cy+ry_+20,2,mk)
# bandit camp ground + palisade + tents + fire + tower
x1,y1,x2,y2=CAMP; X,Y=S((x1+x2)/2,(y1+y2)/2)
add(x1-40,y1-40,x2+40,y2+40,2,'<polygon points="%s" fill="#b99b68" opacity="0.9"/>'%wobble(X,Y,(x2-x1)/2+30,(y2-y1)/2+30,41,50,0.06))
for (a1,b1,a2,b2) in PALISADE:
    X,Y,w,h=RR(a1,b1,a2,b2); n=int(max(w,h)/12); mk='<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#0b2a10" opacity="0.2" transform="translate(5 6)"/>'%(X,Y,w,h)
    for k in range(n):
        if w>h: cx_=X+k*w/n+w/n/2; cy_=Y+h/2
        else: cx_=X+w/2; cy_=Y+k*h/n+h/n/2
        mk+='<circle cx="%.1f" cy="%.1f" r="7" fill="#7a4c24" stroke="#4a2c12" stroke-width="1.6"/><circle cx="%.1f" cy="%.1f" r="2.8" fill="#a8743a"/><path d="M%.1f %.1f l-3 -3" stroke="#4a2c12"/>'%(cx_,cy_,cx_,cy_,cx_+1,cy_+1)
    add(a1-10,b1-10,a2+10,b2+10,3,mk,sorty=b1)
for (a1,b1,a2,b2) in TENTS:
    X,Y,w,h=RR(a1,b1,a2,b2); cx_,cy_=X+w/2,Y+h/2
    mk='<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#0b2a10" opacity="0.22" transform="translate(7 8)"/>'%(X,Y,w,h)
    for (pts,c) in (((X,Y,X+w,Y),"#cdb07a"),((X,Y+h,X+w,Y+h),"#8e7347"),((X,Y,X,Y+h),"#b39463"),((X+w,Y,X+w,Y+h),"#a0835a")):
        mk+='<polygon points="%.1f,%.1f %.1f,%.1f %.1f,%.1f" fill="%s"/>'%(pts[0],pts[1],pts[2],pts[3],cx_,cy_,c)
    mk+='<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="none" stroke="#5a4426" stroke-width="2.2"/>'%(X,Y,w,h)
    mk+='<path d="M%.1f %.1f L%.1f %.1f M%.1f %.1f L%.1f %.1f" stroke="#5a4426" stroke-width="1.5"/>'%(X,Y,X+w,Y+h,X+w,Y,X,Y+h)
    mk+='<polygon points="%.1f,%.1f %.1f,%.1f %.1f,%.1f" fill="#3a2a14"/>'%(cx_-8,Y+h,cx_+8,Y+h,cx_,cy_+6)
    add(a1-5,b1-5,a2+12,b2+5,3,mk,over=(a1-UNDER_M,b2-TENT_TOP-UNDER_M,a2+UNDER_M,b2+UNDER_M))
X,Y,w,h=RR(*TOWER)
mk='<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#0b2a10" opacity="0.25" transform="translate(12 12)"/>'%(X,Y,w,h)
mk+='<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#8a5a2a" stroke="#3a1e0a" stroke-width="2.5"/>'%(X,Y,w,h)
for k in range(1,5): mk+='<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#5a3a1a" stroke-width="1.5"/>'%(X+k*w/5,Y,X+k*w/5,Y+h)
mk+='<path d="M%.1f %.1f l12 -4 l-3 8 l4 6 l-13 -1 Z" fill="#c23a2a" stroke="#5a1408"/><line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#3a1e0a" stroke-width="2"/>'%(X+w/2,Y-14,X+w/2,Y-16,X+w/2,Y+4)
add(TOWER[0]-5,TOWER[1]-5,TOWER[2]+15,TOWER[3]+20,3,mk,over=(TOWER[0]-UNDER_M,TOWER[3]-14-UNDER_M,TOWER[2]+UNDER_M,TOWER[3]+20+UNDER_M))
fx_,fy_=CAMPFIRE; X,Y=S(fx_,fy_)
mk='<circle cx="%.1f" cy="%.1f" r="20" fill="#6b6359"/>'%(X,Y)
for a in range(0,360,40):
    t=math.radians(a); mk+='<circle cx="%.1f" cy="%.1f" r="6" fill="#8f8a80" stroke="#5c574f"/>'%(X+20*math.cos(t),Y+20*math.sin(t))
mk+='<path d="M%.1f %.1f l10 -8 M%.1f %.1f l-10 -8" stroke="#5a3a1a" stroke-width="4"/>'%(X-5,Y+6,X+5,Y+6)
mk+='<path d="M%.1f %.1f q-8 -10 0 -22 q8 12 0 22 Z" fill="#ff8a1e"/><path d="M%.1f %.1f q-4 -6 0 -12 q4 6 0 12 Z" fill="#ffd34d"/>'%(X,Y+4,X,Y+3)
for (a1,b1) in ((-40,10),(40,-16),(-16,-34)): mk+='<rect x="%.1f" y="%.1f" width="22" height="8" rx="3" fill="#7a4c24" stroke="#3a1e0a" transform="rotate(%d %.1f %.1f)"/>'%(X+a1-11,Y+b1-4,a1,X+a1,Y+b1)
add(fx_-50,fy_-50,fx_+50,fy_+50,3,mk)
for (cx_,cy_) in CAMP_CRATES: add(cx_-12,cy_-12,cx_+12,cy_+12,3,crate(cx_,cy_,20))
for (cx_,cy_) in CAMP_BARRELS: add(cx_-10,cy_-10,cx_+10,cy_+10,3,barrel(cx_,cy_))
X,Y=S(*KEEP_OUT); add(690,420,740,480,3,'<rect x="%.1f" y="%.1f" width="40" height="22" rx="3" fill="#7a4c24" stroke="#3a1e0a" stroke-width="2"/>'%(X-20,Y-30,)+txt(X,Y-14,"KEEP OUT",9,"#ffd34d",font="Marker")+'<rect x="%.1f" y="%.1f" width="4" height="14" fill="#5a3a1a"/>'%(X-2,Y-8))
# training dummies + target
for i,(dx,dy) in enumerate(DUMMIES):
    X,Y=S(dx,dy)
    mk=shadow_ellipse(X+5,Y+6,16,12,0.22)+'<rect x="%.1f" y="%.1f" width="38" height="8" rx="3" fill="#8a5a2a" stroke="#4a2c12"/>'%(X-19,Y-4)
    mk+='<circle cx="%.1f" cy="%.1f" r="13" fill="#e2c46a" stroke="#9a7a2a" stroke-width="2"/><path d="M%.1f %.1f l4 6 M%.1f %.1f l-5 5" stroke="#b8963a" stroke-width="1.5"/><circle cx="%.1f" cy="%.1f" r="5" fill="#c23a2a"/>'%(X,Y,X-7,Y-6,X+6,Y-5,X,Y)
    add(dx-20,dy-20,dx+20,dy+20,3,mk)
X,Y=S(*TARGET); add(-700,400,-660,440,3,'<circle cx="%.1f" cy="%.1f" r="16" fill="#ffffff" stroke="#3a1e0a" stroke-width="2"/><circle cx="%.1f" cy="%.1f" r="11" fill="#e0463a"/><circle cx="%.1f" cy="%.1f" r="6" fill="#ffffff"/><circle cx="%.1f" cy="%.1f" r="2.5" fill="#e0463a"/>'%(X,Y,X,Y,X,Y,X,Y))
# buildings
for (x1,y1,x2,y2,roof,wall,kind) in HOUSES:
    add(x1-6,y1-6,x2+16,y2+12,3,building(x1,y1,x2,y2,roof,wall,kind),over=house_over(x1,y1,x2,y2))
# market stall: drawn by the clickable Venn's Fruit Stand sprite (NPC sprite) on the same footprint
# well
X,Y,w,h=RR(*WELL)
add(WELL[0]-6,WELL[1]-6,WELL[2]+6,WELL[3]+14,3,shadow_ellipse(X+w/2+5,Y+h/2+6,w/2,h/2.4)+
    '<circle cx="%.1f" cy="%.1f" r="20" fill="#8f8a80" stroke="#55504a" stroke-width="3"/><circle cx="%.1f" cy="%.1f" r="12" fill="#1d4f7a"/>'%(X+w/2,Y+h/2,X+w/2,Y+h/2)+
    '<path d="M%.1f %.1f h40" stroke="#6b3e1e" stroke-width="4"/><path d="M%.1f %.1f l-20 -10 l-20 10" fill="#b8542a" stroke="#5a1a08" stroke-width="2"/>'%(X,Y+h/2-14,X+w,Y+h/2-14))
# lighthouse
X,Y,w,h=RR(*LIGHTHOUSE); cx_,cy_=X+w/2,Y+h/2
add(LIGHTHOUSE[0]-30,LIGHTHOUSE[1]-30,LIGHTHOUSE[2]+30,LIGHTHOUSE[3]+30,3,shadow_ellipse(cx_+14,cy_+14,30,24,0.28)+
    '<circle cx="%.1f" cy="%.1f" r="30" fill="#f2f2f2" stroke="#55504a" stroke-width="3"/><circle cx="%.1f" cy="%.1f" r="30" fill="none" stroke="#c23a2a" stroke-width="9" stroke-dasharray="16 16"/>'%(cx_,cy_,cx_,cy_)+
    '<circle cx="%.1f" cy="%.1f" r="15" fill="#3a3f48"/><circle cx="%.1f" cy="%.1f" r="9" fill="#ffe14d"/><circle cx="%.1f" cy="%.1f" r="26" fill="#fff3a0" opacity="0.25"/>'%(cx_,cy_,cx_,cy_,cx_,cy_))
# quay + pier
X,Y,w,h=RR(*QUAY)
mk='<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#0b2a10" opacity="0.2" transform="translate(6 8)"/><rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="url(#stone)" stroke="#6e665e" stroke-width="3"/>'%(X,Y,w,h,X,Y,w,h)
for k in range(0,int(w)+1,48): mk+='<circle cx="%.1f" cy="%.1f" r="7" fill="#3a3f48" stroke="#1a1d22" stroke-width="2"/>'%(X+k,Y+h)
add(QUAY[0]-10,QUAY[1]-15,QUAY[2]+10,QUAY[3]+10,2,mk)
X,Y,w,h=RR(*PIER)
mk='<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#0b2a10" opacity="0.25" transform="translate(8 8)"/><rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#a0703a" stroke="#4a2c12" stroke-width="2.5"/>'%(X,Y,w,h,X,Y,w,h)
for k in range(0,int(h),11): mk+='<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#6b4422" stroke-width="1.6"/>'%(X,Y+k,X+w,Y+k)
for k in range(0,int(h)+1,45): mk+='<circle cx="%.1f" cy="%.1f" r="7" fill="#5b3618"/><circle cx="%.1f" cy="%.1f" r="7" fill="#5b3618"/>'%(X,Y+k,X+w,Y+k)
add(PIER[0]-10,PIER[1]-10,PIER[2]+15,PIER[3]+10,2,mk)
for (bx,by,rot) in ((520,-1010,-20),(950,-990,25)):
    X,Y=S(bx,by)
    add(bx-50,by-30,bx+50,by+30,2,'<g transform="rotate(%d %.1f %.1f)"><ellipse cx="%.1f" cy="%.1f" rx="38" ry="14" fill="#7a4a22" stroke="#3a1e0a" stroke-width="2.5"/><ellipse cx="%.1f" cy="%.1f" rx="30" ry="8" fill="#b07a42"/><line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#5a3418" stroke-width="3"/></g>'%(rot,X,Y,X,Y,X,Y,X-6,Y-8,X-6,Y+8))
# shipwreck (raider beach)
wx,wy=WRECK; X,Y=S(wx,wy)
add(wx-110,wy-60,wx+110,wy+60,2,'<g transform="rotate(-28 %.1f %.1f)"><path d="M%.1f %.1f Q%.1f %.1f %.1f %.1f Q%.1f %.1f %.1f %.1f Z" fill="#5a3418" stroke="#2a1608" stroke-width="3"/>'%(X,Y,X-90,Y,X-40,Y-40,X+70,Y-28,X+10,Y+40,X-90,Y)+
    ''.join('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#8a5a2a" stroke-width="5"/>'%(X-60+k*24,Y-26,X-50+k*22,Y+18) for k in range(5))+
    '<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#3a1e0a" stroke-width="7" stroke-linecap="round"/><path d="M%.1f %.1f l40 -10 l-6 22 Z" fill="#d8ccaa" opacity="0.9"/></g>'%(X,Y,X+60,Y-70,X+20,Y-40))
X,Y=S(*BEACH_FIRE); add(-1230,-240,-1130,-160,2,'<circle cx="%.1f" cy="%.1f" r="16" fill="#6b6359"/><path d="M%.1f %.1f q-6 -8 0 -16 q6 8 0 16 Z" fill="#ff8a1e"/>'%(X,Y,X,Y+4)+crate(*BEACH_CRATE,18)+barrel(*BEACH_BARREL))
# beach umbrellas + towels
for i,(ux,uy) in enumerate(UMBRELLAS):
    X,Y=S(ux,uy); c=["#e0463a","#3f8fd2","#f2c14e","#7be08a"][i]
    mk='<rect x="%.1f" y="%.1f" width="26" height="44" rx="4" fill="%s" transform="rotate(-15 %.1f %.1f)"/>'%(X+14,Y-6,["#ffffff","#ffd34d","#ff7fb0","#9fd8f0"][i],X,Y)
    mk+=shadow_ellipse(X+10,Y+10,30,20,0.2)
    for k in range(8):
        a1=k*math.pi/4; a2=a1+math.pi/4
        mk+='<path d="M%.1f %.1f L%.1f %.1f A30 30 0 0 1 %.1f %.1f Z" fill="%s"/>'%(X,Y,X+30*math.cos(a1),Y+30*math.sin(a1),X+30*math.cos(a2),Y+30*math.sin(a2),c if k%2==0 else "#ffffff")
    mk+='<circle cx="%.1f" cy="%.1f" r="4" fill="#5a3a1a"/>'%(X,Y)
    add(ux-40,uy-50,ux+50,uy+40,3,mk,over=(ux-30-UNDER_M,uy-30-UNDER_M,ux+30+UNDER_M,uy+30+UNDER_M))
# rocks
for i,r_ in enumerate(ROCKS): add(r_[0]-10,r_[1]-10,r_[2]+10,r_[3]+10,3,rock(*r_,seed=50+i))
# village props
for (lx,ly) in LAMPS:
    add(lx-10,ly-10,lx+10,ly+30,3,lamp(lx,ly))
for (bx,by) in ((-100,-112),(-205,-250),(5,-250)):
    add(bx-20,by-10,bx+20,by+10,3,bench(bx,by))
for (bx,by) in BARRELS:
    add(bx-10,by-10,bx+10,by+10,3,barrel(bx,by))
for (bx,by) in CRATES: add(bx-12,by-12,bx+12,by+12,3,crate(bx,by,18))
# signposts at crossroads
def signpost(x,y,lines):
    X,Y=S(x,y); o='<rect x="%.1f" y="%.1f" width="5" height="30" fill="#5a3a1a"/>'%(X-2.5,Y-26)
    for i,(t,d) in enumerate(lines):
        yy=Y-26+i*12; w=len(t)*6+14
        if d>0: o+='<path d="M%.1f %.1f h%d l7 5 l-7 5 h%d Z" fill="#a0703a" stroke="#4a2c12"/>'%(X,yy,w,-w)+txt(X+4,yy+8.5,t,8,"#ffffff",anchor="start",extra='font-weight="bold"')
        else: o+='<path d="M%.1f %.1f h%d l-7 5 l7 5 h%d Z" fill="#a0703a" stroke="#4a2c12"/>'%(X,yy,-w,w)+txt(X-4,yy+8.5,t,8,"#ffffff",anchor="end",extra='font-weight="bold"')
    return o
add(-150,200,-40,280,3,signpost(*SIGNS[0],[("CAMP",1),("DOJO",-1),("WOODS",1)]))
add(-880,-290,-770,-200,3,signpost(*SIGNS[1],[("BEACH",-1)]))
add(540,-300,640,-220,3,signpost(*SIGNS[2],[("HARBOR",1)]))

# ======================= VEGETATION (procedural, kept off roads/buildings) =======================
def dist_seg(px_,py_,a,b):
    (x1,y1),(x2,y2)=a,b; dx,dy=x2-x1,y2-y1; L=dx*dx+dy*dy
    t=0 if L==0 else max(0,min(1,((px_-x1)*dx+(py_-y1)*dy)/L))
    return math.hypot(px_-(x1+t*dx),py_-(y1+t*dy))
KEEP_CLEAR=[(SPAWN_PT[0],SPAWN_PT[1],90)]+[(x,y,80) for x,y in OLD_NPC_SPOTS]+[(s[1],s[2],70) for s in SPAWNS]
def blocked(x,y,r):
    if (x/ISLAND_RX)**2+(y/ISLAND_RY)**2>0.93: return True
    for pts,w,_ in ROADS:
        for a,b in zip(pts,pts[1:]):
            if dist_seg(x,y,a,b)<w/2+r+12: return True
    for (x1,y1,x2,y2) in [h[:4] for h in HOUSES]+[STALL,WELL,LIGHTHOUSE,TRAINING,QUAY]+FIELDS+[(CAMP[0]-40,CAMP[1]-40,CAMP[2]+40,CAMP[3]+40)]:
        if x>x1-r-25 and x<x2+r+25 and y>y1-r-30 and y<y2+r+25: return True
    if math.hypot(x-PLAZA[0],y-PLAZA[1])<PLAZA[2]+r+20: return True
    if ((x-POND[0])/(POND[2]+r+25))**2+((y-POND[1])/(POND[3]+r+25))**2<1: return True
    if math.hypot(x-WRECK[0],y-WRECK[1])<130: return True
    for (rx1,ry1,rx2,ry2) in ROCKS:
        if x>rx1-r-10 and x<rx2+r+10 and y>ry1-r-10 and y<ry2+r+10: return True
    for (kx,ky,kr) in KEEP_CLEAR:
        if math.hypot(x-kx,y-ky)<kr+r: return True
    for (tx,ty,tr) in PLACED:
        if math.hypot(x-tx,y-ty)<(tr+r)*0.95: return True
    return False
PLACED=[]
def place_tree(kind,x,y,r,seed):
    if blocked(x,y,r): return False
    PLACED.append((x,y,r))
    if kind=="palm": mk=palm(x,y,r/38,seed)
    elif kind=="pine": mk=pine(x,y,r,seed)
    else: mk=broadleaf(x,y,r,seed,kind)
    add(x-r*1.3,y-r*1.3,x+r*1.6,y+r*1.3,3,mk,over=tree_over(x,y,r))
    SOLIDS.append(tree_trunk(x,y,r))
    return True
# Whispering Woods (between village and camp) - dense, mixed
for i in range(900):
    x=rnd.uniform(150,760); y=rnd.uniform(-40,720)
    if len([p for p in PLACED if 120<p[0]<800])>46: break
    place_tree(rnd.choice([0,0,1,"pine"]),x,y,rnd.uniform(30,44),i)
# north forest band
for i in range(900):
    a=rnd.uniform(0.15*math.pi,0.85*math.pi); k=rnd.uniform(0.7,0.88); x=GRASS_RX*k*math.cos(a); y=GRASS_RY*k*math.sin(a)
    place_tree(rnd.choice([0,1,"pine","pine",2]),x,y,rnd.uniform(28,40),1000+i)
# scattered village / meadow trees
for i in range(500):
    x=rnd.uniform(-1150,1150); y=rnd.uniform(-750,700)
    if (x/GRASS_RX)**2+(y/GRASS_RY)**2<0.95: place_tree(rnd.choice([0,2,1]),x,y,rnd.uniform(24,34),2000+i)
    if len(PLACED)>190: break
# palms on the sand ring
for i in range(260):
    a=rnd.uniform(0,2*math.pi); k=rnd.uniform(0.9,0.97)
    place_tree("palm",ISLAND_RX*k*math.cos(a)*0.985,ISLAND_RY*k*math.sin(a),rnd.uniform(30,38),3000+i)
# bushes, flowers and grass tufts (no collision)
for i in range(260):
    x=rnd.uniform(-1250,1250); y=rnd.uniform(-850,850)
    if (x/GRASS_RX)**2+(y/GRASS_RY)**2>0.97 or blocked(x,y,8): continue
    c=rnd.random()
    if c<0.25: add(x-30,y-25,x+30,y+25,2,bush(x,y,rnd.uniform(14,20),4000+i,rnd.random()<0.4))
    elif c<0.55: add(x-30,y-20,x+30,y+20,1,flowers(x,y,5000+i))
    else: add(x-35,y-20,x+35,y+20,1,tufts(x,y,6000+i))
# shells and starfish on the beach
for i in range(70):
    a=rnd.uniform(0,6.28); k=rnd.uniform(0.92,1.0); x=ISLAND_RX*k*math.cos(a); y=ISLAND_RY*k*math.sin(a); X,Y=S(x,y)
    if i%3==0: mk='<path d="M%.1f %.1f l3 -8 l3 8 l-8 -5 h10 Z" fill="#f28a5a" stroke="#c0603a" stroke-width="0.8"/>'%(X,Y)
    else: mk='<ellipse cx="%.1f" cy="%.1f" rx="4" ry="3" fill="#fff4e0" stroke="#d8bb73"/>'%(X,Y)
    add(x-8,y-8,x+8,y+8,1,mk)

# ======================= COLLISION (ground footprints; smooth shapes so the player slides round them) =======================
def _box(cx,cy,hw,hh): return (round(cx-hw),round(cy-hh),round(cx+hw),round(cy+hh))
def _round(cx,cy,r): return [_box(cx,cy,r,r*0.42),_box(cx,cy,r*0.42,r),_box(cx,cy,r*0.78,r*0.78)]   # circle as an octagon of 3 boxes
def _rc(r): return ((r[0]+r[2])/2,(r[1]+r[3])/2,(r[2]-r[0])/2)
def _fence(pts,t=4):   # axis-aligned fence runs -> thin boxes
    return [(min(a[0],b[0])-t,min(a[1],b[1])-t,max(a[0],b[0])+t,max(a[1],b[1])+t) for a,b in zip(pts,pts[1:])]
SOLIDS+=[house_solid(*h[:4]) for h in HOUSES]
SOLIDS+=_round(*_rc(FOUNTAIN))+_round(*_rc(WELL))+_round(900,-722,28)+_round(*CAMPFIRE,20)+_round(*BEACH_FIRE,15)   # fountain, well, lighthouse, fires
SOLIDS+=[(STALL[0]+4,STALL[1]-4,STALL[2],STALL[1]+18),            # fruit stall counter (the awning behind it is walk-under)
         (SWORD_STAND[0],SWORD_STAND[1],SWORD_STAND[2],-190),       # blade rack, up to the smithy wall
         (STYLE_STAND[0]-4,STYLE_STAND[1]+1,STYLE_STAND[2]+4,STYLE_STAND[1]+13)]   # sparring frame posts + banner foot
SOLIDS+=[_box(x,y,15,9) for x,y in DUMMIES]
SOLIDS+=PALISADE+[(a1+3,b1,a2-3,b2-TENT_TOP) for a1,b1,a2,b2 in TENTS]+[(TOWER[0]+2,TOWER[1],TOWER[2]-2,TOWER[3]-14)]
SOLIDS+=[(round(a+(c-a)*0.08),round(b+(d-b)*0.08),round(c-(c-a)*0.08),round(d-(d-b)*0.08)) for a,b,c,d in ROCKS]
SOLIDS+=[_box(POND[0],POND[1],POND[2]*kx,POND[3]*ky) for kx,ky in ((0.96,0.28),(0.8,0.6),(0.45,0.89))]   # water, as an ellipse of 3 boxes
SOLIDS+=[_box(x,y,10,10) for x,y in CAMP_CRATES+CRATES]+[_box(x,y,9,9) for x,y in CAMP_BARRELS+BARRELS]   # (the raiders' beach camp stays open ground)
SOLIDS+=[_box(x,y,4,4) for x,y in LAMPS+SIGNS+[KEEP_OUT]]+[_box(x,y,3,3) for x,y in UMBRELLAS]
SOLIDS+=[_box(WRECK[0]+dx,WRECK[1]+dy,24,22) for dx,dy in ((-60,-27),(-15,8),(30,42))]   # wreck hull (rotated)
for (x1,y1,x2,y2) in FIELDS: SOLIDS+=_fence([(x1-12,y1+40),(x1-12,y2+12),(x2+12,y2+12),(x2+12,y1-12),(x1-12,y1-12)])
_t=TRAINING; SOLIDS+=_fence([(_t[0],_t[1]+60),(_t[0],_t[3]),(DOJO_GATE[0],_t[3])])+_fence([(DOJO_GATE[1],_t[3]),(_t[2],_t[3]),(_t[2],_t[1]+60)])

# ======================= BACKGROUND + TILES =======================
DEFS=('<pattern id="grs" width="48" height="48" patternUnits="userSpaceOnUse"><rect width="48" height="48" fill="#6cbf4c"/>'
      '<path d="M8 12 l2 -6 l2 6 M30 36 l2 -6 l2 6 M36 10 l1.5 -4 l1.5 4 M14 38 l1.5 -4 l1.5 4 M24 22 l1 -3 l1 3" stroke="#5aac3e" stroke-width="1.4" fill="none"/></pattern>'
      '<pattern id="snd" width="34" height="34" patternUnits="userSpaceOnUse"><rect width="34" height="34" fill="#f0d89c"/>'
      '<circle cx="7" cy="9" r="1" fill="#d9bd7a"/><circle cx="23" cy="25" r="1.2" fill="#d9bd7a"/><circle cx="27" cy="7" r="0.8" fill="#e6cb8a"/></pattern>'
      '<pattern id="cobble" width="22" height="22" patternUnits="userSpaceOnUse"><rect width="22" height="22" fill="#c4b8a4"/>'
      '<rect x="1" y="1" width="9" height="8" rx="2.5" fill="#d6cbb8" stroke="#a89c88"/><rect x="12" y="1" width="9" height="8" rx="2.5" fill="#cfc4b0" stroke="#a89c88"/>'
      '<rect x="6" y="12" width="10" height="8" rx="2.5" fill="#d9cfbd" stroke="#a89c88"/><rect x="-5" y="12" width="9" height="8" rx="2.5" fill="#cfc4b0" stroke="#a89c88"/><rect x="18" y="12" width="9" height="8" rx="2.5" fill="#cfc4b0" stroke="#a89c88"/></pattern>'
      '<pattern id="dirt" width="30" height="30" patternUnits="userSpaceOnUse"><rect width="30" height="30" fill="#e3c98e"/>'
      '<circle cx="6" cy="8" r="1.6" fill="#c9ad72"/><circle cx="20" cy="18" r="1.2" fill="#c9ad72"/><circle cx="25" cy="5" r="1" fill="#d4b97e"/></pattern>'
      '<pattern id="stone" width="40" height="20" patternUnits="userSpaceOnUse"><rect width="40" height="20" fill="#a9a196"/>'
      '<rect x="1" y="1" width="18" height="8" fill="#b7afa4" stroke="#857d72"/><rect x="21" y="1" width="18" height="8" fill="#b1a99e" stroke="#857d72"/>'
      '<rect x="-9" y="11" width="18" height="8" fill="#b1a99e" stroke="#857d72"/><rect x="11" y="11" width="18" height="8" fill="#b7afa4" stroke="#857d72"/><rect x="31" y="11" width="18" height="8" fill="#b1a99e" stroke="#857d72"/></pattern>')
def background():
    cx,cy=S(0,0); rr=random.Random(5)
    b='<rect x="0" y="0" width="%d" height="%d" fill="#1f73c0"/>'%(WW,WH)
    for i in range(0,WH,46):
        off=(i//46%2)*40
        b+='<path d="M%d %d %s" fill="none" stroke="#5fb0e6" stroke-width="2" opacity="0.25"/>'%(-40+off,i," q20 -6 40 0 t40 0"*42)
    b+='<polygon points="%s" fill="#3fb3d6" opacity="0.85"/>'%wobble(cx,cy,ISLAND_RX*1.13,ISLAND_RY*1.16,5)
    b+='<polygon points="%s" fill="#7fdbe8" opacity="0.85"/>'%wobble(cx,cy,ISLAND_RX*1.065,ISLAND_RY*1.085,5)
    b+='<polygon points="%s" fill="#d4f3f2" opacity="0.6"/>'%wobble(cx,cy,ISLAND_RX*1.035,ISLAND_RY*1.05,5)
    b+='<polygon points="%s" fill="url(#snd)" stroke="#d8bb73" stroke-width="3"/>'%wobble(cx,cy,ISLAND_RX*1.02,ISLAND_RY*1.025,5)
    b+='<polygon points="%s" fill="#58a83c" transform="translate(0 7)"/>'%wobble(cx,cy,GRASS_RX,GRASS_RY,9)
    b+='<polygon points="%s" fill="url(#grs)" stroke="#4e9a37" stroke-width="3"/>'%wobble(cx,cy,GRASS_RX,GRASS_RY,9)
    for i in range(40):
        x=rr.uniform(-1100,1100); y=rr.uniform(-750,750)
        if (x/GRASS_RX)**2+(y/GRASS_RY)**2<0.85:
            b+='<ellipse cx="%.0f" cy="%.0f" rx="%.0f" ry="%.0f" fill="#80cf5e" opacity="0.45"/>'%(*S(x,y),rr.uniform(50,120),rr.uniform(30,70))
    return b
def tiles():
    """12 vector tiles. Each keeps the full coordinate space (so the island lines up) but only includes nearby items;
    rotation centers are given in SVG user units, which is what the Scratch renderer expects."""
    bg=background(); out=[]
    items=sorted(ITEMS,key=lambda it:(it[4],-it[5]))
    for j in range(ROWS):
        for i in range(COLS):
            vx,vy=i*TILE,j*TILE
            wx1,wx2=vx-HW,vx+TILE-HW; wy2,wy1=HH-vy,HH-vy-TILE
            body=''.join(it[6] for it in items if it[2]>=wx1-10 and it[0]<=wx2+10 and it[3]>=wy1-10 and it[1]<=wy2+10)
            svg_='<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="%d %d %d %d"><defs>%s</defs>%s%s</svg>'%(TILE,TILE,vx,vy,TILE,TILE,DEFS,bg,body)
            out.append((svg_,vx+TILE/2,vy+TILE/2,wx1+TILE/2,wy1+TILE/2))
    return out
_SHADOW=__import__("re").compile(r'<(?:ellipse|rect)[^>]*fill="#0b2a10"[^>]*/>')
def overhead_items(extra=()):
    """the tall items (roofs, canopies, tents...) + extra (wx1,wy1,wx2,wy2,markup,over) props drawn by sprites, minus their ground shadows"""
    its=sorted([it for it in ITEMS if it[7]],key=lambda it:(it[4],-it[5]))
    return [(it[0],it[1],it[2],it[3],_SHADOW.sub('',it[6]),it[7]) for it in its]+list(extra)
def overhead_tiles(extra=()):
    """Overhead layer: per map tile, the same art as the ground tile but only the tall items (no background).
    It is drawn above the characters (faded) while the player is under one of them; the opaque copy in the
    ground tile below keeps everything else looking unchanged. Same viewBox/centres as tiles()."""
    its=overhead_items(extra); out=[]
    for j in range(ROWS):
        for i in range(COLS):
            vx,vy=i*TILE,j*TILE
            wx1,wx2=vx-HW,vx+TILE-HW; wy2,wy1=HH-vy,HH-vy-TILE
            body=''.join(it[4] for it in its if it[2]>=wx1-10 and it[0]<=wx2+10 and it[3]>=wy1-10 and it[1]<=wy2+10)
            defs='<defs>%s</defs>'%DEFS if 'url(#' in body else ''
            out.append('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="%d %d %d %d">%s%s</svg>'%(TILE,TILE,vx,vy,TILE,TILE,defs,body))
    return out
def full_preview(scale=0.3):
    items=sorted(ITEMS,key=lambda it:(it[4],-it[5]))
    return '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d"><defs>%s</defs>%s%s</svg>'%(WW*scale,WH*scale,WW,WH,DEFS,background(),''.join(it[6] for it in items))
def minimap(scale=0.05):
    """Simplified island for the HUD minimap (160x120)."""
    w,h=WW*scale,WH*scale; o='<rect x="0" y="0" width="%.0f" height="%.0f" rx="10" fill="#1f73c0"/>'%(w,h)
    m=lambda x,y:((x+HW)*scale,(HH-y)*scale)
    cx,cy=m(0,0)
    o+='<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="%.1f" fill="#f0d89c"/>'%(cx,cy,ISLAND_RX*scale*1.02,ISLAND_RY*scale*1.02)
    o+='<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="%.1f" fill="#6cbf4c"/>'%(cx,cy,GRASS_RX*scale,GRASS_RY*scale)
    for (x,y,r) in PLACED:
        if (x/GRASS_RX)**2+(y/GRASS_RY)**2<1: o+='<circle cx="%.1f" cy="%.1f" r="1.3" fill="#3f8f3a"/>'%m(x,y)
    for pts,wd,kind in ROADS:
        o+='<polyline points="%s" fill="none" stroke="%s" stroke-width="1.6"/>'%(" ".join("%.1f,%.1f"%m(*p) for p in pts),"#d6cbb8" if kind=="cobble" else "#e3c98e")
    for (x1,y1,x2,y2,roof,_,_) in HOUSES:
        a,b=m(x1,y2); o+='<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"/>'%(a,b,(x2-x1)*scale,(y2-y1)*scale,roof)
    a,b=m(CAMP[0],CAMP[3]); o+='<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#b99b68" stroke="#7a4c24"/>'%(a,b,(CAMP[2]-CAMP[0])*scale,(CAMP[3]-CAMP[1])*scale)
    a,b=m(TRAINING[0],TRAINING[3]); o+='<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#e3c98a"/>'%(a,b,(TRAINING[2]-TRAINING[0])*scale,(TRAINING[3]-TRAINING[1])*scale)
    a,b=m(POND[0],POND[1]); o+='<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="%.1f" fill="#3f9fd0"/>'%(a,b,POND[2]*scale,POND[3]*scale)
    a,b=m(PLAZA[0],PLAZA[1]); o+='<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#b9b1a2"/>'%(a,b,PLAZA[2]*scale)
    a,b=m(PIER[0],PIER[3]); o+='<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#a0703a"/>'%(a,b,(PIER[2]-PIER[0])*scale,(PIER[3]-PIER[1])*scale)
    o+='<rect x="1" y="1" width="%.0f" height="%.0f" rx="10" fill="none" stroke="#c99a3e" stroke-width="2.5"/>'%(w-2,h-2)
    return '<svg xmlns="http://www.w3.org/2000/svg" width="%.0f" height="%.0f" viewBox="0 0 %.0f %.0f">%s</svg>'%(w,h,w,h,o)
