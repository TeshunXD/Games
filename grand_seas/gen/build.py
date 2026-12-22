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

# Layout (stage coords, x -SCR_HW..SCR_HW, y -SCR_HH..SCR_HH). Menu art is drawn at 640x480-era sizes and scaled by K_*.
MARGIN=40; BAR_Y=-SCR_HH+34                # side margin; baseline row for the description caption + controls scroll
K_LOGO=1.2; LOGO_X=-SCR_HW+MARGIN+190; LOGO_Y=SCR_HH-18-70*K_LOGO
K_RIB=1.15; RIB_W=300*K_RIB                # menu ribbons
RIB_X=-SCR_HW+MARGIN+RIB_W/2; RIB_Y0=56; RIB_DY=58
K_ROW=1.1; LAB_W=210*K_ROW; BAND_W=340*K_ROW; ROW_GAP=18   # options rows: label plate | value band
PANEL_W=700; PANEL_H=302; PANEL_X=SCR_HW-MARGIN-PANEL_W/2; PANEL_Y=-57   # parchment sheet, right of the logo's crossed swords
ROW_X0=PANEL_X-(LAB_W+ROW_GAP+BAND_W)/2; LAB_X=ROW_X0+LAB_W/2; BAND_X=ROW_X0+LAB_W+ROW_GAP+BAND_W/2
ROW_Y0=PANEL_Y+PANEL_H/2-34; ROW_DY=38; BTN_Y0=ROW_Y0-198; BTN_DY=38
K_SC=1.1                                   # controls scroll (bottom right)
TOAST_X=(RIB_X+RIB_W/2+SCR_HW)/2; TOAST_Y=-20    # toasts/credits centre on the open chart, right of the ribbons

# Character creator: preview circle on the left (the Avatar draws the spinning preview at CRE_PX,CRE_PY), choices
# column on the right (rows at CRE_ROWS), one row of buttons along the bottom.
CRE_PX=-165; CRE_PY=35; CRE_PR=132          # preview centre + ring radius
CRE_CW=290; CRE_CX=SCR_HW-MARGIN-CRE_CW/2   # choices column width + centre x
CRE_VK=1.2; CRE_AX=96                       # value box scale; arrows sit CRE_AX either side of the value
CRE_ROW0=145; CRE_RDY=58                     # value-box centre y of the first choice row, row pitch
CRE_ROWS=[CRE_ROW0-CRE_RDY*r for r in range(6)]
CRE_BY=-SCR_HH+52                           # bottom button row

# ---------------- stage ----------------
for n,v in [("GameState","boot"),("Busy",1),("Mode","none"),("PlayerName","Rookie"),("PX",0),("PY",0),("PDir",90),("Spin",90),
            ("MenuSel",1),("OptSel",1),("OptPage",0),("RowSel",1),("SetSI",1),("SetVal",0),
            ("Key",""),("LastKey",""),("NextRep",0),("Fire",0),("MouseMoved",0),("LastMX",0),("LastMY",0),
            ("kRows",0),("kI",0),("kSI",0)]:
    st.var(n,v)
