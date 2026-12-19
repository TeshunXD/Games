# Grand Seas (in-game: Sunken Crown until the rename build) — TurboWarp project generator.  usage: python3 build.py out.sb3
import sys, json, zipfile
from lib import *
import art_menu as A

st=STAGE
# ---------------- data ----------------
# Options: settings 1-17.  Bars (max 16) are volumes; everything else is a choice (1..max).
OPT_PAGES=[  # (ribbon label, description, subtitle, [(setting index, row label, choices or None)])
 ("VOLUME SETTINGS","Music, effects and voice levels.","Volume Settings",
   [(1,"Music Volume",None),(2,"SFX Volume",None),(3,"Voice Volume",None),(4,"Ambience Volume",None)]),
 ("GAME SETTINGS","Health bars, subtitles and auto save.","Game Settings",
   [(5,"Enemy Health Bars",["On","Off"]),(6,"Subtitles",["On","Off"]),(7,"Auto Save",["On","Off"]),
    (8,"Story Events",["Skip","Don't Skip"]),(9,"Damage Numbers",["On","Off"])]),
 ("CONTROL SETTINGS","Movement keys, prompts and camera.","Control Settings",
   [(10,"Move Keys",["Both","WASD","Arrows"]),(11,"Key Prompts",["On","Off"]),(12,"Camera Shake",["On","Off"]),
    (13,"Auto-Run",["Off","On"])]),
 ("DISPLAY SETTINGS","Graphics quality and effects.","Display Settings",
   [(14,"Quality",["High","Medium","Low"]),(15,"Characters Shown",["Maximum","Many","Normal"]),
    (16,"Particle Effects",["On","Off"]),(17,"Post Effects",["On","Off"])]),
]
SET_DEFAULT=[12,12,12,12, 1,1,1,2,1, 1,1,1,1, 1,1,1,1]
SET_MAX=[0]*17; PAGE_ROWS=[]
for _,_,_,rows in OPT_PAGES:
    for si,_,ch in rows: SET_MAX[si-1]=16 if ch is None else len(ch)
    PAGE_ROWS+= [si for si,_,_ in rows]+[0]*(5-len(rows))
PAGE_COUNT=[len(p[3]) for p in OPT_PAGES]
MENU_ITEMS=[("STORY MODE","The legend of the Sunken Crown. Coming soon!"),("OPEN SEAS","Create your own pirate and sail free."),
            ("LOAD GAME","Paste a save code to continue."),("OPTIONS","Volume, controls and display."),("CREDITS","The crew behind the game.")]
OPT_ITEMS=[(p[0],p[1]) for p in OPT_PAGES]+[("BACK","Return to the main menu.")]

# Layout (stage coords)
RIB_X=-172; RIB_Y0=82; RIB_DY=62          # menu ribbons
LAB_X=-165; BAND_X=105                    # options rows
ROW_Y0=92; ROW_DY=42; BTN_Y0=-122; BTN_DY=38

# ---------------- stage ----------------
for n,v in [("GameState","boot"),("Busy",1),("Mode","none"),("PlayerName","Rookie"),("PX",0),("PY",0),("PDir",90),("Spin",90),
            ("MenuSel",1),("OptSel",1),("OptPage",0),("RowSel",1),("SetSI",1),("SetVal",0),
            ("Key",""),("LastKey",""),("NextRep",0),("Fire",0),("MouseMoved",0),("LastMX",0),("LastMY",0),
            ("kRows",0),("kI",0),("kSI",0)]:
    st.var(n,v)
st.lst("Look",[1,1,2,1,1,1]); st.lst("LookMax",[4,6,5,3,6,3])
st.lst("Settings",list(SET_DEFAULT)); st.lst("SetDefault",SET_DEFAULT); st.lst("SetMax",SET_MAX)
st.lst("PageRows",PAGE_ROWS); st.lst("PageCount",PAGE_COUNT)
st.costume("Menu",svg(640,480,'<rect width="640" height="480" fill="#c8cdae"/>'),320,240)
st.costume("Creator",creator_bd(),320,240)

