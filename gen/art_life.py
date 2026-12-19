# ================= SUNKEN CROWN v0.11: island life, discoveries, bounties, milestones, combat polish art =================
import math, random
from lib import svg, txt, shade, ck_cel, ck_ball, ck_limb, ck_fist, ARM_L, ARM_R, FIST_L, FIST_R
from art_world import person, panel, coin, ICONS, hair_cap
from art_quest import _card, _bar, _chips, GOLD, INK, PARCH

# ---------------------------------------------------------------- villagers (64x64 top-down, facing right) + 2-frame walk
VILLAGERS=[  # body, dark, skin, hair colour, accessory
 ("#d0644a","#7a2a1a","#f1c08e","#4a2a14","basket"),
 ("#5a9a5a","#2a5a2a","#8a5a3a","#1d1d1d","straw"),
 ("#7a8fc8","#3a4a7a","#e2b48a","#c8a050","scarf"),
 ("#c89a3a","#6a4a14","#d9a77a","#6b3a1e","bucket"),
 ("#a05aa0","#5a2a5a","#f1c08e","#2b1a12","bun")]
def villager(k,step):
    body,dark,skin,hair,acc=VILLAGERS[k]
    head=hair_cap(hair,38.4)
    if acc=="straw": head=ck_ball(33,32,13,"#e8cf7a",line="#8a6a1e",k=0.86)+'<circle cx="33" cy="32" r="9.6" fill="none" stroke="#c9ac52" stroke-width="1"/>'+ck_ball(32,32,7.2,"#dcbf5e",line="#8a6a1e",hl=False)+'<path d="M24.6 32 a7.4 7.4 0 0 1 14.8 0" stroke="#c8312f" stroke-width="1.6" fill="none"/>'
    if acc=="bun": head+=ck_ball(22.4,32,4.4,hair,line=shade(hair,0.45),k=0.8)
    item=""
    if acc=="basket": item=(ck_cel("M43 49.6 Q50 45.6 57 49.6 Q57 57.4 50 58.4 Q43 57.4 43 49.6 Z","#b07a3a",46,50,k=0.86,line="#4e3014")+
                            ck_ball(47.6,49.8,2.4,"#e0463a",line="#6e1a12",sw=1)+ck_ball(52.4,50.4,2.4,"#7be08a",line="#2a6a3a",sw=1))
    if acc=="bucket": item=ck_cel("M45.4 46.6 H56.4 L55.4 58.4 H46.4 Z","#8a8f96",47,49,k=0.86,line="#3a3f46")+'<ellipse cx="50.9" cy="47.6" rx="4.8" ry="1.6" fill="#5ab8e8" stroke="#2a6a94" stroke-width="0.7"/>'
    sh=ck_limb(24,20.6,37.6,23.4,4,"#e0463a","#6e1a12")+ck_limb(24,43.4,37.6,40.6,4,"#e0463a","#6e1a12") if acc=="scarf" else ""
    # walk cycle: arms swing forward/back in opposite phase
    sw=[-2.5,2.5][step]
    fl=(FIST_L[0]+sw,FIST_L[1]); fr=(FIST_R[0]-sw,FIST_R[1])
    arms=((ARM_L[0],ARM_L[1],ARM_L[2]+sw,ARM_L[3]),(ARM_R[0],ARM_R[1],ARM_R[2]-sw,ARM_R[3]))
    hands=ck_fist(*fl,skin,side=1)+ck_fist(*fr,skin,side=-1)
    return person(body,dark,skin,head,hands,item=item,shoulders=sh,arms=arms)
GREETINGS=["Fine day for sailing!","Rook's been busy at the harbor.","Mind the bandits up north-east.","Fresh fruit at Venn's stand!",
           "Heard there's treasure in the woods...","The lighthouse keeps us safe.","Mara's blades are the sharpest.","Have you tried Sera's fountain?"]
