# ================= SUNKEN CROWN v0.9: quest notifications, pinned tracker, Quest Journal art =================
from lib import svg, txt
from art_world import panel, coin

GOLD="#ffd34d"; INK="#14110c"; PARCH="#2b2210"
# per quest: giver line, objective, progress noun, rewards (chips), short description
QUEST_INFO=[
 ("Captain Rook · Harbor","Defeat 5 Island Bandits at the NE camp","Bandits defeated",["+120 XP","+350 Gold"],
  "Bandits from the north-east camp keep raiding the village."),
 ("Captain Rook · Harbor","Defeat 8 bandits or Shore Raiders","Enemies defeated",["+260 XP","+500 Gold"],
  "Raiders joined the bandits. Thin out both crews."),
 ("Captain Rook · Harbor","Defeat the Bandit Chief at the camp","Chief defeated",["Sloop","Conqueror's Haki"],
  "The Bandit Chief finally shows himself. Watch his red warnings."),
]

def _bar(x,y,w,h,frac,col="#58c04a"):
    b='<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%.1f" fill="#000" opacity="0.55"/>'%(x,y,w,h,h/2)
    if frac>0: b+='<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%.1f" fill="%s"/>'%(x,y,max(h,w*frac),h,h/2,col)
    return b+'<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%.1f" fill="none" stroke="#ffffff" stroke-opacity="0.25"/>'%(x,y,w,h,h/2)
def _chips(x,y,items,dark=True):
    b=""
    for s in items:
        w=len(s)*6.4+16
        col="#c8571f" if "Haki" in s else ("#3f8fd2" if "XP" in s else ("#b8862a" if "Gold" in s else "#58a84a"))
        b+='<rect x="%.0f" y="%.0f" width="%.0f" height="16" rx="5" fill="%s"/>'%(x,y,w,col)+txt(x+w/2,y+12,s,10,"#ffffff",extra='font-weight="bold"')
        x+=w+6
    return b

# ---------------------------------------------------------------- notification cards (right edge = rotation center x)
def _card(w,h,accent):
    return ('<rect x="3" y="3" width="%d" height="%d" rx="10" fill="#000" opacity="0.3"/>'%(w-4,h-4)+
            '<rect x="1" y="1" width="%d" height="%d" rx="10" fill="%s" opacity="0.92" stroke="%s" stroke-width="2.2"/>'%(w-4,h-4,INK,accent)+
            '<rect x="1" y="1" width="7" height="%d" rx="3" fill="%s"/>'%(h-4,accent))
def note_new(q,avail=False):
    """NEW QUEST (accepted) or QUEST AVAILABLE (go see the giver); 260x72"""
    giver,obj,noun,rew,_=QUEST_INFO[q-1]; t=QUEST_TITLES[q-1]
    accent="#3f8fd2" if avail else GOLD
    b=_card(260,72,accent)
    b+=txt(18,18,"QUEST AVAILABLE" if avail else "NEW QUEST",11,accent,anchor="start",extra='font-weight="bold" letter-spacing="1.5"')
    b+=txt(18,38,t,16,"#ffffff",anchor="start",font="Marker")
    b+=txt(18,56,"See Captain Rook at the harbor" if avail else obj,11,"#d9d2c0",anchor="start")
    if not avail: b+=_bar(18,61,150,6,0)+txt(176,67,"0 / %d"%QUEST_TARGETS[q-1],9,"#d9d2c0",anchor="start")
    return svg(260,72,b)
def note_progress(q,p):
    """small progress update; 220x46"""
    giver,obj,noun,rew,_=QUEST_INFO[q-1]; t=QUEST_TITLES[q-1]; T=QUEST_TARGETS[q-1]
    b=_card(220,46,"#8ab4ff")
    b+=txt(16,17,t,11.5,"#8ab4ff",anchor="start",extra='font-weight="bold"')
    b+=txt(16,34,noun,11,"#ffffff",anchor="start")+txt(204,34,"%d / %d"%(p,T),13,GOLD,anchor="end",extra='font-weight="bold"')
    b+=_bar(16,38,188,4,p/T,"#8ab4ff")
    return svg(220,46,b)
def note_complete(q):
    t=QUEST_TITLES[q-1]; T=QUEST_TARGETS[q-1]
    b=_card(260,72,"#58c04a")
    b+=txt(18,18,"OBJECTIVE COMPLETE",11,"#7be08a",anchor="start",extra='font-weight="bold" letter-spacing="1.5"')
    b+='<circle cx="238" cy="22" r="11" fill="#58c04a"/><path d="M232 22 l4 4 l8 -9" stroke="#fff" stroke-width="2.6" fill="none" stroke-linecap="round"/>'
    b+=txt(18,38,t,16,"#ffffff",anchor="start",font="Marker")+txt(18,56,"Return to Captain Rook for your reward",11,"#d9d2c0",anchor="start")
    b+=_bar(18,61,150,6,1)+txt(176,67,"%d / %d"%(T,T),9,"#d9d2c0",anchor="start")
    return svg(260,72,b)