st.lst("Look",[1,1,2,1,1,1]); st.lst("LookMax",[4,6,5,3,6,3])
st.lst("Settings",list(SET_DEFAULT)); st.lst("SetDefault",SET_DEFAULT); st.lst("SetMax",SET_MAX)
st.lst("PageRows",PAGE_ROWS); st.lst("PageCount",PAGE_COUNT)
st.costume("Menu",svg(SCR_W,SCR_H,'<rect width="%d" height="%d" fill="#c8cdae"/>'%(SCR_W,SCR_H)),SCR_HW,SCR_HH)
st.costume("Creator",creator_bd(prev=(CRE_PX,CRE_PY,CRE_PR),col=(CRE_CX,CRE_CW),rows=CRE_ROWS,vh=28*CRE_VK),SCR_HW,SCR_HH)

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
    bwait("Show Screen"), bwait("Build Map"), bwait("Build Ambient"), bwait("Build NPCs"), bwait("Build Enemies"), bwait("Build Avatar"), bwait("Build Roof"), bwait("Build Air"), bwait("Build HUD"),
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
mm.costume("bg",A.map_bg(),SCR_HW,SCR_HH)
mm.costume("cloud",A.bigcloud(1.2),150*1.2,75*1.2)
mm.costume("banner",A.banner(SCR_HW+LOGO_X+120,SCR_HH-LOGO_Y+6),SCR_HW,SCR_HH)
mm.costume("logo",A.logo(K_LOGO),170*K_LOGO,70*K_LOGO)
mm.costume("ologo0",A.options_logo("",K_LOGO),170*K_LOGO,70*K_LOGO)
for p,(_,_,subt,_) in enumerate(OPT_PAGES): mm.costume("ologo%d"%(p+1),A.options_logo(subt,K_LOGO),170*K_LOGO,70*K_LOGO)
for pre,items,fs in (("rib",MENU_ITEMS,22),("orib",OPT_ITEMS,19)):
    for i,(l,_) in enumerate(items):
        mm.costume("%s%d_off"%(pre,i+1),A.ribbon(l,False,size=fs,k=K_RIB),150*K_RIB,24*K_RIB)
        mm.costume("%s%d_on"%(pre,i+1),A.ribbon(l,True,size=fs,k=K_RIB),150*K_RIB,24*K_RIB)
for pre,items in (("desc",MENU_ITEMS),("odesc",OPT_ITEMS)):
    for i,(_,d) in enumerate(items): mm.costume("%s%d"%(pre,i+1),A.desc(d),0,A.DESC_H/2)
mm.costume("marker",A.marker(1.1),22,22)
mm.costume("scroll",A.scroll([("↕","Select"),("↵","Confirm")],K_SC),152*K_SC,22*K_SC)
mm.costume("scroll_opt",A.scroll([("↕","Select"),("↵","Confirm"),("M","Back")],K_SC),152*K_SC,22*K_SC)
mm.costume("scroll_page",A.scroll([("↕","Select"),("↔","Change"),("M","Back")],K_SC),152*K_SC,22*K_SC)
mm.costume("toast_soon",A.toast("STORY MODE: COMING SOON!",320,1.15),160*1.15,25*1.15)
mm.costume("toast_bad",A.toast("INVALID SAVE CODE",260,1.15),130*1.15,25*1.15)
mm.costume("toast_credits",A.credits(1.2),170*1.2,90*1.2)
mm.costume("panel",A.panel(PANEL_W,PANEL_H),PANEL_W/2+3,PANEL_H/2+3)
for _,_,_,rows in OPT_PAGES:
    for si,lab,ch in rows:
        for s in (0,1):
            mm.costume("olab_%d_%d"%(si,s),A.row_label(lab,s==1,k=K_ROW),LAB_W/2,17*K_ROW)
            if ch:
                for v in range(1,len(ch)+1): mm.costume("ch_%d_%d_%d"%(si,v,s),A.choice_band(ch,v,s==1,K_ROW),BAND_W/2,16*K_ROW)