def bubble(line):
    w=max(60,len(line)*6.2+22)
    b='<rect x="1" y="1" width="%.0f" height="24" rx="8" fill="#fffaea" stroke="#5a4a2a" stroke-width="1.5"/>'%(w-2)
    b+='<path d="M%.0f 24 l6 8 l4 -8 Z" fill="#fffaea" stroke="#5a4a2a" stroke-width="1.5"/><rect x="%.0f" y="21" width="12" height="4" fill="#fffaea"/>'%(w/2-5,w/2-6)
    return svg(int(w),34,b+txt(w/2,17,line,10.5,"#2b2210"))

# ---------------------------------------------------------------- ambient: gulls, ocean glints, campfire, fountain, lighthouse beacon
def gull(f):
    """3 wing frames, 60x44, flying right; soft shadow offset below"""
    span=[16,4,-10][f-1]
    b='<ellipse cx="34" cy="38" rx="10" ry="3" fill="#000" opacity="0.18"/>'
    b+='<path d="M14 %d Q22 %d 30 18 Q38 %d 46 %d" fill="none" stroke="#f4f4f0" stroke-width="4.5" stroke-linecap="round"/>'%(18-span,18-span*0.6,18-span*0.6,18-span)
    b+='<path d="M14 %d Q22 %d 30 18 Q38 %d 46 %d" fill="none" stroke="#5a6470" stroke-width="1.4" stroke-linecap="round"/>'%(18-span,18-span*0.6,18-span*0.6,18-span)
    b+='<ellipse cx="30" cy="19" rx="7" ry="3.2" fill="#ffffff" stroke="#5a6470" stroke-width="1.2"/><path d="M37 19 l5 -1 l-5 2Z" fill="#f2a63a"/>'
    return svg(60,44,b)
def glint(f):
    """ocean sparkle, 5 frames 24x24"""
    s=[0.3,0.8,1.0,0.6,0.2][f-1]
    b='<path d="M12 %.1f L13.5 10.5 L%.1f 12 L13.5 13.5 L12 %.1f L10.5 13.5 L%.1f 12 L10.5 10.5 Z" fill="#ffffff" opacity="%.2f"/>'%(12-10*s,12+10*s,12+10*s,12-10*s,0.4+0.6*s)
    return svg(24,24,b+'<ellipse cx="12" cy="12" rx="%.1f" ry="%.1f" fill="none" stroke="#ffffff" stroke-width="1" opacity="%.2f"/>'%(7*s+1,3*s+1,0.5*s))
def wave(f):
    """little foam crest drifting on open water, 4 frames 40x16"""
    o=[0.0,0.55,0.8,0.35][f-1]; d=[0,2,4,6][f-1]
    return svg(40,16,'<path d="M4 %d q8 -6 16 0 t16 0" fill="none" stroke="#ffffff" stroke-width="2.4" stroke-linecap="round" opacity="%.2f"/>'%(10-d/3,o))
def campfire(f):
    rr=random.Random(f*7); b=""
    from art_fx import tongue, EMB, EMB_Y
    for k in range(6):
        b+='<path d="%s" fill="%s" opacity="0.92"/>'%(tongue(30,40,-90+rr.uniform(-28,28),18+rr.uniform(0,12),6),EMB if k%2 else "#e0463a")
    for k in range(4):
        b+='<path d="%s" fill="%s"/>'%(tongue(30,40,-90+rr.uniform(-15,15),10+rr.uniform(0,6),3.5),EMB_Y)
    b+='<circle cx="30" cy="38" r="22" fill="#ffb347" opacity="%.2f"/>'%(0.12+0.05*(f%2))
    for k in range(2):
        x=22+rr.uniform(0,16); y=8+rr.uniform(0,10); b+='<circle cx="%.1f" cy="%.1f" r="1.6" fill="#ffd84a" opacity="0.9"/>'%(x,y)
    return svg(60,50,b)
def fountain(f):
    """water shimmer over the plaza fountain bowl, 4 frames 70x70"""
    b=""
    for k in range(3):
        r=8+((f+k*1.3)%4)*6
        b+='<circle cx="35" cy="35" r="%.1f" fill="none" stroke="#ffffff" stroke-width="1.6" opacity="%.2f"/>'%(r,0.75-r/40)
    for k in range(6):
        a=k*60+f*15; x=35+12*math.cos(math.radians(a)); y=35+12*math.sin(math.radians(a))
        b+='<circle cx="%.1f" cy="%.1f" r="1.8" fill="#dff6ff"/>'%(x,y)
    return svg(70,70,b)
