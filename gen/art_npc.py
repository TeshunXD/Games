# ================= SUNKEN CROWN v0.8: NPCs, portraits, shop stands, dialog + shop interface art =================
import math
from lib import svg, txt, shade, SCR_W, SCR_H, SCR_HW, SCR_HH, ck_cel, ck_ball, ck_limb, ck_fist, ARM_L, ARM_R, FIST_L, FIST_R
from art_world import person, parchment, coin, ICONS, btn, wrap, hair_cap, cloth_cap, beard, fist_icon

# ---------------------------------------------------------------- top-down NPC sprites (64x64, facing right)
def mara():      # blade smith: red bandana over a dark ponytail, leather apron straps, rolled sleeves, a cutlass from her stall
    head=ck_limb(13.6,33.6,22.6,32.6,4.4,"#2b1a12","#0e0806")+cloth_cap("#c8312f","#5a1210",tails=(27,30),front=39.2)
    straps=''.join(ck_limb(23.6,y1,37.6,y2,2.8,"#6b4024","#2a160a")+'<rect x="34" y="%g" width="2.6" height="3" rx="0.6" fill="#d9b04a" stroke="#5c4310" stroke-width="0.6"/>'%(y2-1.5+(0.3 if y2>32 else -0.3)) for y1,y2 in ((22,18.6),(42,45.4)))
    cuffs=''.join(ck_limb(x2-3.2,y2,x2-1.6,y2,7.8,"#5a7cb0") for x1,y1,x2,y2 in (ARM_L,ARM_R))
    item=('<path d="M45.4 48.8 Q54 54 60.6 62 Q55.6 59.6 47.4 52.2 Z" fill="#eef2f6" stroke="#25303c" stroke-width="1" stroke-linejoin="round"/>'
          '<path d="M43 51.6 L48.4 46.4" stroke="#5c4310" stroke-width="3.2" stroke-linecap="round"/><path d="M43 51.6 L48.4 46.4" stroke="#e3b74a" stroke-width="1.6" stroke-linecap="round"/>')
    return person("#3c5c8a","#16243e","#c98c5e",head,item=item,shoulders=cuffs+straps,brow="#2b1a12")
def _wraps(cx,cy,side):   # cloth-wrapped fist (Brin)
    return ck_fist(cx,cy,"#efe8da",side=side,line="#7a7366")+'<path d="M%g %g v9" stroke="#bdb5a4" stroke-width="0.9"/>'%(cx-2,cy-4.5)
def brin():      # martial artist: white gi with crossed lapels, black belt tails, red headband, wrapped fists
    belt=ck_limb(20,30,12,26.6,2.6,"#1d1d1d","#000")+ck_limb(20,34,12.4,38.4,2.6,"#1d1d1d","#000")
    lap='<path d="M26.4 15.6 Q32 20 39.6 25 M26.4 48.4 Q32 44 39.6 39" stroke="#c9c2b2" stroke-width="2.8" fill="none" stroke-linecap="round"/>'
    head=hair_cap("#1d1d1d",38.4)+'<path d="M26 22.6 Q24.4 32 26 41.4" stroke="#e0463a" stroke-width="3" fill="none"/>'
    head+=ck_limb(23.6,31,13,27,2.2,"#e0463a","#6e1a12")+ck_limb(23.6,33,13.6,37.4,2.2,"#e0463a","#6e1a12")
    hands=_wraps(*FIST_L,1)+_wraps(*FIST_R,-1)
    return person("#f2ede2","#7f796c","#8a5a3a",head,hands,under=belt,shoulders=lap,brow="#1d1d1d")