st.script([flag(), setv("Busy",1), setv("GameState","boot"), setv("PlayerName","Rookie"), setv("Mode","none"),
    clearl("Look")]+[addl("Look",v) for v in (1,1,2,1,1,1)]+
    [clearl("LookMax")]+[addl("LookMax",v) for v in (4,6,5,3,6,3)]+
    [if_(not_(eq(llen("Settings"),len(SET_DEFAULT))),[clearl("Settings")]+[addl("Settings",v) for v in SET_DEFAULT]),
     setv("Spin",90), setv("MenuSel",1), setv("OptSel",1), setv("OptPage",0), setv("RowSel",1), bcast("Open Menu")])

exec(open("game_stage.py").read())  # Open Seas data + stage logic (procedures used below)

def nav(msg,state,bd,pre=[]):
    st.script([recv(msg), setv("Busy",1), bwait("Fade Out")]+pre+[setv("GameState",state), backdrop(bd),
        bwait("Show Screen"), bcast("Update Look"), bwait("Fader Front"), bwait("Fade In"), setv("Busy",0)])
nav("Open Menu","menu","Menu")
nav("Open Options","options","Menu")
nav("Open Creator","creator","Creator")
st.script([recv("Open Game"), setv("Busy",1), bwait("Fade Out"), call("reset world"), setv("GameState","game"), backdrop("Sea"),
    bwait("Show Screen"), bwait("Build Map"), bwait("Build Ambient"), bwait("Build NPCs"), bwait("Build Enemies"), bwait("Build Avatar"), bwait("Build Air"), bwait("Build HUD"),
    bwait("Build Text"), bwait("Fader Front"), bwait("Fade In"), setv("Busy",0)])

st.script([recv("Menu Confirm"), if_(eq(V("Busy"),0),[
    if_(gs("menu"),[
        if_(eq(V("MenuSel"),1),[setv("MenuToast","soon"), bcast("Menu Toast")]),
        if_(eq(V("MenuSel"),2),[setv("Mode","open"), bcast("Open Creator")]),
        if_(eq(V("MenuSel"),4),[setv("OptPage",0), setv("OptSel",1), bcast("Open Options")]),
        if_(eq(V("MenuSel"),3),[setv("Busy",1), ask("Paste your SUNKEN CROWN save code:"), call("load save code",answer()), setv("Busy",0),
            ifelse(eq(V("LoadOK"),1),[setv("Mode","open"), bcast("Open Game"), setv("ToastMsg","loaded"), setv("ToastT",add(timer(),0.6))],
                   [setv("MenuToast","bad"), bcast("Menu Toast")])]),
        if_(eq(V("MenuSel"),5),[setv("MenuToast","credits"), bcast("Menu Toast")])]),
    if_(and_(gs("options"),eq(V("OptPage"),0)),[
        ifelse(lt(V("OptSel"),5),[setv("OptPage",V("OptSel")), setv("RowSel",1), bcast("Open Options")],
               [setv("MenuSel",4), bcast("Open Menu")])])])])
# Options actions (shared by keyboard + mouse)
pagerow=lambda i: item("PageRows",add(mul(sub(V("OptPage"),1),5),i))
st.script([recv("Options Set"),
    ifelse(eq(item("SetMax",V("SetSI")),16),[if_(lt(V("SetVal"),0),[setv("SetVal",0)])],[if_(lt(V("SetVal"),1),[setv("SetVal",1)])]),
    if_(gt(V("SetVal"),item("SetMax",V("SetSI"))),[setv("SetVal",item("SetMax",V("SetSI")))]),
    replace("Settings",V("SetSI"),V("SetVal"))])
st.script([recv("Options Reset"), setv("kI",1), repeat(5,[setv("kSI",pagerow(V("kI"))),
    if_(gt(V("kSI"),0),[replace("Settings",V("kSI"),item("SetDefault",V("kSI")))]), chv("kI",1)])])
st.script([recv("Options Back"), setv("OptSel",V("OptPage")), setv("OptPage",0), bcast("Open Options")])

