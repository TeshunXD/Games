# Art for Open Seas: Driftwood Cay map, NPCs, enemies, fx, HUD, panels, glyph font. All original vector art.
import math, random, re
from lib import svg, txt, esc, shade, SCR_W, SCR_H, ck_cel, ck_ball, ck_limb, ck_fist, ck_head, ck_torso, ck_shadow, ARM_L, ARM_R, FIST_L, FIST_R

# ---------- characters (64x64 facing right, like the player; drawn with the character kit in lib.py) ----------
def person(body,dark,skin,head="",hands=None,item="",scale=1.0,shoulders="",under="",sleeve=None,arms=(ARM_L,ARM_R),eye="#2b1a12",brow=None,sleeve_w=7.2):
    """under: capes/tails behind the body; item: held prop (drawn under the fist); shoulders: details over the upper arms;
    hands: replaces the two default fists; head: hair/hat drawn over the head"""
    b=ck_shadow()+under+item+ck_torso(body,dark)
    sl=sleeve or body
    for x1,y1,x2,y2 in arms: b+=ck_limb(x1,y1,x2,y2,sleeve_w,sl,dark if sleeve is None else None)
    b+=shoulders
    b+=hands if hands is not None else ck_fist(*FIST_L,skin,side=1)+ck_fist(*FIST_R,skin,side=-1)
    b+=ck_head(skin,eye=eye,brow=brow)+head
    if scale!=1.0:
        n=64*scale
        return '<svg xmlns="http://www.w3.org/2000/svg" width="%.1f" height="%.1f" viewBox="0 0 64 64">%s</svg>'%(n,n,b)
    return svg(64,64,b)
def hair_cap(col,front=38.6,line=None):
    """hair covering the back and crown of a head at (34,32) r10, hairline at x=front"""
    ln=line or shade(col,0.45)
    d="M24 32 Q24 21.6 33.4 21.4 Q%g 22 %g 27 Q%g 32 %g 37 Q%g 42 33.4 42.6 Q24 42.4 24 32 Z"%(front-1,front,front-1.4,front,front-1)
    return ck_cel(d,col,28,26,k=0.86,line=ln)+'<path d="M26.6 26.4 Q29 23.4 33 23.2" stroke="%s" stroke-width="1.1" fill="none" stroke-linecap="round"/>'%shade(col,1.45)
def cloth_cap(col,line,tails=(28,36),front=39.6,dots=False):
    """a head cloth (bandana / wrap) knotted at the back with two tails"""
    b=''
    for ty,dy in ((tails[0],-1),(tails[1],1)):
        b+=ck_cel("M22.8 32 L%g %g Q%g %g %g %g Z"%(11.4,ty+dy*2.6,10.6,ty,12.6,ty-dy*1.8),shade(col,0.9 if dy>0 else 1),16,32,k=0.86,line=line)
    b+=ck_cel("M24.2 32 Q24.2 22.2 33.4 21.6 Q38.6 22 %g 27.4 Q%g 32 %g 36.6 Q38.6 42 33.4 42.4 Q24.2 41.8 24.2 32 Z"%(front,front+0.8,front),col,28,26,k=0.88,line=line)
    b+='<path d="M%g 23.8 Q%g 32 %g 40.2" stroke="%s" stroke-width="1.3" fill="none"/>'%(front-2.4,front,front-2.4,line)
    if dots: b+=''.join('<circle cx="%g" cy="%g" r="0.95" fill="#f6ddd6"/>'%p for p in ((28,26),(33,25.6),(29.4,31.6),(34.4,32),(28,37.6),(33,38.2)))
    return b+ck_ball(22.6,32,2.5,col,line=line,hl=False)
def beard(col,big=False):
    ln=shade(col,0.55); w=6.4 if big else 4.6
    return ck_cel("M42.4 %g Q%g 32 42.4 %g Q44.2 32 42.4 %g Z"%(32-w,46+w*0.5,32+w,32-w),col,43.4,30,k=0.82,line=ln)
