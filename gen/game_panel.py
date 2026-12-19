# ---------- Panel: dialog, shops, stats, pause, save code, sailing (all clones of one sprite) ----------
pn=sprite("Panel")
for n,v in (("IsClone",0),("Part",""),("Idx",0),("It",0),("Ty",""),("Max",1),("M0","")): pn.var(n,v)
BUSTS={"rook":N.bust_rook(),"mara":N.bust_mara(),"brin":N.bust_brin(),"venn":N.bust_venn(),"sera":N.bust_sera(),"hale":N.bust_hale(),"kade":SW.bust_kade()}
ACTOR_INFO={a[0]:(a[1],a[2]) for a in ACTORS}
# v0.13 960x540 layout: every panel is its 640x480 design drawn PK x bigger (W.scaled), clone positions go through pk().
# Full-screen panels sit on a dim (W.on_dim), so their background costume is placed at the stage centre.
PK,pk=W.PK,W.pk
def pc(name,art,cx,cy): pn.costume(name,W.scaled(art),cx*PK,cy*PK)
def pbg(name,art): pn.costume(name,W.on_dim(W.scaled(art)),SCR_HW,SCR_HH)
# dialog window + its option buttons (label baked into each costume; actions live in the OptAct/OptArg lists)
for d_ in DLG_IDS:
    who,text_,opts=DIALOGS[d_]; nm,ti=ACTOR_INFO[who]
    pn.costume("dlg_"+d_,N.dialog_card(nm,ti,BUSTS[who],text_,progress=(d_=="busy")),N.DLG_W/2,N.DLG_H/2)
    for k_,(lab,kind,_,_) in enumerate(opts):
        for sel in (0,1): pn.costume("op_%s_%d_%d"%(d_,k_+1,sel),N.option_btn(lab,kind,sel==1),N.OPT_BW/2,18)
SHOP_KEEPER=[("Mara","mara"),("Brin","brin"),("Venn","venn")]
for i,t_ in enumerate(SHOP_TITLES):
    pbg("shop_bg_%d"%(i+1),N.shop_bg(t_,SHOP_KEEPER[i][0],BUSTS[SHOP_KEEPER[i][1]],"Up/Down = Select  ·  Enter / click = Buy or Equip  ·  M = Leave"))
ELEM={6:"VOLT",7:"GUST",9:"EMBER",10:"PEBBLE"}
def stat_chips(it):
    if it[2]==2:
        sk={4:("FAST · 3-HIT","#8a5a2a"),8:("SWEEP · 3-HIT","#2c6aa0"),5:("REACH · 4-HIT","#5a6270"),11:("LEGEND · 4-HIT","#3a2450")}[it[0]]
        return [("DMG %d"%it[3],"#c23a2a"),sk,("K HEAVY","#8a7a52")]
    if it[2]==1: return [("DMG %d"%it[3],"#c23a2a"),("STYLE","#c8571f"),("+1.5 / MELEE PT","#8a7a52")]
    return [("DMG %d"%it[3],"#c23a2a"),(ELEM[it[0]],"#7b3fb3"),("4 MOVES · Z X C V","#3f8fd2")]