def venn():      # fruit merchant: hooded violet cloak with gold trim, basket of strange fruit
    cloak=ck_cel("M30 11 Q44 12 43.6 32 Q44 52 30 53 Q16.6 52 15.6 32 Q16.6 12 30 11 Z","#7b3fb3",24,20,k=0.9,line="#2e1248")
    cloak+='<path d="M36.4 12.8 Q43.4 18 43 32 Q43.4 46 36.4 51.2" stroke="#e9c24f" stroke-width="1.4" fill="none"/>'
    item=(ck_cel("M42.6 50 Q50 45.6 57.6 50 Q57.6 58.6 50 59.6 Q42.6 58.6 42.6 50 Z","#b07a3a",46,50,k=0.86,line="#4e3014")+
          '<path d="M43.6 53 Q50 55.6 56.6 53 M44.6 56.4 Q50 58.4 55.6 56.4" stroke="#7a5022" stroke-width="0.8" fill="none"/>'+
          ck_ball(47.4,49.6,2.8,"#ffe34d",line="#8a6a0a",sw=1)+ck_ball(52.6,48.8,2.8,"#ff8a27",line="#8a3a08",sw=1)+ck_ball(51,52.6,2.6,"#40d7d1",line="#16706c",sw=1))
    hood=ck_cel("M20.6 32 Q20.6 19.4 33 19.2 Q42 20 43 26.6 Q38.4 25 37.6 32 Q38.4 39 43 37.4 Q42 44 33 44.8 Q20.6 44.6 20.6 32 Z","#6a3399",26,25,k=0.88,line="#2e1248")
    hood+='<path d="M41.6 24 Q37.2 25.6 36.6 32 Q37.2 38.4 41.6 40" stroke="#e9c24f" stroke-width="1.4" fill="none"/>'
    return person("#7b3fb3","#2e1248","#d9a77a",hood,item=item,under=cloak,eye="#4a1a6a")
def sera():      # island guide: cream tunic, teal scarf, long braid down her back, a rolled map
    braid=''.join(ck_ball(x,33.4+0.12*(24-x),2.5,"#6b3a1e",line="#2e1708",hl=False) for x in (21,17.4,13.8,10.2))+ck_ball(7.4,34.6,1.8,"#3fae95",line="#14584a",hl=False)
    scarf=ck_limb(24,20,38.6,24,4.2,"#3fae95","#14584a")+ck_limb(24,44,38.6,40,4.2,"#3fae95","#14584a")+ck_limb(23,22,14.6,15,3.4,"#3fae95","#14584a")
    item=ck_limb(46,51,58,57.6,5.2,"#f2ead2","#7a6a42")+'<path d="M48 49.4 L45.6 54" stroke="#c8312f" stroke-width="1.2"/>'
    return person("#f2efe2","#7f7a64","#f1c08e",hair_cap("#6b3a1e",38.6)+braid,item=item,under="",shoulders=scarf,brow="#4a2a12")
def hale():      # dockmaster: navy pea coat, flat cap with a short peak, grey beard, brass lantern
    patches='<ellipse cx="30.4" cy="15.2" rx="4.4" ry="2.6" fill="#8c96a6" stroke="#2c3646" stroke-width="0.9"/><ellipse cx="30.4" cy="48.8" rx="4.4" ry="2.6" fill="#8c96a6" stroke="#2c3646" stroke-width="0.9"/>'
    cap=ck_cel("M23.6 32 Q23.6 21.4 33.4 21.2 Q40.4 22 41 32 Q40.4 42 33.4 42.8 Q23.6 42.6 23.6 32 Z","#2c3e5c",28,26,k=0.86,line="#0e1828")
    cap+=ck_cel("M39.2 26 Q45.4 32 39.2 38 Q41.2 32 39.2 26 Z","#1b2a42",40,30,k=0.8,line="#0e1828",sw=1.2)
    cap+='<circle cx="32" cy="32" r="1.2" fill="#0e1828"/><path d="M26.4 26 Q29 23.6 33 23.4" stroke="#5a6e90" stroke-width="1.1" fill="none" stroke-linecap="round"/>'
    item=(ck_limb(44.6,49.2,50.6,53.6,1.4,"#3a2a14","#1a1208")+ck_cel("M49.6 52.4 H58 V62.4 H49.6 Z","#c9a24a",51,54,k=0.84,line="#5c4310",sw=1.2)+
          '<rect x="51.4" y="54.2" width="4.8" height="6.4" rx="1" fill="#ffe08a" stroke="#8a6a14" stroke-width="0.7"/>')
    return person("#2c3e5c","#0e1828","#e2b48a",beard("#bdbdbd")+cap,item=item,shoulders=patches,brow="#8a8a8a")