def club():   # knotted wooden club with an iron band and studs
    return (ck_limb(44,49,52,53.4,3.6,"#6b4424","#2e1c0c")+ck_limb(51.6,53.2,58.6,57,7.4,"#8a5a2e","#2e1c0c")+
            '<path d="M52.6 50.6 L50.4 55.2" stroke="#5a5f68" stroke-width="2.2"/>'+
            ''.join('<circle cx="%g" cy="%g" r="1" fill="#c9cdd4" stroke="#3a3e46" stroke-width="0.6"/>'%p for p in ((56,53.6),(58.6,58.6),(55,58.2),(59.8,55))))
def cutlass(): # plain raider's cutlass: curved steel, brass cross-guard
    return ('<path d="M45.4 48.8 Q54 54 60.6 62 Q55.6 59.6 47.4 52.2 Z" fill="#dfe4ea" stroke="#2c333c" stroke-width="1" stroke-linejoin="round"/>'
            '<path d="M47 50.8 Q54 55.4 59 60.4" stroke="#ffffff" stroke-width="0.8" fill="none"/>'
            '<path d="M43 51.6 L48.4 46.4" stroke="#6b4a10" stroke-width="3.2" stroke-linecap="round"/><path d="M43 51.6 L48.4 46.4" stroke="#e3b74a" stroke-width="1.6" stroke-linecap="round"/>')
def axe():     # the Chief's great axe: long haft, leather grip, crescent head with a bright bevel (inside the 64 box)
    return (ck_limb(42.4,47.4,58.6,56.6,3.4,"#6b4424","#2a180a")+ck_limb(44,48.4,48,50.8,4,"#3a2414","#1a0e06")+
            ck_cel("M50.6 49.6 Q60.4 44 62.4 53.6 Q61.4 61.6 52.6 62.2 Q56.4 55.6 50.6 49.6 Z","#b8c0ca",55,52,k=0.84,line="#3a3f48")+
            '<path d="M56.2 47.4 Q61.6 49.8 61.6 55.4" stroke="#ffffff" stroke-width="1.1" fill="none" stroke-linecap="round"/>')
def bandit():  # Island Bandit: patched leather jerkin, torn shirt sleeves, red bandana, studded club
    sh=('<path d="M25.6 17 l4.2 -0.8 l0.6 3.4 l-4.2 0.8 Z" fill="#a06e3c" stroke="#3a2410" stroke-width="0.8"/>'
        '<path d="M35.6 13.6 l1.4 2.4 l1.2 -2 M35.6 50.4 l1.4 -2.4 l1.2 2" stroke="#7a6a48" stroke-width="0.9" fill="none"/>')
    return person("#7a5230","#33200e","#d39b6a",cloth_cap("#b8322c","#4e100c",tails=(26,38)),item=club(),shoulders=sh,sleeve="#d9c9a2",brow="#3a2410")
def raider():  # Shore Raider: blue-and-white striped shirt, teal head wrap with a long tail, gold earring, cutlass
    st=''.join('<path d="M%g %g L%g %g" stroke="#2a4f9a" stroke-width="2.2"/>'%(x,y1,x,y2) for x,y1,y2 in ((23.6,17.6,46.4),(28.2,14.6,49.4),(32.8,13.8,50.2),(37.4,15.2,48.8)))
    head=('<path d="M23 34 Q16 40 8.6 39" stroke="#0f4a46" stroke-width="4.6" fill="none" stroke-linecap="round"/><path d="M23 34 Q16 40 8.6 39" stroke="#1f8f8a" stroke-width="2.4" fill="none" stroke-linecap="round"/>'
          +cloth_cap("#1f8f8a","#0b3a37",tails=(30,33))+'<circle cx="33.4" cy="43.6" r="1.5" fill="none" stroke="#e3b74a" stroke-width="1"/>')
    return person("#eef0f2","#2a3a56","#8a5a3a",head,item=cutlass(),shoulders=st,sleeve="#2a4f9a",brow="#2b1a12")