for it in ITEMS: pc("srow_%d"%it[0],N.shop_row(it[5],it[1],it[6],"QUEST" if it[0]==SHUSUI else "FREE" if it[4]==0 else "{:,}".format(it[4]),stat_chips(it)),240,31)
pc("bd_legend",svg(78,18,'<rect x="1" y="1" width="76" height="16" rx="5" fill="#3a2450"/>'+txt(39,13,"LEGENDARY",10,"#7fe0d8",extra='font-weight="bold"')),39,9)
pc("b_quest",W.btn("???","#6b6478"),55,16)
pc("rowsel_0",W.row_box(500,66,False),250,33); pc("rowsel_1",W.row_box(500,66,True),250,33)
for k_ in N.BADGES: pc("bd_"+k_,N.badge(k_),39,9)
pc("b_buy",W.btn("BUY","#58c04a"),55,16); pc("b_poor",W.btn("BUY","#8a9a86"),55,16); pc("b_equip",W.btn("EQUIP","#3f8fd2"),55,16)
pc("b_on",W.btn("EQUIPPED","#8a8578"),55,16); pc("b_sold",W.btn("SOLD OUT","#8a5a50"),55,16)
pc("bc_0",W.btn("CLOSE","#a99331",w=140,h=34),70,17); pc("bc_1",W.btn("CLOSE","#f0642c",w=140,h=34),70,17)
pc("bl_0",W.btn("LEAVE","#a99331",w=140,h=34),70,17); pc("bl_1",W.btn("LEAVE","#f0642c",w=140,h=34),70,17)
stats_bg=W.panel(440,384,"STATS","Up/Down = Select  ·  Enter or + = Add point  ·  P / M = Close")
pbg("stats_bg",stats_bg)
STAT_ROWS=[("MELEE","Fist & style damage +1.5 each"),("DEFENSE","+10 Max HP each"),("SWORD","Sword damage +1.5 each"),
           ("FRUIT","Fruit damage +1.5, Energy +5 each"),("HAKI","+2% all damage, stronger Haki each")]
for i,(a_,b_) in enumerate(STAT_ROWS):
    pc("strow_%d"%(i+1),svg(300,40,txt(10,18,a_,16,"#2b2210",font="Marker",anchor="start")+txt(10,34,b_,11,"#5a4a2a",anchor="start")),150,20)
pc("srsel_0",W.row_box(400,42,False),200,21); pc("srsel_1",W.row_box(400,42,True),200,21)
pc("plus_0",W.plus_btn(False),15,15); pc("plus_1",W.plus_btn(True),15,15)
pbg("pause_bg",W.panel(320,320,"PAUSED","Save your code before quitting!"))
for i,l_ in enumerate(("RESUME","QUESTS","SAVE CODE","MAIN MENU")):
    pc("pb_%d_0"%(i+1),W.btn(l_,"#a99331",w=220,h=40),110,20); pc("pb_%d_1"%(i+1),W.btn(l_,"#f0642c",w=220,h=40),110,20)
save_txt=("Click the code box below, press Ctrl+A then Ctrl+C to copy it.",
          "To continue later: Main Menu > LOAD GAME and paste the code.",
          "The code keeps your pirate, level, stats, Gold, items and quests.")
# The SaveCode list monitor (build.py places it from SAVE_MON) sits inside the code box. TurboWarp stores monitor x/y from the
# top-left of a 480x360 stage centred in the real one, clamped to 0..480 / 0..360, so the box spans the centre 480 px at most.
MON_DX,MON_DY=(SCR_W-480)//2,(SCR_H-360)//2
SAVE_MW,SAVE_MH=SCR_W-2*MON_DX,70                    # monitor size in stage pixels
SAVE_BOX=(280-SAVE_MW/PK/2,136,SAVE_MW/PK,SAVE_MH/PK)   # the same rectangle in the 560x300 design panel
sb_=W.panel(560,300,"SAVE CODE").replace('</svg>',''.join(txt(280,80+i*20,l_,13,"#2b2210") for i,l_ in enumerate(save_txt))+
    '<rect x="%g" y="%g" width="%g" height="%g" rx="6" fill="#d8ccaa" stroke="#8a7a52" stroke-width="2"/>'%(SAVE_BOX[0]-6,SAVE_BOX[1]-6,SAVE_BOX[2]+12,SAVE_BOX[3]+12)+'</svg>')