def beacon(f):
    """lighthouse lamp glow + rotating beam, 8 frames 220x220 (center 110,110)"""
    a=f*45
    b='<g transform="rotate(%d 110 110)"><path d="M110 110 L215 92 L215 128 Z" fill="#fff6c8" opacity="0.28"/><path d="M110 110 L5 92 L5 128 Z" fill="#fff6c8" opacity="0.16"/></g>'%a
    b+='<circle cx="110" cy="110" r="16" fill="#ffe680" opacity="0.55"/><circle cx="110" cy="110" r="7" fill="#fffbe0"/>'
    return svg(220,220,b)

# ---------------------------------------------------------------- discovery landmarks + hidden chest + bounty board
def telescope():
    b='<ellipse cx="40" cy="58" rx="26" ry="7" fill="#000" opacity="0.2"/>'
    b+='<path d="M28 58 L40 34 L52 58 M40 34 V58" stroke="#6b4020" stroke-width="3.4" stroke-linecap="round"/>'
    b+='<g transform="rotate(-20 40 30)"><rect x="18" y="24" width="46" height="12" rx="5" fill="#c9a040" stroke="#6b4a10" stroke-width="2"/>'
    b+='<rect x="58" y="22" width="8" height="16" rx="3" fill="#8a6a20"/><circle cx="64" cy="30" r="4" fill="#8ad0ff"/></g>'
    return svg(80,66,b)
def shrine():
    b='<ellipse cx="36" cy="62" rx="28" ry="8" fill="#000" opacity="0.2"/>'
    b+='<path d="M14 62 L18 28 Q36 8 54 28 L58 62 Z" fill="#9aa4ae" stroke="#4a5560" stroke-width="2.2"/>'
    b+='<path d="M24 40 Q36 30 48 40 Q36 52 24 40 Z" fill="#40d7d1" opacity="0.8"/><circle cx="36" cy="40" r="4" fill="#ffffff"/>'
    b+='<path d="M20 52 h32" stroke="#4a5560" stroke-width="1.6"/><path d="M8 60 q6 -6 12 0 M52 60 q6 -6 12 0" stroke="#3a8a3a" stroke-width="3" fill="none"/>'
    return svg(72,70,b)
def cove_crates():
    b='<ellipse cx="44" cy="54" rx="38" ry="9" fill="#000" opacity="0.2"/>'
    for (x,y) in ((10,24),(40,30)):
        b+='<rect x="%d" y="%d" width="28" height="24" fill="#a0703a" stroke="#5a3a1a" stroke-width="2"/><path d="M%d %d l28 24 M%d %d l-28 24" stroke="#5a3a1a" stroke-width="1.6"/>'%(x,y,x,y,x+28,y)
    b+='<ellipse cx="74" cy="34" rx="10" ry="14" fill="#7a4a22" stroke="#3c1f0d" stroke-width="2"/><path d="M64 28 h20 M64 40 h20" stroke="#c9a040" stroke-width="2"/>'
    b+=txt(30,18,"X",14,"#c23a2a",font="Marker")
    return svg(88,62,b)
def chest(opened):
    b='<ellipse cx="32" cy="50" rx="26" ry="7" fill="#000" opacity="0.22"/>'
    b+='<rect x="10" y="24" width="44" height="24" rx="3" fill="#8a5a2a" stroke="#4a2c12" stroke-width="2"/>'
    b+='<rect x="10" y="32" width="44" height="4" fill="#c9a040"/><rect x="28" y="30" width="8" height="10" rx="2" fill="#e0b84a" stroke="#6b4a10"/>'
    if opened:
        b+='<path d="M10 24 L14 8 H50 L54 24 Z" fill="#6b4020" stroke="#4a2c12" stroke-width="2"/><rect x="14" y="20" width="36" height="6" fill="#3a1e0a"/>'
        b+='<circle cx="24" cy="22" r="3" fill="#ffd34d"/><circle cx="32" cy="21" r="3" fill="#ffd34d"/><circle cx="40" cy="22" r="3" fill="#ffd34d"/>'
    else:
        b+='<path d="M10 24 Q32 8 54 24 Z" fill="#a0703a" stroke="#4a2c12" stroke-width="2"/><path d="M30 12 v12 M34 12 v12" stroke="#c9a040" stroke-width="2"/>'
        b+='<path d="M52 8 l3 -6 l3 6 l6 1 l-5 4 l2 6 l-6 -3 l-6 3 l2 -6 l-5 -4 Z" fill="#ffe680" opacity="0.9"/>'
    return svg(64,58,b)
