# ================= OPEN SEAS: sprites (exec'd inside build.py) =================
def scr(x,y): return gotoxy(sub(x,V("CamX")),sub(y,V("CamY")))
# world culling: a sprite is drawn while its anchor is within the view plus a margin that covers its art (no pop-in at the edges)
CULL=60
def onscreen(x,y,mx=SCR_HW+CULL,my=SCR_HH+CULL): return and_(lt(mathop("abs",sub(x,V("CamX"))),mx),lt(mathop("abs",sub(y,V("CamY"))),my))
def face(dx,dy,out):  # Scratch direction (0 = up, 90 = right) from a vector
    return ifelse(eq(dx,0),[ifelse(gt(dy,0),[setv(out,0)],[setv(out,180)])],
                  [setv(out,sub(90,mathop("atan",div(dy,dx)))), if_(lt(dx,0),[chv(out,180)])])
def clear_on_screen_change(t): t.script([recv("Show Screen"), if_(eq(V("IsClone"),1),[delclone()]), hide()])

# ---------- Map: Driftwood Cay (3200x2400) as 12 vector tiles of 800x800; only tiles near the camera are shown ----------
mp=sprite("Map"); mp.var("IsClone",0); mp.var("Idx",1); mp.var("CX",0); mp.var("CY",0)
MAP_TILES=M.tiles()
for i,(svg_,rcx,rcy,wcx,wcy) in enumerate(MAP_TILES): mp.costume("tile%d"%(i+1),svg_,rcx,rcy)
st.lst("TileX",[t[3] for t in MAP_TILES]); st.lst("TileY",[t[4] for t in MAP_TILES])
mp.script([flag(), setv("IsClone",0), hide()])
clear_on_screen_change(mp)
mp.script([recv("Build Map"), if_(eq(V("IsClone"),0),[setv("Idx",1), repeat(len(MAP_TILES),[clone(), chv("Idx",1)])])])
mp.script([clone_start(), setv("IsClone",1), costume(join("tile",V("Idx"))), back(),
    setv("CX",item("TileX",V("Idx"))), setv("CY",item("TileY",V("Idx"))),
    forever([ifelse(and_(onscreen(V("CX"),V("CY"),SCR_HW+400,SCR_HH+400),eq(V("InDoor"),0)),[scr(V("CX"),V("CY")), show()],[hide()])])])

# ---------- Ambient: island life that never needs logic beyond "animate while on screen" ----------
import art_life as L
am=sprite("Ambient")
for n,v in (("IsClone",0),("Part",""),("Idx",0),("AX",0),("AY",0),("Ph",0),("F",0),("A",0),("K",1),("Cyc",-1),("Cy",0)): am.var(n,v)
for i in range(1,4): am.costume("gull_%d"%i,L.gull(i),30,22)
for i in range(1,6): am.costume("glint_%d"%i,L.glint(i),12,12)
for i in range(1,5): am.costume("wave_%d"%i,L.wave(i),20,8); am.costume("fire_%d"%i,L.campfire(i),30,40); am.costume("fount_%d"%i,L.fountain(i),35,35)
for i in range(1,9): am.costume("beacon_%d"%i,L.beacon(i),110,110)
am.costume("telescope",L.telescope(),40,50); am.costume("shrine",L.shrine(),36,56); am.costume("crates",L.cove_crates(),44,46)
_rng=__import__("random").Random(11)
# ocean dressing on rings just outside the beach (ellipse k > 1.05), spread evenly with a little jitter
def _ring(n,k0,k1,seed):
    r_=__import__("random").Random(seed); out=[]
    for i in range(n):
        a_=(i+r_.uniform(-0.3,0.3))*6.2832/n; k_=r_.uniform(k0,k1)
        out.append((round(M.ISLAND_RX*k_*__import__("math").cos(a_)),round(M.ISLAND_RY*k_*__import__("math").sin(a_))))
    return out
AMB=[("fire",*M.CAMPFIRE),("fount",-100,-250),("beacon",900,-722),("telescope",60,955),("shrine",10,530),("crates",1320,-10)]
AMB+=[("glint",x_,y_) for x_,y_ in _ring(6,1.05,1.14,5)]+[("wave",x_,y_) for x_,y_ in _ring(6,1.07,1.18,9)]
st.lst("AmbX",[a_[1] for a_ in AMB]); st.lst("AmbY",[a_[2] for a_ in AMB])
am.script([flag(), setv("IsClone",0), hide()])
clear_on_screen_change(am)
am.script([recv("Build Ambient"), if_(eq(V("IsClone"),0),sum([[setv("Part",a_[0]), setv("Idx",i_+1), clone()] for i_,a_ in enumerate(AMB)],[]))])
am.script([recv("Build Air"), if_(eq(V("IsClone"),0),[setv("Part","gull"), setv("Idx",1), clone(), setv("Idx",2), clone()])])
# ring angle of the camera on the island ellipse, then a random spot within +-25 deg of it
hop=[setv("Cyc",V("Cy")),
     setv("A",mathop("atan",div(div(V("CamY"),M.ISLAND_RY),add(0.0001,mathop("abs",div(V("CamX"),M.ISLAND_RX)))))),
     if_(lt(V("CamX"),0),[setv("A",sub(180,V("A")))]), chv("A",rnd(-25,25)), setv("K",div(rnd(105,115),100)),
     if_(eq(V("Part"),"wave"),[chv("K",0.05)]),
     setv("AX",mul(mul(M.ISLAND_RX,V("K")),mathop("cos",V("A")))), setv("AY",mul(mul(M.ISLAND_RY,V("K")),mathop("sin",V("A"))))]
static_=lambda cos: [costume(cos), forever([ifelse(onscreen(V("AX"),V("AY")),[scr(V("AX"),V("AY")), show()],[hide()])])]
am.script([clone_start(), setv("IsClone",1), setv("Ph",rnd(0,20)),
    ifelse(eq(V("Part"),"gull"),[front(), setv("AX",add(V("CamX"),mul(V("Idx"),-260))), setv("AY",add(V("CamY"),rnd(-(SCR_HH-80),SCR_HH-80))), setsize(add(80,mul(V("Idx"),12))),
        # gulls drift across the view: re-enter on the left once they leave on the right
        forever([chv("AX",add(1.4,mul(0.3,V("Idx")))), chv("AY",mul(0.6,mathop("sin",add(mul(timer(),90),mul(V("Ph"),18))))),
            if_(gt(sub(V("AX"),V("CamX")),SCR_HW+40),[setv("AX",sub(V("CamX"),SCR_HW+40)), setv("AY",add(V("CamY"),rnd(-(SCR_HH-50),SCR_HH-50)))]),
            if_(gt(mathop("abs",sub(V("AY"),V("CamY"))),SCR_HH+CULL),[setv("AY",add(V("CamY"),rnd(-(SCR_HH-90),SCR_HH-90)))]),
            costume(join("gull_",add(1,mod(mathop("floor",add(mul(timer(),7),V("Ph"))),3)))), scr(V("AX"),V("AY")), ifelse(eq(V("InDoor"),1),[hide()],[show()])])],[
    setv("AX",item("AmbX",V("Idx"))), setv("AY",item("AmbY",V("Idx"))),
    if_(eq(V("Part"),"telescope"),static_("telescope")), if_(eq(V("Part"),"shrine"),static_("shrine")), if_(eq(V("Part"),"crates"),static_("crates")),
    forever([ifelse(onscreen(V("AX"),V("AY"),SCR_HW+110,SCR_HH+110),[
        if_(eq(V("Part"),"fire"),[costume(join("fire_",add(1,mod(mathop("floor",mul(timer(),8)),4))))]),
        if_(eq(V("Part"),"fount"),[costume(join("fount_",add(1,mod(mathop("floor",mul(timer(),5)),4))))]),
        if_(eq(V("Part"),"beacon"),[costume(join("beacon_",add(1,mod(mathop("floor",mul(timer(),5)),8))))]),
        if_(eq(V("Part"),"wave"),[costume(join("wave_",add(1,mod(mathop("floor",add(mul(timer(),2.5),V("Ph"))),4))))]),
        ifelse(eq(V("Part"),"glint"),[setv("F",mod(mathop("floor",add(mul(timer(),7),V("Ph"))),16)),
            ifelse(lt(V("F"),5),[costume(join("glint_",add(V("F"),1))), scr(V("AX"),V("AY")), show()],[hide()])],[scr(V("AX"),V("AY")), show()])],[hide()]),
        # each finished glint/foam cycle hops to a fresh spot on the ocean ring next to the camera (6 of each cover any shore)
        if_(eq(V("Part"),"glint"),[setv("Cy",mathop("floor",div(add(mul(timer(),7),V("Ph")),16)))]),
        if_(eq(V("Part"),"wave"),[setv("Cy",mathop("floor",div(add(mul(timer(),2.5),V("Ph")),4)))]),
        if_(and_(or_(eq(V("Part"),"glint"),eq(V("Part"),"wave")),not_(eq(V("Cy"),V("Cyc")))),hop)])])])

# ---------- NPCs, ship and shop stands: every one is clickable from anywhere it is on screen (no proximity needed) ----------
npc=sprite("NPC")
st.lst("IndDY",[72,90,46])   # CLICK badge height above each stand
for n,v in (("IsClone",0),("Idx",1),("Part",""),("Dir",90),("TD",90),("HD",180),("Hov",0),("VX",0),("VY",0),("WP",1),("PT",0),("G",0),("Near",0),
            ("TX",0),("TY",0),("VD",0),("Mv",0),("Arr",0),("Sk",0),("ddx",0),("ddy",0),("Ok",0),("OkI",0),("OkC",0),("OkCY",0),("Sz",100),("Slot",0),("Best",0),("BY",0),("oI",0)): npc.var(n,v)
# characters: 3 idle poses each (i1 rest, i2/i3 a gesture), Sera also has 4 stride frames for her stroll
for i,f in enumerate(N.NPC_ART):
    for p_ in N.IDLE_POSES: npc.costume("npc%d_%s"%(i+1,p_),f(p_),32,32)
for p_ in N.SERA_WALK: npc.costume("npc5_%s"%p_,N.sera(p_),32,32)
# idle timeline per NPC (one digit = one pose for 1/4 s); lengths differ so nobody moves in step with anyone else
st.lst("IdleSeq",["1111111111112222333332222111111111","1111111111111223332211111111111","11111111111111112323232111111111111",
                  "111111111122333221111111111111","111111111112222222211111111111333311111","1111111111111122332221111111111"])
npc.costume("ship",W.ship_svg(False),110,42); npc.costume("ship_locked",W.ship_svg(True),110,42)
STAND_ART=((N.stand_sword,50,52),(N.stand_style,48,70),(N.stand_fruit,64,32)); BOARD_C=(50,70)   # costume centres (also the Roof layer)
for i,(f,cx_,cy_) in enumerate(STAND_ART):
    npc.costume("stand%d"%(STAND_I[i]),f(False),cx_,cy_); npc.costume("stand%d_h"%(STAND_I[i]),f(True),cx_,cy_)
for i,k_ in enumerate(("sword","style","fruit")):
    for f_ in (1,2,3,4): npc.costume("ind%d_%d"%(STAND_I[i],f_),N.indicator(k_,f_),18,50)