pbg("save_bg",sb_)
SAVE_MON=[SCR_HW-SAVE_MW//2-MON_DX, round(SCR_HH+(SAVE_BOX[1]-150)*PK)-MON_DY, SAVE_MW, SAVE_MH]   # x, y (TurboWarp's 480x360 frame), width, height
SAVE_DONE_Y=pk(150-250)
pc("b_done_0",W.btn("DONE","#a99331",w=140,h=34),70,17); pc("b_done_1",W.btn("DONE","#f0642c",w=140,h=34),70,17)
pn.costume("sail_bg",W.sail_scene(),SCR_HW,SCR_HH)
# Quest Journal (v0.9): every quest card state is pre-drawn; the clone picks the one matching the live quest variables
pbg("journal_bg",QA.journal_bg())
for i_,l_ in ((1,"ACTIVE"),(2,"COMPLETED"),(3,"TITLES")):
    for s_ in (0,1): pc("tab%d_%d"%(i_,s_),QA.tab(l_,s_==1),75,17)
for q_ in range(1,len(QUESTS)+1):
    for p_ in range(QUESTS[q_-1][1]+1): pc("ja_%d_%d"%(q_,p_),QA.jcard("active",q_,p_),260,59)
    pc("jr_%d"%q_,QA.jcard("ready",q_),260,59); pc("jv_%d"%q_,QA.jcard("avail",q_),260,59)
    pc("jl_%d"%q_,QA.jcard("lock",q_),260,59); pc("jc_%d"%q_,QA.jcard("done",q_),260,32)
pc("jsd_1",SW.jcard_side(1),260,39); pc("jsd_2",SW.jcard_side(2),260,39); pc("jsd_3",SW.jcard_side(3),260,32)
pc("je_active",QA.jempty("active"),260,35); pc("je_done",QA.jempty("done"),260,35)
for on_ in (0,1):
    for sel_ in ("false","true"): pc("tg_%d_%s"%(on_,sel_),QA.toggle(on_==1,sel_=="true"),150,20)
# v0.11 journal TITLES rows (state 0 locked / 1 unlocked / 2 equipped, selected outline)
for k_,(nm_,cond_) in enumerate(MILESTONES):
    for st_ in (0,1,2):
        for sel_ in (0,1): pc("tr_%d_%d_%s"%(k_+1,st_,["false","true"][sel_]),L.title_row(nm_,cond_,st_,sel_==1),250,14)
# v0.11 bounty board: notice rows per state/progress + action buttons
pbg("bounty_bg",L.bounty_bg())
for k_,(bt_,bd_,bn_,bT_,bg_,bx_) in enumerate(BOUNTIES):
    rew_=["+%d Gold"%bg_,"+%d XP"%bx_]
    pc("br_%d_0_0"%(k_+1),L.bounty_row(bt_,bd_,bn_,0,bT_,rew_,0),250,43)
    for p_ in range(bT_): pc("br_%d_1_%d"%(k_+1,p_),L.bounty_row(bt_,bd_,bn_,p_,bT_,rew_,1),250,43)
    pc("br_%d_2_0"%(k_+1),L.bounty_row(bt_,bd_,bn_,bT_,bT_,rew_,2),250,43)
    pc("br_%d_3_0"%(k_+1),L.bounty_row(bt_,bd_,bn_,0,bT_,rew_,3),250,43)
for s_ in (0,1,2,3):
    for sel_ in (0,1): pc("bb_%d_%s"%(s_,["false","true"][sel_]),L.bounty_btn(s_,sel_==1),60,17)
BOUNTY_Y=pk(112,20,-72)
# row state: 3 locked (Chief Hunt before the Chief quest is done), else BState 0 open / 1 active / 2 claimable
b_state=lambda k: [setv("Ty",item("BState",k)), if_(and_(eq(k,3),lt(V("QStep"),4)),[setv("Ty",3)])]
pc("b_ret_1",W.btn("RETURN TO DRIFTWOOD CAY","#f0642c",w=260,h=40),130,20)

def mkp(part,x,y,idx=0,extra=[]): return [setv("Part",part), setv("Idx",idx), gotoxy(x,y)]+extra+[clone()]
shop_item=lambda i: item("ShopItems",add(mul(sub(V("ShopId"),1),SHOP_W),i))
shop_n=lambda: item("ShopCount",V("ShopId"))
SHOP_Y0=pk(122); SHOP_DY=pk(68)   # shop rows y = SHOP_Y0 - SHOP_DY*(row-1); Leave sits under the last row
DLG_Y0=N.DLG_OPT_Y0; DLG_DY=N.DLG_OPT_DY   # dialog option buttons (right column of the dialog window)
define(pn,"panel close",[],[setv("UIMode",""), setv("CloseT",timer()), hidelist("SaveCode"), bcast("Panel Close")])
define(pn,"shop buy",["it"],[setv("Ty",item("ItemType",Arg("it"))),
    # Shusui can't be bought: it is earned from Kade (the row only teases that it exists)
    if_(and_(eq(Arg("it"),SHUSUI),eq(item("Owned",SHUSUI),0)),toast("notsale")+[stop_script()]),
    ifelse(eq(item("Equip",V("Ty")),Arg("it")),toast("have"),[
    ifelse(eq(item("Owned",Arg("it")),1),[replace("Equip",V("Ty"),Arg("it")), setv("ActiveSlot",V("Ty"))]+toast("equip"),[
    ifelse(eq(item("ItemStock",Arg("it")),0),toast("soldout"),[
    ifelse(lt(V("Gold"),item("ItemPrice",Arg("it"))),toast("nogold"),[chv("Gold",mul(-1,item("ItemPrice",Arg("it")))),
        if_(gt(item("ItemStock",Arg("it")),0),[replace("ItemStock",Arg("it"),sub(item("ItemStock",Arg("it")),1)),
            if_(eq(item("ItemStock",Arg("it")),0),[replace("RestockT",Arg("it"),add(timer(),RESTOCK_S))])]),
        if_(and_(eq(V("Ty"),3),gt(item("Equip",3),0)),[replace("Owned",item("Equip",3),0)]),
        replace("Owned",Arg("it"),1), replace("Equip",V("Ty"),Arg("it")), setv("ActiveSlot",V("Ty")),
        ifelse(eq(V("Ty"),3),toast("fruit"),toast("bought"))])])]),
    # a new fruit means new moves: refresh the fruit index and clear the Z X C V cooldowns
    if_(eq(V("Ty"),3),[setv("NeedRecalc",1), setv("gI",1), repeat(4,[replace("MoveCD",V("gI"),0), chv("gI",1)])])])])
define(pn,"panel act",[],[setv("M0",V("UIMode")),   # branch on the mode we started in

    if_(eq(V("M0"),"dialog"),[setv("It",add(mul(sub(V("DlgN"),1),OPT_W),V("PanelSel"))), setv("Ty",item("OptAct",V("It"))),
        if_(eq(V("Ty"),"leave"),[call("panel close")]),
        if_(eq(V("Ty"),"accept"),[setv("QActive",1), setv("QProg",0), call("panel close")]),   # the NEW QUEST card follows (stage notify)
        if_(eq(V("Ty"),"turnin"),[bcast("Turn In Quest"), call("panel close")]),
        if_(eq(V("Ty"),"heal"),[setv("HP",V("MaxHP")), setv("Energy",V("MaxEnergy"))]+toast("rested")+[call("panel close")]),
        if_(eq(V("Ty"),"shop"),[setv("ShopId",item("OptArg",V("It")))]+open_panel("shop")),
        if_(eq(V("Ty"),"talk"),[setv("DialogId",item("OptArg",V("It")))]+open_panel("dialog")),
        if_(eq(V("Ty"),"sail"),open_panel("sail")),
        if_(eq(V("Ty"),"saccept"),[if_(eq(V("ShuQ"),0),[setv("ShuQ",1)]), call("panel close")]),
        if_(eq(V("Ty"),"sgive"),[setv("DialogId","kade_gift")]+open_panel("dialog")),
        # completion: the one place Shusui is granted (ShuQ 2 -> 3 guards against a second copy)
        if_(eq(V("Ty"),"sgift"),[if_(eq(V("ShuQ"),2),[setv("ShuQ",3), replace("Owned",SHUSUI,1), replace("Equip",2,SHUSUI), setv("ActiveSlot",2),
            chv("KillXP",300), setv("SwA",7), setv("SwT0",timer()), setv("SwDur",0.6)]+fxpush("sgift",V("PX"),V("PY"),0,90)+toast("shusui")), call("panel close")])]),
    if_(eq(V("M0"),"shop"),[ifelse(not_(gt(V("PanelSel"),shop_n())),[call("shop buy",shop_item(V("PanelSel")))],[call("panel close")])]),
    if_(eq(V("M0"),"stats"),[ifelse(lt(V("PanelSel"),6),[
        ifelse(gt(V("Points"),0),[replace("Stats",V("PanelSel"),add(item("Stats",V("PanelSel")),1)), chv("Points",-1), setv("NeedRecalc",1)],toast("nostat"))],
        [call("panel close")])]),
    if_(eq(V("M0"),"pause"),[
        if_(eq(V("PanelSel"),1),[call("panel close")]),
        if_(eq(V("PanelSel"),2),open_panel("journal")),
        if_(eq(V("PanelSel"),3),[bwait("Make Save Code")]+open_panel("save")),
        if_(eq(V("PanelSel"),4),[call("panel close"), bcast("Open Menu")])]),
    # Quest Journal: 1 = Keep Tracker Visible toggle (never touches quest state), 2 = Close
    if_(eq(V("M0"),"journal"),[ifelse(eq(V("PanelSel"),1),[setv("TrackPin",sub(1,V("TrackPin")))],[ifelse(eq(V("PanelSel"),2),[call("panel close")],[
        # TITLES tab rows: equip an unlocked title, or take it off again
        setv("It",sub(V("PanelSel"),2)), if_(eq(item("Mile",V("It")),1),[ifelse(eq(V("TitleSel"),V("It")),[setv("TitleSel",0)]+toast("titleoff"),[setv("TitleSel",V("It"))]+toast("titleon"))])])])]),
    # bounty board: 1-3 accept / claim, 4 leave
    if_(eq(V("M0"),"bounty"),[ifelse(gt(V("PanelSel"),3),[call("panel close")],b_state(V("PanelSel"))+[
        if_(eq(V("Ty"),3),toast("blocked")),
        if_(eq(V("Ty"),0),[replace("BState",V("PanelSel"),1), replace("BProg",V("PanelSel"),0), replace("LastBP",V("PanelSel"),0)]+toast("baccept")),
        if_(eq(V("Ty"),2),[chv("Gold",item("BGold",V("PanelSel"))), chv("KillXP",item("BXP",V("PanelSel"))), chv("BClaimed",1),
            replace("BState",V("PanelSel"),0), replace("BProg",V("PanelSel"),0), replace("LastBP",V("PanelSel"),0)]+toast("claimed"))])]),
    if_(or_(eq(V("M0"),"save"),eq(V("M0"),"sail")),[call("panel close")])])
pn.script([flag(), setv("IsClone",0), hide(), hidelist("SaveCode")])
pn.script([recv("Show Screen"), if_(eq(V("IsClone"),1),[delclone()]), hide()])
pn.script([recv("Panel Close"), if_(eq(V("IsClone"),1),[delclone()])])
pn.script([recv("Panel Open"), if_(eq(V("IsClone"),1),[delclone()]), hidelist("SaveCode"),
    if_(eq(V("UIMode"),"dialog"),[setv("DlgN",B("data_itemnumoflist",{"ITEM":V("DialogId")},{"LIST":LF("DlgIds")})), setv("Max",item("OptCount",V("DlgN")))]+
        mkp("dlg",0,N.DLG_CY)+[setv("It",1), repeat(V("Max"),mkp("opt",N.DLG_OPT_X,sub(DLG_Y0,mul(DLG_DY,sub(V("It"),1))),V("It"))+[chv("It",1)])]),
    if_(eq(V("UIMode"),"shop"),[setv("Max",add(shop_n(),1))]+mkp("bg",0,0)+[setv("It",1),
        repeat(shop_n(),[setv("Ty",sub(SHOP_Y0,mul(SHOP_DY,sub(V("It"),1))))]+mkp("rowsel",0,V("Ty"),V("It"))+mkp("row",pk(-10),V("Ty"),V("It"))+
                        mkp("badge",pk(150),add(V("Ty"),pk(16)),V("It"))+mkp("btn",pk(186),sub(V("Ty"),pk(9)),V("It"))+[chv("It",1)])]+
        mkp("leave",0,sub(SHOP_Y0-pk(2),mul(SHOP_DY,shop_n())),add(shop_n(),1))),
    if_(eq(V("UIMode"),"stats"),[setv("Max",6)]+mkp("bg",0,0)+sum([mkp("srsel",0,pk(78-46*i),i+1)+mkp("strow",pk(-40),pk(78-46*i),i+1)+mkp("plus",pk(172),pk(78-46*i),i+1) for i in range(5)],[])+mkp("close",0,pk(-146),6)),
    if_(eq(V("UIMode"),"pause"),[setv("Max",4)]+mkp("bg",0,0)+sum([mkp("pb",0,pk(75-50*i),i+1) for i in range(4)],[])),
    if_(eq(V("UIMode"),"bounty"),[setv("Max",4)]+mkp("bg",0,0)+sum([mkp("brow",0,y_,k_+1)+mkp("bbtn",pk(175),y_+pk(16),k_+1) for k_,y_ in enumerate(BOUNTY_Y)],[])+mkp("leave",0,pk(-160),4)),
    if_(eq(V("UIMode"),"journal"),[setv("Max",2)]+mkp("bg",0,0)+sum([mkp("tab",pk(-185+160*i),pk(101),0,[setv("It",i+1)]) for i in range(3)],[])+[
        if_(eq(V("JTab"),3),[setv("Max",2+len(MILESTONES))]+sum([mkp("trow",0,pk(70-27*k_),k_+3,[setv("It",k_+1)]) for k_ in range(len(MILESTONES))],[])),
        ifelse(eq(V("JTab"),3),[],[ifelse(eq(V("JTab"),1),[ifelse(lt(V("QStep"),len(QUESTS)+1),mkp("jcard",0,pk(13),0,[setv("It",V("QStep"))]),mkp("jempty",0,pk(30),0,[setv("It",1)])),
            # side quest (Kade) sits under Captain Rook's card while it is running
            if_(and_(gt(V("ShuQ"),0),lt(V("ShuQ"),3)),mkp("jside",0,pk(-92)))],[
            # completed: with the side quest done the list tightens (82% cards) so four entries fit above the toggle
            ifelse(eq(V("ShuQ"),3),[setsize(82)]+mkp("jside",0,pk(56))+[setv("Ty",1), repeat(sub(V("QStep"),1),mkp("jcard",0,sub(0,mul(pk(56),sub(V("Ty"),1))),0,[setv("It",V("Ty"))])+[chv("Ty",1)]), setsize(100)],[
            ifelse(eq(V("QStep"),1),mkp("jempty",0,pk(30),0,[setv("It",2)]),[setv("Ty",1), repeat(sub(V("QStep"),1),mkp("jcard",0,sub(pk(42),mul(pk(70),sub(V("Ty"),1))),0,[setv("It",V("Ty"))])+[chv("Ty",1)])])])])])]+
        mkp("toggle",pk(-125),pk(-160),1)+mkp("close",pk(180),pk(-160),2)),
    if_(eq(V("UIMode"),"save"),[setv("Max",1)]+mkp("bg",0,0)+mkp("done",0,SAVE_DONE_Y,1)+[showlist("SaveCode")]),
    if_(eq(V("UIMode"),"sail"),[setv("Max",1)]+mkp("bg",0,0)+mkp("ret",0,-SCR_HH+pk(56),1)),
    bcast("Build Panel Text")])
pn.script([clone_start(), setv("IsClone",1), front(), show(),
    if_(eq(V("Part"),"dlg"),[costume(join("dlg_",V("DialogId")))]),
    if_(eq(V("Part"),"badge"),[setv("It",shop_item(V("Idx")))]),
    if_(eq(V("Part"),"bg"),[
        if_(eq(V("UIMode"),"shop"),[costume(join("shop_bg_",V("ShopId")))]),
        if_(eq(V("UIMode"),"stats"),[costume("stats_bg")]), if_(eq(V("UIMode"),"pause"),[costume("pause_bg")]),
        if_(eq(V("UIMode"),"save"),[costume("save_bg")]), if_(eq(V("UIMode"),"sail"),[costume("sail_bg")]),
        if_(eq(V("UIMode"),"journal"),[costume("journal_bg")]), if_(eq(V("UIMode"),"bounty"),[costume("bounty_bg")])]),
    if_(eq(V("Part"),"jempty"),[ifelse(eq(V("It"),1),[costume("je_active")],[costume("je_done")])]),
    if_(eq(V("Part"),"row"),[costume(join("srow_",shop_item(V("Idx"))))]),
    if_(eq(V("Part"),"strow"),[costume(join("strow_",V("Idx")))]),
    if_(eq(V("Part"),"ret"),[costume("b_ret_1")]),
    forever([
        if_(and_(and_(gt(V("Idx"),0),eq(V("MouseMoved"),1)),touchmouse()),[setv("PanelSel",V("Idx"))]),
        if_(eq(V("Part"),"rowsel"),[ifelse(eq(V("PanelSel"),V("Idx")),[costume("rowsel_1")],[costume("rowsel_0")])]),
        if_(eq(V("Part"),"srsel"),[ifelse(eq(V("PanelSel"),V("Idx")),[costume("srsel_1")],[costume("srsel_0")])]),
        if_(eq(V("Part"),"plus"),[ifelse(gt(V("Points"),0),[costume("plus_1")],[costume("plus_0")])]),
        if_(eq(V("Part"),"close"),[ifelse(eq(V("PanelSel"),V("Idx")),[costume("bc_1")],[costume("bc_0")])]),
        if_(eq(V("Part"),"leave"),[ifelse(eq(V("PanelSel"),V("Idx")),[costume("bl_1")],[costume("bl_0")])]),
        if_(eq(V("Part"),"opt"),[ifelse(eq(V("PanelSel"),V("Idx")),[costume(join("op_",join(V("DialogId"),join("_",join(V("Idx"),"_1")))))],
                                                                   [costume(join("op_",join(V("DialogId"),join("_",join(V("Idx"),"_0")))))])]),
        # ownership / stock badge, kept live (Gold and stock change while the shop is open)
        if_(eq(V("Part"),"badge"),[ifelse(eq(item("Equip",item("ItemType",V("It"))),V("It")),[costume("bd_equipped")],[
            ifelse(eq(item("Owned",V("It")),1),[costume("bd_owned")],[ifelse(eq(V("It"),SHUSUI),[costume("bd_legend")],[
            ifelse(eq(item("ItemStock",V("It")),-1),[ifelse(eq(item("ItemType",V("It")),1),[costume("bd_teach")],[costume("bd_instock")])],[
            ifelse(eq(item("ItemStock",V("It")),0),[costume("bd_soldout")],[costume(join("bd_stock",item("ItemStock",V("It"))))])])])])])]),
        if_(eq(V("Part"),"trow"),[setv("Ty",item("Mile",V("It"))), if_(and_(eq(V("Ty"),1),eq(V("TitleSel"),V("It"))),[setv("Ty",2)]),
            costume(join("tr_",join(V("It"),join("_",join(V("Ty"),join("_",eq(V("PanelSel"),V("Idx"))))))))]),
        if_(eq(V("Part"),"brow"),b_state(V("Idx"))+[ifelse(eq(V("Ty"),1),[costume(join("br_",join(V("Idx"),join("_1_",item("BProg",V("Idx"))))))],
            [costume(join("br_",join(V("Idx"),join("_",join(V("Ty"),"_0")))))])]),
        if_(eq(V("Part"),"bbtn"),b_state(V("Idx"))+[costume(join("bb_",join(V("Ty"),join("_",eq(V("PanelSel"),V("Idx"))))))]),
        if_(eq(V("Part"),"done"),[ifelse(eq(V("PanelSel"),V("Idx")),[costume("b_done_1")],[costume("b_done_0")])]),
        # journal: tabs, live quest cards (progress always read straight from QStep/QActive/QProg), tracker toggle
        if_(eq(V("Part"),"tab"),[ifelse(eq(V("JTab"),V("It")),[costume(join("tab",join(V("It"),"_1")))],[costume(join("tab",join(V("It"),"_0")))])]),
        if_(eq(V("Part"),"jcard"),[ifelse(eq(V("JTab"),2),[costume(join("jc_",V("It")))],[
            ifelse(eq(V("QActive"),1),[costume(join("ja_",join(V("It"),join("_",V("QProg")))))],[
            ifelse(eq(V("QActive"),2),[costume(join("jr_",V("It")))],[
            ifelse(lt(V("Level"),item("QLevel",V("It"))),[costume(join("jl_",V("It")))],[costume(join("jv_",V("It")))])])])])]),
        if_(eq(V("Part"),"jside"),[costume(join("jsd_",V("ShuQ")))]),
        if_(eq(V("Part"),"toggle"),[costume(join("tg_",join(V("TrackPin"),join("_",eq(V("PanelSel"),1)))))]),
        if_(eq(V("Part"),"pb"),[ifelse(eq(V("PanelSel"),V("Idx")),[costume(join(join("pb_",V("Idx")),"_1"))],[costume(join(join("pb_",V("Idx")),"_0"))])]),
        if_(eq(V("Part"),"btn"),[setv("It",shop_item(V("Idx"))),
            ifelse(eq(item("Equip",item("ItemType",V("It"))),V("It")),[costume("b_on")],[
            ifelse(eq(item("Owned",V("It")),1),[costume("b_equip")],[ifelse(eq(V("It"),SHUSUI),[costume("b_quest")],[
            ifelse(eq(item("ItemStock",V("It")),0),[costume("b_sold")],[
            ifelse(lt(V("Gold"),item("ItemPrice",V("It"))),[costume("b_poor")],[costume("b_buy")])])])])])])])])
pn.script([clicked(), if_(and_(eq(V("IsClone"),1),gt(timer(),add(V("PanelT"),0.15))),[
    if_(gt(V("Idx"),0),[setv("PanelSel",V("Idx"))]),
    if_(and_(eq(V("Part"),"tab"),not_(eq(V("JTab"),V("It")))),[setv("JTab",V("It"))]+open_panel("journal")),
    if_(or_(or_(eq(V("Part"),"opt"),eq(V("Part"),"leave")),or_(or_(eq(V("Part"),"btn"),eq(V("Part"),"plus")),or_(or_(eq(V("Part"),"close"),eq(V("Part"),"done")),
        or_(or_(eq(V("Part"),"pb"),eq(V("Part"),"ret")),or_(eq(V("Part"),"toggle"),or_(eq(V("Part"),"trow"),or_(eq(V("Part"),"brow"),eq(V("Part"),"bbtn")))))))),[call("panel act")])])])
# keyboard for every panel (reads the shared Key/Fire from the stage's key reader)
closes=lambda: or_(or_(k("back"),and_(k("journal"),eq(V("UIMode"),"journal"))),or_(and_(k("interact"),or_(eq(V("UIMode"),"shop"),eq(V("UIMode"),"stats"))),and_(k("stats"),eq(V("UIMode"),"stats"))))
pn.script([flag(), forever([if_(and_(and_(gs("game"),not_(eq(V("UIMode"),""))),and_(eq(V("Fire"),1),gt(timer(),add(V("PanelT"),0.15)))),[
    ifelse(closes(),[ifelse(eq(V("UIMode"),"save"),open_panel("pause"),[call("panel close")])],[
        if_(k("up"),[wrap_up("PanelSel",V("Max"))]), if_(k("down"),[wrap_down("PanelSel",V("Max"))]),
        if_(and_(k("right"),eq(V("UIMode"),"journal")),[setv("JTab",add(mod(V("JTab"),3),1))]+open_panel("journal")),
        if_(and_(k("left"),eq(V("UIMode"),"journal")),[setv("JTab",add(mod(add(V("JTab"),1),3),1))]+open_panel("journal")),
        if_(or_(k("enter"),or_(and_(k("interact"),or_(eq(V("UIMode"),"dialog"),eq(V("UIMode"),"sail"))),and_(k("right"),eq(V("UIMode"),"stats")))),[call("panel act")])])])])])