def chief():   # Bandit Chief: fur-trimmed cape, iron pauldrons on a crimson coat, horned iron helm, braided beard, great axe
    cape=ck_cel("M27 16 Q6 13 4.6 32 Q6 51 27 48 Z","#5e3a22",14,22,k=0.9,line="#2a160a")
    cape+=''.join('<path d="M%g %g l-3.6 %g" stroke="#3a2212" stroke-width="1" stroke-linecap="round"/>'%(9.6,y,(y-32)*0.06) for y in (20,26,32,38,44))
    fur="M31 13.4"+"".join(" Q%.1f %.1f %.1f %.1f"%(30-12.6*math.cos(math.radians(a+9)),32-19.4*math.sin(math.radians(a+9)),30-10.4*math.cos(math.radians(a+18)),32-17.2*math.sin(math.radians(a+18))) for a in range(-90,90,18))+" Q24 32 31 13.4 Z"
    fur=ck_cel(fur,"#cbb48c",20,24,k=0.9,line="#5e4c30")+'<path d="M22.6 24 Q20.6 32 22.6 40" stroke="#9c8660" stroke-width="1" fill="none"/>'
    paul=''.join(ck_cel("M24 %g Q31 %g 37.4 %g Q31 %g 24 %g Z"%(y,y-4.8*s,y,y+3.6*s,y),"#7d838c",28,y-2*s,k=0.84,line="#2e3238")+
                 ''.join('<circle cx="%g" cy="%g" r="0.8" fill="#d9dde3"/>'%(x,y-1.2*s) for x in (27.4,31,34.6)) for y,s in ((15.4,1),(48.6,-1)))
    def _horn(f):   # f maps a y on the upper side to its mirror for the lower horn
        return (ck_cel("M27 %g Q22.4 %g 18.6 %g Q25.8 %g 33.2 %g Z"%(f(23.8),f(18.4),f(10.6),f(15.2),f(22.4)),"#efe6cf",26,f(19),k=0.8,line="#5a4a2a",sw=1.1)+
                '<path d="M23.4 %g l3.2 %g M21 %g l2.6 %g" stroke="#a8946a" stroke-width="1"/>'%(f(18.6),f(19.6)-f(18.6),f(14.4),f(15.6)-f(14.4)))
    horns=_horn(lambda y: y)+_horn(lambda y: 64-y)
    helm=ck_cel("M24.4 32 Q24.4 21.4 33.6 21.2 Q39.8 21.8 40 27 Q38.8 32 40 37 Q39.8 42.2 33.6 42.8 Q24.4 42.6 24.4 32 Z","#7d838c",28.6,26,k=0.86,line="#2a2e34")
    helm+='<path d="M39.6 32 H44.4" stroke="#2a2e34" stroke-width="3.4" stroke-linecap="round"/><path d="M39.6 32 H44" stroke="#9aa1aa" stroke-width="1.4" stroke-linecap="round"/>'
    helm+='<path d="M27 25.4 Q30 23 34 23" stroke="#c4cad2" stroke-width="1.2" fill="none" stroke-linecap="round"/><circle cx="30.4" cy="32" r="1.4" fill="#c4cad2" stroke="#2a2e34" stroke-width="0.7"/>'
    return person("#9a2f24","#3e0e08","#c48a5a",beard("#2b1d16",True)+horns+helm,item=axe(),under=cape,shoulders=fur+paul,sleeve="#4a2a18",scale=1.55,brow="#1a0e08")
def rook():    # Captain Rook: navy captain's coat with gold epaulettes, white beard, bicorne worn side to side
    tails=ck_cel("M25 19 L11 21.4 Q8.6 32 11 42.6 L25 45 Z","#1b2748",20,24,k=0.9,line="#0a1024")+'<path d="M11 32 H21" stroke="#0a1024" stroke-width="1.2"/>'
    ep=''.join(ck_cel("M24.6 %g Q30.5 %g 35.2 %g Q30.5 %g 24.6 %g Z"%(y,y-3.6*s,y,y+3.6*s,y),"#e9c24f",27,y-1.5*s,k=0.82,line="#7a5414",sw=1.2) for y,s in ((14.6,1),(49.4,-1)))
    cuffs=''.join(ck_limb(x2-1.6,y2,x2+0.2,y2,7.8,"#e3b74a") for x1,y1,x2,y2 in (ARM_L,ARM_R))
    hat=hair_cap("#d8d6d0",37)+ck_cel("M30 11.6 Q36.4 19 36.8 32 Q36.4 45 30 52.4 Q25.6 45 25.4 32 Q25.6 19 30 11.6 Z","#1c1c26",28,24,k=0.88,line="#06060a")
    hat+='<path d="M31.2 14.6 Q35.4 21 35.6 32 Q35.4 43 31.2 49.4" stroke="#e0b84a" stroke-width="1.3" fill="none"/>'
    hat+='<circle cx="34.6" cy="32" r="2.4" fill="#f4f1e8" stroke="#8a8478" stroke-width="0.8"/><circle cx="34.6" cy="32" r="0.9" fill="#c8312f"/>'
    return person("#22305a","#0b1430","#f1c08e",beard("#ecebe6")+hat,under=tails,shoulders=ep+cuffs,brow="#8a8478")