def bounty_board():
    b='<ellipse cx="50" cy="84" rx="40" ry="8" fill="#000" opacity="0.22"/>'
    b+='<path d="M18 84 V14 M82 84 V14" stroke="#6b3e1e" stroke-width="6" stroke-linecap="round"/>'
    b+='<rect x="10" y="12" width="80" height="56" rx="4" fill="#a0703a" stroke="#4a2c12" stroke-width="2.5"/>'
    for i,(x,r) in enumerate(((16,-5),(40,3),(64,-2))):
        b+='<g transform="rotate(%d %d 40)"><rect x="%d" y="20" width="20" height="26" fill="#f2ead2" stroke="#8a7a52"/>'%(r,x+10,x)
        b+='<path d="M%d 28 h12 M%d 33 h12 M%d 38 h8" stroke="#8a7a52" stroke-width="1.4"/><circle cx="%d" cy="22" r="2" fill="#c23a2a"/></g>'%(x+4,x+4,x+4,x+10)
    b+='<rect x="26" y="50" width="48" height="14" rx="3" fill="#3a1e0a"/>'+txt(50,61,"BOUNTIES",10,GOLD,extra='font-weight="bold"')
    return svg(100,92,b)

# ---------------------------------------------------------------- combat polish
def warn_mark(f):
    """enemy wind-up: red ! above the head, 3 pulse frames, 26x34"""
    s=[1.0,1.15,1.05][f-1]
    return svg(26,34,'<g transform="translate(13 15) scale(%.2f) translate(-13 -15)"><circle cx="13" cy="14" r="11" fill="#c23a2a" stroke="#fff" stroke-width="2"/>'%s+
               txt(13,20.5,"!",16,"#ffffff",font="Marker")+'<path d="M9 25 L13 32 L17 25 Z" fill="#c23a2a"/></g>')
def swipe_warn():
    """small red wedge in front of a bandit/raider during its wind-up; rotation center at the enemy (0,40)"""
    return svg(70,80,'<path d="M0 40 L62 8 A70 70 0 0 1 62 72 Z" fill="#ff2a2a" fill-opacity="0.32" stroke="#ff4a4a" stroke-width="2" stroke-dasharray="6 4"/>')
def poof(f):
    """death dust cloud, 6 frames 90x90"""
    t=f/6; b=""
    for k in range(7):
        a=k*51+f*8; r=8+26*t; x=45+r*math.cos(math.radians(a)); y=45+r*math.sin(math.radians(a))
        b+='<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#e8e0cc" opacity="%.2f"/>'%(x,y,10*(1-t)+4,0.85*(1-t)+0.05)
    if f<=2: b+='<circle cx="45" cy="45" r="%d" fill="#ffffff" opacity="0.7"/>'%(16-f*4)
    return svg(90,90,b)
def coin_pop(f):
    """gold coin flipping up, 6 frames 26x26"""
    w=[10,6,1.5,6,10,8][f-1]
    return svg(26,26,'<ellipse cx="13" cy="13" rx="%.1f" ry="10" fill="#ffd34d" stroke="#a87a10" stroke-width="2"/>'%w+
               ('<path d="M13 8 v10" stroke="#a87a10" stroke-width="2"/>' if w>5 else ''))