for s in (0,1):
    for v in range(0,A.BAR_SEGS+1): mm.costume("bar_%d_%d"%(v,s),A.bar_band(v,s==1,K_ROW),BAND_W/2,16*K_ROW)
    mm.costume("odef_%d"%s,A.row_label("Return to Default",s==1,230,K_ROW),LAB_W/2,17*K_ROW)   # left edge lines up with the row labels
    mm.costume("ofin_%d"%s,A.row_label("Finish Setup",s==1,230,K_ROW),LAB_W/2,17*K_ROW)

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
    if_(isP("cloud"),[costume("cloud"), gotoxy(sub(SCR_HW-20,mul(V("Idx"),SCR_W*0.36)),sub(-SCR_HH+130,mul(V("Idx"),60))), seteff("GHOST",15), show(),
        forever([changex(-0.25), if_(lt(xpos(),-SCR_HW-190),[setx(SCR_HW+190)])])]),
    if_(isP("logo"),[ifelse(gs("menu"),[costume("logo")],[costume(join("ologo",V("OptPage")))]), gotoxy(LOGO_X,LOGO_Y), show()]),
    if_(isP("panel"),[costume("panel"), gotoxy(PANEL_X+2,PANEL_Y-2), show()]),
    if_(isP("rib"),[gotoxy(RIB_X,ribY(V("Idx"))), show(),
        forever([sync_sel,
            ifelse(eq(V("Idx"),V("Sel")),[costume(join(join(V("Pre"),V("Idx")),"_on"))],[costume(join(join(V("Pre"),V("Idx")),"_off"))]),
            chsize(div(sub(100,size()),3)),
            if_(and_(and_(eq(V("MouseMoved"),1),eq(V("Busy"),0)),touchmouse()),
                [ifelse(gs("menu"),[setv("MenuSel",V("Idx"))],[setv("OptSel",V("Idx"))])])])]),
    if_(isP("desc"),[gotoxy(-SCR_HW+MARGIN,BAR_Y), show(), forever([sync_sel, costume(join(V("Pre"),V("Sel")))])]),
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
        forever([ifelse(in_sub(),[calc_row_y(V("RowSel")), gotoxy(ROW_X0-6,V("TY"))],[sync_sel, gotoxy(RIB_X-RIB_W/2+20,ribY(V("Sel")))])])]),
    if_(isP("scroll"),[ifelse(gs("menu"),[costume("scroll")],[ifelse(in_sub(),[costume("scroll_page")],[costume("scroll_opt")])]),
        gotoxy(SCR_HW-MARGIN-148*K_SC,BAR_Y), show()]),
    if_(isP("toast"),[gotoxy(TOAST_X,TOAST_Y), hide()]),
])
mm.script([recv("Menu Toast"), if_(and_(isP("toast"),eq(V("IsClone"),1)),[costume(join("toast_",V("MenuToast"))), front(), show(),
    ifelse(eq(V("MenuToast"),"credits"),[wait(4)],[wait(1.4)]), hide()])])
mm.script([recv("Menu Confirm"), if_(and_(isP("rib"),eq(V("Idx"),V("Sel"))),[setsize(108)])])
mm.script([clicked(), if_(eq(V("Busy"),0),[
    if_(isP("rib"),[ifelse(gs("menu"),[setv("MenuSel",V("Idx"))],[setv("OptSel",V("Idx"))]), bcast("Menu Confirm")]),
    if_(isP("olab"),[setv("RowSel",V("Idx")),
        if_(eq(V("Idx"),add(V("Rows"),1)),[bcast("Options Reset")]),
        if_(eq(V("Idx"),add(V("Rows"),2)),[bcast("Options Back")])]),
    if_(isP("oband"),[setv("RowSel",V("Idx")), setv("SetSI",V("SI")), setv("LX",div(sub(mousex(),BAND_X-BAND_W/2),K_ROW)),   # band-local x in unscaled art units (0..340)
        ifelse(eq(item("SetMax",V("SI")),16),[
            ifelse(lt(V("LX"),30),[setv("SetVal",sub(item("Settings",V("SI")),1))],[
            ifelse(gt(V("LX"),306),[setv("SetVal",add(item("Settings",V("SI")),1))],[
                setv("SetVal",rround(add(div(sub(V("LX"),38),16.5),0.5)))])])],
            [setv("SetVal",add(mathop("floor",div(sub(V("LX"),20),div(300,item("SetMax",V("SI"))))),1))]),
        bcast("Options Set")])])])

# ---------------- Creator UI ----------------
nt=sprite("NameTag")
nt.costume("tag",svg(4,4,'<circle cx="2" cy="2" r="2" fill="#fff" opacity="0.01"/>'),2,2)
nt.script([recv("Show Screen"), ifelse(gs("creator"),[gotoxy(CRE_PX-CRE_PR+10,CRE_PY+CRE_PR-14), show(), say(join("Name: ",V("PlayerName")))],[say(""),hide()])])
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
    if_(gs("creator"),[setv("Row",1), repeat(6,[gotoxy(CRE_CX,sub(CRE_ROW0,mul(CRE_RDY,sub(V("Row"),1)))), clone(), chv("Row",1)])])])