# Unified key reader: Key = up/down/left/right/enter/back/interact/stats; Fire=1 on press, arrows auto-repeat after 0.4s held.
def k(name): return eq(V("Key"),name)
def wrap_up(var,n): return setv(var,add(mod(sub(V(var),2),n),1))
def wrap_down(var,n): return setv(var,add(mod(V(var),n),1))
read_keys=[
    ifelse(or_(key("up arrow"),key("w")),[setv("Key","up")],[
    ifelse(or_(key("down arrow"),key("s")),[setv("Key","down")],[
    ifelse(or_(key("left arrow"),key("a")),[setv("Key","left")],[
    ifelse(or_(key("right arrow"),key("d")),[setv("Key","right")],[
    ifelse(or_(key("enter"),key("space")),[setv("Key","enter")],[
    ifelse(key("m"),[setv("Key","back")],[
    ifelse(key("e"),[setv("Key","interact")],[
    ifelse(key("p"),[setv("Key","stats")],[ifelse(key("l"),[setv("Key","journal")],[setv("Key","")])])])])])])])])]),
    # Time-based (not loop-count) so it behaves the same at any frame rate.
    setv("Fire",0),
    ifelse(not_(eq(V("Key"),V("LastKey"))),[
        if_(not_(eq(V("Key"),"")),[setv("Fire",1), setv("NextRep",add(timer(),0.4))])],[
        if_(and_(or_(or_(k("up"),k("down")),or_(k("left"),k("right"))),gt(timer(),V("NextRep"))),
            [setv("Fire",1), setv("NextRep",add(timer(),0.07))])]),
    setv("LastKey",V("Key")),
    ifelse(and_(eq(V("LastMX"),mousex()),eq(V("LastMY"),mousey())),[setv("MouseMoved",0)],[setv("MouseMoved",1)]),
    setv("LastMX",mousex()), setv("LastMY",mousey()),
]
options_page_keys=[
    setv("kRows",item("PageCount",V("OptPage"))),
    if_(k("up"),[wrap_up("RowSel",add(V("kRows"),2))]),
    if_(k("down"),[wrap_down("RowSel",add(V("kRows"),2))]),
    if_(and_(or_(k("left"),k("right")),not_(gt(V("RowSel"),V("kRows")))),[
        setv("SetSI",pagerow(V("RowSel"))),
        ifelse(k("left"),[setv("SetVal",sub(item("Settings",V("SetSI")),1))],[setv("SetVal",add(item("Settings",V("SetSI")),1))]),
        bcast("Options Set")]),
    if_(k("enter"),[if_(eq(V("RowSel"),add(V("kRows"),1)),[bcast("Options Reset")]),
                    if_(eq(V("RowSel"),add(V("kRows"),2)),[bcast("Options Back")])]),
    if_(k("back"),[bcast("Options Back")]),
]
st.script([flag(), forever(read_keys+[
    if_(gs("creator"),[chv("Spin",1.5)]),
    if_(gs("game"),[call("game tick")]),
    if_(eq(V("Busy"),0),[
        if_(eq(V("Fire"),1),[
            if_(and_(gs("creator"),k("back")),[bcast("Open Menu")]),
            if_(gs("menu"),[if_(k("up"),[wrap_up("MenuSel",5)]), if_(k("down"),[wrap_down("MenuSel",5)]),
                            if_(k("enter"),[bcast("Menu Confirm")])]),
            if_(gs("options"),[ifelse(eq(V("OptPage"),0),[
                    if_(k("up"),[wrap_up("OptSel",5)]), if_(k("down"),[wrap_down("OptSel",5)]),
                    if_(k("enter"),[bcast("Menu Confirm")]), if_(k("back"),[setv("MenuSel",4),bcast("Open Menu")])],
                options_page_keys)])])])])])
cfg={"framerate":30,"runtimeOptions":{"maxClones":400,"miscLimits":True,"fencing":False},"interpolation":True,"turbo":False,"hq":False,"width":SCR_W,"height":SCR_H}
st.comments["twconfig"]={"blockId":None,"x":0,"y":0,"width":350,"height":170,"minimized":False,
    "text":"Configuration for https://turbowarp.org/\nYou can move, resize, and minimize this comment, but don't edit it by hand. This comment can be deleted to remove the stored settings.\n"+json.dumps(cfg,separators=(',',':'))+" // _twconfig_"}

sprites=[]
def sprite(name,visible=False):
    t=Target(name); t.x=0; t.y0=0; t.visible=visible; t.size=100; sprites.append(t); return t