NAME_COL={"rook":"#ffd34d","mara":"#8ab4ff","brin":"#ff9a7a","venn":"#c8a8ff","sera":"#7be0c8","hale":"#c9cdd4"}
for i,a_ in enumerate(ACTORS[:NPC_COUNT]): c_=N.nameplate(a_[1],a_[2],NAME_COL[a_[0]]); npc.costume("name%d"%(i+1),c_,int(c_.split('width="')[1].split('"')[0])/2,16)
for k_ in ("new","busy","ready"): npc.costume("mk_"+k_,N.quest_mark(k_),16,40)
npc.costume("mk_sail",N.sail_mark(),16,40)
# the room art's 900x700 dark surround sits in a stage-sized one: the camera follows the player inside the room
# (and stops at the world edge), so the room can be up to ~150 px off centre and the view must stay covered
_rm=SW.room(); _rw,_rh=SCR_W+320,SCR_H+240
npc.costume("room",svg(_rw,_rh,'<rect width="%d" height="%d" fill="#0c0a08"/><g transform="translate(%d %d)">'%(_rw,_rh,(_rw-900)//2,(_rh-700)//2)+
    _rm[_rm.index('>')+1:_rm.rindex('</svg>')]+'</g>'),_rw/2,_rh/2)
npc.costume("kade",SW.kade(),32,32); npc.costume("door_0",SW.door_glint(False),13,38); npc.costume("door_1",SW.door_glint(True),13,38)
npc.costume("mat",SW.exit_mat(),23,9); npc.costume("seal_1",SW.seal(1),20,20); npc.costume("seal_2",SW.seal(2),20,20)
# v0.11: chest + bounty board props, villagers (standing + 4-frame walk) and their greeting bubbles
npc.costume("chest_0",L.chest(False),32,40); npc.costume("chest_1",L.chest(True),32,40); npc.costume("board",L.bounty_board(),*BOARD_C)
npc.costume("board_h",L.bounty_board().replace('stroke="#4a2c12" stroke-width="2.5"','stroke="#ffd34d" stroke-width="3.5"'),50,70)
for k_ in range(len(N.VILLAGERS)):
    for s_ in range(5): npc.costume("vil%d_%d"%(k_+1,s_),N.villager(k_,s_),32,32)
for g_,line_ in enumerate(L.GREETINGS):
    c_=L.bubble(line_); npc.costume("bub_%d"%(g_+1),c_,int(c_.split('width="')[1].split('"')[0])/2,34)
# villager routes follow the roads and step around the plaza planters, benches and lamps; the walk itself is collision
# checked against the map (npc walk), so a route that meets a new obstacle slides along it or turns back instead of clipping
_ring=[(round(-100+74*math.cos(math.radians(a_))),round(-250+74*math.sin(math.radians(a_)))) for a_ in range(90,-270,-45)]
VILPATH=[[(-600,-265),(-300,-265)],[(150,-258),(450,-258)],[(-100,-420),(-100,-700)],[(-600,-520),(-250,-520)],_ring]
st.lst("VPX",[p_[0] for w_ in VILPATH for p_ in w_]); st.lst("VPY",[p_[1] for w_ in VILPATH for p_ in w_])
st.lst("VS",[1+sum(len(w_) for w_ in VILPATH[:k_]) for k_ in range(len(VILPATH))]); st.lst("VN",[len(w_) for w_ in VILPATH])
st.lst("VilX",[w_[0][0] for w_ in VILPATH]); st.lst("VilY",[w_[0][1] for w_ in VILPATH]); st.lst("VilG",[0]*len(VILPATH))
SERA_WALK=[ACTORS[4][5:7],(26,-344)]   # Sera strolls between the plaza edge and Venn's stall
# y-sort: each character publishes what it shows (slot 1-6 NPCs, 7 Kade, 8+ villagers); one overlay clone layered above the
# player redraws whichever character stands in front of (south of) the player while they overlap
OVER_N=7+len(VILPATH)
for n_ in ("ChC","ChX","ChY","ChD","ChS"): st.lst(n_,[""]*OVER_N if n_=="ChC" else [0]*OVER_N)
st.lst("ChI",[i_+1 for i_ in range(NPC_COUNT)]+[KADE_I]+[0]*len(VILPATH))
npc.script([flag(), setv("IsClone",0), hide()])
clear_on_screen_change(npc)
def mk(part,first,count): return [setv("Part",part), setv("Idx",first), repeat(count,[clone(), chv("Idx",1)])]
npc.script([recv("Build NPCs"), if_(eq(V("IsClone"),0),[clearl("ChC"), repeat(OVER_N,[addl("ChC","")])]+mk("room",0,1)+mk("stand",8,3)+mk("prop",CHEST_I,6)+mk("vil",1,len(VILPATH))+mk("npc",1,NPC_COUNT+1))])
# labels (bubbles, nameplates, CLICK badges, quest marks) and the y-sort overlay are made after the player and the Roof
# layer, so they sit above both
npc.script([recv("Build Air"), if_(eq(V("IsClone"),0),mk("over",0,1)+mk("bub",1,len(VILPATH))+mk("name",1,NPC_COUNT)+mk("ind",8,3)+mk("mark",1,1)+mk("mark",6,1))])

# walking: one collision test per step (the map's walk areas and solids, like the player and enemies), sliding along an
# axis when the straight step is blocked; Arr=1 on arrival or after ~1.5 s stuck so the walker moves on
define(npc,"npc walk",["x","y"],walk_body("Ok",6))
define(npc,"npc step",["spd"],[setv("VD",mathop("sqrt",add(sq(sub(V("TX"),V("VX"))),sq(sub(V("TY"),V("VY")))))), setv("Arr",0),
    ifelse(lt(V("VD"),Arg("spd")),[setv("VX",V("TX")), setv("VY",V("TY")), setv("Arr",1), setv("Mv",0)],[
        setv("ddx",mul(div(sub(V("TX"),V("VX")),V("VD")),Arg("spd"))), setv("ddy",mul(div(sub(V("TY"),V("VY")),V("VD")),Arg("spd"))),
        call("npc walk",add(V("VX"),V("ddx")),add(V("VY"),V("ddy"))),
        ifelse(eq(V("Ok"),1),[chv("VX",V("ddx")), chv("VY",V("ddy")), setv("Sk",0)],[
            call("npc walk",add(V("VX"),V("ddx")),V("VY")),
            ifelse(eq(V("Ok"),1),[chv("VX",V("ddx")), setv("ddy",0)],[
                call("npc walk",V("VX"),add(V("VY"),V("ddy"))),
                ifelse(eq(V("Ok"),1),[chv("VY",V("ddy")), setv("ddx",0)],[chv("Sk",1), if_(gt(V("Sk"),45),[setv("Sk",0), setv("Arr",1)])])])]),
        setv("Mv",1), if_(not_(and_(eq(V("ddx"),0),eq(V("ddy"),0))),[face(V("ddx"),V("ddy"),"TD"), setv("HD",V("TD"))])])])
# turn toward TD a little each frame (shortest way round) instead of snapping
turn=lambda k: [chv("Dir",mul(k,sub(mod(add(sub(V("TD"),V("Dir")),540),360),180))), setv("Dir",mod(V("Dir"),360))]
publish=lambda x,y: [replace("ChC",V("Slot"),cname()), replace("ChX",V("Slot"),x), replace("ChY",V("Slot"),y), replace("ChD",V("Slot"),V("Dir")), replace("ChS",V("Slot"),V("Sz"))]
unpublish=[if_(gt(V("Slot"),0),[replace("ChC",V("Slot"),"")])]
# overlay: the character closest to the camera among those overlapping the player from the south
define(npc,"find over",[],[setv("Best",0), setv("BY",V("PY")), setv("oI",1), repeat(OVER_N,[
    if_(and_(not_(eq(item("ChC",V("oI")),"")),and_(lt(mathop("abs",sub(item("ChX",V("oI")),V("PX"))),34),
        and_(lt(item("ChY",V("oI")),V("BY")),gt(item("ChY",V("oI")),sub(V("PY"),46))))),[setv("Best",V("oI")), setv("BY",item("ChY",V("oI")))]),
    chv("oI",1)])])

# villagers: walk their route, pause and look around at each point, stop + turn + greet when the player comes close
vil_logic=[if_(eq(V("Paused"),0),[setv("VD",add(sq(sub(V("PX"),V("VX"))),sq(sub(V("PY"),V("VY"))))),
    ifelse(lt(V("VD"),75*75),[if_(eq(V("Near"),0),[setv("G",rnd(1,len(L.GREETINGS))), setv("Near",1)]), face(sub(V("PX"),V("VX")),sub(V("PY"),V("VY")),"TD"), setv("Mv",0)],[
        setv("Near",0), setv("Mv",0),
        ifelse(gt(timer(),V("PT")),[setv("TX",item("VPX",add(item("VS",V("Idx")),sub(V("WP"),1)))), setv("TY",item("VPY",add(item("VS",V("Idx")),sub(V("WP"),1)))),
            call("npc step",1.1),
            if_(eq(V("Arr"),1),[setv("WP",add(mod(V("WP"),item("VN",V("Idx"))),1)), setv("PT",add(timer(),div(rnd(12,35),10)))])],[
            setv("TD",add(V("HD"),mul(55,mathop("sin",add(mul(timer(),70),mul(V("Idx"),90))))))])]),   # pausing: glance around
    ifelse(eq(V("Near"),1),[replace("VilG",V("Idx"),V("G"))],[replace("VilG",V("Idx"),0)]),
    replace("VilX",V("Idx"),V("VX")), replace("VilY",V("Idx"),V("VY"))]+turn(0.22)),
    ifelse(onscreen(V("VX"),V("VY")),[ifelse(eq(V("Mv"),1),[costume(join("vil",join(V("Idx"),join("_",add(1,mod(mathop("floor",mul(timer(),7)),4))))))],
        [costume(join("vil",join(V("Idx"),"_0")))]), point(V("Dir")), scr(V("VX"),V("VY")), show()]+publish(V("VX"),V("VY")),[hide()]+unpublish)]
bub_logic=[ifelse(and_(and_(gt(item("VilG",V("Idx")),0),eq(V("UIMode"),"")),onscreen(item("VilX",V("Idx")),item("VilY",V("Idx")),SCR_HW+90,SCR_HH+CULL)),[
    costume(join("bub_",item("VilG",V("Idx")))), scr(item("VilX",V("Idx")),add(item("VilY",V("Idx")),28)), show()],[hide()])]
# Sera strolls by the plaza while nobody is near her or talking (her click point + E point move with her)
sera_walk=[ifelse(and_(and_(eq(V("Paused"),0),eq(V("UIMode"),"")),not_(eq(V("NameI"),5))),[if_(gt(timer(),V("PT")),[
    setv("TX",SERA_WALK[0][0]), setv("TY",SERA_WALK[0][1]), if_(eq(V("WP"),2),[setv("TX",SERA_WALK[1][0]), setv("TY",SERA_WALK[1][1])]),
    setv("VX",item("NDX",5)), setv("VY",item("NDY",5)), call("npc step",0.75),
    replace("NDX",5,V("VX")), replace("NDY",5,V("VY")), replace("NX",5,V("VX")), replace("NY",5,sub(V("VY"),25)),
    if_(eq(V("Arr"),1),[setv("WP",sub(3,V("WP"))), setv("PT",add(timer(),div(rnd(25,50),10))), setv("Mv",0)])])],[setv("Mv",0)])]
quest_ready=lambda: and_(and_(eq(V("QActive"),0),lt(V("QStep"),4)),not_(lt(V("Level"),item("QLevel",V("QStep")))))
AX_=lambda: item("NDX",V("Idx")); AY_=lambda: item("NDY",V("Idx"))
# attending = the player is close, hovering, or in this character's dialog/shop: turn to them and stand at rest
attending=lambda i: or_(or_(eq(V("NearNPC"),i),eq(V("Hov"),1)),and_(not_(eq(V("UIMode"),"")),eq(V("TalkI"),i)))
npc.script([clone_start(), setv("IsClone",1), front(), setv("WP",1), setv("PT",0), setv("Dir",180), setv("TD",180), setv("Sz",100), setv("Slot",0),
    if_(eq(V("Part"),"vil"),[setv("Slot",add(7,V("Idx"))), setv("VX",item("VilX",V("Idx"))), setv("VY",item("VilY",V("Idx"))), forever(vil_logic)]),
    if_(eq(V("Part"),"bub"),[forever(bub_logic)]),
    # Kade's room: only drawn while the player is inside (its dark surround hides the ocean corner it sits in)
    if_(eq(V("Part"),"room"),[costume("room"), forever([ifelse(eq(V("InDoor"),1),[scr(RCX,RCY), show()],[hide()])])]),
    if_(eq(V("Part"),"over"),[forever([call("find over"),
        ifelse(gt(V("Best"),0),[setv("Idx",item("ChI",V("Best"))), costume(item("ChC",V("Best"))), point(item("ChD",V("Best"))), setsize(item("ChS",V("Best"))),
            scr(item("ChX",V("Best")),item("ChY",V("Best"))),
            ifelse(and_(gt(V("Idx"),0),and_(eq(V("HoverI"),V("Idx")),lt(sub(timer(),V("HoverT")),0.1))),[seteff("BRIGHTNESS",18)],[seteff("BRIGHTNESS",0)]), show()],[hide()])])]),
    if_(and_(eq(V("Part"),"npc"),not_(eq(V("Idx"),SHIP_I))),[setv("Slot",V("Idx"))]), if_(and_(eq(V("Part"),"prop"),eq(V("Idx"),KADE_I)),[setv("Slot",7), setv("TD",200)]),
    forever([
    if_(and_(eq(V("Part"),"npc"),eq(V("Idx"),5)),sera_walk),
    ifelse(onscreen(AX_(),AY_(),SCR_HW+120,SCR_HH+100),[
        # hover = mouse over this actor while the game is running: highlight + nameplate, and the stage skips the mouse attack
        ifelse(and_(and_(eq(V("UIMode"),""),eq(V("Busy"),0)),touchmouse()),[setv("Hov",1), setv("HoverT",timer()), setv("HoverI",V("Idx"))],[setv("Hov",0)]),
        if_(eq(V("Part"),"npc"),[
            ifelse(eq(V("Idx"),SHIP_I),[ifelse(eq(V("QStep"),4),[costume("ship")],[costume("ship_locked")]), point(90)],[
                # rest: look about with the idle timeline; attending: turn to the player at rest; Sera walking: stride frames
                ifelse(attending(V("Idx")),[face(sub(V("PX"),AX_()),sub(V("PY"),AY_()),"TD"), costume(join("npc",join(V("Idx"),"_i1")))],[
                    ifelse(and_(eq(V("Idx"),5),eq(V("Mv"),1)),[setv("TD",V("HD")), costume(join("npc5_w",add(1,mod(mathop("floor",mul(timer(),6)),4))))],[
                        setv("TD",add(180,mul(28,mathop("sin",add(mul(timer(),35),mul(V("Idx"),77)))))),
                        costume(join("npc",join(V("Idx"),join("_i",letter(add(1,mod(mathop("floor",add(mul(timer(),4),mul(V("Idx"),7))),lenstr(item("IdleSeq",V("Idx"))))),item("IdleSeq",V("Idx")))))))])])]+
                turn(0.25)+[setv("Sz",add(100,mul(1.5,mathop("sin",add(mul(timer(),160),mul(V("Idx"),60)))))), point(V("Dir")), setsize(V("Sz"))]),
            scr(AX_(),AY_())]),
        if_(eq(V("Part"),"prop"),[
            if_(eq(V("Idx"),CHEST_I),[costume(join("chest_",V("ChestOpen")))]),
            if_(eq(V("Idx"),BOARD_I),[ifelse(eq(V("Hov"),1),[costume("board_h")],[costume("board")])]),
            if_(eq(V("Idx"),KADE_I),[costume("kade"), ifelse(attending(KADE_I),[face(sub(V("PX"),AX_()),sub(V("PY"),AY_()),"TD")],[setv("TD",200)])]+turn(0.2)+[
                setv("Sz",add(100,mul(2,mathop("sin",mul(timer(),120))))), point(V("Dir")), setsize(V("Sz"))]),
            if_(eq(V("Idx"),DOOR_I),[ifelse(or_(eq(V("Hov"),1),eq(V("NearNPC"),DOOR_I)),[costume("door_1")],[costume("door_0")])]),
            if_(eq(V("Idx"),EXIT_I),[costume("mat")]),
            if_(eq(V("Idx"),SEAL_I),[costume(join("seal_",add(1,mod(mathop("floor",mul(timer(),3)),2))))]),
            scr(AX_(),AY_())]),
        if_(eq(V("Part"),"stand"),[ifelse(eq(V("Hov"),1),[costume(join("stand",join(V("Idx"),"_h")))],[costume(join("stand",V("Idx")))]), scr(AX_(),AY_())]),
        if_(eq(V("Part"),"ind"),[costume(join("ind",join(V("Idx"),join("_",add(1,mod(mathop("floor",mul(timer(),6)),4)))))),
            scr(item("NDX",V("Idx")),add(item("NDY",V("Idx")),item("IndDY",sub(V("Idx"),7))))]),
        if_(eq(V("Part"),"name"),[costume(join("name",V("Idx"))), setsize(85), scr(AX_(),add(AY_(),38))]),
        if_(eq(V("Part"),"mark"),[scr(AX_(),add(AY_(),60)),
            if_(eq(V("Idx"),1),[ifelse(eq(V("QActive"),2),[costume("mk_ready")],[ifelse(eq(V("QActive"),1),[costume("mk_busy")],[
                ifelse(quest_ready(),[costume("mk_new")],[costume("au_0")])])])]),
            if_(eq(V("Idx"),6),[ifelse(eq(V("QStep"),4),[costume("mk_sail")],[costume("au_0")])])]),
        # visibility: nameplates only when hovered or close; markers only with something to say
        # one label at a time: the hovered NPC, else the nearest NPC (180 px) - and never while its E prompt is showing
        ifelse(eq(V("Part"),"name"),[ifelse(and_(or_(and_(lt(sub(timer(),V("HoverT")),0.1),eq(V("HoverI"),V("Idx"))),eq(V("NameI"),V("Idx"))),
            not_(eq(V("NearNPC"),V("Idx")))),[show()],[hide()])],[
            ifelse(or_(and_(eq(V("Part"),"mark"),eq(cname(),"au_0")),and_(eq(V("Part"),"prop"),or_(
                and_(eq(V("Idx"),SEAL_I),or_(not_(eq(V("ShuQ"),1)),gt(add(sq(sub(V("PX"),AX_())),sq(sub(V("PY"),AY_()))),220*220))),
                and_(or_(eq(V("Idx"),KADE_I),eq(V("Idx"),EXIT_I)),eq(V("InDoor"),0))))),[hide()],[show()])]),
        # characters tell the overlay what they show (Kade only while the player is inside with him)
        if_(gt(V("Slot"),0),[ifelse(and_(eq(V("Slot"),7),eq(V("InDoor"),0)),[replace("ChC",7,"")],publish(AX_(),AY_()))]),
        ifelse(eq(V("Hov"),1),[seteff("BRIGHTNESS",18)],[seteff("BRIGHTNESS",0)])],
        [hide(), setv("Hov",0)]+unpublish)])])
npc.costume("au_0",svg(4,4,''),2,2)
# everything but quest markers and the villagers/bubbles (scenery) is clickable; the overlay passes clicks to the character it shows
npc.script([clicked(), if_(and_(and_(eq(V("IsClone"),1),gt(V("Idx"),0)),not_(or_(eq(V("Part"),"mark"),or_(eq(V("Part"),"vil"),eq(V("Part"),"bub"))))),[setv("IReq",V("Idx"))])])
# ---------- Enemies: one body + one health-bar clone per spawn slot ----------
en=sprite("Enemy")
for n,v in (("IsClone",0),("Role",""),("Slot",1),("T",1),("X",0),("Y",0),("HX",0),("HY",0),("HP",1),("MaxH",1),("State","dead"),
            ("Cd",0),("WindT",0),("Aggro",0),("Pat",1),("DirX",0),("DirY",0),("N",0),("HitP",0),("RespT",0),("Dmg",0),("D",0),
            ("ddx",0),("ddy",0),("Ok",0),("OkI",0),("OkC",0),("OkCY",0),("Flash",0),("Range",30),("Dir",90),("KX",0),("KY",0),("SX0",0),("SY0",0),
            ("StunT",0),("BurnT",0),("BurnD",0),("BurnNext",0),("Squash",0),("Kb",0),("Sd",0),("DieT",0)): en.var(n,v)
st.lst("EHPF",[10]*ECOUNT); st.lst("EBar",[0]*ECOUNT)
for i,f in enumerate((W.bandit,W.raider)): en.costume("e%d"%(i+1),f(),32,32)
en.costume("e3",W.chief(),49.6,49.6)
for k_ in range(11): en.costume("eb_%d"%k_,W.bar(k_/10,40,7,"#e0463a"),20,3.5)
VILLAGE_R=650   # enemies may never step inside this circle around the plaza
define(en,"enemy walk",["x","y"],walk_body("Ok",8)+[
    if_(lt(add(sq(sub(Arg("x"),M.PLAZA[0])),sq(sub(Arg("y"),M.PLAZA[1]))),VILLAGE_R*VILLAGE_R),[setv("Ok",0)]),
    # Pebble "Rising Wall": no stepping deeper into the wall (stepping out is allowed, so nobody gets stuck)
    if_(lt(timer(),V("WallT")),[setv("Sd",add(sq(sub(Arg("x"),V("WallX"))),sq(sub(Arg("y"),V("WallY"))))),
        if_(and_(lt(V("Sd"),44*44),lt(V("Sd"),add(sq(sub(V("X"),V("WallX"))),sq(sub(V("Y"),V("WallY")))))),[setv("Ok",0)])])])
define(en,"enemy step",["dx","dy"],[setv("SX0",V("X")), setv("SY0",V("Y")),
    call("enemy walk",add(V("X"),Arg("dx")),V("Y")), if_(eq(V("Ok"),1),[chv("X",Arg("dx"))]),
    call("enemy walk",V("X"),add(V("Y"),Arg("dy"))), if_(eq(V("Ok"),1),[chv("Y",Arg("dy"))]),
    # fully blocked (tree, wall): slide sideways so pursuit doesn't get stuck
    if_(and_(eq(V("X"),V("SX0")),eq(V("Y"),V("SY0"))),[
        call("enemy walk",add(V("X"),Arg("dy")),sub(V("Y"),Arg("dx"))),
        if_(eq(V("Ok"),1),[chv("X",Arg("dy")), chv("Y",mul(-1,Arg("dx")))])])])
def stat_t(lst): return item(lst,V("T"))
next_pat=setv("Pat",sub(3,V("Pat")))      # Chief alternates 1 Heavy Swing / 2 Charge
counts_for_quest=or_(or_(and_(eq(V("QStep"),1),eq(V("T"),1)),and_(eq(V("QStep"),2),lt(V("T"),3))),and_(eq(V("QStep"),3),eq(V("T"),3)))
start_charge=[setv("State","cwind"), setv("WindT",add(timer(),0.7)), setv("DirX",div(V("ddx"),V("D"))), setv("DirY",div(V("ddy"),V("D"))),
              face(V("ddx"),V("ddy"),"Dir")]+fxpush("line",V("X"),V("Y"),0.7,V("Dir"))
start_heavy=[setv("State","hwind"), setv("WindT",add(timer(),0.65)), face(V("ddx"),V("ddy"),"Dir")]+fxpush("arc",V("X"),V("Y"),0.65,V("Dir"))
can_spawn=or_(lt(V("T"),3),or_(and_(eq(V("QStep"),3),eq(V("QActive"),1)),eq(V("QStep"),4)))
KNOCK=[0,9,7,2.5]   # knockback strength per type (Chief barely moves)
st.lst("ETKnock",KNOCK[1:])
define(en,"enemy tick",[],[
  if_(eq(V("Paused"),0),[
    ifelse(eq(V("State"),"dead"),[
        if_(and_(gt(timer(),V("RespT")),can_spawn),[setv("X",V("HX")), setv("Y",V("HY")), setv("HP",V("MaxH")), setv("State","idle"),
            setv("Aggro",0), setv("Pat",1), setv("KX",0), setv("KY",0), setv("Cd",add(timer(),1)), replace("EAlive",V("Slot"),1), replace("EDmg",V("Slot"),0),
            setv("StunT",0), setv("BurnT",0), replace("EStunT",V("Slot"),0), replace("EBurnT",V("Slot"),0),
            if_(and_(eq(V("T"),3),eq(V("QStep"),3)),toast("chief"))])],[
    ifelse(eq(V("State"),"dying"),[if_(gt(timer(),V("DieT")),[setv("State","dead")])],[
    # take damage queued by player attacks / projectiles: flash, number, spark, knockback away from the player
    if_(gt(item("EDmg",V("Slot")),0),[setv("Dmg",rround(item("EDmg",V("Slot")))), replace("EDmg",V("Slot"),0), chv("HP",mul(-1,V("Dmg"))),
        setv("Aggro",1), setv("Flash",3), setv("Squash",4),
        # knockback away from where the hit came from (negative = pulled in, e.g. Cyclone); Armament hits shove 40% harder
        setv("Kb",mul(item("EKb",V("Slot")),stat_t("ETKnock"))), if_(eq(V("ArmOn"),1),[setv("Kb",mul(V("Kb"),1.4))]),
        setv("ddx",sub(V("X"),item("EHX",V("Slot")))), setv("ddy",sub(V("Y"),item("EHY",V("Slot")))), setv("D",add(0.01,mathop("sqrt",add(sq(V("ddx")),sq(V("ddy")))))),
        if_(lt(V("D"),1),[setv("ddx",sub(V("X"),V("PX"))), setv("ddy",sub(V("Y"),V("PY"))), setv("D",add(0.01,mathop("sqrt",add(sq(V("ddx")),sq(V("ddy"))))))]),
        if_(not_(eq(V("State"),"dash")),[setv("KX",mul(div(V("ddx"),V("D")),V("Kb"))), setv("KY",mul(div(V("ddy"),V("D")),V("Kb")))]),
        # stun (the Chief shrugs most of it off), burn, Conqueror's fear
        if_(gt(item("EStun",V("Slot")),0),[setv("Sd",item("EStun",V("Slot"))), if_(eq(V("T"),3),[setv("Sd",mul(V("Sd"),0.3))]),
            if_(lt(V("StunT"),timer()),fxpush("stun",0,0,V("Slot"),add(1,item("EFear",V("Slot"))))),
            if_(gt(add(timer(),V("Sd")),V("StunT")),[setv("StunT",add(timer(),V("Sd")))]),
            if_(and_(eq(V("T"),3),eq(item("EFear",V("Slot")),1)),fxpush("resist",V("X"),add(V("Y"),44)))]),
        if_(gt(item("EBurn",V("Slot")),0),[if_(lt(V("BurnT"),timer()),fxpush("burn",0,0,V("Slot"))+[setv("BurnNext",add(timer(),0.5))]),
            setv("BurnT",add(timer(),item("EBurn",V("Slot")))), setv("BurnD",item("EBurnD",V("Slot")))]),
        if_(and_(and_(eq(item("EFear",V("Slot")),1),lt(V("T"),3)),lt(V("HP"),mul(0.3,V("MaxH")))),[setv("HP",0)]),
        replace("EStun",V("Slot"),0), replace("EBurn",V("Slot"),0), replace("EFear",V("Slot"),0), replace("EKb",V("Slot"),1),
        replace("EStunT",V("Slot"),V("StunT")), replace("EBurnT",V("Slot"),V("BurnT")),
        if_(eq(item("Settings",9),1),fxpush("num",V("X"),add(V("Y"),20),V("Dmg"))),
        if_(eq(item("Settings",16),1),[ifelse(eq(V("ArmOn"),1),fxpush("aspark",V("X"),V("Y")),fxpush("spark",V("X"),V("Y")))])]),
    # burning: a tick every 0.5 s
    if_(and_(lt(timer(),V("BurnT")),gt(timer(),V("BurnNext"))),[setv("BurnNext",add(timer(),0.5)), chv("HP",mul(-1,V("BurnD"))), setv("Flash",2),
        if_(eq(item("Settings",9),1),fxpush("num",V("X"),add(V("Y"),20),V("BurnD")))]),
    ifelse(lt(V("HP"),1),[setv("State","dying"), setv("DieT",add(timer(),0.4)), replace("EAlive",V("Slot"),0), setv("RespT",add(timer(),stat_t("ETResp"))),
        chv("KillXP",stat_t("ETXP")), chv("Gold",stat_t("ETGold")), chv("KillsTotal",1),
        if_(eq(item("BState",V("T")),1),[replace("BProg",V("T"),add(item("BProg",V("T")),1))]),
        if_(eq(V("T"),3),[setv("ChiefDown",1)])]+fxpush("poof",V("X"),V("Y"),V("T"))+fxpush("coin",V("X"),add(V("Y"),14),0)+[
        if_(and_(eq(V("QActive"),1),counts_for_quest),[chv("QProg",1)]),
        if_(eq(V("T"),3),[setv("BossOn",0)])],[
      if_(gt(add(mathop("abs",V("KX")),mathop("abs",V("KY"))),0.4),[call("enemy step",V("KX"),V("KY")), setv("KX",mul(V("KX"),0.6)), setv("KY",mul(V("KY"),0.6))]),
      setv("ddx",sub(V("PX"),V("X"))), setv("ddy",sub(V("PY"),V("Y"))), setv("D",add(0.01,mathop("sqrt",add(sq(V("ddx")),sq(V("ddy")))))),
      ifelse(lt(timer(),V("StunT")),[
        # stunned: every wind-up is cancelled, no moving or attacking
        if_(not_(or_(eq(V("State"),"idle"),eq(V("State"),"return"))),[setv("State","chase"), setv("Cd",add(timer(),0.6))])],[
      if_(and_(eq(V("State"),"idle"),or_(lt(V("D"),stat_t("ETAggro")),eq(V("Aggro"),1))),[setv("State","chase"), setv("Aggro",1)]),
      if_(eq(V("State"),"chase"),[
          # leash: never chase farther than ETLeash from home (and never into the village, see "enemy walk")
          ifelse(gt(add(sq(sub(V("X"),V("HX"))),sq(sub(V("Y"),V("HY")))),sq(stat_t("ETLeash"))),[setv("State","return"), setv("Aggro",0)],[
            if_(gt(V("D"),V("Range")),[call("enemy step",mul(div(V("ddx"),V("D")),stat_t("ETSpd")),mul(div(V("ddy"),V("D")),stat_t("ETSpd")))]),
            if_(gt(timer(),V("Cd")),[
                ifelse(lt(V("T"),3),[if_(lt(V("D"),add(V("Range"),6)),[setv("State","wind"), setv("WindT",add(timer(),0.45)), face(V("ddx"),V("ddy"),"Dir")]+
                    fxpush("warn",0,0,V("Slot"))+fxpush("swarn",V("X"),V("Y"),V("Slot"),V("Dir")))],[
                # Bandit Chief: 1 Heavy Swing when close, 2 Charge (backs off first if you're too close)
                ifelse(eq(V("Pat"),1),[if_(lt(V("D"),add(V("Range"),14)),start_heavy)],[
                    ifelse(lt(V("D"),140),[setv("State","back"), setv("WindT",add(timer(),0.5))],[if_(lt(V("D"),300),start_charge)])])])])])]),
      if_(eq(V("State"),"back"),[call("enemy step",mul(div(V("ddx"),V("D")),mul(-1.6,stat_t("ETSpd"))),mul(div(V("ddy"),V("D")),mul(-1.6,stat_t("ETSpd")))),
          if_(gt(timer(),V("WindT")),start_charge)]),
      if_(and_(eq(V("State"),"wind"),gt(timer(),V("WindT"))),[
          if_(lt(V("D"),add(V("Range"),12)),[chv("PDmgIn",stat_t("ETDmg"))]), setv("State","chase"), setv("Cd",add(timer(),1.1))]),
      if_(and_(eq(V("State"),"hwind"),gt(timer(),V("WindT"))),[
          if_(lt(V("D"),80),[chv("PDmgIn",stat_t("ETDmg")), if_(eq(item("Settings",12),1),[setv("ShakeT",add(timer(),0.25))])]),
          setv("State","chase"), setv("Cd",add(timer(),1.3)), next_pat]+fxpush("slash",add(V("X"),mul(mathop("sin",V("Dir")),40)),add(V("Y"),mul(mathop("cos",V("Dir")),40)),230,V("Dir"))),
      if_(and_(eq(V("State"),"cwind"),gt(timer(),V("WindT"))),[setv("State","dash"), setv("N",16), setv("HitP",0)]),
      if_(eq(V("State"),"dash"),[call("enemy step",mul(V("DirX"),12),mul(V("DirY"),12)), chv("N",-1),
          if_(and_(lt(V("D"),46),eq(V("HitP"),0)),[chv("PDmgIn",26), setv("HitP",1), if_(eq(item("Settings",12),1),[setv("ShakeT",add(timer(),0.25))])]),
          if_(lt(V("N"),1),[setv("State","chase"), setv("Cd",add(timer(),1.4)), next_pat])]),
      if_(eq(V("State"),"return"),[setv("ddx",sub(V("HX"),V("X"))), setv("ddy",sub(V("HY"),V("Y"))),
          setv("D",mathop("sqrt",add(sq(V("ddx")),sq(V("ddy"))))),
          ifelse(lt(V("D"),12),[setv("State","idle"), setv("HP",V("MaxH"))],
                 [call("enemy step",mul(div(V("ddx"),V("D")),mul(1.6,stat_t("ETSpd"))),mul(div(V("ddy"),V("D")),mul(1.6,stat_t("ETSpd"))))])])])])])]),
    replace("EX",V("Slot"),V("X")), replace("EY",V("Slot"),V("Y")),
    replace("EHPF",V("Slot"),B("operator_round",{"NUM":mul(10,div(V("HP"),V("MaxH")))})),
    # health bar only while fighting or hurt
    ifelse(or_(or_(eq(V("Aggro"),1),lt(V("HP"),V("MaxH"))),eq(V("ObsOn"),1)),[replace("EBar",V("Slot"),1)],[replace("EBar",V("Slot"),0)]),
    if_(eq(V("T"),3),[ifelse(and_(eq(item("EAlive",V("Slot")),1),eq(V("Aggro"),1)),[setv("BossOn",1)],[setv("BossOn",0)]),
                      setv("BossFrac",B("operator_round",{"NUM":mul(20,div(V("HP"),V("MaxH")))}))])])])
en.script([flag(), setv("IsClone",0), hide()])
clear_on_screen_change(en)
en.script([recv("Build Enemies"), if_(eq(V("IsClone"),0),[setv("Slot",1), repeat(ECOUNT,[setv("Role","body"), clone(), setv("Role","bar"), clone(), chv("Slot",1)])])])
en.script([recv("Player Respawn"), if_(and_(eq(V("Role"),"body"),not_(eq(V("State"),"dead"))),[setv("State","return"), setv("Aggro",0)])])
windups=lambda: or_(or_(eq(V("State"),"wind"),eq(V("State"),"cwind")),eq(V("State"),"hwind"))
en.script([clone_start(), setv("IsClone",1), front(), setv("T",item("ESType",V("Slot"))),
    ifelse(eq(V("Role"),"body"),[setv("HX",item("ESX",V("Slot"))), setv("HY",item("ESY",V("Slot"))), setv("X",V("HX")), setv("Y",V("HY")),
        setv("MaxH",stat_t("ETHP")), setv("HP",V("MaxH")), setv("State","dead"), setv("RespT",0), setv("Range",add(20,stat_t("ETRad"))),
        costume(join("e",V("T"))), hide(),
        forever([call("enemy tick"),
            ifelse(and_(eq(V("State"),"dying"),onscreen(V("X"),V("Y"))),[setv("Sd",div(sub(V("DieT"),timer()),0.4)), if_(lt(V("Sd"),0),[setv("Sd",0)]),
                scr(V("X"),V("Y")), point(add(V("Dir"),mul(sub(1,V("Sd")),300))), setsize(add(35,mul(65,V("Sd")))),
                seteff("GHOST",mul(sub(1,V("Sd")),90)), seteff("BRIGHTNESS",mul(V("Sd"),40)), show()],[
            ifelse(and_(eq(item("EAlive",V("Slot")),1),onscreen(V("X"),V("Y"))),[
                scr(V("X"),V("Y")), show(), seteff("GHOST",0),
                if_(not_(or_(eq(V("State"),"dash"),eq(V("State"),"hwind"))),[face(sub(V("PX"),V("X")),sub(V("PY"),V("Y")),"Dir")]),
                ifelse(lt(timer(),V("StunT")),[point(add(V("Dir"),mul(14,mathop("sin",mul(timer(),900)))))],[point(V("Dir"))]),
                ifelse(gt(V("Squash"),0),[setsize(sub(100,mul(3.5,V("Squash")))), chv("Squash",-1)],[setsize(100)]),
                ifelse(gt(V("Flash"),0),[seteff("BRIGHTNESS",70), chv("Flash",-1)],[
                    ifelse(windups(),[seteff("BRIGHTNESS",35)],[seteff("BRIGHTNESS",0)])])],
                [hide()])])])],
        [forever([ifelse(and_(and_(eq(item("EAlive",V("Slot")),1),lt(V("T"),3)),
                             and_(and_(eq(item("Settings",5),1),eq(item("EBar",V("Slot")),1)),onscreen(item("EX",V("Slot")),item("EY",V("Slot"))))),
            [costume(join("eb_",item("EHPF",V("Slot")))), scr(item("EX",V("Slot")),add(item("EY",V("Slot")),26)), show()],[hide()])])])])

# ---------- Avatar: 4 layer clones (body, skin, gear, hair) for the creator preview and the player ----------
st.lst("GearByStyle",["g_6","w1_i","g_fist"])  # creator preview gear per starting style
av=sprite("Avatar"); av.var("IsClone",0); av.var("Layer",1)
for s_ in (1,2,3):
    for c in range(6): av.costume("o%d_%d"%(s_,c+1),body_svg(s_,OUTC[c][1]),32,32)
for i,c in enumerate(SKIN): av.costume("s%d"%(i+1),skin_svg(c),32,32); av.costume("s%db"%(i+1),skin_svg(c,sword=True),32,32)  # b: sword hand drawn by the held frame
av.costume("g_fist",W.gear_fist(),32,32); av.costume("g_2",W.gear_fist(),32,32); av.costume("g_3",W.gear_fist(),32,32)
# v0.12 swords: every blade has its own held frames (idle, walk, run, 17 swing angles, thrusts, wind-up, empty hand)
# and a sheathed version worn on the back while another slot is active
for si_,k_ in enumerate(SW.SW_KEYS):
    for n_,c_ in SW.held_frames(k_).items(): av.costume("w%d_%s"%(si_+1,n_),c_,SW.HC,SW.HC)
    av.costume("sh%d"%(si_+1),SW.sheath(k_),64,64)
for it_,col_ in ((6,FX.VOLT),(7,FX.GUST),(9,FX.EMB),(10,FX.PEB)): av.costume("g_%d"%it_,W.gear_fruit(col_),32,32)
# v0.7 layer 5: Armament coat (fists, or fists + blade when the sword is out); layer 6: aura (cast flare, Conqueror's, Observation)
av.costume("au_0",svg(64,64,''),32,32)
for sw_,tag_ in ((False,""),(True,"s")):
    for i in range(1,6): av.costume("ar%sa%d"%(tag_,i),FX.arm_activate(i,sw_),32,32)
    for i in range(1,5): av.costume("ar%sl%d"%(tag_,i),FX.arm_loop(i,sw_),32,32)
for f_ in (1,2,3,4):
    for i in range(1,7): av.costume("ca_%d_%d"%(f_,i),FX.cast_flare(f_,i),64,64)
for i in range(1,5):
    av.costume("cq_%d"%i,FX.conq_aura(i),64,64); av.costume("ob_%d"%i,FX.obs_aura(i),64,64)
av.var("AF",0); av.var("AT","")
for s_ in (1,2,3,4):
    for c in range(6): av.costume("h%d_%d"%(s_,c+1),hair_svg(s_,HAIR[c][1]),32,32)
av.script([flag(), setv("IsClone",0), hide()])
av.script([recv("Show Screen"), if_(eq(V("IsClone"),1),[delclone()]), hide(),
    if_(gs("creator"),[setv("Layer",1), repeat(4,[clone(), chv("Layer",1)])])])
av.script([recv("Build Avatar"), if_(eq(V("IsClone"),0),[setv("Layer",1), repeat(7,[clone(), chv("Layer",1)])])])
av.script([clone_start(), setv("IsClone",1), front(), rotstyle("all around"), show(), forever([
    if_(eq(V("Layer"),1),[costume(join("o",join(item("Look",4),join("_",item("Look",5)))))]),
    if_(eq(V("Layer"),2),[ifelse(or_(and_(gs("creator"),eq(item("Look",6),2)),and_(not_(gs("creator")),and_(eq(V("ActiveSlot"),2),gt(V("SwIdx"),0)))),
        [costume(join("s",join(item("Look",3),"b")))],[costume(join("s",item("Look",3)))])]),
    if_(eq(V("Layer"),3),[ifelse(gs("creator"),[costume(item("GearByStyle",item("Look",6)))],[
        ifelse(and_(eq(V("ActiveSlot"),2),gt(V("SwIdx"),0)),[costume(join("w",join(V("SwIdx"),join("_",V("SwPose")))))],[costume(V("GearCos"))])])]),
    if_(eq(V("Layer"),7),[ifelse(and_(not_(gs("creator")),and_(gt(V("SwIdx"),0),not_(eq(V("ActiveSlot"),2)))),[costume(join("sh",V("SwIdx")))],[costume("au_0")])]),
    if_(eq(V("Layer"),4),[costume(join("h",join(item("Look",1),join("_",item("Look",2)))))]),
    if_(eq(V("Layer"),5),[ifelse(eq(V("ActiveSlot"),2),[setv("AT","ars")],[setv("AT","ar")]),
        ifelse(eq(V("ArmOn"),1),[setv("AF",mathop("floor",mul(sub(timer(),V("ArmStart")),20))),
            ifelse(lt(V("AF"),5),[costume(join(V("AT"),join("a",add(V("AF"),1))))],[costume(join(V("AT"),join("l",add(mod(mathop("floor",mul(timer(),8)),4),1))))])],[
            # coat retracting: activation frames backwards
            ifelse(lt(timer(),V("ArmOffT")),[costume(join(V("AT"),join("a",add(1,mathop("floor",mul(sub(V("ArmOffT"),timer()),18))))))],[costume("au_0")])])]),
    if_(eq(V("Layer"),6),[ifelse(lt(timer(),V("CastEnd")),[costume(join("ca_",join(V("CastF"),join("_",add(1,mathop("floor",mul(sub(timer(),V("CastStart")),19)))))))],[
        ifelse(lt(timer(),V("ConqEnd")),[costume(join("cq_",add(mod(mathop("floor",mul(timer(),12)),4),1)))],[
        ifelse(eq(V("ObsOn"),1),[costume(join("ob_",add(mod(mathop("floor",mul(timer(),8)),4),1)))],[costume("au_0")])])])]),
    ifelse(gs("creator"),[gotoxy(CRE_PX,add(CRE_PY,mul(4,mathop("sin",mul(timer(),120))))), point(V("Spin")), setsize(380)],[
        gotoxy(sub(V("PX"),V("CamX")),sub(V("PY"),V("CamY"))),
        ifelse(lt(timer(),V("RollEnd")),[point(add(V("PDir"),mul(div(sub(V("RollEnd"),timer()),0.22),-360))), setsize(88)],[point(add(V("PDir"),V("SwSpin"))),
            # Moonfall leap: the body rises (scales up) and comes back down
            ifelse(lt(timer(),V("LeapEnd")),[setsize(add(100,mul(38,mathop("sin",mul(180,div(sub(timer(),V("LeapT0")),0.45))))))],[setsize(100)])]),
        ifelse(lt(sub(timer(),V("LastHurt")),0.12),[seteff("BRIGHTNESS",60)],[seteff("BRIGHTNESS",0)])])])])

# ---------- Roof: the overhead layer (roofs, canopies, tents, stall awnings) drawn faded over the player while under one ----------
# One clone per map tile, shown only next to the player. Shop stands and the bounty board are NPC sprites, so their art is
# copied in at their fixed spots. RoofG (stage) fades it in/out; see M.overhead_tiles for why a faded copy is enough.
UM=M.UNDER_M
def _prop(svgs,ax,ay,cx,cy,over):
    w_,h_=(float(svgs.split(k_+'="')[1].split('"')[0]) for k_ in ("width","height")); X_,Y_=M.S(ax,ay)
    inner_=M._SHADOW.sub('',svgs[svgs.index('>')+1:svgs.rindex('</svg>')])
    return (ax-cx,ay-(h_-cy),ax-cx+w_,ay+cy,'<g transform="translate(%.1f %.1f)">%s</g>'%(X_-cx,Y_-cy,inner_),
            (ax-cx-UM,over,ax-cx+w_+UM,ay+cy+UM))
_ax=lambda i: ACTORS[i-1][5:7]
ROOF_PROPS=[_prop(STAND_ART[0][0](False),*_ax(STAND_I[0]),*STAND_ART[0][1:],M.SWORD_STAND[3]+8),   # blade rack (smithy wall behind)
            _prop(STAND_ART[1][0](False),*_ax(STAND_I[1]),*STAND_ART[1][1:],M.STYLE_STAND[1]+13),  # sparring frame
            _prop(STAND_ART[2][0](False),*_ax(STAND_I[2]),*STAND_ART[2][1:],M.STALL[1]+18),        # fruit stall awning
            _prop(L.bounty_board(),*_ax(BOARD_I),*BOARD_C,_ax(BOARD_I)[1]-9)]
ROOF_TILES=M.overhead_tiles(ROOF_PROPS); OVER=[it[5] for it in M.overhead_items(ROOF_PROPS)]
st.lst("OX1",[o_[0] for o_ in OVER]); st.lst("OY1",[o_[1] for o_ in OVER]); st.lst("OX2",[o_[2] for o_ in OVER]); st.lst("OY2",[o_[3] for o_ in OVER])
grid_lists("OG",OVER,0)
rf=sprite("Roof"); rf.var("IsClone",0); rf.var("Idx",1); rf.var("CX",0); rf.var("CY",0)
for i,svg_ in enumerate(ROOF_TILES): rf.costume("roof%d"%(i+1),svg_,MAP_TILES[i][1],MAP_TILES[i][2])
rf.script([flag(), setv("IsClone",0), hide()])
clear_on_screen_change(rf)
rf.script([recv("Build Roof"), if_(eq(V("IsClone"),0),[setv("Idx",1), repeat(len(ROOF_TILES),[clone(), chv("Idx",1)])])])
rf.script([clone_start(), setv("IsClone",1), costume(join("roof",V("Idx"))), front(),
    setv("CX",item("TileX",V("Idx"))), setv("CY",item("TileY",V("Idx"))),
    forever([ifelse(and_(and_(lt(V("RoofG"),100),eq(V("InDoor"),0)),
                         and_(lt(mathop("abs",sub(V("PX"),V("CX"))),M.TILE/2+60),lt(mathop("abs",sub(V("PY"),V("CY"))),M.TILE/2+60))),
                    [scr(V("CX"),V("CY")), seteff("GHOST",V("RoofG")), show()],[hide()])])])

# ---------- Fx: hit effects, telegraphs, numbers, fruit moves + Haki (spawned from the Fx queue; every effect is a frame sequence) ----------
fx=sprite("Fx")
for n,v in (("IsClone",0),("K",""),("X",0),("Y",0),("V",0),("D",90),("T",0),("R",0),("Pierce",0),("Spd",0),("HitS",""),
            ("Dead",0),("Ch",""),("i",0),("Life",0),("F",0),("Kb",1),("Stn",0),("Brn",0),("Fear",0),("HitNow",0),
            ("Tk",""),("Tx",0),("Ty",0),("Tv",0),("Td",0),("Cmb",1)): fx.var(n,v)
fx.costume("punch",W.fx_punch(),30,30); fx.costume("slash",W.fx_slash(),40,40); fx.costume("spark",W.fx_spark(),20,20)
fx.costume("arc",W.fx_arc(),0,90); fx.costume("line",W.fx_line(),0,20)
for d in "0123456789": fx.costume("d_"+d,W.fx_digit(d,"#ffe14d"),7,11)
# frame sets: name -> (generator, frames, rotation center)
FRAMES={
 "obs":(FX.obs_pulse,8,(160,160)),"after":(FX.afterimage,4,(32,32)),"dstreak":(FX.dodge_streak,4,(80,25)),"omark":(FX.obs_mark,4,(18,14)),
 "armon":(FX.arm_burst,6,(90,90)),"aspark":(FX.arm_spark,4,(35,35)),"conq":(FX.conq_wave,8,(250,250)),
 "stn":(FX.stun_fx,4,(30,20)),"stnr":(lambda i: FX.stun_fx(i,True),4,(30,20)),"burn":(FX.burn_fx,4,(22,30)),
 "gz":(FX.gust_crescent,4,(40,36)),"gtr":(FX.gust_ribbon,4,(56,12)),"gimp":(FX.gust_puff,5,(50,50)),"gwrap":(FX.gust_wrap,4,(50,50)),
 "gcyc":(FX.gust_cyclone,6,(85,85)),"gtemp":(FX.gust_tempest,8,(180,180)),
 "ez":(FX.ember_ball,4,(52,22)),"eexp":(FX.ember_blast,6,(65,65)),"efire":(FX.ember_patch,4,(28,30)),"ewrap":(FX.ember_wrap,4,(50,50)),
 "ering":(FX.ember_ring,7,(135,135)),"ewarn":(FX.ember_warn,4,(100,100)),"epil":(FX.ember_pillar,8,(115,115)),"emb":(FX.ember_spark,4,(8,10)),
 "vz":(FX.volt_bolt,3,(40,15)),"vimp":(FX.volt_burst,4,(40,40)),"vflash":(FX.volt_flash,5,(65,65)),"vseg":(FX.volt_segment,4,(0,15)),
 "vstrike":(FX.volt_strike,6,(60,280)),"vaura":(FX.volt_aura,4,(50,50)),
 "pz":(FX.pebble_shot,4,(38,22)),"pdust":(FX.pebble_dust,5,(55,55)),"pwall":(FX.pebble_wall,6,(35,70)),"pcrum":(FX.pebble_crumble,4,(35,70)),
 "pquake":(FX.pebble_quake,7,(145,145)),"pshadow":(FX.pebble_shadow,4,(100,100)),"pfist":(FX.pebble_fist,7,(120,120)),"pdeb":(FX.pebble_chunk,4,(12,12)),
 # v0.12 sword techniques
 "bwave":(lambda i: SW.wave("sailor",i),4,(20,70)),"swave":(lambda i: SW.wave("shusui",i),4,(20,70)),"flur":(SW.flurry,3,(45,45)),
 "toss":(SW.toss,4,(35,35)),"whirl":(SW.whirl,4,(80,80)),"lunge":(SW.lunge,4,(0,15)),"spf":(SW.point_flash,4,(0,15)),"ripo":(SW.riposte,4,(40,40)),
 "chg":(SW.charge,4,(50,50)),"bfl":(SW.black_flash,4,(0,20)),"scut":(SW.cut_mark,6,(40,40)),"srip":(SW.ripple,8,(140,140)),"smn":(SW.moon,8,(130,130)),
 "scres":(SW.small_crescent,3,(8,30)),"gift":(SW.gift,6,(110,110)),"sshad":(lambda i: SW.leap_shadow(),1,(30,15)),
}
# per-sword swing trails (A, B, T thrust, W wide, H heavy) and impacts
for si_,k_ in enumerate(SW.SW_KEYS):
    for t_ in "ABTWH":
        for f_ in range(1,6): fx.costume("tr%d%s_%d"%(si_+1,t_,f_),SW.trail(k_,t_,f_),100,100)
    for f_ in range(1,6): fx.costume("im%d_%d"%(si_+1,f_),SW.impact(k_,f_),32,32)
st.lst("TrK",list("ABTWH"))
for k_,(g_,n_,(cx_,cy_)) in FRAMES.items():
    for i in range(1,n_+1): fx.costume("%s_%d"%(k_,i),g_(i),cx_,cy_)
import art_life as L
for i in range(1,4): fx.costume("warn_%d"%i,L.warn_mark(i),13,15)
fx.costume("swarn",L.swipe_warn(),0,40)
for i in range(1,7): fx.costume("poof_%d"%i,L.poof(i),45,45); fx.costume("coin_%d"%i,L.coin_pop(i),13,13)
for i in range(1,5): fx.costume("ddust_%d"%i,L.dodge_dust(i),25,20)
FRAMES["ddust"]=(L.dodge_dust,4,(25,20))
fx.costume("dodge",FX.dodge_txt(),55,17); fx.costume("resist",FX.resist_txt(),65,17); fx.costume("cqflash",FX.conq_flash(),SCR_HW,SCR_HH)
# hit profile per kind: radius, pierce, knockback scale, stun s, burn s, fear
HITS={"p6":(14,0,0.6,0.2,0,0),"p7":(18,0,1.3,0,0,0),"p9":(15,0,0.8,0,1.5,0),"p10":(16,0,2.0,0,0,0),
 "gz":(22,1,1.6,0,0,0),"gdash":(34,1,2.2,0,0,0),"gcyc":(62,1,-1.0,0,0,0),"gtemp":(160,1,3.0,0,0,0),
 "ez":(16,0,0.6,0,0,0),"eexp":(44,1,1.0,0,2,0),"efire":(24,1,0.3,0,2.5,0),"ering":(125,1,1.4,0,3,0),"epil":(92,1,1.5,0,4,0),
 "vz":(14,0,0.6,0.35,0,0),"vflash":(58,1,1.0,0.6,0,0),"vstrike":(48,1,0.5,1.0,0,0),
 "pz":(18,0,2.6,0,0,0),"pwall":(48,1,2.4,0,0,0),"pquake":(118,1,1.2,0.8,0,0),"pfist":(88,1,3.0,0.5,0,0)}
def hitprof(k_):
    r,pi,kb,stn,brn,fe=HITS[k_]
    return [setv("R",r), setv("Pierce",pi), setv("Kb",kb), setv("Stn",stn), setv("Brn",brn), setv("Fear",fe), setv("Cmb",0 if k_=="efire" else 1)]
define(fx,"drain fx",[],[until(eq(llen("FxK"),0),[setv("K",item("FxK",1)), setv("X",item("FxX",1)), setv("Y",item("FxY",1)),
    setv("V",item("FxV",1)), setv("D",item("FxD",1)), delitem("FxK",1), delitem("FxX",1), delitem("FxY",1), delitem("FxV",1), delitem("FxD",1), clone()])])
define(fx,"proj hits",[],[setv("i",1), repeat(ECOUNT,[
    if_(and_(eq(item("EAlive",V("i")),1),not_(contains(V("HitS"),join("|",join(V("i"),"|"))))),[
        if_(lt(add(sq(sub(item("EX",V("i")),V("X"))),sq(sub(item("EY",V("i")),V("Y")))),sq(add(V("R"),item("ERad",V("i"))))),
            apply_hit(V("i"),V("X"),V("Y"),V("V"),V("Kb"),V("Stn"),V("Brn"),V("Fear"),combo=V("Cmb"))+[
            setv("HitS",join(V("HitS"),join("|",join(V("i"),"|")))), setv("HitNow",1),
            if_(eq(V("Pierce"),0),[setv("Dead",1), stop_script()])])]),
    chv("i",1)])])
fx.script([flag(), setv("IsClone",0), hide(), forever([if_(and_(gs("game"),gt(llen("FxK"),0)),[call("drain fx")])])])
clear_on_screen_change(fx)
# -- building blocks --
def spawn(k_,x,y,v=0,d=None):
    """clone a child effect from inside an effect, then restore this clone's own fields"""
    return [setv("Tk",V("K")), setv("Tx",V("X")), setv("Ty",V("Y")), setv("Tv",V("V")), setv("Td",V("D")),
            setv("K",k_), setv("X",x), setv("Y",y), setv("V",v)]+([setv("D",d)] if d is not None else [])+[clone(),
            setv("K",V("Tk")), setv("X",V("Tx")), setv("Y",V("Ty")), setv("V",V("Tv")), setv("D",V("Td"))]
def fr(k_,hold): return costume(join(k_+"_",add(1,mathop("floor",div(V("F"),hold)))))
def loopfr(k_,n,hold=2): return costume(join(k_+"_",add(1,mod(mathop("floor",div(V("F"),hold)),n))))
FOLLOW=[setv("X",V("PX")), setv("Y",V("PY"))]
def anim(k_,hold=1,at={},follow=False,per=[],point_=False):
    n=FRAMES[k_][1]
    return [setv("F",0)]+([point(V("D"))] if point_ else [])+[show(), repeat(n*hold,(FOLLOW if follow else [])+[fr(k_,hold), scr(V("X"),V("Y"))]+per+
        [if_(eq(V("F"),f_),blk) for f_,blk in at.items()]+[chv("F",1)])]
HIT_NOW=[setv("HitS",""), call("proj hits")]
def proj(k_,spd,life,size_,trail=None,impact=None,end=None,hold=2):
    """travelling shot: animates its own frames, hits through 'proj hits', impact effect on every hit, optional trail"""
    n=FRAMES[k_][1]
    return [setsize(size_), point(V("D")), setv("F",0), setv("Life",life), show(),
        repeat(V("Life"),[if_(eq(V("Paused"),0),[chv("X",mul(mathop("sin",V("D")),spd)), chv("Y",mul(mathop("cos",V("D")),spd)),
            setv("HitNow",0), call("proj hits"),
            if_(eq(V("HitNow"),1),spawn(impact,V("X"),V("Y")) if impact else []),
            if_(eq(V("Dead"),1),(end or [])+[delclone()]),
            if_(eq(mod(V("F"),3),1),spawn(trail,V("X"),V("Y")) if trail else [])]),
            loopfr(k_,n,hold), scr(V("X"),V("Y")), chv("F",1)])]+(end or [])+[delclone()]
def follow_slot(k_,n,hold,dy,until_):
    """status effect riding an enemy (V = enemy slot) until the status ends"""
    return [setv("F",0), show(), until(or_(until_,eq(item("EAlive",V("V")),0)),[loopfr(k_,n,hold),
        scr(item("EX",V("V")),add(item("EY",V("V")),dy)), chv("F",1)]), delclone()]
def rise(cos,frames,dy):
    return [costume(cos), show(), repeat(frames,[chv("Y",dy), cheff("GHOST",100/frames), scr(V("X"),V("Y"))])]
KIND={
 # ---- basics (unchanged behaviour)
 "punch":[costume("punch"), setsize(V("V")), show(), repeat(5,[chsize(8), scr(V("X"),V("Y"))])],
 "slash":[costume("slash"), setsize(V("V")), point(V("D")), show(), repeat(6,[cheff("GHOST",15), scr(V("X"),V("Y"))])],
 "spark":[costume("spark"), setsize(100), show(), repeat(5,[chsize(10), cheff("GHOST",18), scr(V("X"),V("Y"))])],
 "arc":[costume("arc"), point(V("D")), seteff("GHOST",10), show(), setv("T",add(timer(),V("V"))), until(gt(timer(),V("T")),[scr(V("X"),V("Y"))])],
 "line":[costume("line"), point(V("D")), show(), setv("T",add(timer(),V("V"))), until(gt(timer(),V("T")),[scr(V("X"),V("Y"))])],
 "num":[setv("i",1), setv("Ch",V("V")), setv("K","digit"), setv("T",V("X")),
        repeat(lenstr(V("Ch")),[setv("V",letter(V("i"),V("Ch"))), setv("X",add(V("T"),mul(12,sub(V("i"),div(add(lenstr(V("Ch")),1),2))))), clone(), chv("i",1)])],
 "digit":[costume(join("d_",V("V"))), show(), repeat(20,[chv("Y",1.2), cheff("GHOST",4), scr(V("X"),V("Y"))])],
 # ---- basic fruit shots (J with the fruit slot)
 "p6":hitprof("p6")+proj("vz",10,36,80,impact="vimp"),
 "p7":hitprof("p7")+proj("gz",8,40,60,impact="gimp"),
 "p9":hitprof("p9")+proj("ez",8,36,65,impact="eexp9"),
 "p10":hitprof("p10")+proj("pz",8.5,34,70,impact="pdust"),
 "eexp9":[setsize(55)]+anim("eexp",1),
 # ---- Haki
 "obs":anim("obs",2,follow=True),
 "omark":follow_slot("omark",4,3,36,eq(V("ObsOn"),0)),
 "after":[point(V("D")), seteff("GHOST",10)]+anim("after",3),
 "dstreak":anim("dstreak",2,point_=True),
 "dodge":rise("dodge",22,1.4),
 "resist":rise("resist",26,1.2),
 "armon":anim("armon",2,follow=True),
 "aspark":anim("aspark",1),
 "conq":anim("conq",2),
 # ---- v0.11 combat feedback: attack telegraphs (follow the enemy until the swing lands), death poof, gold pop, dodge dust
 "warn":[setv("F",0), show(), setv("T",add(timer(),0.45)), until(or_(or_(gt(timer(),V("T")),eq(item("EAlive",V("V")),0)),lt(timer(),item("EStunT",V("V")))),[
        costume(join("warn_",add(1,mod(mathop("floor",div(V("F"),2)),3)))), scr(item("EX",V("V")),add(item("EY",V("V")),34)), chv("F",1)])],
 "swarn":[costume("swarn"), point(V("D")), seteff("GHOST",70), setsize(80), show(), setv("T",add(timer(),0.45)),
        until(or_(or_(gt(timer(),V("T")),eq(item("EAlive",V("V")),0)),lt(timer(),item("EStunT",V("V")))),[cheff("GHOST",-5), chsize(1.5), scr(item("EX",V("V")),item("EY",V("V")))])],
 "poof":[ifelse(eq(V("V"),3),[setsize(150)],[setsize(100)]), setv("F",0), show(), repeat(12,[fr("poof",2), scr(V("X"),V("Y")), chv("F",1)])],
 "coin":[setv("F",0), show(), repeat(18,[costume(join("coin_",add(1,mod(V("F"),6)))), chv("Y",mul(0.25,sub(12,V("F")))), if_(gt(V("F"),10),[cheff("GHOST",12)]), scr(V("X"),V("Y")), chv("F",1)])],
 "ddust":[point(V("D"))]+anim("ddust",2),
 "cqflash":[costume("cqflash"), gotoxy(0,0), seteff("GHOST",25), show(), repeat(14,[cheff("GHOST",5.5)])],
 "stun":[ifelse(eq(V("D"),2),follow_slot("stnr",4,2,30,gt(timer(),item("EStunT",V("V")))),follow_slot("stn",4,2,30,gt(timer(),item("EStunT",V("V")))))],
 "burn":follow_slot("burn",4,2,6,gt(timer(),item("EBurnT",V("V")))),
 # ---- GUST: Z Gale Crescent, X Tailwind Dash, C Cyclone, V Tempest Burst
 "gz":hitprof("gz")+proj("gz",11,32,100,trail="gtr",impact="gimp"),
 "gtr":[point(V("D"))]+anim("gtr",2),
 "gimp":anim("gimp",2),
 "gdash":hitprof("gdash")+[setv("F",0), show(), repeat(9,FOLLOW+[loopfr("gwrap",4,1), scr(V("X"),V("Y")), call("proj hits"),
          if_(eq(mod(V("F"),2),0),spawn("gtrail",V("PX"),V("PY"))), chv("F",1)])],
 "gtrail":[setsize(170), point(V("D"))]+anim("gtr",3),
 "gcyc":hitprof("gcyc")+[setv("F",0), setsize(30), show(), repeat(75,[loopfr("gcyc",6,1), scr(V("X"),V("Y")),
          if_(lt(V("F"),7),[chsize(10)]), if_(gt(V("F"),66),[cheff("GHOST",11)]),
          if_(eq(mod(V("F"),9),4),HIT_NOW), if_(eq(mod(V("F"),6),0),spawn("gtr",add(V("X"),rnd(-40,40)),add(V("Y"),rnd(-40,40)),0,rnd(0,359))),
          chv("F",1)])],
 "gtemp":hitprof("gtemp")+anim("gtemp",2,at={2:HIT_NOW}),
 # ---- EMBER: Z Fireball (explodes), X Flame Step (burning trail), C Blaze Ring, V Inferno Pillar
 "ez":hitprof("ez")+proj("ez",8.5,34,100,trail="emb",end=spawn("eexp",V("X"),V("Y"),rround(mul(V("V"),0.75)))),
 "eexp":hitprof("eexp")+anim("eexp",2,at={0:HIT_NOW}),
 "emb":[setv("X",add(V("X"),rnd(-8,8)))]+anim("emb",3,per=[chv("Y",1.6)]),
 "edash":[setv("F",0), show(), repeat(8,FOLLOW+[loopfr("ewrap",4,1), scr(V("X"),V("Y")),
          if_(eq(mod(V("F"),2),0),spawn("efire",V("PX"),V("PY"),V("V"))), chv("F",1)])],
 "efire":hitprof("efire")+[setv("F",0), show(), repeat(46,[loopfr("efire",4,2), scr(V("X"),V("Y")), if_(eq(mod(V("F"),3),0),[call("proj hits")]),
          if_(gt(V("F"),37),[cheff("GHOST",11)]), chv("F",1)])],
 "ering":hitprof("ering")+anim("ering",2,at={4:HIT_NOW}),
 "epil":hitprof("epil")+[setv("F",0), show(), repeat(16,[loopfr("ewarn",4,2), scr(V("X"),V("Y")), chv("F",1)]), setv("ShakeT",add(timer(),0.3))]+
        anim("epil",2,at={0:HIT_NOW, 4:sum([spawn("emb",add(V("X"),rnd(-60,60)),add(V("Y"),rnd(-50,50))) for _ in range(5)],[])}),
 # ---- VOLT: Z Volt Shot, X Flash Step, C Chain Lightning (stage picks targets), V Thunder Judgment
 "vz":hitprof("vz")+proj("vz",15,22,100,impact="vimp",hold=1),
 "vimp":anim("vimp",1),
 "vblink":anim("vflash",1),
 "vflash":hitprof("vflash")+anim("vflash",2,at={0:HIT_NOW}),
 "vstreak":[setsize(V("V"))]+anim("vseg",2,point_=True),
 "vseg":[setsize(V("V"))]+anim("vseg",2,point_=True),
 "vjudge":[setv("F",0), show(), setv("T",0), repeat(6,[
        # a strike on a random living enemy within 230 px of the caster, else a random spot nearby
        setv("i",rnd(1,ECOUNT)), setv("Tx",add(V("PX"),rnd(-150,150))), setv("Ty",add(V("PY"),rnd(-120,120))), setv("Life",0),
        repeat(ECOUNT,[if_(and_(eq(V("Life"),0),and_(eq(item("EAlive",V("i")),1),
            lt(add(sq(sub(item("EX",V("i")),V("PX"))),sq(sub(item("EY",V("i")),V("PY")))),230*230))),[
            setv("Tx",item("EX",V("i"))), setv("Ty",item("EY",V("i"))), setv("Life",1)]), setv("i",add(mod(V("i"),ECOUNT),1))]),
        setv("K","vstrike"), setv("Ch",V("X")), setv("X",V("Tx")), setv("T",V("Y")), setv("Y",V("Ty")), clone(), setv("K","vjudge"), setv("X",V("Ch")), setv("Y",V("T")),
        repeat(6,FOLLOW+[loopfr("vaura",4,1), scr(V("X"),V("Y")), chv("F",1)])])],
 "vstrike":hitprof("vstrike")+anim("vstrike",2,at={4:HIT_NOW+[setv("ShakeT",add(timer(),0.12))]}),
 # ---- PEBBLE: Z Stone Shot, X Rising Wall (blocks enemies), C Quake Stomp, V Avalanche Fist
 "pz":hitprof("pz")+proj("pz",9,30,100,impact="pdust"),
 "pdust":anim("pdust",2),
 "pwall":hitprof("pwall")+anim("pwall",1,at={1:HIT_NOW},point_=True)+[
        until(or_(gt(timer(),sub(V("WallT"),0.3)),not_(eq(V("WallX"),V("X")))),[scr(V("X"),V("Y"))])]+anim("pcrum",2),
 "pquake":hitprof("pquake")+anim("pquake",2,at={0:HIT_NOW+sum([spawn("pdeb",V("X"),V("Y"),0,a_) for a_ in (20,110,200,290)],[])}),
 "pdeb":[setv("Spd",7), show(), repeat(14,[chv("X",mul(mathop("sin",V("D")),V("Spd"))), chv("Y",mul(mathop("cos",V("D")),V("Spd"))), setv("Spd",mul(V("Spd"),0.86)),
        loopfr("pdeb",4,1), if_(gt(V("F"),8),[cheff("GHOST",16)]), scr(V("X"),V("Y")), chv("F",1)])],
 "pfist":hitprof("pfist")+[setv("F",0), show(), repeat(12,[fr("pshadow",3), scr(V("X"),V("Y")), chv("F",1)])]+
        anim("pfist",2,at={6:HIT_NOW+[setv("ShakeT",add(timer(),0.35))]+sum([spawn("pdeb",V("X"),V("Y"),0,a_) for a_ in (0,60,120,180,240,300)],[])}),
}

# ---- v0.12 swords (V = damage, D = facing). Hits go through "proj hits" like every other effect.
def hitset(r,pi,kb,stn): return [setv("R",r), setv("Pierce",pi), setv("Kb",kb), setv("Stn",stn), setv("Brn",0), setv("Fear",0), setv("Cmb",1)]
def at_(d,lat=0): return [setv("X",add(V("PX"),add(mul(mathop("sin",V("D")),d),mul(mathop("cos",V("D")),lat)))),
                          setv("Y",add(V("PY"),sub(mul(mathop("cos",V("D")),d),mul(mathop("sin",V("D")),lat))))]
def swan(a,dur): return [setv("SwA",a), setv("SwT0",timer()), setv("SwDur",dur)]
def imp(si): return [setv("V",si), point(rnd(0,359)), setv("F",0), show(), repeat(5,[costume(join("im",join(V("V"),join("_",add(V("F"),1))))), scr(V("X"),V("Y")), chv("F",1)])]
def strike(si): return [setv("HitS",""), setv("HitNow",0), call("proj hits"), if_(eq(V("HitNow"),1),spawn("ip%d"%si,V("X"),V("Y")))]
def TICK(): return wait(0)          # hidden loops must yield a frame themselves (nothing redraws)
def wait_fr(n,per=[]): return [repeat(n,per+[TICK()])]
def trl(si,t): return spawn("trl",V("PX"),V("PY"),si*10+"ABTWH".index(t)+1,V("D"))
HEAVY_FX={
 1:[setv("NextAtk",add(timer(),0.42))]+swan(6,0.18)+wait_fr(5)+swan(5,0.24)+at_(30)+hitset(36,1,2.2,0.5)+strike(1)+trl(1,"H"),
 2:[setv("NextAtk",add(timer(),0.55))]+swan(6,0.2)+wait_fr(6)+swan(4,0.36)+[setv("X",V("PX")), setv("Y",V("PY"))]+hitset(64,1,2.6,0)+strike(2)+trl(2,"W"),
 3:[setv("NextAtk",add(timer(),0.7)), setv("RipT",add(timer(),0.55)), setv("RipHit",0)]+swan(3,0.12)+[setv("F",0), show(),
    until(or_(gt(timer(),V("RipT")),eq(V("RipHit"),1)),FOLLOW+[loopfr("ripo",4,2), scr(V("X"),V("Y")), chv("F",1)]), hide(), setv("RipT",-9),
    # countered: instant punishing thrust, then a short step through
    ifelse(eq(V("RipHit"),1),[setv("Invuln",add(timer(),0.4)), setv("V",rround(mul(V("V"),1.8)))]+swan(3,0.25)+at_(40)+hitset(40,1,2.0,0.8)+strike(3)+trl(3,"T")+
        [setv("ShakeT",add(timer(),0.15)), setv("DashN",4), setv("DashDX",mul(mathop("sin",V("D")),8)), setv("DashDY",mul(mathop("cos",V("D")),8))],
        swan(3,0.25)+[setv("V",rround(mul(V("V"),0.8)))]+at_(46)+hitset(28,1,1.6,0)+strike(3)+trl(3,"T"))],
 4:[setv("NextAtk",add(timer(),0.85))]+swan(6,0.38)+[setv("F",0), show(), repeat(12,FOLLOW+[fr("chg",3), scr(V("X"),V("Y")), chv("F",1)]), hide()]+
    swan(5,0.3)+at_(34)+hitset(62,1,2.6,0.6)+strike(4)+trl(4,"H")+at_(30)+spawn("swave",V("X"),V("Y"),rround(mul(V("V"),0.8)),V("D"))+[setv("ShakeT",add(timer(),0.2))],
}
SWORD_KIND={
 "trl":[point(V("D")), setv("F",0), show(), repeat(5,FOLLOW+[costume(join("tr",join(mathop("floor",div(V("V"),10)),join(item("TrK",mod(V("V"),10)),join("_",add(V("F"),1)))))),
        scr(V("X"),V("Y")), chv("F",1)])],
 "imp":[point(V("D")), setv("F",0), show(), repeat(5,[costume(join("im",join(V("V"),join("_",add(V("F"),1))))), scr(V("X"),V("Y")), chv("F",1)])],
 "ip1":imp(1),"ip2":imp(2),"ip3":imp(3),"ip4":imp(4),
 "swh":[hide()]+sum([[if_(eq(V("SwIdx"),k_),v_)] for k_,v_ in HEAVY_FX.items()],[]),
 # Rusty Cutlass: Z Scrap Flurry (6 quick cuts), X Cutlass Toss (boomerang; the hand is empty until it comes back)
 "sflur":[setv("F",0), show()]+hitset(30,1,0.6,0)+[repeat(18,at_(30)+[loopfr("flur",3,1), point(V("D")), scr(V("X"),V("Y")),
        if_(eq(mod(V("F"),3),0),[ifelse(eq(mod(V("F"),6),0),swan(1,0.1)+trl(1,"A"),swan(2,0.1)+trl(1,"B"))]+strike(1)), chv("F",1)])],
 "stoss":[setv("SwAway",1), setv("F",0), show()]+hitset(20,1,1.2,0)+[
        repeat(13,[chv("X",mul(mathop("sin",V("D")),14)), chv("Y",mul(mathop("cos",V("D")),14)), setv("HitNow",0), call("proj hits"),
            if_(eq(V("HitNow"),1),spawn("ip1",V("X"),V("Y"))), loopfr("toss",4,1), scr(V("X"),V("Y")), chv("F",1)]), setv("HitS",""),
        until(or_(lt(add(sq(sub(V("PX"),V("X"))),sq(sub(V("PY"),V("Y")))),18*18),gt(V("F"),60)),[
            setv("Tx",sub(V("PX"),V("X"))), setv("Ty",sub(V("PY"),V("Y"))), setv("Td",mathop("sqrt",add(sq(V("Tx")),sq(V("Ty"))))),
            chv("X",mul(div(V("Tx"),V("Td")),15)), chv("Y",mul(div(V("Ty"),V("Td")),15)), setv("HitNow",0), call("proj hits"),
            if_(eq(V("HitNow"),1),spawn("ip1",V("X"),V("Y"))), loopfr("toss",4,1), scr(V("X"),V("Y")), chv("F",1)]), setv("SwAway",0)],
 # Sailor's Cutlass: Z Tide Cleave (water crescent that shoves), X Anchor Whirl (spinning sweep around you)
 "stide":hitset(40,1,2.6,0)+proj("bwave",11,20,100,impact="ip2",hold=2),
 "swhirl":swan(7,1.1)+[setv("F",0), show()]+hitset(62,1,1.2,0)+[repeat(33,FOLLOW+[loopfr("whirl",4,1), scr(V("X"),V("Y")),
        if_(eq(mod(V("F"),6),2),strike(2)), chv("F",1)])],
 # Steel Saber: Z Piercing Lunge (dash through), X Hundred Points (thrust barrage)
 "slunge":spawn("lst",V("PX"),V("PY"),0,V("D"))+[hide()]+hitset(30,1,1.5,0)+[repeat(11,FOLLOW+[setv("HitNow",0), call("proj hits"),
        if_(eq(V("HitNow"),1),spawn("ip3",V("X"),V("Y"))), TICK()])],
 "lst":[point(V("D"))]+anim("lunge",2),
 "spoint":[hide()]+hitset(22,1,0.5,0)+[setv("F",0), repeat(24,[if_(eq(mod(V("F"),3),0),at_(rnd(34,82),rnd(-18,18))+strike(3)+swan(3,0.1)+
        spawn("spf",add(V("PX"),mul(mathop("sin",V("D")),14)),add(V("PY"),mul(mathop("cos",V("D")),14)),0,add(V("D"),rnd(-12,12)))), chv("F",1), TICK()])],
 "spf":[point(V("D"))]+anim("spf",1,follow=False),
 # Shusui: Z Black Flash (cut through, the cuts burst a moment later), X Ripple Ring (pull in, then burst), C Moonfall (leap + crash)
 "sbf":[setv("Life",V("V"))]+spawn("bfl",V("PX"),V("PY"),0,V("D"))+[hide(), repeat(10,[setv("i",1), repeat(ECOUNT,[
        if_(and_(eq(item("EAlive",V("i")),1),not_(contains(V("HitS"),join("|",join(V("i"),"|"))))),[
            if_(lt(add(sq(sub(item("EX",V("i")),V("PX"))),sq(sub(item("EY",V("i")),V("PY")))),sq(add(36,item("ERad",V("i"))))),[
                setv("HitS",join(V("HitS"),join("|",join(V("i"),"|"))))]+spawn("scut",item("EX",V("i")),item("EY",V("i")),V("i"),V("Life")))]),
        chv("i",1)]), TICK()])],
 "bfl":[point(V("D"))]+anim("bfl",2),
 "scut":[setv("F",0), show(), repeat(11,[if_(eq(item("EAlive",V("V")),1),[setv("X",item("EX",V("V"))), setv("Y",item("EY",V("V")))]),
        costume(join("scut_",add(1,mathop("floor",div(V("F"),4))))), scr(V("X"),V("Y")), chv("F",1)])]+
        [if_(eq(item("EAlive",V("V")),1),apply_hit(V("V"),V("PX"),V("PY"),V("D"),1.4,0.5,0,0)+[setv("ShakeT",add(timer(),0.08))])]+
        [setv("F",0), repeat(9,[costume(join("scut_",add(4,mathop("floor",div(V("F"),3))))), scr(V("X"),V("Y")), chv("F",1)])],
 "sring":swan(7,0.6)+[setv("Life",V("V")), setv("F",0), show(), repeat(16,FOLLOW+[fr("srip",2), scr(V("X"),V("Y")),
        if_(or_(eq(V("F"),2),or_(eq(V("F"),6),eq(V("F"),10))),[setv("V",rround(mul(V("Life"),0.12)))]+hitset(125,1,-1.2,0)+strike(4)),
        if_(eq(V("F"),13),[setv("V",V("Life"))]+hitset(125,1,1.6,0.8)+strike(4)+[setv("ShakeT",add(timer(),0.25))]), chv("F",1)])],
 "smoon":[setv("Life",V("V")), costume("sshad_1"), show(), repeat(13,FOLLOW+[scr(V("X"),sub(V("Y"),6))]),
        setv("X",V("PX")), setv("Y",V("PY"))]+hitset(95,1,2.0,0.7)+strike(4)+[setv("ShakeT",add(timer(),0.3))]+
        sum([spawn("scres",V("PX"),V("PY"),rround(mul(V("Life"),0.35)),add(V("D"),k_*60)) for k_ in range(6)],[])+anim("smn",2),
 "swave":hitset(44,1,2.2,0.6)+proj("swave",12,20,100,impact="ip4",hold=2),
 "scres":hitset(20,1,1.2,0)+proj("scres",10,14,100,impact="ip4",hold=2),
 "sgift":anim("gift",2,follow=True),
}
KIND.update(SWORD_KIND)
fx.script([clone_start(), setv("IsClone",1), front(), setv("HitS",""), setv("Dead",0), seteff("GHOST",0), setsize(100), scr(V("X"),V("Y"))]+
    [if_(eq(V("K"),k_),blk+[delclone()]) for k_,blk in KIND.items()]+[delclone()])

# ---------- HUD ----------
hud=sprite("HUD"); hud.var("IsClone",0); hud.var("Part",""); hud.var("Idx",0); hud.var("Cd",0); hud.var("Sc",100)
hud.costume("frame",W.frame_tl(),125,35); hud.costume("gold",W.frame_gold(),75,17)
for k_ in range(21):
    hud.costume("hp_%d"%k_,W.bar(k_/20,190,14,"#e0463a"),95,7); hud.costume("xp_%d"%k_,W.bar(k_/20,190,14,"#3fa8e0"),95,7)
    hud.costume("en_%d"%k_,W.bar(k_/20,190,14,"#9b6bff"),95,7)
    hud.costume("bb_%d"%k_,svg(300,44,'<rect x="1" y="1" width="298" height="42" rx="8" fill="#14110c" opacity="0.8" stroke="#c23a2a" stroke-width="2"/>'+
        txt(150,17,"BANDIT CHIEF  ·  BOSS",13,"#ff8a8a",font="Marker")+W.bar(k_/20,280,14,"#c23a2a").replace('<svg xmlns="http://www.w3.org/2000/svg" width="280" height="14" viewBox="0 0 280 14">','<g transform="translate(10 23)">').replace('</svg>','</g>')),150,22)
# ---- v0.9 quest UI: notification cards, pinned tracker, QUESTS button (all states pre-drawn; right edge = rotation x) ----
for q_ in range(1,len(QUESTS)+1):
    T_=QUESTS[q_-1][1]
    hud.costume("nq_%d"%q_,QA.note_new(q_),260,36); hud.costume("nv_%d"%q_,QA.note_new(q_,True),260,36)
    hud.costume("nc_%d"%q_,QA.note_complete(q_),260,36); hud.costume("nr_%d"%q_,QA.note_reward(q_),260,36)
    for p_ in range(T_+1):
        hud.costume("np_%d_%d"%(q_,p_),QA.note_progress(q_,p_),220,23); hud.costume("tk_%d_%d"%(q_,p_),QA.tracker("active",q_,p_),210,24)
    hud.costume("tkr_%d"%q_,QA.tracker("ready",q_),210,24); hud.costume("tkv_%d"%q_,QA.tracker("avail",q_),210,24); hud.costume("tkl_%d"%q_,QA.tracker("lock",q_),210,24)
hud.costume("tk_none",QA.tracker("none"),210,24)
for k_,n_ in (("new",1),("obj",2),("done",3)): hud.costume("ns_%d"%n_,SW.note_side(k_),260,36)
# sword technique slots (Z X C; V and unused keys show an empty slot) + heavy box
for si_,k_ in enumerate(SW.SW_KEYS):
    for m_ in range(1,len(SW.MOVE_NAMES[k_])+1):
        for r_ in (0,1): hud.costume("ms_%d_%d_%d"%(si_+1,m_,r_),SW.move_slot(k_,m_,r_==1),25,25)
hud.costume("skill_h1",SW.heavy_box(True,"K: HEAVY"),30,15); hud.costume("skill_h0",SW.heavy_box(False,"K: ..."),30,15)
# v0.11 cards: discovery, chest, bounty progress/complete, milestone (same right-edge anchor as the quest cards)
for k_,d_ in enumerate(DISCOVERIES): hud.costume("nd_%d"%(k_+1),L.note_discovery(d_[0],d_[6]),260,36)
hud.costume("nchest",L.note_chest("+%d Gold"%CHEST_GOLD),260,36)
for k_,b_ in enumerate(BOUNTIES):
    hud.costume("nbc_%d"%(k_+1),L.note_bounty_done(b_[0]),260,36)
    for p_ in range(b_[3]+1): hud.costume("nbp_%d_%d"%(k_+1,p_),L.note_bounty(b_[0],b_[2],p_,b_[3]),220,23)
for k_,m_ in enumerate(MILESTONES): hud.costume("nm_%d"%(k_+1),L.note_milestone(m_[0]),260,36)
for t_ in (0,1,2): hud.costume("combo_%d"%t_,L.combo_badge(t_),61,24)
MM_KIND=["sword","style","fruit","rook","sera","dock","bounty"]+["disc"]*len(DISCOVERIES)
for k_ in set(MM_KIND): hud.costume("mm_"+k_,L.mini_icon(k_),7,7)
hud.costume("parrow",L.player_arrow(),8,8)
st.lst("MMKind",MM_KIND)
MM_POS=[(-372,-212),(-885,402),(120,-406),ACTORS[0][5:7],(-5,-300),(680,-990),ACTORS[BOARD_I-1][5:7]]+[(d_[1],d_[2]) for d_ in DISCOVERIES]
hud.costume("qbtn_0",QA.quests_btn(False),54,16); hud.costume("qbtn_1",QA.quests_btn(True),54,16)
# ---- HUD layout (v0.13 widescreen). Every group was laid out on the old 640x480 screen (4 px margin, corner at +-316,+-236);
# anchor() moves an old position to the matching corner of the real screen (HUD_M margin) and grows it by HUD_G around that corner.
# sx/sy: -1 left/bottom, 1 right/top, 0 centred on that axis. Sizes grow by the same HUD_G.
HUD_G=1.2; HUD_M=8; HUD_X=SCR_HW-HUD_M; HUD_Y=SCR_HH-HUD_M
def anchor(x,y,sx,sy): return (round(sx*HUD_X+(x-sx*316)*HUD_G,1), round(sy*HUD_Y+(y-sy*236)*HUD_G,1))
S_TL=0.78; S_TR=0.8; S_BL=0.8; S_MAP=0.75; S_TRK=0.82   # v0.10 design scale of each group (before HUD_G)
# notification cards / tracker: right edge = rotation x; they slide in from fully past the right screen edge
NOTE_R=HUD_X; NOTE_OFF=SCR_HW+round(260*S_TRK*HUD_G)+HUD_M; TRK_Y=anchor(0,184,1,1)[1]; NOTE_Y=(anchor(0,175,1,1)[1],anchor(0,122,1,1)[1])   # (tracker hidden, tracker pinned)
for n_,v_ in (("NS",0),("NA",0),("NLast",0),("NHold",0),("NPr",0),("NX",NOTE_OFF),("NY",NOTE_Y[0]),("Fq",0)): hud.var(n_,v_)
ease_out=lambda f: sub(1,mul(mul(sub(1,f),sub(1,f)),sub(1,f)))
ICON_OF={0:"none"}; ICON_OF.update({i[0]:i[5] for i in ITEMS})
for slot,items_ in ((1,(1,2,3)),(2,(0,4,5,8)),(3,(0,6,7,9,10))):
    for it in items_:
        for a in (0,1): hud.costume("w%d_%d_%d"%(slot,it,a),W.wslot(W.ICONS[ICON_OF[it]],a==1,str(slot)),25,25)
hud.costume("skill_1",W.skill_box(True),30,15); hud.costume("skill_0",W.skill_box(False),30,15); hud.costume("skill_f",W.skill_box(True,"Z X C V"),30,15)
# v0.7: Z X C V fruit move slots (+ cooldown shade) and Q F R Haki badges (+ radial cooldown)
for f_ in (1,2,3,4):
    for m_ in (1,2,3,4):
        for r_ in (0,1): hud.costume("mv_%d_%d_%d"%(f_,m_,r_),FX.move_slot(f_,m_,r_==1),25,25)
for m_ in (1,2,3,4): hud.costume("mv_0_%d"%m_,FX.move_slot(0,m_,False),25,25)
for k_ in range(11): hud.costume("cd_%d"%k_,FX.cd_overlay(k_),25,25); hud.costume("hcd_%d"%k_,FX.haki_cd(k_),15,15)
for h_,lk_ in ((1,"LV 6"),(2,"LV 3"),(3,"BOSS")):
    for st_ in (0,1,2): hud.costume("hk_%d_%d"%(h_,st_),FX.haki_icon(h_,st_,lk_),15,15)
for i,l_ in enumerate(("Talk to Captain Rook","Talk to Mara","Talk to Brin","Talk to Venn","Talk to Sera","Talk to Dockmaster Hale","Board the sloop","Blade Stall","Style Dojo","Fruit Stand","Search the chest","Read the Bounty Board",
                    "Talk to the old man","Knock on the door","Step outside","Dig up the glint")):
    c_=W.prompt(l_); hud.costume("pr_%d"%(i+1),c_,int(c_.split('width="')[1].split('"')[0])/2,13)
TOASTS={"nofruit":"Eat a Devil Fruit first (Fruit Dealer)","noenergy":"Not enough Energy!","fruitkeys":"Fruit moves: Z  X  C  V",
        "lockarm":"Armament Haki unlocks at Lv 3","lockobs":"Observation Haki unlocks at Lv 6","lockconq":"Defeat the Bandit Chief to awaken it",
        "nogold":"Not enough Gold!","bought":"Purchased & equipped!","fruit":"Fruit eaten! It replaces your old fruit.",
        "equip":"Equipped!","have":"Already equipped","nostat":"No stat points left","noslot":"Nothing equipped in that slot",
        "dead":"You were defeated...","soldout":"Sold out! Venn restocks soon","rested":"Rested! HP and Energy restored","chief":"The Bandit Chief has appeared!","loaded":"Save loaded!",
        "chestempty":"The chest is empty now","blocked":"Beat the Bandit Chief first","claimed":"Bounty reward claimed!","titleon":"Title equipped!","titleoff":"Title removed",
        "indoor":"The door creaks open...","notsale":"Mara: Not for sale. That blade belongs to a legend.","shusui":"Shusui equipped! Z X C techniques, K heavy","baccept":"Bounty accepted! Progress shows on the right"}
for k_,m_ in TOASTS.items():
    c_=W.toast(m_); hud.costume("t_"+k_,c_,int(c_.split('width="')[1].split('"')[0])/2,23)
hud.script([flag(), setv("IsClone",0), hide()])
clear_on_screen_change(hud)
hud.costume("minimap",M.minimap(),80,60)
hud.costume("lvlup",svg(340,60,'<path d="M24 6 H316 L336 30 L316 54 H24 L4 30 Z" fill="#14110c" opacity="0.85" stroke="#ffd34d" stroke-width="3"/>'+
    txt(170,42,"LEVEL UP!",32,"#ffd34d",font="Marker",stroke="#5a2a08",sw=7)),170,30)
hud.costume("pts",svg(96,30,'<rect x="2" y="2" width="92" height="26" rx="7" fill="#3a2a08" stroke="#ffd34d" stroke-width="2"/>'+
    txt(48,20,"P: STAT PTS",11,"#ffd34d",extra='font-weight="bold"')),0,15)
hud.costume("dot",svg(14,14,'<circle cx="7" cy="7" r="5" fill="#ffffff" stroke="#c23a2a" stroke-width="2.5"/>'),7,7)
hud.costume("star",svg(18,18,'<path d="M9 1 L11.4 6.6 L17.5 7 L12.8 11 L14.3 17 L9 13.7 L3.7 17 L5.2 11 L0.5 7 L6.6 6.6 Z" fill="#ffd34d" stroke="#5a3a08" stroke-width="1.4"/>'),9,9)
for i,(zn,_,_,_) in enumerate(M.ZONES):
    zc=svg(300,44,'<path d="M20 4 H280 L296 22 L280 40 H20 L4 22 Z" fill="#14110c" opacity="0.8" stroke="#c99a3e" stroke-width="2"/>'+
           txt(150,30,zn.upper(),20,"#ffd34d",font="Marker",stroke="#3a1d0a",sw=4))
    hud.costume("z_%d"%(i+1),zc,150,22)
# ---- compact HUD: each corner group keeps its v0.10 proportions (design scale S_*), anchored to its own screen corner ----
def tl(x,y,s=S_TL): return anchor(-316+(x+320)*s, 236+(y-240)*s,-1,1)   # top-left group (status frame)
def tr(x,y,s=S_TR): return anchor(316+(x-320)*s, 236+(y-240)*s,1,1)     # top-right group (gold, quests)
def bl(x,y,s=S_BL): return anchor(-316+(x+320)*s, -236+(y+240)*s,-1,-1) # bottom-left group (slots, skills)
MAP_C=anchor(316-80*S_MAP,-236+60*S_MAP,1,-1); MINI=0.05*S_MAP*HUD_G   # minimap center + world->minimap scale
SLOT0=bl(-292,-212); SLOT_DX=54*S_BL*HUD_G
parts=[("frame",*tl(-195,205),S_TL),("hp",*tl(-185,202),S_TL),("xp",*tl(-185,182),S_TL),("en",*tl(-185,162),S_TL),
       ("gold",*tr(240,220),S_TR),("qbtn",*anchor(146,220,1,1),S_TR),("track",0,0,S_TRK),("note",0,0,S_TRK),("slot",0,0,S_BL),("slot",0,0,S_BL),("slot",0,0,S_BL),
       ("skill",*bl(-125,-222),S_BL),("boss",0,round(HUD_Y-22*0.8*HUD_G,1),0.8),("prompt",0,0,0.85),("toast",*anchor(0,-128,0,0),0.85),("lvlup",*anchor(0,-52,0,0),0.8),
       ("pts",*anchor(-316,-178,-1,-1),S_BL),("minimap",*MAP_C,S_MAP),("mm",0,0,S_MAP),("star",0,0,S_MAP),("dot",0,0,S_MAP),("zone",*anchor(0,72,0,0),0.85),
       ("combo",*anchor(-250,95,-1,1),0.8)]
HAKI=[anchor(x_,150,-1,1) for x_ in (-301,-275,-249)]; S_HK=0.85
MOVE_X=[bl(x_,-212)[0] for x_ in (-60,-8,44,96)]; MOVE_Y=bl(0,-212)[1]
build=[]
for p_,x_,y_,sc_ in parts:
    if p_=="mm":   # minimap markers: shops, NPCs, dock, bounty board, then discoveries (hidden until found)
        for k_,(wx_,wy_) in enumerate(MM_POS): build+=[setv("Part","mm"), setv("Idx",k_+1), setv("Sc",round(sc_*HUD_G*100,1)), gotoxy(round(MAP_C[0]+MINI*wx_,1),round(MAP_C[1]+MINI*wy_,1)), clone()]
        build+=[setv("Idx",0)]; continue
    build+=[setv("Part",p_), setv("Sc",round(sc_*HUD_G*100,1)), gotoxy(x_,y_)]+([chv("Idx",1)] if p_=="slot" else [])+[clone()]
for i_,(x_,y_) in enumerate(HAKI): build+=[setv("Idx",i_+1), setv("Sc",round(S_HK*HUD_G*100,1))]+sum([[setv("Part",p_), gotoxy(x_,y_), clone()] for p_ in ("hk","hkc")],[])
for i_,x_ in enumerate(MOVE_X): build+=[setv("Idx",i_+1), setv("Sc",round(S_BL*HUD_G*100,1))]+sum([[setv("Part",p_), gotoxy(x_,MOVE_Y), clone()] for p_ in ("mv","mvc")],[])
hud.script([recv("Build HUD"), if_(eq(V("IsClone"),0),[setv("Idx",0)]+build)])
hud.script([clicked(), if_(and_(eq(V("Part"),"qbtn"),eq(V("IsClone"),1)),[setv("OpenJ",1)])])
hud.script([clone_start(), setv("IsClone",1), front(), setsize(V("Sc")),
    if_(eq(V("Part"),"slot"),[gotoxy(add(SLOT0[0],mul(SLOT_DX,sub(V("Idx"),1))),SLOT0[1])]),
    if_(eq(V("Part"),"frame"),[costume("frame"), show()]),
    if_(eq(V("Part"),"gold"),[costume("gold"), show()]),
    show(),
    forever([
        if_(eq(V("Part"),"hp"),[costume(join("hp_",B("operator_round",{"NUM":mul(20,div(V("HP"),V("MaxHP")))})))]),
        if_(eq(V("Part"),"xp"),[costume(join("xp_",B("operator_round",{"NUM":mul(20,div(V("XP"),V("XPNeed")))})))]),
        if_(eq(V("Part"),"lvlup"),[ifelse(lt(sub(timer(),V("LevelT")),2.6),[costume("lvlup"), show()],[hide()])]),
        if_(eq(V("Part"),"pts"),[ifelse(gt(V("Points"),0),[costume("pts"), show()],[hide()])]),
        # QUESTS button (click or L): hover lights it and keeps the mouse attack from firing
        if_(eq(V("Part"),"qbtn"),[ifelse(and_(and_(eq(V("UIMode"),""),eq(V("Busy"),0)),touchmouse()),[costume("qbtn_1"), setv("HoverT",timer())],[costume("qbtn_0")])]),
        # pinned tracker: slides in/out when Keep Tracker Visible changes, always shows live progress
        if_(eq(V("Part"),"track"),[
            ifelse(gt(V("QStep"),len(QUESTS)),[costume("tk_none")],[ifelse(eq(V("QActive"),1),[costume(join("tk_",join(V("QStep"),join("_",V("QProg")))))],[
                ifelse(eq(V("QActive"),2),[costume(join("tkr_",V("QStep")))],[ifelse(lt(V("Level"),item("QLevel",V("QStep"))),[costume(join("tkl_",V("QStep")))],[costume(join("tkv_",V("QStep")))])])])]),
            if_(and_(eq(V("UIMode"),""),not_(eq(V("TrkShown"),V("TrackPin")))),[setv("TrkShown",V("TrackPin")), setv("TrkT",timer())]),
            setv("Fq",div(sub(timer(),V("TrkT")),0.3)), if_(gt(V("Fq"),1),[setv("Fq",1)]), if_(lt(V("Fq"),0),[setv("Fq",0)]),
            ifelse(eq(V("TrkShown"),1),[gotoxy(sub(NOTE_OFF,mul((NOTE_OFF-NOTE_R),ease_out(V("Fq")))),TRK_Y), show()],[
                gotoxy(add(NOTE_R,mul((NOTE_OFF-NOTE_R),mul(V("Fq"),V("Fq")))),TRK_Y), if_(eq(V("Fq"),1),[hide()])])]),
        # notification card: idle -> slide in (0.32 s) -> hold (4.5 s, progress 2.4 s) -> slide out (0.28 s); waits while a panel is open
        if_(eq(V("Part"),"note"),[
            setv("Fq",sub(timer(),V("NLast"))), if_(gt(V("Fq"),0.067),[setv("Fq",0.067)]), if_(lt(V("Fq"),0),[setv("Fq",0)]), setv("NLast",timer()), chv("NA",V("Fq")),
            if_(eq(V("NS"),0),[ifelse(and_(and_(gt(llen("NoteQ"),0),eq(V("UIMode"),"")),eq(V("Busy"),0)),[
                costume(item("NoteQ",1)), setv("NPr",item("NoteP",1)), delitem("NoteQ",1), delitem("NoteP",1), setv("NoteUpd",""), setv("NoteCut",0),
                ifelse(eq(V("NPr"),0),[setv("NHold",2.4)],[setv("NHold",4.5)]), setv("NS",1), setv("NA",0), setv("NX",NOTE_OFF), show()],[hide()])]),
            if_(and_(gt(V("NS"),0),not_(eq(V("NoteUpd"),""))),[costume(V("NoteUpd")), setv("NoteUpd",""), if_(eq(V("NS"),2),[setv("NA",0)])]),
            if_(eq(V("NS"),1),[setv("Fq",div(V("NA"),0.32)), ifelse(lt(V("Fq"),1),[setv("NX",sub(NOTE_OFF,mul((NOTE_OFF-NOTE_R),ease_out(V("Fq")))))],[
                setv("NX",NOTE_R), setv("NS",2), setv("NA",0)])]),
            if_(eq(V("NS"),2),[if_(or_(gt(V("NA"),V("NHold")),eq(V("NoteCut"),1)),[setv("NS",3), setv("NA",0), setv("NoteCut",0)])]),
            if_(eq(V("NS"),3),[setv("Fq",div(V("NA"),0.28)), ifelse(lt(V("Fq"),1),[setv("NX",add(NOTE_R,mul((NOTE_OFF-NOTE_R),mul(V("Fq"),V("Fq")))))],[
                setv("NS",0), hide()])]),
            # sit under the pinned tracker when it is on screen
            ifelse(eq(V("TrkShown"),1),[chv("NY",mul(sub(NOTE_Y[1],V("NY")),0.25))],[chv("NY",mul(sub(NOTE_Y[0],V("NY")),0.25))]),
            gotoxy(V("NX"),V("NY")), setv("NoteState",V("NS")), setv("NoteShowP",V("NPr"))]),
        if_(eq(V("Part"),"slot"),[ifelse(eq(V("ActiveSlot"),V("Idx")),[costume(join(join("w",V("Idx")),join(join("_",item("Equip",V("Idx"))),"_1")))],
                                                                   [costume(join(join("w",V("Idx")),join(join("_",item("Equip",V("Idx"))),"_0")))])]),
        if_(eq(V("Part"),"skill"),[ifelse(eq(V("ActiveSlot"),3),[costume("skill_f")],[ifelse(eq(V("ActiveSlot"),2),[
            ifelse(gt(timer(),V("NextSkill")),[costume("skill_h1")],[costume("skill_h0")])],[ifelse(gt(timer(),V("NextSkill")),[costume("skill_1")],[costume("skill_0")])])])]),
        if_(eq(V("Part"),"en"),[costume(join("en_",rround(mul(20,div(V("Energy"),V("MaxEnergy"))))))]),
        # sword slot active: the bar shows that blade's techniques; otherwise the eaten fruit's moves
        if_(and_(eq(V("Part"),"mv"),gt(V("MSet"),4)),[ifelse(gt(V("Idx"),item("SwMvN",V("SwIdx"))),[costume(join("mv_0_",V("Idx")))],[
            ifelse(and_(not_(lt(timer(),item("SwCD",V("Idx")))),not_(lt(V("Energy"),item("SwMvCost",add(mul(sub(V("SwIdx"),1),4),V("Idx")))))),
                [costume(join("ms_",join(V("SwIdx"),join("_",join(V("Idx"),"_1")))))],[costume(join("ms_",join(V("SwIdx"),join("_",join(V("Idx"),"_0")))))])])]),
        if_(and_(eq(V("Part"),"mv"),not_(gt(V("MSet"),4))),[ifelse(eq(V("FruitIdx"),0),[costume(join("mv_0_",V("Idx")))],[
            ifelse(and_(not_(lt(timer(),item("MoveCD",V("Idx")))),not_(lt(V("Energy"),item("MvCost",add(mul(sub(V("FruitIdx"),1),4),V("Idx")))))),
                [costume(join("mv_",join(V("FruitIdx"),join("_",join(V("Idx"),"_1")))))],[costume(join("mv_",join(V("FruitIdx"),join("_",join(V("Idx"),"_0")))))])])]),
        if_(eq(V("Part"),"mvc"),[ifelse(gt(V("MSet"),4),[ifelse(lt(timer(),item("SwCD",V("Idx"))),[
            costume(join("cd_",mathop("ceiling",mul(10,div(sub(item("SwCD",V("Idx")),timer()),item("SwCDLen",V("Idx")))))))],[costume("cd_0")])],[
            ifelse(lt(timer(),item("MoveCD",V("Idx"))),[
            costume(join("cd_",mathop("ceiling",mul(10,div(sub(item("MoveCD",V("Idx")),timer()),item("MoveLen",V("Idx")))))))],[costume("cd_0")])])]),
        # Haki badges: 0 locked / 1 ready / 2 active (pulsing)
        if_(eq(V("Part"),"hk"),[setv("Cd",1),   # badge state: 0 locked / 1 ready / 2 active (pulsing)
            if_(eq(V("Idx"),1),[ifelse(lt(V("Level"),6),[setv("Cd",0)],[if_(eq(V("ObsOn"),1),[setv("Cd",2)])])]),
            if_(eq(V("Idx"),2),[ifelse(lt(V("Level"),3),[setv("Cd",0)],[if_(eq(V("ArmOn"),1),[setv("Cd",2)])])]),
            if_(eq(V("Idx"),3),[ifelse(lt(V("QStep"),4),[setv("Cd",0)],[if_(lt(timer(),V("ConqEnd")),[setv("Cd",2)])])]),
            costume(join("hk_",join(V("Idx"),join("_",V("Cd"))))),
            ifelse(eq(V("Cd"),2),[setsize(mul(V("Sc"),add(1.04,mul(0.06,mathop("sin",mul(timer(),500))))))],[setsize(V("Sc"))])]),
        if_(eq(V("Part"),"hkc"),[setv("Cd",0),
            if_(and_(eq(V("Idx"),1),lt(timer(),V("ObsCD"))),[setv("Cd",div(sub(V("ObsCD"),timer()),18))]),
            if_(and_(eq(V("Idx"),2),lt(timer(),V("ArmCD"))),[setv("Cd",div(sub(V("ArmCD"),timer()),8))]),
            if_(and_(eq(V("Idx"),3),lt(timer(),V("ConqCD"))),[setv("Cd",div(sub(V("ConqCD"),timer()),35))]),
            if_(gt(V("Cd"),1),[setv("Cd",1)]), costume(join("hcd_",mathop("ceiling",mul(10,V("Cd")))))]),
        if_(eq(V("Part"),"boss"),[ifelse(eq(V("BossOn"),1),[costume(join("bb_",V("BossFrac"))), show()],[hide()])]),
        if_(eq(V("Part"),"prompt"),[ifelse(and_(and_(gt(V("NearNPC"),0),eq(V("UIMode"),"")),eq(item("Settings",11),1)),[
            costume(join("pr_",V("NearNPC"))), scr(item("NDX",V("NearNPC")),add(item("NDY",V("NearNPC")),42)), show()],[hide()])]),
        if_(eq(V("Part"),"toast"),[ifelse(lt(sub(timer(),V("ToastT")),1.8),[costume(join("t_",V("ToastMsg"))), show()],[hide()])]),
        if_(eq(V("Part"),"minimap"),[costume("minimap")]),
        if_(eq(V("Part"),"mm"),[costume(join("mm_",item("MMKind",V("Idx")))),
            ifelse(or_(not_(gt(V("Idx"),7)),eq(item("Disc",sub(V("Idx"),7)),1)),[show()],[hide()])]),
        if_(eq(V("Part"),"combo"),[ifelse(and_(gt(V("ComboN"),1),lt(sub(timer(),V("ComboT")),2)),[setv("Cd",mathop("floor",div(V("ComboN"),10))), if_(gt(V("Cd"),2),[setv("Cd",2)]),
            costume(join("combo_",V("Cd"))),
            # pop on every hit, settle in 1/8 s
            setv("Fq",sub(1,mul(8,sub(timer(),V("ComboT"))))), if_(lt(V("Fq"),0),[setv("Fq",0)]), if_(gt(V("Fq"),1),[setv("Fq",1)]), setsize(mul(V("Sc"),add(1,mul(0.25,V("Fq"))))), show()],[hide()])]),
        if_(eq(V("Part"),"dot"),[costume("parrow"), ifelse(eq(V("InDoor"),1),[gotoxy(round(MAP_C[0]+MINI*HOUSE_DOOR[0],1),round(MAP_C[1]+MINI*HOUSE_DOOR[1],1))],
            [gotoxy(add(MAP_C[0],mul(MINI,V("PX"))),add(MAP_C[1],mul(MINI,V("PY"))))]), point(V("PDir"))]),
        if_(eq(V("Part"),"star"),[costume("star"), gotoxy(add(MAP_C[0],mul(MINI,V("ObjX"))),add(MAP_C[1],mul(MINI,V("ObjY"))))]),
        if_(eq(V("Part"),"zone"),[ifelse(lt(sub(timer(),V("ZoneT")),2.5),[costume(join("z_",V("ZoneShow"))), show()],[hide()])])])])

# ---------- Glyph: dynamic text (one clone per character, reads the TextVal list) ----------
gl=sprite("Glyph")
for n,v in (("IsClone",0),("Slot",1),("Idx",1),("X0",0),("Y0",0),("Len",0),("Align",0),("Sz",100),("Group",""),("Str",""),("CW",11)): gl.var(n,v)
for ch in W.GLYPHS: gl.costume("c_"+ch,W.glyph(ch),5.5,10)
define(gl,"text",["slot","x","y","len","align","size","group"],[setv("Slot",Arg("slot")), setv("X0",Arg("x")), setv("Y0",Arg("y")),
    setv("Align",Arg("align")), setv("Sz",Arg("size")), setv("Group",Arg("group")), setv("Idx",1), repeat(Arg("len"),[clone(), chv("Idx",1)])])
gl.script([flag(), setv("IsClone",0), hide()])
clear_on_screen_change(gl)
# only the original builds text; clones receive these broadcasts too
G_=lambda sz: round(sz*HUD_G,1)   # HUD text grows with the HUD
gl.script([recv("Build Text"), if_(eq(V("IsClone"),0),[call("text",1,*tl(-306,225),16,0,G_(84),"hud"), call("text",2,*tl(-82,225),6,1,G_(84),"hud"),
    call("text",3,*tl(-185,202),11,2,G_(66),"hud"), call("text",4,*tl(-185,182),18,2,G_(64),"hud"), call("text",15,*tl(-185,162),9,2,G_(66),"hud"),
    call("text",5,*tr(306,220),9,1,G_(100*S_TR),"hud"), call("text",14,*anchor(0,-84,0,0),32,2,G_(85),"hud"), call("text",16,*anchor(-273,100,-1,1),3,2,G_(130),"hud"),
    call("text",17,*anchor(-306,132,-1,1),18,0,G_(70),"hud")])])
gl.script([recv("Build Panel Text"), if_(eq(V("IsClone"),0),[
    if_(eq(V("UIMode"),"stats"),[call("text",7,*W.pk(200,142),12,1,W.pk(100),"stats"), call("text",13,*W.pk(200,118),9,1,W.pk(90),"stats")]+
        [call("text",8+i,*W.pk(118,78-46*i),3,1,W.pk(110),"stats") for i in range(5)]),
    if_(eq(V("UIMode"),"shop"),[call("text",5,*W.pk(104,166),9,0,W.pk(100),"shop")]),
    if_(and_(eq(V("UIMode"),"dialog"),eq(V("DialogId"),"busy")),[call("text",6,*N.DLG_PROG,7,0,110,"dialog")]),
    if_(and_(eq(V("UIMode"),"journal"),eq(V("JTab"),3)),[call("text",18+k_,*W.pk(166,70-27*k_),5,1,W.pk(70),"jtitles") for k_ in range(len(MILESTONES))])])])
gl.script([clone_start(), setv("IsClone",1), front(), setsize(V("Sz")), setv("CW",mul(0.11,V("Sz"))), forever([
    if_(and_(and_(not_(eq(V("Group"),"hud")),not_(eq(V("UIMode"),V("Group")))),not_(and_(eq(V("Group"),"jtitles"),and_(eq(V("UIMode"),"journal"),eq(V("JTab"),3))))),[delclone()]),
    if_(not_(eq(V("Group"),"hud")),[front()]),
    setv("Str",item("TextVal",V("Slot"))), setv("Len",lenstr(V("Str"))),
    ifelse(gt(V("Idx"),V("Len")),[hide()],[costume(join("c_",letter(V("Idx"),V("Str")))),
        if_(eq(V("Align"),0),[setx(add(V("X0"),mul(sub(V("Idx"),0.5),V("CW"))))]),
        if_(eq(V("Align"),1),[setx(sub(V("X0"),mul(add(sub(V("Len"),V("Idx")),0.5),V("CW"))))]),
        if_(eq(V("Align"),2),[setx(add(V("X0"),mul(sub(V("Idx"),div(add(V("Len"),1),2)),V("CW"))))]),
        B("motion_sety",{"Y":V("Y0")}), show()])])])