va.script([clone_start(), setv("IsClone",1), costume(vexpr()), setsize(CRE_VK*100), show()])
va.script([recv("Update Look"), if_(eq(V("IsClone"),1),[costume(vexpr())])])

ar=sprite("OptionArrow")
ar.var("Row",1); ar.var("IsClone",0); ar.var("D",1)
ar.costume("left",arrow_svg(True),15,15); ar.costume("right",arrow_svg(False),15,15)
ar.script([flag(), setv("IsClone",0), hide()])
ar.script([recv("Show Screen"), if_(eq(V("IsClone"),1),[delclone()]), hide(),
    if_(gs("creator"),[setv("Row",1), repeat(6,[
        costume("left"), gotoxy(CRE_CX-CRE_AX,sub(CRE_ROW0,mul(CRE_RDY,sub(V("Row"),1)))), clone(),
        costume("right"), gotoxy(CRE_CX+CRE_AX,sub(CRE_ROW0,mul(CRE_RDY,sub(V("Row"),1)))), clone(), chv("Row",1)])])])
ar.script([clone_start(), setv("IsClone",1), show(), setsize(100), forever([
    ifelse(touchmouse(),[chsize(div(sub(120,size()),3))],[chsize(div(sub(100,size()),3))])])])
ar.script([clicked(), if_(and_(eq(V("IsClone"),1),eq(V("Busy"),0)),[
    ifelse(eq(cname(),"right"),[setv("D",1)],[setv("D",-1)]),
    replace("Look",V("Row"),add(mod(add(sub(item("Look",V("Row")),1),V("D")),item("LookMax",V("Row"))),1)),
    setsize(80), bcast("Update Look")])])

bt=sprite("Button")
bt.var("IsClone",0); bt.var("I",1)
BTN_H=52   # creator buttons: one row along the bottom, EDIT NAME + RANDOMIZE under the preview, BACK + SET SAIL under the choices
BTNS=[("name",176,"#8fb8ff","EDIT NAME",21,"#0b2148",CRE_PX-96),("random",176,"#c79bff","RANDOMIZE",21,"#2a0d4a",CRE_PX+96),
      ("back",112,"#b9c0cc","BACK",21,"#1f242c",CRE_CX-CRE_CW/2+56),("sail",166,"#7be08a","SET SAIL!",24,"#0d3a17",CRE_CX+CRE_CW/2-83)]
for n,w,f,l,fs,tf,_ in BTNS: bt.costume(n,plate(w,BTN_H,f,l,fs,tf),w/2,BTN_H/2)
bt.script([flag(), setv("IsClone",0), hide()])
bt.script([recv("Show Screen"), if_(eq(V("IsClone"),1),[delclone()]), hide(),
    if_(gs("creator"),sum([[costume(n),gotoxy(x,CRE_BY),clone()] for n,_,_,_,_,_,x in BTNS],[]))])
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
fd.costume("black",svg(SCR_W+80,SCR_H+80,'<rect width="%d" height="%d" fill="#000"/>'%(SCR_W+80,SCR_H+80)),SCR_HW+40,SCR_HH+40)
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
           "width":SAVE_MON[2],"height":SAVE_MON[3],"x":SAVE_MON[0],"y":SAVE_MON[1],"visible":False}]
proj={"targets":targets,"monitors":monitors,"extensions":[],"meta":{"semver":"3.0.0","vm":"0.2.0","agent":"Claude"}}
with zipfile.ZipFile(sys.argv[1],"w",zipfile.ZIP_DEFLATED) as z:
    z.writestr("project.json",json.dumps(proj))
    for k_,v in assets.items(): z.writestr(k_,v)
print("ok", len(assets),"assets", sum(len(t.blocks) for t in [st]+sprites),"blocks")