def combo_badge(tier):
    """HUD combo counter base (number drawn by glyph text); tier 0 white, 1 gold (10+), 2 red-hot (20+)"""
    col=["#ffffff","#ffd34d","#ff6a3a"][tier]
    b='<path d="M8 2 H118 L110 34 H2 Z" fill="%s" opacity="0.88" stroke="%s" stroke-width="2"/>'%(INK,col)
    b+=txt(108,26,"COMBO",14,col,anchor="end",font="Marker")
    if tier: b+=txt(60,45,"+%d%% DMG"%(5*tier),11,col,extra='font-weight="bold"')
    return svg(122,48,b)
def dodge_dust(f):
    t=f/4
    return svg(50,30,''.join('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#e8dcc0" opacity="%.2f"/>'%(25+k*9-9-8*t*(k-1),20-6*t,6*(1-t)+3,0.8*(1-t)) for k in range(3)))

# ---------------------------------------------------------------- minimap icons (14x14) + player arrow
def mini_icon(kind):
    c={"sword":("#3c5c8a",'<path d="M4 10 L10 4" stroke="#fff" stroke-width="2.2"/>'),
       "style":("#c23a2a",'<circle cx="7" cy="7" r="3" fill="#f2ece0"/>'),
       "fruit":("#7b3fb3",'<circle cx="7" cy="7.5" r="3.2" fill="#ff8a27"/>'),
       "rook":("#22305a",'<path d="M3 8 Q7 2 11 8 Z" fill="#e0b84a"/>'),
       "sera":("#3fae95",'<text x="7" y="10.5" font-size="9" text-anchor="middle" fill="#fff" font-weight="bold">i</text>'),
       "dock":("#1d6fb8",'<path d="M3 8 Q7 12 11 8 M7 3 V9" stroke="#fff" stroke-width="1.6" fill="none"/>'),
       "bounty":("#8a5a2a",'<rect x="4" y="3" width="6" height="8" fill="#f2ead2"/>'),
       "disc":("#c99a3e",'<path d="M7 2 L8.5 5.5 L12 7 L8.5 8.5 L7 12 L5.5 8.5 L2 7 L5.5 5.5 Z" fill="#fff6c8"/>')}[kind]
    return svg(14,14,'<circle cx="7" cy="7" r="6.2" fill="%s" stroke="#14110c" stroke-width="1.2"/>'%c[0]+c[1])
def player_arrow():
    return svg(16,16,'<path d="M14 8 L3 2.5 L5.5 8 L3 13.5 Z" fill="#ffffff" stroke="#c23a2a" stroke-width="1.8" stroke-linejoin="round"/>')

# ---------------------------------------------------------------- notification cards (same family as quest cards)
def note_discovery(name,reward):
    b=_card(260,72,"#c99a3e")
    b+=txt(18,18,"NEW LOCATION DISCOVERED",10.5,"#f2c14e",anchor="start",extra='font-weight="bold" letter-spacing="1.2"')
    b+='<path d="M236 10 l3 7 l7 1 l-5 5 l1 7 l-6 -3 l-6 3 l1 -7 l-5 -5 l7 -1Z" fill="%s"/>'%GOLD
    b+=txt(18,40,name,16,"#ffffff",anchor="start",font="Marker")+_chips(18,50,[reward])
    return svg(260,72,b)
def note_chest(reward):
    b=_card(260,72,GOLD)
    b+=txt(18,18,"TREASURE FOUND!",12,GOLD,anchor="start",font="Marker")
    b+=txt(18,40,"Hidden Chest",16,"#ffffff",anchor="start",font="Marker")+_chips(18,50,[reward])
    return svg(260,72,b)
def note_bounty(title,noun,p,T):
    b=_card(220,46,"#c8571f")
    b+=txt(16,17,"BOUNTY · "+title,11,"#ff9a5a",anchor="start",extra='font-weight="bold"')
    b+=txt(16,34,noun,11,"#ffffff",anchor="start")+txt(204,34,"%d / %d"%(p,T),13,GOLD,anchor="end",extra='font-weight="bold"')
    b+=_bar(16,38,188,4,p/T,"#ff9a5a")
    return svg(220,46,b)
def note_bounty_done(title):
    b=_card(260,72,"#c8571f")
    b+=txt(18,18,"BOUNTY COMPLETE",11,"#ff9a5a",anchor="start",extra='font-weight="bold" letter-spacing="1.5"')
    b+=txt(18,40,title,16,"#ffffff",anchor="start",font="Marker")+txt(18,58,"Claim it at the harbor bounty board",11,"#d9d2c0",anchor="start")
    return svg(260,72,b)