# ---------------- MainMenu: one sprite, clones for every piece (main menu + options) ----------------
mm=sprite("MainMenu")
for n,v in (("IsClone",0),("Part",""),("Idx",1),("Pre",""),("Sel",1),("Rows",0),("SI",0),("TY",0),("S",0),("LX",0)): mm.var(n,v)
mm.costume("bg",A.map_bg(),320,240)
mm.costume("cloud",A.bigcloud(),150,75)
mm.costume("banner",A.banner(),320,240)
mm.costume("logo",A.logo(),170,70)
mm.costume("ologo0",A.options_logo(""),170,70)
for p,(_,_,subt,_) in enumerate(OPT_PAGES): mm.costume("ologo%d"%(p+1),A.options_logo(subt),170,70)
for pre,items,fs in (("rib",MENU_ITEMS,22),("orib",OPT_ITEMS,19)):
    for i,(l,_) in enumerate(items):
        mm.costume("%s%d_off"%(pre,i+1),A.ribbon(l,False,size=fs),150,24)
        mm.costume("%s%d_on"%(pre,i+1),A.ribbon(l,True,size=fs),150,24)
for pre,items in (("desc",MENU_ITEMS),("odesc",OPT_ITEMS)):
    for i,(_,d) in enumerate(items): mm.costume("%s%d"%(pre,i+1),A.desc(d),130,12)
mm.costume("marker",A.marker(),20,20)
mm.costume("scroll",A.scroll([("↕","Select"),("↵","Confirm")]),152,22)
mm.costume("scroll_opt",A.scroll([("↕","Select"),("↵","Confirm"),("M","Back")]),152,22)
mm.costume("scroll_page",A.scroll([("↕","Select"),("↔","Change"),("M","Back")]),152,22)
mm.costume("toast_soon",A.toast("STORY MODE: COMING SOON!",320),160,25)
mm.costume("toast_bad",A.toast("INVALID SAVE CODE",260),130,25)
mm.costume("toast_credits",A.credits(),170,90)
mm.costume("panel",A.panel(),303,158)
for _,_,_,rows in OPT_PAGES:
    for si,lab,ch in rows:
        for s in (0,1):
            mm.costume("olab_%d_%d"%(si,s),A.row_label(lab,s==1),105,17)
            if ch:
                for v in range(1,len(ch)+1): mm.costume("ch_%d_%d_%d"%(si,v,s),A.choice_band(ch,v,s==1),170,16)
for s in (0,1):
    for v in range(0,A.BAR_SEGS+1): mm.costume("bar_%d_%d"%(v,s),A.bar_band(v,s==1),170,16)
    mm.costume("odef_%d"%s,A.row_label("Return to Default",s==1,230),115,17)
    mm.costume("ofin_%d"%s,A.row_label("Finish Setup",s==1,230),115,17)

def mk(part,extra=[]): return [setv("Part",part)]+extra+[clone()]
def isP(p): return eq(V("Part"),p)
in_sub=lambda: and_(gs("options"),gt(V("OptPage"),0))
# Row y: rows stack from ROW_Y0; "Return to Default" and "Finish Setup" sit below.
def calc_row_y(idx):
    return ifelse(gt(idx,V("Rows")),[setv("TY",sub(BTN_Y0,mul(BTN_DY,sub(sub(idx,V("Rows")),1))))],
                                   [setv("TY",sub(ROW_Y0,mul(ROW_DY,sub(idx,1))))])
sync_sel=ifelse(gs("menu"),[setv("Sel",V("MenuSel"))],[setv("Sel",V("OptSel"))])
ribY=lambda i: sub(RIB_Y0,mul(RIB_DY,sub(i,1)))

mm.script([flag(), setv("IsClone",0), hide()])
mm.script([recv("Show Screen"), if_(eq(V("IsClone"),1),[delclone()]), hide(),
    if_(or_(gs("menu"),gs("options")),
        mk("bg")+[setv("Idx",1)]+mk("cloud")+[setv("Idx",2)]+mk("cloud")+mk("banner")+mk("logo")+[
        ifelse(in_sub(),
            mk("panel")+[setv("Rows",item("PageCount",V("OptPage"))), setv("Idx",1),
                repeat(add(V("Rows"),2),mk("olab")+[if_(not_(gt(V("Idx"),V("Rows"))),mk("oband")), chv("Idx",1)])],
            [ifelse(gs("menu"),[setv("Pre","rib")],[setv("Pre","orib")]), setv("Idx",1), repeat(5,mk("rib")+[chv("Idx",1)]),
             ifelse(gs("menu"),[setv("Pre","desc")],[setv("Pre","odesc")])]+mk("desc"))]+
        mk("marker")+mk("scroll")+mk("toast"))])