def ship_svg(locked):
    """starter sloop from above, bow to the right (220x84, centre 110,42): planked deck, stern cabin, mast + boom with
    a wind-filled mainsail, bowsprit with a jib, rudder, barrels and a coiled line"""
    W_D,W_L,W_K="#5e341a","#2a160a","#b9834a"          # hull wood, ink, deck planks
    b='<ellipse cx="100" cy="46" rx="98" ry="38" fill="#0a2a4a" opacity="0.28"/>'
    b+='<path d="M10 37 L4 38 L4 46 L10 47 Z" fill="#4a2a14" stroke="%s" stroke-width="2" stroke-linejoin="round"/>'%W_L      # rudder
    b+='<path d="M196 40 L217 37.6" stroke="%s" stroke-width="5.4" stroke-linecap="round"/><path d="M196 40 L217 37.6" stroke="#7a4a24" stroke-width="3" stroke-linecap="round"/>'%W_L
    hull="M10 42 Q10 9 64 7.4 Q150 6.6 199 40 Q150 75.4 64 76.6 Q10 75 10 42 Z"
    b+=ck_cel(hull,W_D,60,20,k=0.94,line=W_L,sw=3,dark=0.72)
    deck="M19 42 Q19 17 66 15.6 Q144 15 184 40 Q144 69 66 68.4 Q19 67 19 42 Z"
    b+='<path d="%s" fill="%s"/>'%(deck,W_K)
    for y in (24,32,40,48,56,64):                                  # planks run fore-aft; each line stops inside the deck edge
        t=abs(y-42)/27.0; x0=19+47*(1-(1-t*t)**0.5)+3; x1=184-110*t**1.6-6
        b+='<path d="M%.1f %d H%.1f" stroke="#8f5f30" stroke-width="1.2"/>'%(x0,y,x1)
    b+=''.join('<path d="M%d %d v8" stroke="#8f5f30" stroke-width="1"/>'%(x,y) for x,y in ((60,24),(120,32),(86,40),(150,48),(52,56),(104,64)))
    b+='<path d="M19.6 38 Q22 18 66 16.4 Q140 16 178 36" stroke="#d6a466" stroke-width="1.6" fill="none" stroke-linecap="round"/>'   # sunlit rail
    b+='<path d="%s" fill="none" stroke="%s" stroke-width="1.4"/>'%(deck,shade(W_D,0.8))
    b+=''.join('<circle cx="%.1f" cy="%.1f" r="1.5" fill="#3a2010"/>'%p for p in ((40,13),(80,10.6),(120,11.8),(160,20.6),(40,71),(80,73.4),(120,72.2),(160,63.4)))
    b+=ck_cel("M28 27 H58 Q61 27 61 30 V54 Q61 57 58 57 H28 Q25 57 25 54 V30 Q25 27 28 27 Z","#7a4a24",30,32,k=0.9,line=W_L,sw=2)     # stern cabin
    b+='<path d="M27 42 H59" stroke="%s" stroke-width="1.4"/><rect x="36" y="33" width="14" height="6" rx="1.4" fill="#9fd8f0" stroke="%s" stroke-width="1.2"/>'%(W_L,W_L)
    b+='<rect x="128" y="35" width="16" height="14" rx="2" fill="#6b4020" stroke="%s" stroke-width="1.6"/>'%W_L+''.join('<path d="M%d 36 V48" stroke="%s" stroke-width="1"/>'%(x,W_L) for x in (132,136,140))  # hatch grate
    b+=ck_ball(160,58,4.6,"#9a6a36",line=W_L,sw=1.4,hl=False)+'<circle cx="160" cy="58" r="2.4" fill="none" stroke="%s" stroke-width="1"/>'%W_L
    b+=ck_ball(150,60.6,4.2,"#9a6a36",line=W_L,sw=1.4,hl=False)
    b+='<circle cx="72" cy="60" r="5" fill="none" stroke="#d9c08a" stroke-width="2"/><circle cx="72" cy="60" r="2.4" fill="none" stroke="#d9c08a" stroke-width="1.6"/>'   # coiled line
    b+='<path d="M104 40 L196 40" stroke="#e6dcc4" stroke-width="0.9"/>'                                                                       # forestay
    b+=ck_cel("M118 40 Q150 34 186 39.6 Q152 30 118 40 Z","#efe6d0",150,36,k=0.9,line="#8a7a5a",sw=1.1)                                       # jib
    b+='<path d="M104 41 L36 43" stroke="%s" stroke-width="4.4" stroke-linecap="round"/><path d="M104 41 L36 43" stroke="#8a5a2a" stroke-width="2.2" stroke-linecap="round"/>'%W_L   # boom
    sail="M101 41.4 Q78 70 38 44 Q72 50 101 41.4 Z"
    b+=ck_cel(sail,"#f3ead7",80,46,k=0.9,line="#8a7a5a",sw=1.4)
    b+='<path d="M86 46.6 Q80 56 72 57.6 M70 46.6 Q64 53 56 52.4" stroke="#c9bb98" stroke-width="1" fill="none"/>'
    b+='<path d="M94 44.6 Q88 59 79 62.6" stroke="#c8312f" stroke-width="2.6" fill="none" stroke-linecap="round"/>'
    b+=ck_ball(104,41,5.4,"#6b3e1e",line=W_L,sw=1.8)                                                                                           # mast
    if locked:
        b+='<circle cx="157" cy="40" r="15" fill="#14110c" stroke="#f2c14e" stroke-width="2.4"/>'
        b+='<path d="M151.4 38 v-4.6 a5.6 5.6 0 0 1 11.2 0 V38" fill="none" stroke="#f2c14e" stroke-width="2.6"/>'
        b+=ck_cel("M149 37.6 H165 V48.6 Q165 50 163.6 50 H150.4 Q149 50 149 48.6 Z","#f2c14e",152,40,k=0.86,line="#6b4a10",sw=1.2)
        b+='<circle cx="157" cy="42.6" r="1.8" fill="#4a3208"/><path d="M157 43.6 V46.6" stroke="#4a3208" stroke-width="1.6"/>'
    return svg(220,84,b)