def note_milestone(name):
    b=_card(260,72,"#c8a8ff")
    b+=txt(18,18,"MILESTONE · TITLE UNLOCKED",10.5,"#c8a8ff",anchor="start",extra='font-weight="bold" letter-spacing="1.2"')
    b+=txt(18,42,"« %s »"%name,17,"#ffffff",anchor="start",font="Marker")+txt(18,60,"Equip it in the Quest Journal (L) > Titles",10.5,"#d9d2c0",anchor="start")
    return svg(260,72,b)

# ---------------------------------------------------------------- bounty board panel
def bounty_bg():
    b=panel(560,430,"BOUNTY BOARD","Up/Down = Select  ·  Enter / click = Accept or Claim  ·  M = Leave")
    return b
def bounty_row(title,desc,noun,p,T,rew,state):
    """500x86 notice: title, description, progress bar, rewards; state 0 open, 1 active, 2 claimable, 3 locked"""
    pin={0:"#8a7a52",1:"#c8571f",2:"#58a84a",3:"#8a8578"}[state]
    b='<rect x="4" y="4" width="492" height="78" rx="6" fill="%s" stroke="#8a7a52" stroke-width="2"/>'%("#f6efd8" if state!=3 else "#e2dccb")
    b+='<circle cx="18" cy="16" r="5" fill="%s"/>'%pin
    b+=txt(32,24,title,17,PARCH if state!=3 else "#8a8578",anchor="start",font="Marker")+txt(32,42,desc,11,"#5a4a2a",anchor="start")
    if state==3: b+=txt(32,66,"Unlocks after THE CHIEF'S ORDERS",11,"#8a8578",anchor="start",extra='font-weight="bold"')
    else:
        b+=_bar(32,56,150,10,(T if state==2 else p)/T if state else 0,"#58a84a" if state==2 else "#e0a020")
        b+=txt(190,66,"%d / %d"%(T if state==2 else (p if state else 0),T),11,PARCH,anchor="start",extra='font-weight="bold"')
    b+=_chips(250,56,rew)
    return svg(500,86,b)
def bounty_btn(state,sel):
    lab,col={0:("ACCEPT","#3f8fd2"),1:("IN PROGRESS","#8a8578"),2:("CLAIM","#58a84a"),3:("LOCKED","#8a8578")}[state]
    fill=col if sel else shade(col,0.75)
    return svg(120,34,'<rect x="2" y="2" width="116" height="30" rx="8" fill="%s" stroke="%s" stroke-width="%s"/>'%(fill,"#ffd34d" if sel else shade(col,0.45),3 if sel else 2)+
               txt(60,22,lab,12.5,"#ffffff",font="Marker"))

# ---------------------------------------------------------------- milestones (journal TITLES tab)
def title_row(name,cond,state,sel):
    """500x26 row: state 0 locked, 1 unlocked, 2 equipped"""
    fill={0:"#e2dccb",1:"#fffaea",2:"#fff1c0"}[state]
    b='<rect x="2" y="2" width="496" height="24" rx="6" fill="%s" stroke="%s" stroke-width="%s"/>'%(fill,"#f08a1c" if sel else "#b8a878",2.6 if sel else 1.2)
    b+=txt(14,19,("« %s »"%name) if state else name,13.5,PARCH if state else "#8a8578",anchor="start",font="Marker")
    b+=txt(190,18.5,cond,10.5,"#5a4a2a" if state else "#8a8578",anchor="start")
    tag={0:("LOCKED","#8a8578"),1:("EQUIP","#3f8fd2"),2:("EQUIPPED","#58a84a")}[state]
    w=len(tag[0])*6.6+16
    b+='<rect x="%.0f" y="6" width="%.0f" height="16" rx="5" fill="%s"/>'%(490-w,w,tag[1])+txt(490-w/2,18,tag[0],9.5,"#ffffff",extra='font-weight="bold"')
    return svg(500,28,b)