def note_reward(q):
    t=QUEST_TITLES[q-1]; rew=QUEST_INFO[q-1][3]
    b=_card(260,72,GOLD)
    b+='<rect x="1" y="1" width="256" height="24" rx="10" fill="%s" opacity="0.18"/>'%GOLD
    b+=txt(18,18,"QUEST COMPLETE!",12,GOLD,anchor="start",font="Marker")
    for i in range(3): b+='<path d="M%d 6 l2 5 l5 0 l-4 3 l2 5 l-5 -3 l-5 3 l2 -5 l-4 -3 l5 0Z" fill="%s"/>'%(206+i*16,GOLD)
    b+=txt(18,42,t,15,"#ffffff",anchor="start",font="Marker")+_chips(18,50,rew)
    return svg(260,72,b)

# ---------------------------------------------------------------- pinned tracker (compact, 210x48)
def tracker(state,q=1,p=0):
    b=_card(210,48,{"active":GOLD,"ready":"#58c04a","avail":"#3f8fd2","lock":"#8a8578","none":"#8a8578"}[state])
    b+='<rect x="174" y="5" width="30" height="14" rx="4" fill="#000" opacity="0.45"/>'+txt(189,15,"PIN",8.5,GOLD,extra='font-weight="bold"')
    if state=="none":
        b+=txt(16,20,"NO ACTIVE QUEST",11,"#d9d2c0",anchor="start",extra='font-weight="bold"')+txt(16,37,"Open the Quest Journal (L)",10.5,"#ffffff",anchor="start")
        return svg(210,48,b)
    t=QUEST_TITLES[q-1]; T=QUEST_TARGETS[q-1]; noun=QUEST_INFO[q-1][2]
    b+=txt(16,19,t,12.5,GOLD if state=="active" else "#ffffff",anchor="start",font="Marker")
    if state=="active":
        b+=txt(16,33,noun,10.5,"#ffffff",anchor="start")+txt(196,33,"%d / %d"%(p,T),12,GOLD,anchor="end",extra='font-weight="bold"')+_bar(16,37,180,5,p/T)
    elif state=="ready": b+=txt(16,36,"Return to Captain Rook",11,"#7be08a",anchor="start",extra='font-weight="bold"')+_bar(16,40,180,3,1)
    elif state=="avail": b+=txt(16,36,"Talk to Captain Rook (harbor)",11,"#8ab4ff",anchor="start")
    else: b+=txt(16,36,"Next quest unlocks at Lv %d"%QUEST_LEVELS[q-1],11,"#c9c4b4",anchor="start")
    return svg(210,48,b)

# ---------------------------------------------------------------- Quest Journal
def journal_bg():
    b=panel(580,440,"QUEST JOURNAL","Left/Right = Tabs  ·  Up/Down = Select  ·  Enter = Toggle  ·  L / M = Close")
    return b.replace('</svg>','<path d="M24 136 H556" stroke="#c8b88a" stroke-width="2"/></svg>')
def tab(label,sel):
    fill="#c8571f" if sel else "#d8ccaa"
    return svg(150,34,'<path d="M2 32 V10 Q2 2 10 2 H140 Q148 2 148 10 V32 Z" fill="%s" stroke="%s" stroke-width="2"/>'%(fill,"#5a1408" if sel else "#a8987a")+
               txt(75,23,label,15,"#ffffff" if sel else "#6b5a3a",font="Marker"))
def _status(x,y,label,col):
    w=len(label)*6.6+18
    return '<rect x="%.0f" y="%.0f" width="%.0f" height="18" rx="6" fill="%s"/>'%(x-w,y,w,col)+txt(x-w/2,y+13,label,10.5,"#ffffff",extra='font-weight="bold"')