# ---------- gear layers for the player ----------
def gear_fist():   # cloth hand wraps over both fists (knuckle band + wrist band), lined up with the kit fists
    b=''
    for (cx,cy) in (FIST_L,FIST_R):
        b+='<g transform="translate(%g %g)">'%(cx,cy)
        b+='<rect x="-6" y="-3" width="3" height="6" rx="1.2" fill="#f4efe2" stroke="#7a7262" stroke-width="1"/>'
        b+='<rect x="0.4" y="-4.9" width="2.8" height="9.8" rx="1.3" fill="#f4efe2" stroke="#7a7262" stroke-width="1"/>'
        b+='<path d="M1.8 -4.4 V4.4 M-4.5 -2.6 V2.6" stroke="#c9c1ae" stroke-width="0.8"/></g>'
    return svg(64,64,b)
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
def fist_icon(cx,cy,sc,skin,wrap=None,wrap_line=None):
    """front-facing clenched fist for icons: four knuckles, thumb across the front, wrist; optional hand wraps"""
    ln=shade(skin,0.42); g='<g transform="translate(%g %g) scale(%g)">'%(cx,cy,sc)
    g+=ck_cel("M-6 6 H6 V13 H-6 Z",shade(skin,0.9),-4,8,k=0.86,line=ln,sw=1.4)
    g+=ck_cel("M-8.4 -3 Q-8.6 8.6 0 9 Q8.6 8.6 8.4 -3 Z",skin,-5,0,k=0.88,line=ln,sw=1.4)
    for i,x in enumerate((-8.4,-4.2,0,4.2)):
        g+=ck_cel("M%g -9.6 h4.2 a2.1 2.1 0 0 1 2.1 2.1 v5 a2.1 2.1 0 0 1 -2.1 2.1 h-4.2 a2.1 2.1 0 0 1 -2.1 -2.1 v-5 a2.1 2.1 0 0 1 2.1 -2.1 Z"%(x+2.1-2.1,),skin,x+1.4,-8.4,k=0.86,line=ln,sw=1.3)
    g+=ck_cel("M-9 1 Q-9 -1 -7 -1 H2.6 Q5.2 -1 5.2 1.6 Q5.2 4.4 2.6 4.4 H-7 Q-9 4.4 -9 2.6 Z",skin,-6,0.4,k=0.86,line=ln,sw=1.3)
    if wrap:
        wl=wrap_line or shade(wrap,0.5)
        g+='<path d="M-6.2 7 H6.2 V10 H-6.2 Z M-6.2 11 H6.2 V13 H-6.2 Z" fill="%s" stroke="%s" stroke-width="1"/>'%(wrap,wl)
        g+='<path d="M-8.6 -5.8 H8.6" stroke="%s" stroke-width="3.2"/><path d="M-8.6 -5.8 H8.6" stroke="%s" stroke-width="0.8" stroke-dasharray="2 1.6"/>'%(wrap,wl)
    g+='<path d="M-6.6 -7.6 Q-5.4 -8.8 -4 -8.6" stroke="%s" stroke-width="1" fill="none" stroke-linecap="round"/>'%shade(skin,1.4)
    return g+'</g>'