mm.script([clone_start(), setv("IsClone",1), front(), setsize(100), point(90),
    if_(or_(isP("bg"),isP("banner")),[costume(V("Part")), gotoxy(0,0), show()]),
    if_(isP("cloud"),[costume("cloud"), gotoxy(sub(460,mul(V("Idx"),340)),sub(-110,mul(V("Idx"),60))), seteff("GHOST",15), show(),
        forever([changex(-0.25), if_(lt(xpos(),-470),[setx(470)])])]),
    if_(isP("logo"),[ifelse(gs("menu"),[costume("logo")],[costume(join("ologo",V("OptPage")))]), gotoxy(-150,176), show()]),
    if_(isP("panel"),[costume("panel"), gotoxy(5,-31), show()]),
    if_(isP("rib"),[gotoxy(RIB_X,ribY(V("Idx"))), show(),
        forever([sync_sel,
            ifelse(eq(V("Idx"),V("Sel")),[costume(join(join(V("Pre"),V("Idx")),"_on"))],[costume(join(join(V("Pre"),V("Idx")),"_off"))]),
            chsize(div(sub(100,size()),3)),
            if_(and_(and_(eq(V("MouseMoved"),1),eq(V("Busy"),0)),touchmouse()),
                [ifelse(gs("menu"),[setv("MenuSel",V("Idx"))],[setv("OptSel",V("Idx"))])])])]),
    if_(isP("desc"),[show(), forever([sync_sel, costume(join(V("Pre"),V("Sel"))), gotoxy(-178,sub(ribY(V("Sel")),31))])]),
    if_(or_(isP("olab"),isP("oband")),[setv("Rows",item("PageCount",V("OptPage"))), setv("SI",pagerow(V("Idx"))), calc_row_y(V("Idx")),
        ifelse(isP("olab"),[gotoxy(LAB_X,V("TY"))],[gotoxy(BAND_X,V("TY"))]), show(),
        forever([
            ifelse(eq(V("RowSel"),V("Idx")),[setv("S",1)],[setv("S",0)]),
            if_(isP("olab"),[
                if_(not_(gt(V("Idx"),V("Rows"))),[costume(join(join("olab_",V("SI")),join("_",V("S"))))]),
                if_(eq(V("Idx"),add(V("Rows"),1)),[costume(join("odef_",V("S")))]),
                if_(eq(V("Idx"),add(V("Rows"),2)),[costume(join("ofin_",V("S")))])]),
            if_(isP("oband"),[ifelse(eq(item("SetMax",V("SI")),16),
                [costume(join(join("bar_",item("Settings",V("SI"))),join("_",V("S"))))],
                [costume(join(join(join("ch_",V("SI")),join("_",item("Settings",V("SI")))),join("_",V("S"))))])]),
            if_(and_(and_(eq(V("MouseMoved"),1),eq(V("Busy"),0)),touchmouse()),[setv("RowSel",V("Idx"))])])]),
    if_(isP("marker"),[costume("marker"), show(), setv("Rows",item("PageCount",V("OptPage"))),
        forever([ifelse(in_sub(),[calc_row_y(V("RowSel")), gotoxy(-272,V("TY"))],[sync_sel, gotoxy(-300,ribY(V("Sel")))])])]),
    if_(isP("scroll"),[ifelse(gs("menu"),[costume("scroll")],[ifelse(in_sub(),[costume("scroll_page")],[costume("scroll_opt")])]),
        gotoxy(170,-212), show()]),
    if_(isP("toast"),[gotoxy(150,-110), hide()]),
])
mm.script([recv("Menu Toast"), if_(isP("toast"),[costume(join("toast_",V("MenuToast"))), front(), show(),
    ifelse(eq(V("MenuToast"),"credits"),[wait(4)],[wait(1.4)]), hide()])])
mm.script([recv("Menu Confirm"), if_(and_(isP("rib"),eq(V("Idx"),V("Sel"))),[setsize(108)])])
mm.script([clicked(), if_(eq(V("Busy"),0),[
    if_(isP("rib"),[ifelse(gs("menu"),[setv("MenuSel",V("Idx"))],[setv("OptSel",V("Idx"))]), bcast("Menu Confirm")]),
    if_(isP("olab"),[setv("RowSel",V("Idx")),
        if_(eq(V("Idx"),add(V("Rows"),1)),[bcast("Options Reset")]),
        if_(eq(V("Idx"),add(V("Rows"),2)),[bcast("Options Back")])]),
    if_(isP("oband"),[setv("RowSel",V("Idx")), setv("SetSI",V("SI")), setv("LX",sub(mousex(),BAND_X-170)),
        ifelse(eq(item("SetMax",V("SI")),16),[
            ifelse(lt(V("LX"),30),[setv("SetVal",sub(item("Settings",V("SI")),1))],[
            ifelse(gt(V("LX"),306),[setv("SetVal",add(item("Settings",V("SI")),1))],[
                setv("SetVal",rround(add(div(sub(V("LX"),38),16.5),0.5)))])])],
            [setv("SetVal",add(mathop("floor",div(sub(V("LX"),20),div(300,item("SetMax",V("SI"))))),1))]),
        bcast("Options Set")])])])