# ---------------------------------------------------------------- front-facing bust portraits (100x100) for dialogs and shops
FACE_D="M31.4 41 Q31.4 22.4 50 21.6 Q68.6 22.4 68.6 41 Q68.6 52.6 63 59.4 Q57.2 66.2 50 66.4 Q42.8 66.2 37 59.4 Q31.4 52.6 31.4 41 Z"
SHOULDER_D="M18.3 86 Q19 71.6 50 70 Q81 71.6 81.7 86 A48 48 0 0 1 18.3 86 Z"     # the bottom follows the frame circle (r 48)
def _eye(x,y,col,lid,look=0.4):
    return ('<ellipse cx="%g" cy="%g" rx="3.7" ry="3.1" fill="#fbf8f2"/>'%(x,y)+
            '<circle cx="%g" cy="%g" r="2.5" fill="%s"/><circle cx="%g" cy="%g" r="1.15" fill="#120a06"/>'%(x+look,y+0.3,col,x+look,y+0.3)+
            '<circle cx="%g" cy="%g" r="0.8" fill="#ffffff"/>'%(x+look-0.9,y-0.7)+
            '<path d="M%g %g Q%g %g %g %g" stroke="%s" stroke-width="1.7" fill="none" stroke-linecap="round"/>'%(x-4,y+0.2,x,y-4.2,x+4,y+0.2,lid))
BROWS={"calm":((-5,-0.6),(5,0.6)),"stern":((-5,1.6),(5,-0.4)),"raised":((-5,-1.4),(5,-0.8)),"sad":((-5,-1),(5,1.2))}
def _bust(skin,outfit,hair_back="",hair_front="",extra="",eye="#2b1a12",mouth="smile",accent=None,brow="#3a2414",brows="calm",lid=None,cheek=""):
    """front-facing bust portrait (100x100) inside a circle r 48 at (50,50); light from the top left"""
    sk=shade(skin,0.55); od=shade(outfit,0.42); lid=lid or shade(skin,0.3)
    b='<circle cx="50" cy="50" r="48" fill="#123063"/><circle cx="50" cy="50" r="48" fill="url(#pg)"/>'
    b+=hair_back
    b+=ck_cel(SHOULDER_D,outfit,30,76,k=0.9,line=od,sw=1.8,dark=0.74)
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
    b+=hair_front+extra
    return svg(100,100,b,'<radialGradient id="pg" cx="50%" cy="35%" r="65%"><stop offset="0" stop-color="#2d5a9a"/><stop offset="1" stop-color="#0e2246"/></radialGradient>')
def _beard(col,long=False,mous=True):
    ln=shade(col,0.6); end=86 if long else 72
    d="M33.6 50 Q34 %g 50 %g Q66 %g 66.4 50 Q64 59.6 57.4 60.6 Q50 57.8 42.6 60.6 Q36 59.6 33.6 50 Z"%(end-6,end,end-6)
    b=ck_cel(d,col,42,58,k=0.9,line=ln,sw=1.4)
    b+='<path d="M44 %g Q46 %g 45 %g M55 %g Q54 %g 55.6 %g" stroke="%s" stroke-width="1" fill="none"/>'%(64,end-10,end-4,64,end-10,end-4,ln)
    if mous: b+=ck_cel("M41 57 Q45 52.6 50 55.2 Q55 52.6 59 57 Q55 56.6 50 58 Q45 56.6 41 57 Z",col,46,55,k=0.86,line=ln,sw=1.2)
    return b