def _leaf(x,y,a,col="#3f8a2a"):
    return '<path d="M%g %g q4 -5.4 9 -2.4 q-3.6 5 -9 2.4 Z" fill="%s" stroke="%s" stroke-width="1.1" stroke-linejoin="round" transform="rotate(%g %g %g)"/><path d="M%g %g q4 -2 7.6 -2" stroke="%s" stroke-width="0.8" fill="none" transform="rotate(%g %g %g)"/>'%(x,y,col,shade(col,0.45),a,x,y,x+0.6,y-0.4,shade(col,1.4),a,x,y)
def fruit_icon(kind):
    """the four Fruits: each its own original shape (no swirl patterns)"""
    if kind=="volt":   # lemon-shaped, ridged, a bright zigzag seam
        g=ck_cel("M25 15 Q36 16.4 36.6 27.6 Q36 38.6 25 39.6 Q14 38.6 13.4 27.6 Q14 16.4 25 15 Z","#ffd83a",20,22,k=0.88,line="#8a6200",sw=1.6)
        g+='<path d="M15.4 27 L19.4 23 L22.6 29 L26.4 22.6 L29.6 29 L33.4 23.4 L35 26" stroke="#fff6c2" stroke-width="2.2" fill="none" stroke-linejoin="round" stroke-linecap="round"/>'
        g+='<path d="M18 33.6 Q25 36.6 32 33.6" stroke="#c99a10" stroke-width="1.1" fill="none"/>'
        g+='<path d="M25 15.6 Q25.6 12 27.6 10.4" stroke="#5a3a14" stroke-width="1.8" fill="none" stroke-linecap="round"/>'+_leaf(26.6,12,-20)
    elif kind=="gust": # three soft lobes like a puffed cloud, two pale wind grooves
        g=ck_cel("M16.6 22 Q16.6 14.6 25 14.6 Q33.4 14.6 33.4 22 Q38.6 24 37.4 30.6 Q36 38.4 25 38.6 Q14 38.4 12.6 30.6 Q11.4 24 16.6 22 Z","#3fd0c8",21,22,k=0.88,line="#0f5e5a",sw=1.6)
        g+='<path d="M16.4 26.6 Q22 24.4 26.4 27.4 Q30.4 30 34.6 27.6 M17.6 32.4 Q23 30.6 27 33 Q30.6 35 33.4 33.2" stroke="#c8fbf6" stroke-width="1.6" fill="none" stroke-linecap="round"/>'
        g+='<path d="M25 15 Q24.6 11.6 26.6 9.6" stroke="#5a3a14" stroke-width="1.8" fill="none" stroke-linecap="round"/>'+_leaf(25.6,11.6,-35,"#2f7a3a")
    elif kind=="ember":# a flame-tipped teardrop with a yellow heart
        g=ck_cel("M26 12.4 Q29 18 34.4 22.6 Q38.4 27 37 32 Q35 39.6 25 39.6 Q15 39.6 13 32 Q11.6 26 17.4 21.6 Q18.4 25.4 21.4 25.6 Q20.4 18 26 12.4 Z","#ff7a1f",20,24,k=0.88,line="#7a2406",sw=1.6)
        g+=ck_cel("M25.6 22.6 Q30.6 27.6 30.6 31.6 Q30.6 36 25 36 Q19.4 36 19.4 31.6 Q19.4 28.4 22.6 26.6 Q23 29.6 24.4 29.6 Q23.6 25.6 25.6 22.6 Z","#ffd84a",22,28,k=0.86,line="#c2410c",sw=1)
        g+=_leaf(26.6,13,-60,"#3f7a2a")
    else:              # pebble: a knobbly stone-skinned gourd, plated facets
        g=ck_cel("M25 13.8 Q31.4 14.2 34 19.6 Q39 23.6 37.6 30.6 Q36 39 25 39.4 Q14 39 12.4 30.6 Q11 23.6 16 19.6 Q18.6 14.2 25 13.8 Z","#9aabbb",20,22,k=0.88,line="#36414c",sw=1.6)
        g+='<path d="M16.6 24 L22 21 L28.6 22.6 L33.2 26.4 M22 21 L21 29 L26.4 33.6 L33.6 31.4 M21 29 L14.4 30.4 M28.6 22.6 L26.4 33.6 M26.4 33.6 L24.6 38.6" stroke="#6b7a88" stroke-width="1.1" fill="none" stroke-linejoin="round"/>'
        g+='<path d="M18.4 21.6 Q20 18.4 23.6 17.6" stroke="#dbe4ec" stroke-width="1.3" fill="none" stroke-linecap="round"/>'
        g+='<path d="M25 14.4 Q24.4 11 26.4 9.4" stroke="#5a3a14" stroke-width="1.8" fill="none" stroke-linecap="round"/>'+_leaf(25.6,11.4,-28,"#4a7a3a")
    return g