# ---------------- Creator UI ----------------
nt=sprite("NameTag")
nt.costume("tag",svg(4,4,'<circle cx="2" cy="2" r="2" fill="#fff" opacity="0.01"/>'),2,2)
nt.script([recv("Show Screen"), ifelse(gs("creator"),[gotoxy(-250,150), show(), say(join("Name: ",V("PlayerName")))],[say(""),hide()])])
nt.script([recv("Update Look"), if_(gs("creator"),[say(join("Name: ",V("PlayerName")))])])
nt.script([flag(), say(""), hide()])

va=sprite("OptionValue")
va.var("Row",1); va.var("IsClone",0)
vals={1:[(n,None) for n in HAIRSTYLES],2:[(n,c) for n,c in HAIR],3:[("Tone %d"%(i+1),c) for i,c in enumerate(SKIN)],
      4:[(n,None) for n in OUTFITS],5:[(n,c) for n,c in OUTC],6:[(n,None) for n in STYLES]}
for r in range(1,7):
    for i,(n,c) in enumerate(vals[r]): va.costume("r%d_%d"%(r,i+1),value_svg(n,c),55,14)
vexpr=lambda: join(join("r",V("Row")),join("_",item("Look",V("Row"))))
va.script([flag(), setv("IsClone",0), hide()])
va.script([recv("Show Screen"), if_(eq(V("IsClone"),1),[delclone()]), hide(),
    if_(gs("creator"),[setv("Row",1), repeat(6,[gotoxy(225,sub(SEL[0],mul(55,sub(V("Row"),1)))), clone(), chv("Row",1)])])])
va.script([clone_start(), setv("IsClone",1), costume(vexpr()), show()])
va.script([recv("Update Look"), if_(eq(V("IsClone"),1),[costume(vexpr())])])

ar=sprite("OptionArrow")
ar.var("Row",1); ar.var("IsClone",0); ar.var("D",1)
ar.costume("left",arrow_svg(True),15,15); ar.costume("right",arrow_svg(False),15,15)
ar.script([flag(), setv("IsClone",0), hide()])
ar.script([recv("Show Screen"), if_(eq(V("IsClone"),1),[delclone()]), hide(),
    if_(gs("creator"),[setv("Row",1), repeat(6,[
        costume("left"), gotoxy(150,sub(SEL[0],mul(55,sub(V("Row"),1)))), clone(),
        costume("right"), gotoxy(300,sub(SEL[0],mul(55,sub(V("Row"),1)))), clone(), chv("Row",1)])])])
ar.script([clone_start(), setv("IsClone",1), show(), setsize(100), forever([
    ifelse(touchmouse(),[chsize(div(sub(120,size()),3))],[chsize(div(sub(100,size()),3))])])])
ar.script([clicked(), if_(and_(eq(V("IsClone"),1),eq(V("Busy"),0)),[
    ifelse(eq(cname(),"right"),[setv("D",1)],[setv("D",-1)]),
    replace("Look",V("Row"),add(mod(add(sub(item("Look",V("Row")),1),V("D")),item("LookMax",V("Row"))),1)),
    setsize(80), bcast("Update Look")])])

bt=sprite("Button")
bt.var("IsClone",0); bt.var("I",1)
bt.costume("name",plate(160,42,"#8fb8ff","EDIT NAME",18,"#0b2148"),80,21)
bt.costume("random",plate(160,42,"#c79bff","RANDOMIZE",18,"#2a0d4a"),80,21)
bt.costume("back",plate(130,46,"#b9c0cc","BACK",20,"#1f242c"),65,23)
bt.costume("sail",plate(170,50,"#7be08a","SET SAIL!",24,"#0d3a17"),85,25)
bt.script([flag(), setv("IsClone",0), hide()])
bt.script([recv("Show Screen"), if_(eq(V("IsClone"),1),[delclone()]), hide(),
    if_(gs("creator"),[costume("name"),gotoxy(-165,-118),clone(), costume("random"),gotoxy(-165,-170),clone(),
                      costume("back"),gotoxy(62,-198),clone(), costume("sail"),gotoxy(222,-198),clone()])])