def bust_rook():
    hat=ck_cel("M14.6 33.6 Q20 24 30 22.4 Q40 12.6 50 12.4 Q60 12.6 70 22.4 Q80 24 85.4 33.6 Q74 30 66 31.4 Q50 28 34 31.4 Q26 30 14.6 33.6 Z","#1c1c26",34,22,k=0.9,line="#06060a",sw=1.8)
    hat+='<path d="M17.6 31.6 Q30 27 50 27.4 Q70 27 82.4 31.6" stroke="#e0b84a" stroke-width="1.8" fill="none" stroke-linecap="round"/>'
    hat+=ck_ball(50,22.6,4.4,"#f4f1e8",line="#8a8478",sw=1.2,hl=False)+'<circle cx="50" cy="22.6" r="1.6" fill="#c8312f"/>'
    side='<path d="M31.6 34 Q30.6 42 32.6 47 L35 46 Q34.2 38 35.4 34 Z M68.4 34 Q69.4 42 67.4 47 L65 46 Q65.8 38 64.6 34 Z" fill="#d8d6d0" stroke="#8a8478" stroke-width="1"/>'
    epa=''.join(ck_cel("M%g 78 Q%g 72.6 %g 75 Q%g 80 %g 82.6 Z"%(x,x+9*sg,x+17*sg,x+15*sg,x+3*sg),"#e9c24f",x+4*sg,76,k=0.84,line="#7a5414",sw=1.2) for x,sg in ((22,1),(78,-1)))
    lap='<path d="M43 72 L50 86 L57 72" fill="none" stroke="#e0b84a" stroke-width="1.6"/><path d="M38.6 73 L44 88 M61.4 73 L56 88" stroke="#0b1430" stroke-width="1.4"/>'
    return _bust("#f1c08e","#22305a",hair_front=side+_beard("#ecebe6")+hat,accent=epa+lap,mouth="flat",brow="#d8d6d0",brows="stern")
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
    return _bust("#c98c5e","#3c5c8a",hair_back=hb,hair_front=fringe+band+smudge+hoop,accent=apron,mouth="grin",brow="#2b1a12",brows="raised")
def bust_brin():
    hair=ck_cel("M31.4 37.6 Q31 19.4 50 18.6 Q69 19.4 68.6 37.6 Q64 30 57 31 L53 27.6 L49 31 L44 27.6 L40 31 Q34 31 31.4 37.6 Z","#1d1d1d",40,24,k=0.9,line="#000",sw=1.4)
    hair+='<path d="M38 24 Q44 21 51 21.4" stroke="#55555c" stroke-width="1.2" fill="none" stroke-linecap="round"/>'
    band='<path d="M31.4 35 Q50 29 68.6 35 L68.6 39.4 Q50 33.4 31.4 39.4 Z" fill="#e0463a" stroke="#6e1a12" stroke-width="1.2"/>'
    band+=ck_cel("M68 36.4 L83.6 40 L81 44 Z","#d23c31",74,40,k=0.84,line="#6e1a12",sw=1.1)+ck_cel("M68 38 L80 47.6 L76.4 49.8 Z","#b8332a",72,43,k=0.84,line="#6e1a12",sw=1.1)
    gi='<path d="M40 71.6 L52.4 92 M60 71.6 L47.6 92" stroke="#c9c2b2" stroke-width="3.4" stroke-linecap="round"/><path d="M41.6 71 L50 84.6 L58.4 71" fill="%s"/>'%"#8a5a3a"
    gi+='<path d="M30.6 89.6 Q50 91.4 69.4 89.6 L68 94 Q50 95.6 32 94 Z" fill="#1d1d1d"/>'
    return _bust("#8a5a3a","#f2ede2",hair_front=hair+band,accent=gi,mouth="smile",brow="#1d1d1d",brows="stern")