ICONS={   # sword tiles are added by art_sword (rusty, sailor, saber, shusui)
 "none":'',
 "fist":fist_icon(25,26.6,1.05,"#f1c08e"),
 "brawl":'<path d="M9 30 L14 26 L11 21 L17.4 21.6 L18 15 L22.6 19.6 L27.4 14 L28.6 20.4 L35 18.4 L32.6 24 L40 25.6 L33.6 29" fill="#e8822a" stroke="#8a3e0a" stroke-width="1.4" stroke-linejoin="round" opacity="0.95"/>'+fist_icon(25,28,1.0,"#e2a878","#f6efe2","#8a3e0a"),
 "tide":'<path d="M7 34 Q10 24 19 22.4 Q14 27.6 18.6 30.6 Q24 33 30 28 Q38 21.6 44 27 Q40 26.6 37.6 30 Q34 37 24 37.6 Q13 38 7 34 Z" fill="#3fa8e0" stroke="#14507a" stroke-width="1.4" stroke-linejoin="round"/><path d="M12 33 Q17 35.4 23 34.4" stroke="#d8f0ff" stroke-width="1.3" fill="none" stroke-linecap="round"/>'+fist_icon(25,25.4,0.95,"#f1c08e","#bfe6ff","#14507a"),
 "volt":fruit_icon("volt"),
 "gust":fruit_icon("gust"),
 "ember":fruit_icon("ember"),
 "pebble":fruit_icon("pebble"),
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