bt.script([clone_start(), setv("IsClone",1), setsize(100), show(), forever([
    ifelse(touchmouse(),[chsize(div(sub(108,size()),3))],[chsize(div(sub(100,size()),3))])])])
bt.script([clicked(), if_(and_(eq(V("IsClone"),1),eq(V("Busy"),0)),[
    setsize(90),
    if_(eq(cname(),"back"),[bcast("Open Menu")]),
    if_(eq(cname(),"sail"),[bcast("New Game")]),
    if_(eq(cname(),"random"),[setv("I",1), repeat(6,[replace("Look",V("I"),rnd(1,item("LookMax",V("I")))), chv("I",1)]), bcast("Update Look")]),
    if_(eq(cname(),"name"),[ask("What's your pirate name? (16 letters max)"),
        if_(not_(eq(answer(),"")),[setv("PlayerName",""), setv("I",1),   # max 16 letters, no "|" (save-code separator)
            repeat(lenstr(answer()),[if_(and_(lt(lenstr(V("PlayerName")),16),not_(eq(letter(V("I"),answer()),"|"))),
                [setv("PlayerName",join(V("PlayerName"),letter(V("I"),answer())))]), chv("I",1)])]),
        bcast("Update Look")])])])

exec(open("game_sprites.py").read())
exec(open("game_panel.py").read())

# ---------------- Fader (always top) ----------------
fd=sprite("Fader",visible=True)
fd.costume("black",svg(720,560,'<rect width="720" height="560" fill="#000"/>'),360,280)
fd.script([flag(), gotoxy(0,0), seteff("GHOST",0), show(), front()])
fd.script([recv("Fade Out"), show(), front(), repeat(8,[cheff("GHOST",-12.5)])])
fd.script([recv("Fader Front"), front()])
fd.script([recv("Fade In"), repeat(8,[cheff("GHOST",12.5)]), hide()])

# ---------------- serialize ----------------
flush_procs()
assets={}
def target_json(t,layer):
    cs=[]
    for c in t.costumes:
        assets[c["md5"]+".svg"]=c["data"]
        cs.append({"name":c["name"],"bitmapResolution":1,"dataFormat":"svg","assetId":c["md5"],
                   "md5ext":c["md5"]+".svg","rotationCenterX":c["cx"],"rotationCenterY":c["cy"]})
    j={"isStage":t.stage,"name":t.name,"variables":{vid:[n,val] for n,(vid,val) in t.vars.items()},
       "lists":{lid:[n,vals] for n,(lid,vals) in t.lists.items()},"broadcasts":{},"blocks":t.blocks,
       "comments":t.comments,"currentCostume":0,"costumes":cs,"sounds":[],"volume":100,"layerOrder":layer}
    if t.stage: j.update({"tempo":60,"videoTransparency":50,"videoState":"off","textToSpeechLanguage":None})
    else: j.update({"visible":t.visible,"x":t.x,"y":t.y0,"size":t.size,"direction":90,"draggable":False,"rotationStyle":"all around"})
    return j
targets=[target_json(st,0)]+[target_json(t,i+1) for i,t in enumerate(sprites)]
targets[0]["broadcasts"]={"b_"+m.replace(' ','_'):m for m in sorted(BROADCASTS)}
save_list_id=st.lists["SaveCode"][0]
monitors=[{"id":save_list_id,"mode":"list","opcode":"data_listcontents","params":{"LIST":"SaveCode"},"spriteName":None,"value":[],
           "width":520,"height":64,"x":60,"y":214,"visible":False}]
proj={"targets":targets,"monitors":monitors,"extensions":[],"meta":{"semver":"3.0.0","vm":"0.2.0","agent":"Claude"}}
with zipfile.ZipFile(sys.argv[1],"w",zipfile.ZIP_DEFLATED) as z:
    z.writestr("project.json",json.dumps(proj))
    for k_,v in assets.items(): z.writestr(k_,v)
print("ok", len(assets),"assets", sum(len(t.blocks) for t in [st]+sprites),"blocks")