def jcard(state,q,p=0):
    """journal quest card 520x118 (active tab) or 520x64 (completed)"""
    giver,obj,noun,rew,desc=QUEST_INFO[q-1]; t=QUEST_TITLES[q-1]; T=QUEST_TARGETS[q-1]
    if state=="done":
        b='<rect x="2" y="2" width="516" height="60" rx="10" fill="#efe6cc" stroke="#9a8a5a" stroke-width="2"/>'
        b+='<circle cx="30" cy="32" r="15" fill="#58a84a"/><path d="M22 32 l6 6 l11 -12" stroke="#fff" stroke-width="3.4" fill="none" stroke-linecap="round"/>'
        b+=txt(56,28,t,16,PARCH,anchor="start",font="Marker")+txt(56,46,obj,11,"#6b5a3a",anchor="start")
        b+=_status(508,8,"COMPLETED","#58a84a")+_chips(318,36,rew)
        return svg(520,64,b)
    b='<rect x="2" y="2" width="516" height="114" rx="12" fill="#fffaea" stroke="%s" stroke-width="2.5"/>'%("#c8571f" if state in ("active","ready") else "#b8a878")
    b+=txt(20,28,t,19,PARCH,anchor="start",font="Marker")
    st={"active":("IN PROGRESS","#c8571f"),"ready":("READY TO TURN IN","#58a84a"),"avail":("AVAILABLE","#3f8fd2"),"lock":("LOCKED · LV %d"%QUEST_LEVELS[q-1],"#8a8578")}[state]
    b+=_status(506,12,*st)
    b+=txt(20,46,giver,10.5,"#8a7a52",anchor="start",extra='font-weight="bold"')+txt(20,63,desc,11.5,"#4a3e24",anchor="start")
    b+=txt(20,82,"OBJECTIVE",9.5,"#8a7a52",anchor="start",extra='font-weight="bold" letter-spacing="1"')+txt(86,82,obj,11.5,PARCH,anchor="start",extra='font-weight="bold"')
    frac={"active":p/T,"ready":1,"avail":0,"lock":0}[state]; shown={"active":p,"ready":T}.get(state,0)
    b+=_bar(20,92,180,12,frac,"#58c04a" if state=="ready" else "#e0a020")+txt(208,103,"%d / %d"%(shown,T),12,PARCH,anchor="start",extra='font-weight="bold"')
    b+=txt(262,103,"REWARDS",9.5,"#8a7a52",anchor="start",extra='font-weight="bold" letter-spacing="1"')
    return svg(520,118,b+_chips(318,92,rew))
def jempty(kind):
    msg={"active":("No active quests","Every job on Driftwood Cay is done. New seas await!"),
         "done":("No completed quests yet","Finish a quest for Captain Rook and it shows up here.")}[kind]
    return svg(520,70,'<rect x="2" y="2" width="516" height="66" rx="12" fill="#efe6cc" stroke="#b8a878" stroke-width="2" stroke-dasharray="8 6"/>'+
               txt(260,32,msg[0],16,"#6b5a3a",font="Marker")+txt(260,52,msg[1],11.5,"#8a7a52"))
def toggle(on,sel):
    b='<rect x="2" y="2" width="296" height="36" rx="10" fill="%s" stroke="%s" stroke-width="%s"/>'%("#fffdf6" if sel else "#e6dfc8","#f08a1c" if sel else "#b8a878",3 if sel else 1.5)
    b+=txt(16,25,"KEEP TRACKER VISIBLE",14,PARCH,anchor="start",font="Marker")
    b+='<rect x="222" y="9" width="62" height="22" rx="11" fill="%s" stroke="#5a4a2a" stroke-width="1.5"/>'%("#58a84a" if on else "#9a9080")
    b+='<circle cx="%d" cy="20" r="9" fill="#ffffff" stroke="#5a4a2a" stroke-width="1.2"/>'%(273 if on else 233)
    b+=txt(244 if on else 262,24.5,"ON" if on else "OFF",10,"#ffffff",extra='font-weight="bold"')
    return svg(300,40,b)
def quests_btn(hover):
    b='<rect x="1" y="1" width="106" height="30" rx="8" fill="%s" opacity="0.9" stroke="%s" stroke-width="2"/>'%("#3a2a08" if hover else INK,GOLD if hover else "#c99a3e")
    b+='<rect x="9" y="7" width="14" height="18" rx="2" fill="#f2ead2" stroke="#8a7a52"/><path d="M12 12 h8 M12 16 h8 M12 20 h5" stroke="#8a7a52" stroke-width="1.4"/>'
    b+=txt(29,21,"QUESTS",11.5,GOLD,anchor="start",extra='font-weight="bold" letter-spacing="0.5"')+'<rect x="85" y="8" width="16" height="16" rx="3" fill="#000" opacity="0.6"/>'+txt(93,20,"L",10,"#ffffff",extra='font-weight="bold"')
    return svg(108,32,b)

QUEST_TITLES=[]; QUEST_TARGETS=[]; QUEST_LEVELS=[]
def bind(quests):
    """called once by the generator with game_stage.QUESTS so titles/targets/levels have one source"""
    QUEST_TITLES[:]=[q[0] for q in quests]; QUEST_TARGETS[:]=[q[1] for q in quests]; QUEST_LEVELS[:]=[q[4] for q in quests]