def bust_venn():
    hood=ck_cel("M22.6 52 Q18.6 13.4 50 11.6 Q81.4 13.4 77.4 52 Q72 30.4 50 29 Q28 30.4 22.6 52 Z","#6a3399",36,20,k=0.9,line="#2e1248",sw=1.8)
    hood+='<path d="M27 46 Q29.6 26 50 23.4 Q70.4 26 73 46" stroke="#e9c24f" stroke-width="1.8" fill="none"/>'
    shadow='<path d="M33 34.6 Q50 27.6 67 34.6 Q60 33.6 50 34 Q40 33.6 33 34.6 Z" fill="#2a1638" opacity="0.5"/>'
    cloak=ck_cel("M20.7 88 Q16 66 30 61 L50 80 L70 61 Q84 66 79.3 88 A48 48 0 0 1 20.7 88 Z","#6a3399",28,72,k=0.9,line="#2e1248",sw=1.8)
    cloak+='<path d="M30 61 L50 80 L70 61" stroke="#e9c24f" stroke-width="1.8" fill="none"/>'+ck_ball(50,80,3.6,"#e9c24f",line="#7a5414",sw=1)
    fruit=ck_ball(73.6,77.6,6.4,"#ff8a27",line="#8a3a08",sw=1.4)+'<path d="M73.6 71.4 q3 -4.4 6.4 -3.2" stroke="#3a7a2a" stroke-width="2" fill="none" stroke-linecap="round"/><path d="M70.4 76 Q73.6 79.4 76.8 76" stroke="#c2410c" stroke-width="1" fill="none"/>'
    return _bust("#d9a77a","#7b3fb3",hair_front=shadow+hood,accent=cloak+fruit,mouth="smirk",eye="#6b2a8a",brow="#3a2414",brows="raised")
def bust_sera():
    hb='<path d="M29.6 42 Q25 70 31 86 L38 62 Z" fill="#6b3a1e" stroke="#2e1708" stroke-width="1.2"/>'
    braid=''.join(ck_ball(x,y,3.6,"#6b3a1e",line="#2e1708",sw=1.1,hl=False) for x,y in ((69,56),(70.6,63),(71.4,70),(71.6,77)))+ck_ball(71.6,82.4,2.2,"#3fae95",line="#14584a",sw=1)
    hf=ck_cel("M30.4 42 Q29.6 18.6 50 18 Q70.4 18.6 69.6 42 Q66 31 58 29.4 Q48 34 36.4 31 Q32.6 34 30.4 42 Z","#6b3a1e",40,24,k=0.9,line="#2e1708",sw=1.4)
    hf+='<path d="M38.6 23 Q45 20 52 20.6" stroke="#a8683a" stroke-width="1.3" fill="none" stroke-linecap="round"/>'
    freckles=''.join('<circle cx="%g" cy="%g" r="0.65" fill="#b86e3e"/>'%p for p in ((37.6,52),(40,53.2),(38.6,54.6),(62.4,52),(60,53.2),(61.4,54.6)))
    scarf=ck_cel("M30 69.6 Q50 81.6 70 69.6 L72 77.6 Q50 90 28 77.6 Z","#3fae95",36,73,k=0.88,line="#14584a",sw=1.4)+ck_cel("M57 80 L61.4 94.6 L53.6 95.4 Z","#36997f",58,84,k=0.84,line="#14584a",sw=1.2)
    return _bust("#f1c08e","#f2efe2",hair_back=hb,hair_front=hf+braid,accent=scarf,mouth="smile",brow="#5a2e14",cheek=freckles)
def bust_hale():
    cap=ck_cel("M28.6 36 Q29 15.6 50 15.2 Q71 15.6 71.4 36 Z","#2c3e5c",38,22,k=0.9,line="#0e1828",sw=1.6)
    cap+=ck_cel("M26 36 Q50 42.6 78 34 L81 38.4 Q50 46.6 24 40 Z","#1b2a42",36,38,k=0.86,line="#0e1828",sw=1.4)
    cap+='<path d="M36 22 Q43 18.6 52 18.6" stroke="#5a6e90" stroke-width="1.3" fill="none" stroke-linecap="round"/>'
    coat=''.join('<circle cx="%g" cy="%g" r="2" fill="#c9cdd4" stroke="#5a6070" stroke-width="0.8"/>'%p for p in ((43,84),(57,84),(43,93),(57,93)))
    coat+='<path d="M41 71 L50 80 L59 71" fill="none" stroke="#0e1828" stroke-width="1.6"/>'+ck_cel("M40 71 L50 80 L36 85 Q34 76 40 71 Z M60 71 L50 80 L64 85 Q66 76 60 71 Z","#34496c",42,74,k=0.9,line="#0e1828",sw=1.2)
    return _bust("#e2b48a","#2c3e5c",hair_front=_beard("#bdbdbd")+cap,accent=coat,mouth="flat",brow="#8a8a8a",brows="stern")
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
