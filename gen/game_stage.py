# ================= OPEN SEAS: data + stage logic (exec'd inside build.py) =================
import art_world as W
import art_fx as FX
import art_map as M
import art_npc as N
import art_quest as QA
import art_sword as SW

# ---- static data ----
ITEMS=[  # id: (name, type 1 style/2 sword/3 fruit, base dmg, price, icon, description)
 (1,"Combat",1,7,0,"fist","Basic punches. Everyone knows it."),
 (2,"Street Brawl",1,11,400,"brawl","Heavy punches. Skill: Haymaker dash."),
 (3,"Tide Fist",1,17,1800,"tide","Water-fast strikes. Skill: Haymaker dash."),
 (4,"Rusty Cutlass",2,12,350,"rusty","Fast 3-hit combo. Z Scrap Flurry · X Cutlass Toss"),
 (5,"Steel Saber",2,19,1500,"saber","Long reach, thrusts. Z Piercing Lunge · X Hundred Points"),
 (6,"Volt Fruit",3,13,1200,"volt","Z Bolt · X Flash Step · C Chain · V Thunder"),
 (7,"Gust Fruit",3,20,3000,"gust","Z Crescent · X Tailwind · C Cyclone · V Tempest"),
 (8,"Sailor's Cutlass",2,15,1000,"sailor","Wide sweeps, knockback. Z Tide Cleave · X Anchor Whirl"),
 (9,"Ember Fruit",3,16,2000,"ember","Z Fireball · X Flame Step · C Ring · V Pillar"),
 (10,"Pebble Fruit",3,18,2400,"pebble","Z Stone · X Wall · C Quake · V Avalanche"),
 (11,"Shusui",2,30,0,"shusui","Kade's blade, fully forged. Z Black Flash · X Ripple · C Moonfall"),
]
SHUSUI=11
# ---- v0.12 swords: each blade has its own combo, heavy attack (K) and abilities (Z X C while the sword slot is active)
SWORD_OF={4:1,8:2,5:3,11:4}          # item id -> sword index (art_sword.SW_KEYS order: rusty, sailor, saber, shusui)
# combo hits per sword: (anim 1 swing R->L, 2 swing L->R, 3 thrust, 4 wide sweep; duration s; reach; hit radius; dmg x; knockback; stun s)
COMBOS={1:[(1,.24,26,32,1.0,1.0,0),(2,.24,26,32,1.0,1.0,0),(3,.30,34,26,1.35,1.8,0)],
        2:[(1,.30,30,38,1.0,1.2,0),(2,.30,30,38,1.05,1.2,0),(4,.40,24,54,1.4,2.4,0)],
        3:[(3,.22,42,24,0.85,0.8,0),(3,.22,42,24,0.85,0.8,0),(1,.30,34,40,1.0,1.0,0),(3,.36,50,28,1.6,2.0,0)],
        4:[(1,.28,36,46,1.0,1.2,0),(2,.28,36,46,1.0,1.2,0),(3,.28,48,30,1.15,1.4,0),(4,.42,30,64,1.8,2.6,0.6)]}
HEAVY={1:(1.6,2.0),2:(2.2,1.7),3:(2.4,1.0),4:(3.0,2.6)}     # cooldown s, damage x
# abilities: (sword, key) -> (energy, cooldown s, damage x)
SW_MOVES={(1,1):(12,5,0.55),(1,2):(15,6,1.3),(2,1):(15,6,1.6),(2,2):(22,9,0.6),
          (3,1):(15,5,1.9),(3,2):(22,8,0.45),(4,1):(18,6,2.4),(4,2):(26,9,1.8),(4,3):(40,15,3.2)}
# ---- fruits: fruit index 1 Gust, 2 Ember, 3 Volt, 4 Pebble; item id -> fruit index ----
FRUIT_OF={7:1,9:2,6:3,10:4}
MOVES={  # (fruit,move): (energy cost, cooldown s, damage multiplier)   moves are Z X C V
 (1,1):(10,1.2,1.0),(1,2):(18,4,1.3),(1,3):(28,8,0.35),(1,4):(50,16,3.0),
 (2,1):(12,1.3,0.8),(2,2):(20,5,0.7),(2,3):(28,7,1.8),(2,4):(50,15,3.2),
 (3,1):(8,0.9,0.85),(3,2):(18,4,1.4),(3,3):(26,7,1.3),(3,4):(50,16,1.6),
 (4,1):(10,1.4,1.2),(4,2):(20,6,1.2),(4,3):(30,8,1.8),(4,4):(50,16,3.4)}
SHOP_LISTS=[[4,8,5,SHUSUI],[2,3],[6,9,10,7]]   # sword shop, fighting styles, fruit dealer
SHOP_W=4                            # ShopItems stride (rows per shop, padded with 0)
SHOP_TITLES=["BLADE STALL","STYLE DOJO","FRUIT STAND"]
# shop stock: -1 = always available; fruits are limited and restock 150 s after selling out
STOCK={6:2,7:1,9:1,10:1}; RESTOCK_S=150
ENEMY_TYPES=[  # hp, dmg, speed, xp, gold, radius, respawn s, aggro range, leash range
 (45,6,2.0,25,12,14,6,190,320),       # 1 Island Bandit
 (80,10,2.4,45,22,14,8,200,330),      # 2 Shore Raider
 (450,22,2.2,250,500,24,60,260,420),  # 3 Bandit Chief: 450 HP, Heavy Swing 22 (Charge 26), 250 XP + 500 Gold
]
SPAWNS=M.SPAWNS
ECOUNT=len(SPAWNS)
QUESTS=[  # title, target count, xp, gold, level needed
 ("BANDIT BEATER",5,120,350,1),("CAMP CLEANUP",8,260,500,3),("THE CHIEF'S ORDERS",1,0,0,6)]   # Chief's own drop pays 250 XP / 500 Gold; turning in gives the ship
QA.bind(QUESTS)
SPAWN_PT=M.SPAWN_PT
# ---- v0.8 actors: every NPC, the ship and each shop stand is clickable (anywhere on screen) or usable with E when close
# key, name, title, interact x,y, draw x,y
ACTORS=[("rook","Captain Rook","Harbor Captain",600,-930,600,-900),
        ("mara","Mara","Blade Smith",-440,-240,-440,-214),
        ("brin","Brin","Style Master",-820,385,-820,410),
        ("venn","Venn","Fruit Dealer",120,-322,120,-352),
        ("sera","Sera","Island Guide",0,-317,0,-292),
        ("hale","Dockmaster Hale","Harbor Master",680,-1020,680,-990),
        ("ship","Starter Sloop","Your ship",680,-1135,M.SHIP_POS[0],M.SHIP_POS[1]),
        ("st1","Blade Stall","Mara's swords",-372,-240,-372,-212),
        ("st2","Style Dojo","Brin's fighting styles",-885,380,-885,402),
        ("st3","Fruit Stand","Venn's Devil Fruits",120,-452,120,-406),
        ("chest","Hidden Chest","Whispering Hollow",760,285,760,300),
        ("board","Bounty Board","Harbor",360,-840,360,-810)]
# ---- v0.12 hidden side quest "The Weight of the Past": Kade lives in an ordinary-looking house by the fields;
# its interior is a room out in the ocean corner of the world (walkable rect, own furniture), entered through the front door.
RCX,RCY=-1250,880; ROOM_HW,ROOM_HH=SW.ROOM_W/2,SW.ROOM_H/2
HOUSE_DOOR=(-605,-462); SEAL_POS=(-1215,-565)
ACTORS+=[("kade","Old Kade","Retired sailor",RCX+40,RCY-28,RCX+40,RCY),
         ("door","Old House","",HOUSE_DOOR[0],HOUSE_DOOR[1]-20,HOUSE_DOOR[0],HOUSE_DOOR[1]),
         ("exit","Doorway","",RCX,RCY-ROOM_HH+6,RCX,RCY-ROOM_HH+4),
         ("seal","Captain's Seal","",SEAL_POS[0],SEAL_POS[1],SEAL_POS[0],SEAL_POS[1])]
NPC_COUNT=6; SHIP_I=7; STAND_I=(8,9,10); CHEST_I=11; BOARD_I=12; KADE_I=13; DOOR_I=14; EXIT_I=15; SEAL_I=16
def RW(sx,sy): return (RCX-ROOM_HW+sx, RCY+ROOM_HH-sy)      # room-art coords (y down) -> world
ROOM_SOLIDS=[(RW(12,56)[0],RW(12,56)[1],RW(72,12)[0],RW(72,12)[1]),      # bed
             (RW(200,78)[0],RW(200,78)[1],RW(256,40)[0],RW(256,40)[1]),    # table
             (RW(250,176)[0],RW(250,176)[1],RW(290,150)[0],RW(290,150)[1])]  # sea chest
# ---- v0.11 island life ----
# discoverable locations: name, x, y, radius, reward kind (gold/xp/point), amount, reward label
DISCOVERIES=[("Sunken Shipwreck",-1290,-380,120,"gold",150,"+150 Gold"),
             ("North Lookout",60,935,95,"xp",120,"+120 XP"),
             ("Whispering Hollow",760,300,110,"xp",60,"+60 XP"),
             ("Smuggler's Cove",1290,-10,110,"gold",250,"+250 Gold"),
             ("Pond Shrine",10,530,90,"point",1,"+1 Stat Point"),
             ("Lighthouse Point",975,-735,95,"xp",100,"+100 XP")]
CHEST_GOLD=400
# repeatable bounties (index = enemy type): title, description, progress noun, target, gold, xp
BOUNTIES=[("Bandit Sweep","Defeat 6 Island Bandits at the north-east camp","Bandits defeated",6,180,40),
          ("Raider Patrol","Defeat 4 Shore Raiders on the west beach","Raiders defeated",4,240,70),
          ("Chief Hunt","Defeat the Bandit Chief again","Chief defeated",1,500,150)]
# milestones -> cosmetic titles: title, condition text
MILESTONES=[("Wanderer","Discover 3 locations"),("Cartographer","Discover all 6 locations"),("Brawler","Defeat 25 enemies"),
            ("Combo Artist","Land a 15-hit combo"),("Chief Breaker","Defeat the Bandit Chief"),("Rising Star","Reach Level 5"),
            ("Bounty Hunter","Claim 5 bounties"),("Captain of the Cay","Finish Captain Rook's quests")]
st.lst("TitleNames",[m[0] for m in MILESTONES])
# milestone conditions + their progress text (journal TITLES tab), evaluated in the game tick
MILE_COND=[not_(lt(V("DiscCount"),3)), not_(lt(V("DiscCount"),len(DISCOVERIES))), not_(lt(V("KillsTotal"),25)), not_(lt(V("MaxCombo"),15)),
           eq(V("ChiefDown"),1), not_(lt(V("Level"),5)), not_(lt(V("BClaimed"),5)), gt(V("QStep"),3)]
def _cap(v,n): return join(v,"/%d"%n)
MILE_PROG=[_cap(V("DiscCount"),3), _cap(V("DiscCount"),len(DISCOVERIES)), _cap(V("KillsTotal"),25), _cap(V("MaxCombo"),15),
           _cap(item("Mile",5),1), _cap(V("Level"),5), _cap(V("BClaimed"),5), _cap(sub(V("QStep"),1),3)]
# dialogs: id -> (actor, text, [(label, kind, action, arg)]); kinds colour the button, actions run in Panel "panel act"
DIALOGS={
 "q1":("rook","Ahoy! Bandits from the north-east camp keep raiding the village. Beat 5 of them and I'll pay you 350 Gold.",[("Accept: Bandit Beater","go","accept",""),("Leave","leave","leave","")]),
 "q2":("rook","Good work! Raiders now prowl the west beach too. Defeat 8 bandits or raiders for 500 Gold.",[("Accept: Camp Cleanup","go","accept",""),("Leave","leave","leave","")]),
 "q3":("rook","Their Bandit Chief now shows himself at the camp. Watch for his red warnings. Beat him and my sloop is yours!",[("Accept: Chief's Orders","go","accept",""),("Leave","leave","leave","")]),
 "lock2":("rook","You need more seasoning. Reach Level 3 and spend your stat points (P), then come back.",[("Leave","leave","leave","")]),
 "lock3":("rook","The Chief is no joke. Reach Level 6 first, and grab a better blade or style from the shops.",[("Leave","leave","leave","")]),
 "busy":("rook","Keep at it, sailor! Your target is marked on the map. Come back here when it's done.",[("Leave","leave","leave","")]),
 "turnin1":("rook","Ha! Those bandits will think twice now. Here's your reward: 350 Gold and 120 XP.",[("Collect reward","go","turnin",""),("Leave","leave","leave","")]),
 "turnin2":("rook","The camp is in chaos! 500 Gold and 260 XP for you. Next: their leader, once you reach Level 6.",[("Collect reward","go","turnin",""),("Leave","leave","leave","")]),
 "turnin3":("rook","You beat the Chief! I felt Conqueror's Haki from here: press R to use it. Hale has your sloop ready.",[("Collect reward","go","turnin",""),("Leave","leave","leave","")]),
 "done":("rook","Driftwood Cay is safe thanks to you. Dockmaster Hale keeps your sloop ready on the pier.",[("Leave","leave","leave","")]),
 "mara":("mara","Steel for every pirate! Every blade fights its own way: J combos, K heavy, Z and X techniques.",[("Browse blades","svc","shop","1"),("Leave","leave","leave","")]),
 "brin":("brin","Fists first, questions later. A style powers slot 1 and the K Haymaker dash.",[("Train styles","svc","shop","2"),("Leave","leave","leave","")]),
 "venn":("venn","Devil Fruits, rare and strange. One per stomach, friend! Stock is limited but it comes back.",[("Browse fruits","svc","shop","3"),("Leave","leave","leave","")]),
 "sera":("sera","Welcome to Driftwood Cay! Captain Rook waits at the harbor with work. How can I help?",
         [("Ask about Haki","talk","talk","sera_haki"),("Ask about swords","talk","talk","sera_sword"),("Rest at the fountain","svc","heal",""),("Leave","leave","leave","")]),
 "sera_haki":("sera","Armament (F) wakes at Lv 3, Observation (Q) at Lv 6. Conqueror's (R) only in a true captain.",[("Ask about fruits","talk","talk","sera_fruit"),("Back","talk","talk","sera"),("Leave","leave","leave","")]),
 "sera_fruit":("sera","Venn's stand is by the plaza. Each fruit gives 4 moves on Z X C V, paid with Energy.",[("Back","talk","talk","sera"),("Leave","leave","leave","")]),
 "hale_lock":("hale","Name's Hale. That sloop belongs to Captain Rook until someone beats the Bandit Chief.",[("Leave","leave","leave","")]),
 "hale_sail":("hale","Your sloop is rigged and ready, captain. Shall we cast off?",[("Set sail","svc","sail",""),("Leave","leave","leave","")]),
 "sera_sword":("sera","Mara's blades are honest steel. The finest sword on this island was never for sale, though... ask old Kade by the fields.",[("Back","talk","talk","sera"),("Leave","leave","leave","")]),
 "kade_0":("kade","Hm? A visitor. Few knock on this door. Name's Kade. I mend nets these days, nothing more.",[("Ask about the sword rack","talk","talk","kade_1"),("Leave","leave","leave","")]),
 "kade_1":("kade","Sharp eyes. I sailed with a crew that feared no sea. Our captain's seal sank with our ship off the west beach.",[("I'll find the seal","go","saccept",""),("Leave","leave","leave","")]),
 "kade_hint":("kade","That wreck still lies on the west beach. The tide drags things south-east of it, toward the rocks. Look where the sand glitters.",[("Leave","leave","leave","")]),
 "kade_ret":("kade","...That shine. The Captain's Seal. I never thought I'd hold it again.",[("Give the seal","go","sgive",""),("Leave","leave","leave","")]),
 "kade_gift":("kade","Then take this. Shusui, 'Autumn Water'. It cut storms in half once. It has waited on that rack long enough.",[("Take Shusui","go","sgift","")]),
 "kade_done":("kade","Swing it with a calm heart. Z, X and C hold its three forms; K unleashes the Autumn Cleave.",[("Leave","leave","leave","")]),
}
DLG_IDS=list(DIALOGS); OPT_W=4
CHIEF_SLOT=[i+1 for i,s in enumerate(SPAWNS) if s[0]==3][0]
# where the quest tracker / minimap star points for each quest state
OBJ_CAMP=(900,530); OBJ_ROOK=ACTORS[0][5:7]; OBJ_SHIP=ACTORS[5][5:7]

for n,v in [("CamX",0),("CamY",0),("UIMode",""),("Paused",0),("Level",1),("XP",0),("XPNeed",100),("Points",0),("Gold",0),
            ("HP",100),("MaxHP",100),("ActiveSlot",1),("QStep",1),("QActive",0),("QProg",0),("KillXP",0),("PDmgIn",0),
            ("LastHurt",0),("NextAtk",0),("NextSkill",0),("CloseT",0),("ShakeT",0),("ToastMsg",""),("ToastT",-9),("MenuToast","soon"),
            ("GearCos","g_fist"),("NearNPC",0),("IReq",0),("HoverT",-9),("HoverI",0),("DlgN",1),("NameI",0),("NameD",0),
            ("ComboN",0),("gCb",0),("ComboT",-9),("MaxCombo",0),("HitStopT",-9),("DodgeCD",0),("RollEnd",-9),("EdgeSp",0),("SpT",0),("KillsTotal",0),
            ("ChestOpen",0),("ChiefDown",0),
            # v0.12 swords: combo step/timing, pose driver for the Avatar sword layer, toss/leap/riposte, side quest + interior
            ("SwIdx",0),("SwLast",0),("SwStep",0),("SwEnd",-9),("SwA",0),("SwT0",-9),("SwDur",1),("SwPose","i"),("SwSpin",0),("SwAway",0),
            ("HitFx",0),("PMov",0),("MSet",0),("RipT",-9),("RipHit",0),("LeapT0",-9),("LeapEnd",-9),("gP",0),("gE",0),("gTh",0),("gK",0),
            ("ShuQ",0),("LastShuQ",0),("InDoor",0),("gD",0),("gQ",0),("gHS",0),("TitleSel",0),("BClaimed",0),("DiscT",0),("DiscCount",0),("MileT",0),
            # v0.9 quest UI: tracker pin (saved), journal tab, notification queue hand-shake with the HUD note clone
            ("TrackPin",0),("TrkShown",0),("TrkT",-9),("JTab",1),("OpenJ",0),("LastProg",0),("LastQA",0),("LastAvail",0),
            ("NoteState",0),("NoteShowP",0),("NoteCut",0),("NoteUpd",""),("NeedRecalc",0),("DialogId",""),("ShopId",1),("PanelSel",1),("PanelT",0),
            ("BossOn",0),("BossFrac",20),("Walk",0),("LoadOK",0),("SaveStr",""),
            ("gI",0),("gA",0),("gB",0),("gDmg",0),("gDX",0),("gDY",0),("gSpd",0),("gItem",0),("gS",""),("gC",""),
            ("EdgeE",0),("EdgeC",0),("EdgeM",0),("Edge1",0),("Edge2",0),("Edge3",0),
            ("ZoneNow",0),("ZoneLast",0),("ZoneShow",0),("ZoneT",-9),("ObjX",0),("ObjY",0),("LevelT",-9),
            # v0.7 fruits + Haki
            ("Energy",100),("MaxEnergy",100),("FruitIdx",0),("EnergyT",-9),("Invuln",0),("DashN",0),("DashDX",0),("DashDY",0),
            ("CastStart",-9),("CastEnd",-9),("CastF",1),("WallX",0),("WallY",0),("WallT",-9),
            ("ArmOn",0),("ArmStart",-9),("ArmEnd",-9),("ArmOffT",-9),("ArmCD",0),
            ("ObsOn",0),("ObsEnd",-9),("ObsCD",0),("ObsDodge",0),("ConqCD",0),("ConqEnd",-9),
            ("EdgeQ",0),("EdgeL",0),("EdgeF",0),("EdgeR",0),("EdgeZ",0),("EdgeX",0),("EdgeCc",0),("EdgeV",0),
            ("gF",0),("gM",0),("gN",0),("gAim",0),("gE",0),("gX",0),("gY",0),("gK",0)]:
    st.var(n,v)
st.lst("Stats",[0]*5); st.lst("Owned",[1]+[0]*(len(ITEMS)-1)); st.lst("Equip",[1,0,0])
st.lst("ItemType",[i[2] for i in ITEMS]); st.lst("ItemBase",[i[3] for i in ITEMS]); st.lst("ItemPrice",[i[4] for i in ITEMS])
st.lst("SlotStat",[1,3,4]); st.lst("ShopItems",sum([l+[0]*(SHOP_W-len(l)) for l in SHOP_LISTS],[])); st.lst("ShopCount",[len(l) for l in SHOP_LISTS])
st.lst("NoteQ",[]); st.lst("NoteP",[])
st.lst("DiscX",[d[1] for d in DISCOVERIES]); st.lst("DiscY",[d[2] for d in DISCOVERIES]); st.lst("DiscR",[d[3] for d in DISCOVERIES])
st.lst("DiscKind",[d[4] for d in DISCOVERIES]); st.lst("DiscAmt",[d[5] for d in DISCOVERIES]); st.lst("Disc",[0]*len(DISCOVERIES))
st.lst("BState",[0,0,0]); st.lst("BProg",[0,0,0]); st.lst("LastBP",[0,0,0]); st.lst("BTarget",[b[3] for b in BOUNTIES])
st.lst("BGold",[b[4] for b in BOUNTIES]); st.lst("BXP",[b[5] for b in BOUNTIES]); st.lst("Mile",[0]*len(MILESTONES))   # queued notification costumes + priority (2 completion/reward, 1 new/available, 0 progress)
st.lst("QTarget",[q[1] for q in QUESTS]); st.lst("QXP",[q[2] for q in QUESTS]); st.lst("QGold",[q[3] for q in QUESTS]); st.lst("QLevel",[q[4] for q in QUESTS])
SOLIDS_ALL=M.SOLIDS+[(min(a[0],a[2]),min(a[1],a[3]),max(a[0],a[2]),max(a[1],a[3])) for a in ROOM_SOLIDS]
_bx,_by=ACTORS[BOARD_I-1][5:7]; _cx,_cy=ACTORS[CHEST_I-1][5:7]
SOLIDS_ALL+=[(_bx-36,_by-18,_bx+36,_by-9),(_cx-18,_cy-16,_cx+18,_cy+2)]   # bounty board posts, hidden chest (NPC-sprite props)
st.lst("SX1",[s[0] for s in SOLIDS_ALL]); st.lst("SY1",[s[1] for s in SOLIDS_ALL]); st.lst("SX2",[s[2] for s in SOLIDS_ALL]); st.lst("SY2",[s[3] for s in SOLIDS_ALL])
# spatial grid over the world: per cell, the rects that touch it (grown by `grow`), so a point test only scans its own cell
GRID=160; GCOLS,GROWS=M.WW//GRID,M.WH//GRID
def grid_lists(prefix,rects,grow):
    starts,counts,flat=[],[],[]
    for cy in range(GROWS):
        for cx in range(GCOLS):
            x1,y1=cx*GRID-M.HW,cy*GRID-M.HH; x2,y2=x1+GRID,y1+GRID
            hit=[k+1 for k,r in enumerate(rects) if r[0]-grow<x2 and r[2]+grow>x1 and r[1]-grow<y2 and r[3]+grow>y1]
            starts.append(len(flat)+1); counts.append(len(hit)); flat+=hit
    st.lst(prefix+"S",starts); st.lst(prefix+"N",counts); st.lst(prefix+"I",flat)
grid_lists("SG",SOLIDS_ALL,12)    # 12 >= every walker's pad
def grid_cell(x,y,out):
    """1-based grid cell of world point (x,y) into variable `out` (clamped to the world)"""
    return [setv(out,mathop("floor",div(add(x,M.HW),GRID))), if_(lt(V(out),0),[setv(out,0)]), if_(gt(V(out),GCOLS-1),[setv(out,GCOLS-1)]),
            setv(out+"Y",mathop("floor",div(add(y,M.HH),GRID))), if_(lt(V(out+"Y"),0),[setv(out+"Y",0)]), if_(gt(V(out+"Y"),GROWS-1),[setv(out+"Y",GROWS-1)]),
            setv(out,add(add(V(out),mul(V(out+"Y"),GCOLS)),1))]
WALKS=M.WALK_RECTS+[(RCX-ROOM_HW+6,RCY-ROOM_HH,RCX+ROOM_HW-6,RCY+ROOM_HH-16)]     # + Kade's room
st.lst("WX1",[s[0] for s in WALKS]); st.lst("WY1",[s[1] for s in WALKS]); st.lst("WX2",[s[2] for s in WALKS]); st.lst("WY2",[s[3] for s in WALKS])
st.lst("ZX",[z[1] for z in M.ZONES]); st.lst("ZY",[z[2] for z in M.ZONES]); st.lst("ZR",[z[3] for z in M.ZONES])
for n,idx in (("ETHP",0),("ETDmg",1),("ETSpd",2),("ETXP",3),("ETGold",4),("ETRad",5),("ETResp",6),("ETAggro",7),("ETLeash",8)):
    st.lst(n,[e[idx] for e in ENEMY_TYPES])
st.lst("ESType",[s[0] for s in SPAWNS]); st.lst("ESX",[s[1] for s in SPAWNS]); st.lst("ESY",[s[2] for s in SPAWNS])
for n in ("EX","EY","EAlive","EDmg","ERad"): st.lst(n,[0]*ECOUNT)
st.lst("NX",[a[3] for a in ACTORS]); st.lst("NY",[a[4] for a in ACTORS]); st.lst("NDX",[a[5] for a in ACTORS]); st.lst("NDY",[a[6] for a in ACTORS])
st.lst("DlgIds",DLG_IDS); st.lst("OptCount",[len(DIALOGS[d][2]) for d in DLG_IDS])
st.lst("OptAct",sum([[o[2] for o in DIALOGS[d][2]]+[""]*(OPT_W-len(DIALOGS[d][2])) for d in DLG_IDS],[]))
st.lst("OptArg",sum([[o[3] for o in DIALOGS[d][2]]+[""]*(OPT_W-len(DIALOGS[d][2])) for d in DLG_IDS],[]))
st.lst("ItemStock",[STOCK.get(i[0],-1) for i in ITEMS]); st.lst("StockMax",[STOCK.get(i[0],-1) for i in ITEMS]); st.lst("RestockT",[0]*len(ITEMS))
st.lst("TextVal",[""]*(25))   # v0.11: 16 combo count, 17 equipped title, 18-25 milestone progress   # 1 name 2 Lv 3 HP 4 XP 5 Gold 6 quest progress 7 points 8-12 stats 13 level 14 level-up line 15 energy
st.lst("FruitOf",[FRUIT_OF.get(i[0],0) for i in ITEMS])
st.lst("SwOf",[SWORD_OF.get(i[0],0) for i in ITEMS])
st.lst("CbN",[len(COMBOS[k]) for k in (1,2,3,4)])
for j_,n_ in enumerate(("CbAnim","CbDur","CbOff","CbRad","CbMul","CbKb","CbStun")):
    st.lst(n_,[(COMBOS[k][h][j_] if h<len(COMBOS[k]) else 0) for k in (1,2,3,4) for h in range(4)])
st.lst("HvCD",[HEAVY[k][0] for k in (1,2,3,4)]); st.lst("HvMul",[HEAVY[k][1] for k in (1,2,3,4)])
st.lst("SwMvN",[sum(1 for (a_,b_) in SW_MOVES if a_==k) for k in (1,2,3,4)])
for j_,n_ in enumerate(("SwMvCost","SwMvCD","SwMvMul")): st.lst(n_,[SW_MOVES.get((k,m),(0,0,0))[j_] for k in (1,2,3,4) for m in (1,2,3,4)])
st.lst("SwCD",[0]*4); st.lst("SwCDLen",[1]*4)
st.lst("MvCost",[MOVES[(f,m)][0] for f in (1,2,3,4) for m in (1,2,3,4)])
st.lst("MvCD",[MOVES[(f,m)][1] for f in (1,2,3,4) for m in (1,2,3,4)])
st.lst("MvMul",[MOVES[(f,m)][2] for f in (1,2,3,4) for m in (1,2,3,4)])
st.lst("MoveCD",[0]*4); st.lst("MoveLen",[1]*4)
# per-enemy hit statuses written by any hitter, read (and cleared) by the enemy: knockback scale + source point, stun / burn seconds, fear
for n in ("EKb","EHX","EHY","EStun","EBurn","EBurnD","EFear","EStunT","EBurnT"): st.lst(n,[0]*ECOUNT)
for n in ("FxK","FxX","FxY","FxV","FxD"): st.lst(n,[])
st.lst("SaveF",[]); st.lst("SaveCode",[])
st.costume("Sea",svg(SCR_W,SCR_H,'<rect width="%d" height="%d" fill="#1d6fb8"/>'%(SCR_W,SCR_H)),SCR_HW,SCR_HH)

def fxpush(kind,x,y,v=0,d=90):
    return [addl("FxK",kind),addl("FxX",x),addl("FxY",y),addl("FxV",v),addl("FxD",d)]
def toast(msg): return [setv("ToastMsg",msg), setv("ToastT",timer())]
def open_panel(mode): return [setv("UIMode",mode), setv("PanelSel",1), setv("PanelT",timer()), bcast("Panel Open")]
def sq(a): return mul(a,a)

# walkable test shared by player (stage) and enemies (own copy): writes 1/0 into `out`
def walk_body(out,pad):
    """Island ellipse or a walk rect (quay, pier) -> then no solid rect of the point's grid cell may contain it.
    Uses the caller's variables out, outI, outC, outCY."""
    X=lambda: Arg("x"); Y=lambda: Arg("y"); I=lambda: V(out+"I"); J=lambda: item("SGI",V(out+"I"))
    in_rect=lambda: and_(and_(gt(X(),add(item("WX1",I()),pad)),lt(X(),sub(item("WX2",I()),pad))),and_(gt(Y(),item("WY1",I())),lt(Y(),item("WY2",I()))))
    return [setv(out,0),
        ifelse(lt(add(sq(div(X(),M.ISLAND_RX)),sq(div(Y(),M.ISLAND_RY))),1),[setv(out,1)],[
            setv(out+"I",1), repeat(llen("WX1"),[if_(in_rect(),[setv(out,1)]), chv(out+"I",1)])]),
        if_(eq(V(out),1),grid_cell(X(),Y(),out+"C")+[
            setv(out+"I",item("SGS",V(out+"C"))),
            repeat(item("SGN",V(out+"C")),[
                if_(and_(and_(gt(X(),sub(item("SX1",J()),pad)),lt(X(),add(item("SX2",J()),pad))),
                         and_(gt(Y(),sub(item("SY1",J()),pad)),lt(Y(),add(item("SY2",J()),pad)))),[setv(out,0), stop_script()]),
                chv(out+"I",1)])])]
for n in ("WalkI","WalkC","WalkCY","MvD","MvOK","MvN"): st.var(n,0)
define(st,"can walk",["x","y"],walk_body("Walk",10))
# movement: each axis separately (slides along walls); a blocked step retries at 1/2 and 1/4 so the player ends flush
# with the wall; a step blocked outright near a corner nudges sideways round it (no snagging on box edges)
def slide(axis):
    P="PX" if axis=="x" else "PY"
    at=lambda d: (call("can walk",add(V("PX"),d),V("PY")) if axis=="x" else call("can walk",V("PX"),add(V("PY"),d)))
    return [setv("MvOK",0), setv("MvD",Arg("d")),
        repeat(3,[if_(eq(V("MvOK"),0),[at(V("MvD")), ifelse(eq(V("Walk"),1),[chv(P,V("MvD")), setv("MvOK",1)],[setv("MvD",div(V("MvD"),2))])])])]
define(st,"slide x",["d"],slide("x"))
define(st,"slide y",["d"],slide("y"))
def nudge(axis,d):
    """blocked along `axis` by d: find the free side within 18 px across it, then step that way"""
    tst=(lambda o: call("can walk",add(V("PX"),d),add(V("PY"),o))) if axis=="x" else (lambda o: call("can walk",add(V("PX"),o),add(V("PY"),d)))
    out=[setv("MvN",0)]
    for o in (6,12,18):
        out.append(if_(eq(V("MvN"),0),[tst(o), ifelse(eq(V("Walk"),1),[setv("MvN",1)],[tst(-o), if_(eq(V("Walk"),1),[setv("MvN",-1)])])]))
    step=mul(V("MvN"),mathop("abs",d))
    return out+[if_(not_(eq(V("MvN"),0)),[call("slide y" if axis=="x" else "slide x",step)])]
define(st,"move player",["dx","dy"],[
    if_(not_(eq(Arg("dx"),0)),[call("slide x",Arg("dx")), if_(and_(eq(V("MvOK"),0),eq(Arg("dy"),0)),nudge("x",Arg("dx")))]),
    if_(not_(eq(Arg("dy"),0)),[call("slide y",Arg("dy")), if_(and_(eq(V("MvOK"),0),eq(Arg("dx"),0)),nudge("y",Arg("dy")))])])
# overhead layer: RoofOn = the player is under a roof/canopy/awning (rects OX*, grid OG* built with the Roof sprite);
# RoofG eases the Roof sprite's ghost between 100 (hidden) and ROOF_GHOST
ROOF_GHOST=50
for n,v in (("RoofOn",0),("RoofG",100),("RfI",0),("RfC",0),("RfCY",0)): st.var(n,v)
_RJ=lambda: item("OGI",V("RfI"))
define(st,"roof check",[],[setv("RoofOn",0),
    if_(eq(V("InDoor"),0),grid_cell(V("PX"),V("PY"),"RfC")+[setv("RfI",item("OGS",V("RfC"))),
        repeat(item("OGN",V("RfC")),[
            if_(and_(and_(gt(V("PX"),item("OX1",_RJ())),lt(V("PX"),item("OX2",_RJ()))),and_(gt(V("PY"),item("OY1",_RJ())),lt(V("PY"),item("OY2",_RJ())))),
                [setv("RoofOn",1), stop_script()]),
            chv("RfI",1)])])])
define(st,"recalc stats",[],[
    setv("MaxHP",add(add(100,mul(8,sub(V("Level"),1))),mul(10,item("Stats",2)))),
    setv("XPNeed",add(60,mul(40,V("Level")))),
    setv("MaxEnergy",add(100,mul(5,item("Stats",4)))),
    setv("FruitIdx",item("FruitOf",item("Equip",3))), if_(eq(item("Equip",3),0),[setv("FruitIdx",0)]),
    if_(gt(V("HP"),V("MaxHP")),[setv("HP",V("MaxHP"))])])
define(st,"add xp",["n"],[chv("XP",Arg("n")),
    until(or_(lt(V("XP"),V("XPNeed")),not_(lt(V("Level"),50))),[
        chv("XP",mul(-1,V("XPNeed"))), chv("Level",1), chv("Points",3), call("recalc stats"), setv("HP",V("MaxHP")), setv("LevelT",timer())]),
    if_(not_(lt(V("Level"),50)),[setv("XP",0)])])
def apply_hit(i,sx,sy,dmg,kb,stun,burn,fear,combo=None):
    """One writer for every hitter (stage melee/Haki and Fx projectiles/areas): the enemy applies it next frame.
    combo: optional reporter; 0 = this hit does not extend the combo (lingering fire patches)"""
    cmb=[if_(gt(sub(timer(),V("ComboT")),2),[setv("ComboN",0)]), chv("ComboN",1), setv("ComboT",timer()),
         if_(gt(V("ComboN"),V("MaxCombo")),[setv("MaxCombo",V("ComboN"))])]
    return [replace("EDmg",i,add(item("EDmg",i),dmg)),
        # combo: every landed hit within 2 s of the last one extends it
        *(cmb if combo is None else [if_(eq(combo,1),cmb)]),
        # hit-stop (~2 frames) only for the player's own melee swings, so area effects never make walking stutter
        if_(eq(V("gHS"),1),[setv("HitStopT",add(timer(),0.05))]),
        replace("EHX",i,sx), replace("EHY",i,sy), replace("EKb",i,kb),
        if_(gt(stun,item("EStun",i)),[replace("EStun",i,stun)]),
        if_(gt(burn,item("EBurn",i)),[replace("EBurn",i,burn), replace("EBurnD",i,add(rround(mul(dmg,0.18)),1))]),
        if_(eq(fear,1),[replace("EFear",i,1)])]
define(st,"hit area",["x","y","r","dmg","kb","stun","burn","fear"],[setv("gI",1), repeat(ECOUNT,[
    if_(eq(item("EAlive",V("gI")),1),[
        if_(lt(add(sq(sub(item("EX",V("gI")),Arg("x"))),sq(sub(item("EY",V("gI")),Arg("y")))),sq(add(Arg("r"),item("ERad",V("gI"))))),
            apply_hit(V("gI"),Arg("x"),Arg("y"),Arg("dmg"),Arg("kb"),Arg("stun"),Arg("burn"),Arg("fear"))+
            [if_(gt(V("HitFx"),0),fxpush("imp",item("EX",V("gI")),item("EY",V("gI")),V("HitFx"),rnd(0,359)))])]),
    chv("gI",1)])])
define(st,"new game",[],[setv("Level",1),setv("XP",0),setv("Points",0),setv("Gold",50),setv("QStep",1),setv("QActive",0),setv("QProg",0),setv("TrackPin",0),
    setv("ChestOpen",0), setv("ChiefDown",0), setv("TitleSel",0), setv("KillsTotal",0), setv("MaxCombo",0), setv("BClaimed",0),
    setv("gI",1), repeat(len(DISCOVERIES),[replace("Disc",V("gI"),0), chv("gI",1)]), setv("gI",1), repeat(len(MILESTONES),[replace("Mile",V("gI"),0), chv("gI",1)]),
    setv("gI",1), repeat(3,[replace("BState",V("gI"),0), replace("BProg",V("gI"),0), chv("gI",1)]),
    setv("gI",1), repeat(5,[replace("Stats",V("gI"),0),chv("gI",1)]),
    setv("gI",1), repeat(llen("Owned"),[replace("Owned",V("gI"),0),chv("gI",1)]),
    replace("Owned",1,1), replace("Equip",1,1), replace("Equip",2,0), replace("Equip",3,0), setv("ShuQ",0), setv("InDoor",0),
    if_(eq(item("Look",6),1),[replace("Owned",6,1), replace("Equip",3,6), setv("ActiveSlot",3)]),
    if_(eq(item("Look",6),2),[replace("Owned",4,1), replace("Equip",2,4), setv("ActiveSlot",2)]),
    if_(eq(item("Look",6),3),[replace("Owned",2,1), replace("Equip",1,2), setv("ActiveSlot",1)])])
define(st,"reset world",[],[setv("PX",SPAWN_PT[0]),setv("PY",SPAWN_PT[1]),setv("PDir",180),setv("InDoor",0),
    setv("SwA",0),setv("SwAway",0),setv("LastShuQ",V("ShuQ")),setv("SwStep",0),setv("LeapEnd",-9),setv("RipT",-9),setv("SwLast",0),setv("UIMode",""),setv("PDmgIn",0),setv("KillXP",0),
    setv("BossOn",0), call("recalc stats"), setv("HP",V("MaxHP")), setv("NextSkill",0), setv("ToastT",-9),
    # quest UI: start quiet (no stale notes), but announce an available quest once the island loads
    clearl("NoteQ"), clearl("NoteP"), setv("NoteCut",0), setv("NoteUpd",""), setv("LastProg",V("QProg")), setv("LastQA",V("QActive")), setv("LastAvail",0), setv("TrkShown",V("TrackPin")), setv("TrkT",-9), setv("JTab",1),
    setv("ComboN",0), setv("ComboT",-9), setv("DodgeCD",0), setv("RollEnd",-9), setv("MileT",0),
    setv("gI",1), repeat(3,[replace("LastBP",V("gI"),item("BProg",V("gI"))), chv("gI",1)]),
    setv("Energy",V("MaxEnergy")), setv("DashN",0), setv("Invuln",0), setv("WallT",-9), setv("CastEnd",-9),
    setv("ArmOn",0), setv("ArmCD",0), setv("ArmOffT",-9), setv("ObsOn",0), setv("ObsCD",0), setv("ConqCD",0), setv("ConqEnd",-9),
    setv("gI",1), repeat(4,[replace("MoveCD",V("gI"),0), chv("gI",1)]),
    clearl("FxK"),clearl("FxX"),clearl("FxY"),clearl("FxV"),clearl("FxD"),
    setv("gI",1), repeat(ECOUNT,[replace("EAlive",V("gI"),0), replace("EDmg",V("gI"),0),
        replace("ERad",V("gI"),item("ETRad",item("ESType",V("gI")))), replace("EStunT",V("gI"),0), replace("EBurnT",V("gI"),0), chv("gI",1)])])
define(st,"fx",["k","x","y","v","d"],fxpush(Arg("k"),Arg("x"),Arg("y"),Arg("v"),Arg("d")))

# ---- combat ----
DIRX=lambda: mathop("sin",V("PDir")); DIRY=lambda: mathop("cos",V("PDir"))
define(st,"calc damage",["slot"],[setv("gItem",item("Equip",Arg("slot"))),
    setv("gDmg",mul(add(item("ItemBase",V("gItem")),mul(1.5,item("Stats",item("SlotStat",Arg("slot"))))),add(1,mul(0.02,item("Stats",5))))),
    # Armament Haki coats every attack: +25% (+1% per Haki point)
    if_(eq(V("ArmOn"),1),[setv("gDmg",mul(V("gDmg"),add(1.25,mul(0.01,item("Stats",5)))))]),
    # combo: +5% at 10 hits, +10% at 20 (only while the combo is alive)
    if_(lt(sub(timer(),V("ComboT")),2),[setv("gCb",mathop("floor",div(V("ComboN"),10))), if_(gt(V("gCb"),2),[setv("gCb",2)]),
        setv("gDmg",mul(V("gDmg"),add(1,mul(0.05,V("gCb")))))]),
    setv("gDmg",rround(V("gDmg")))])
def swanim(a,dur): return [setv("SwA",a), setv("SwT0",timer()), setv("SwDur",dur)]
define(st,"player attack",[],[setv("gHS",1), call("calc damage",V("ActiveSlot")), setv("gDX",DIRX()), setv("gDY",DIRY()),
    if_(eq(V("ActiveSlot"),1),[call("hit area",add(V("PX"),mul(V("gDX"),28)),add(V("PY"),mul(V("gDY"),28)),30,V("gDmg"),1,0,0,0),
        call("fx","punch",add(V("PX"),mul(V("gDX"),30)),add(V("PY"),mul(V("gDY"),30)),100,V("PDir")), setv("NextAtk",add(timer(),0.32))]),
    if_(eq(V("ActiveSlot"),2),[setv("gS",V("SwIdx")),
        # chain: a swing within 0.55 s of the last one continues the combo; the finisher has a short recovery
        if_(gt(timer(),add(V("SwEnd"),0.55)),[setv("SwStep",0)]), setv("SwStep",add(mod(V("SwStep"),item("CbN",V("gS"))),1)),
        setv("gK",add(mul(sub(V("gS"),1),4),V("SwStep"))), setv("gDmg",rround(mul(V("gDmg"),item("CbMul",V("gK"))))),
        setv("HitFx",V("gS")),
        call("hit area",add(V("PX"),mul(V("gDX"),item("CbOff",V("gK")))),add(V("PY"),mul(V("gDY"),item("CbOff",V("gK")))),item("CbRad",V("gK")),V("gDmg"),item("CbKb",V("gK")),item("CbStun",V("gK")),0,0),
        setv("HitFx",0)]+swanim(item("CbAnim",V("gK")),mul(item("CbDur",V("gK")),0.85))+[
        call("fx","trl",V("PX"),V("PY"),add(mul(V("gS"),10),item("CbAnim",V("gK"))),V("PDir")),
        setv("SwEnd",add(timer(),item("CbDur",V("gK")))), setv("NextAtk",V("SwEnd")),
        if_(eq(V("SwStep"),item("CbN",V("gS"))),[chv("NextAtk",0.14)])]),
    if_(eq(V("ActiveSlot"),3),[
        call("fx",join("p",V("gItem")),add(V("PX"),mul(V("gDX"),20)),add(V("PY"),mul(V("gDY"),20)),V("gDmg"),V("PDir")),
        setv("NextAtk",add(timer(),0.5))]), setv("gHS",0)])
define(st,"player skill",[],[call("calc damage",V("ActiveSlot")), setv("gDX",DIRX()), setv("gDY",DIRY()),
    if_(eq(V("ActiveSlot"),3),toast("fruitkeys")+[stop_script()]), setv("NextSkill",add(timer(),4)), setv("gHS",1),
    if_(eq(V("ActiveSlot"),1),[repeat(7,[call("move player",mul(V("gDX"),11),mul(V("gDY"),11))]),
        call("hit area",add(V("PX"),mul(V("gDX"),20)),add(V("PY"),mul(V("gDY"),20)),55,mul(V("gDmg"),2.2),2,0,0,0),
        call("fx","punch",add(V("PX"),mul(V("gDX"),24)),add(V("PY"),mul(V("gDY"),24)),190,V("PDir"))]),
    # heavy attack: the Fx routine "swh" runs the sword's own wind-up + release (Riposte stance for the Steel Saber)
    if_(eq(V("ActiveSlot"),2),[setv("NextSkill",add(timer(),item("HvCD",V("SwIdx")))), setv("NextAtk",add(timer(),0.3)),
        call("fx","swh",V("PX"),V("PY"),rround(mul(V("gDmg"),item("HvMul",V("SwIdx")))),V("PDir"))]), setv("gHS",0)])


# ---- v0.7 Haki + fruit moves ----
for n in ("hI","hB","hA","hS"): st.var(n,0)
def dir_to(dx,dy,out):
    """Scratch direction (0 up, 90 right) of the vector (dx,dy) -> variable out"""
    return [ifelse(eq(dx,0),[ifelse(gt(dy,0),[setv(out,0)],[setv(out,180)])],
                   [setv(out,sub(90,mathop("atan",div(dy,dx)))), if_(lt(dx,0),[chv(out,180)])])]
AHEAD=lambda d: (add(V("PX"),mul(V("gDX"),d)), add(V("PY"),mul(V("gDY"),d)))
SIN=lambda a: mathop("sin",a); COS=lambda a: mathop("cos",a)
# aim assist for shots: nearest living enemy within range and within 40 degrees of where you face
define(st,"aim",["range"],[setv("gAim",V("PDir")), setv("hA",sq(Arg("range"))), setv("hI",1), repeat(ECOUNT,[
    if_(eq(item("EAlive",V("hI")),1),[setv("gX",sub(item("EX",V("hI")),V("PX"))), setv("gY",sub(item("EY",V("hI")),V("PY"))),
        setv("gE",add(sq(V("gX")),sq(V("gY")))),
        if_(lt(V("gE"),V("hA")),dir_to(V("gX"),V("gY"),"gN")+[
            setv("gK",sub(mod(add(sub(V("gN"),V("PDir")),540),360),180)),
            if_(lt(mathop("abs",V("gK")),40),[setv("hA",V("gE")), setv("gAim",V("gN"))])])]),
    chv("hI",1)])])
# Volt C: bolt jumps to up to 4 enemies (260 px first jump, 170 px after), never the same one twice
define(st,"chain lightning",["dmg"],[setv("gX",V("PX")), setv("gY",V("PY")), setv("hS","|"), setv("gN",0), setv("gK",1),
    repeat(4,[if_(eq(V("gK"),1),[
        setv("hB",0), ifelse(eq(V("gN"),0),[setv("hA",260*260)],[setv("hA",170*170)]), setv("hI",1),
        repeat(ECOUNT,[if_(and_(eq(item("EAlive",V("hI")),1),not_(contains(V("hS"),join("|",join(V("hI"),"|"))))),[
            setv("gE",add(sq(sub(item("EX",V("hI")),V("gX"))),sq(sub(item("EY",V("hI")),V("gY"))))),
            if_(lt(V("gE"),V("hA")),[setv("hA",V("gE")), setv("hB",V("hI"))])]), chv("hI",1)]),
        ifelse(gt(V("hB"),0),dir_to(sub(item("EX",V("hB")),V("gX")),sub(item("EY",V("hB")),V("gY")),"gAim")+[
            call("fx","vseg",V("gX"),V("gY"),mathop("sqrt",V("hA")),V("gAim")),
            call("hit area",item("EX",V("hB")),item("EY",V("hB")),1,Arg("dmg"),0.6,0.7,0,0),
            call("fx","vimp",item("EX",V("hB")),item("EY",V("hB")),0,90),
            setv("hS",join(V("hS"),join(V("hB"),"|"))), setv("gX",item("EX",V("hB"))), setv("gY",item("EY",V("hB"))), chv("gN",1)],
            [setv("gK",0)])])]),
    if_(eq(V("gN"),0),[call("fx","vseg",V("PX"),V("PY"),110,V("PDir"))])])
def dash(n,step): return [setv("DashN",n), setv("DashDX",mul(V("gDX"),step)), setv("DashDY",mul(V("gDY"),step)), setv("Invuln",add(timer(),n/30+0.1))]
MOVE_CODE={
 1:[call("aim",300), call("fx","gz",add(V("PX"),mul(SIN(V("gAim")),18)),add(V("PY"),mul(COS(V("gAim")),18)),V("gDmg"),V("gAim"))],
 2:dash(8,18)+[call("fx","gdash",V("PX"),V("PY"),V("gDmg"),V("PDir"))],
 3:[call("fx","gcyc",*AHEAD(110),V("gDmg"),V("PDir"))],
 4:[call("fx","gtemp",V("PX"),V("PY"),V("gDmg"),90), setv("ShakeT",add(timer(),0.25))],
 5:[call("aim",300), call("fx","ez",add(V("PX"),mul(SIN(V("gAim")),18)),add(V("PY"),mul(COS(V("gAim")),18)),V("gDmg"),V("gAim"))],
 6:dash(7,20)+[call("fx","edash",V("PX"),V("PY"),V("gDmg"),V("PDir"))],
 7:[call("fx","ering",V("PX"),V("PY"),V("gDmg"),90)],
 8:[call("fx","epil",*AHEAD(120),V("gDmg"),90)],
 9:[call("aim",320), call("fx","vz",add(V("PX"),mul(SIN(V("gAim")),18)),add(V("PY"),mul(COS(V("gAim")),18)),V("gDmg"),V("gAim"))],
 10:[setv("gX",V("PX")), setv("gY",V("PY")), repeat(17,[call("move player",mul(V("gDX"),10),mul(V("gDY"),10))]),
     call("fx","vblink",V("gX"),V("gY"),0,90),
     call("fx","vstreak",V("gX"),V("gY"),mathop("sqrt",add(sq(sub(V("PX"),V("gX"))),sq(sub(V("PY"),V("gY"))))),V("PDir")),
     call("fx","vflash",V("PX"),V("PY"),V("gDmg"),90), setv("Invuln",add(timer(),0.3))],
 11:[call("chain lightning",V("gDmg"))],
 12:[call("fx","vjudge",V("PX"),V("PY"),V("gDmg"),90)],
 13:[call("aim",300), call("fx","pz",add(V("PX"),mul(SIN(V("gAim")),18)),add(V("PY"),mul(COS(V("gAim")),18)),V("gDmg"),V("gAim"))],
 14:[setv("WallX",AHEAD(58)[0]), setv("WallY",AHEAD(58)[1]), setv("WallT",add(timer(),4)), call("fx","pwall",V("WallX"),V("WallY"),V("gDmg"),V("PDir"))],
 15:[call("fx","pquake",V("PX"),V("PY"),V("gDmg"),90), setv("ShakeT",add(timer(),0.3))],
 16:[call("fx","pfist",*AHEAD(110),V("gDmg"),90)],
}
define(st,"player move",["m"],[setv("gF",V("FruitIdx")),
    if_(eq(V("gF"),0),toast("nofruit")+[stop_script()]),
    setv("gM",add(mul(sub(V("gF"),1),4),Arg("m"))),
    if_(lt(timer(),item("MoveCD",Arg("m"))),[stop_script()]),
    if_(lt(V("Energy"),item("MvCost",V("gM"))),[if_(gt(timer(),add(V("EnergyT"),1.2)),toast("noenergy")+[setv("EnergyT",timer())]), stop_script()]),
    chv("Energy",mul(-1,item("MvCost",V("gM")))), replace("MoveCD",Arg("m"),add(timer(),item("MvCD",V("gM")))), replace("MoveLen",Arg("m"),item("MvCD",V("gM"))),
    call("calc damage",3), setv("gDmg",rround(mul(V("gDmg"),item("MvMul",V("gM"))))), if_(lt(V("gDmg"),1),[setv("gDmg",1)]),
    setv("CastStart",timer()), setv("CastEnd",add(timer(),0.3)), setv("CastF",V("gF")), setv("gDX",DIRX()), setv("gDY",DIRY())]+
    [if_(eq(V("gM"),k_),v_) for k_,v_ in MOVE_CODE.items()])
# ---- sword abilities (Z X C while the sword slot is active); same energy + cooldown rules as fruit moves
SW_CODE={
 1:[call("fx","sflur",V("PX"),V("PY"),V("gDmg"),V("PDir"))],
 2:[call("aim",260), call("fx","stoss",V("PX"),V("PY"),V("gDmg"),V("gAim"))],
 5:[call("aim",300), call("fx","stide",*AHEAD(20),V("gDmg"),V("gAim"))]+swanim(4,0.34),
 6:[call("fx","swhirl",V("PX"),V("PY"),V("gDmg"),V("PDir"))],
 9:dash(9,14)+[call("fx","slunge",V("PX"),V("PY"),V("gDmg"),V("PDir"))]+swanim(3,0.3),
 10:[call("fx","spoint",V("PX"),V("PY"),V("gDmg"),V("PDir"))],
 13:dash(8,19)+[call("fx","sbf",V("PX"),V("PY"),V("gDmg"),V("PDir"))]+swanim(3,0.3),
 14:[call("fx","sring",V("PX"),V("PY"),V("gDmg"),V("PDir"))],
 15:dash(13,10)+[setv("LeapT0",timer()), setv("LeapEnd",add(timer(),0.45)), setv("Invuln",add(timer(),0.55)),
     call("fx","smoon",V("PX"),V("PY"),V("gDmg"),V("PDir"))],
}
define(st,"sword move",["m"],[setv("gS",V("SwIdx")),
    if_(gt(Arg("m"),item("SwMvN",V("gS"))),[stop_script()]),
    setv("gM",add(mul(sub(V("gS"),1),4),Arg("m"))),
    if_(lt(timer(),item("SwCD",Arg("m"))),[stop_script()]),
    if_(lt(V("Energy"),item("SwMvCost",V("gM"))),[if_(gt(timer(),add(V("EnergyT"),1.2)),toast("noenergy")+[setv("EnergyT",timer())]), stop_script()]),
    chv("Energy",mul(-1,item("SwMvCost",V("gM")))), replace("SwCD",Arg("m"),add(timer(),item("SwMvCD",V("gM")))), replace("SwCDLen",Arg("m"),item("SwMvCD",V("gM"))),
    call("calc damage",2), setv("gDmg",rround(mul(V("gDmg"),item("SwMvMul",V("gM"))))), if_(lt(V("gDmg"),1),[setv("gDmg",1)]),
    setv("gDX",DIRX()), setv("gDY",DIRY()), setv("NextAtk",add(timer(),0.35))]+
    [if_(eq(V("gM"),k_),v_) for k_,v_ in SW_CODE.items()])
# Haki: Armament (F, toggle, Lv 3), Observation (Q, Lv 6), Conqueror's (R, after beating the Bandit Chief)
define(st,"haki armament",[],[
    if_(lt(V("Level"),3),toast("lockarm")+[stop_script()]),
    ifelse(eq(V("ArmOn"),1),[setv("ArmOn",0), setv("ArmOffT",add(timer(),0.25)), setv("ArmCD",add(timer(),6))],[
        if_(lt(timer(),V("ArmCD")),[stop_script()]),
        setv("ArmOn",1), setv("ArmStart",timer()), setv("ArmEnd",add(timer(),15)), call("fx","armon",V("PX"),V("PY"),0,90)])])
define(st,"haki observation",[],[
    if_(lt(V("Level"),6),toast("lockobs")+[stop_script()]),
    if_(or_(eq(V("ObsOn"),1),lt(timer(),V("ObsCD"))),[stop_script()]),
    setv("ObsOn",1), setv("ObsEnd",add(timer(),10)), setv("ObsDodge",add(3,mathop("floor",div(item("Stats",5),10)))),
    call("fx","obs",V("PX"),V("PY"),0,90),
    # sense every living enemy nearby: a blue mark follows each one while Observation lasts
    setv("hI",1), repeat(ECOUNT,[if_(and_(eq(item("EAlive",V("hI")),1),lt(add(sq(sub(item("EX",V("hI")),V("PX"))),sq(sub(item("EY",V("hI")),V("PY")))),450*450)),
        [call("fx","omark",0,0,V("hI"),90)]), chv("hI",1)])])
define(st,"haki conqueror",[],[
    if_(lt(V("QStep"),4),toast("lockconq")+[stop_script()]),
    if_(lt(timer(),V("ConqCD")),[stop_script()]),
    setv("ConqCD",add(timer(),35)), setv("ConqEnd",add(timer(),1.2)), setv("ShakeT",add(timer(),0.45)),
    call("fx","conq",V("PX"),V("PY"),0,90), call("fx","cqflash",V("PX"),V("PY"),0,90),
    call("hit area",V("PX"),V("PY"),add(230,mul(3,item("Stats",5))),add(8,V("Level")),2.5,2.5,0,1)])

# ---- quests + interaction ----
# one entry point for every NPC, the ship and the shop stands (mouse click or E)
st.lst("KadeDlg",["kade_0","kade_hint","kade_ret","kade_done"])
define(st,"leave house",[],[setv("InDoor",0), setv("PX",HOUSE_DOOR[0]), setv("PY",HOUSE_DOOR[1]-28), setv("PDir",180), setv("DashN",0)])
# TalkI: the NPC who keeps facing the player while their dialog or shop is open (a stand's keeper, Hale for the sloop)
_keeper={"ship":"hale","st1":"mara","st2":"brin","st3":"venn"}; _ai={a[0]:i+1 for i,a in enumerate(ACTORS)}
st.var("TalkI",0); st.lst("TalkOf",[_ai[_keeper.get(a[0],a[0])] if i<NPC_COUNT or a[0] in _keeper or a[0]=="kade" else 0 for i,a in enumerate(ACTORS)])
define(st,"interact",["i"],[setv("TalkI",item("TalkOf",Arg("i"))),
    if_(eq(Arg("i"),1),[   # Captain Rook: dialog follows quest progress
        ifelse(eq(V("QStep"),4),[setv("DialogId","done")],[
        ifelse(eq(V("QActive"),2),[setv("DialogId",join("turnin",V("QStep")))],[
        ifelse(eq(V("QActive"),1),[setv("DialogId","busy")],[
        ifelse(lt(V("Level"),item("QLevel",V("QStep"))),[setv("DialogId",join("lock",V("QStep")))],
               [setv("DialogId",join("q",V("QStep")))])])])])]),
    if_(eq(Arg("i"),2),[setv("DialogId","mara")]), if_(eq(Arg("i"),3),[setv("DialogId","brin")]), if_(eq(Arg("i"),4),[setv("DialogId","venn")]),
    if_(eq(Arg("i"),5),[setv("DialogId","sera")]),
    if_(or_(eq(Arg("i"),6),eq(Arg("i"),7)),[ifelse(eq(V("QStep"),4),[setv("DialogId","hale_sail")],[setv("DialogId","hale_lock")])]),
    if_(eq(Arg("i"),KADE_I),[setv("DialogId",item("KadeDlg",add(V("ShuQ"),1)))]),
    if_(eq(Arg("i"),DOOR_I),[setv("InDoor",1), setv("PX",RCX), setv("PY",RCY-ROOM_HH+22), setv("PDir",0), setv("DashN",0)]+toast("indoor")+[stop_script()]),
    if_(eq(Arg("i"),EXIT_I),[call("leave house"), stop_script()]),
    if_(eq(Arg("i"),SEAL_I),[if_(eq(V("ShuQ"),1),[setv("ShuQ",2), call("fx","sgift",SEAL_POS[0],SEAL_POS[1],0,90)]), stop_script()]),
    ifelse(and_(gt(Arg("i"),7),lt(Arg("i"),CHEST_I)),[setv("ShopId",sub(Arg("i"),7))]+open_panel("shop"),[
        ifelse(eq(Arg("i"),CHEST_I),[ifelse(eq(V("ChestOpen"),0),[setv("ChestOpen",1), chv("Gold",CHEST_GOLD), call("notify","nchest",2)],toast("chestempty"))],[
        ifelse(eq(Arg("i"),BOARD_I),open_panel("bounty"),open_panel("dialog"))])])])
# ---- save codes:  SC6 = SC5 fields + shusui owned|side quest state before the checksum
# ---- (older) SC5 = SC4 fields + disc|miles|chest|title|kills|maxcombo|bclaimed|bstate x3|bprog x3 before the checksum
# ---- (older) SC4|name|look x6|level|xp|points|stats x5|gold|owned x10|equip x3|slot|qstep|qactive|qprog|trackpin|checksum ----
# (SC3 had no tracker pin; it loads with the tracker off)
# (older SC1 codes had 7 owned items, SC2 had 8; both still load and the newer items start at 0.
#  Haki needs no save field: it unlocks from Level and quest progress.)
def add_list(lst): return [setv("gI",1), repeat(llen(lst),[addl("SaveF",item(lst,V("gI"))), chv("gI",1)])]
define(st,"make save code",[],[clearl("SaveF"), addl("SaveF","SC6"), addl("SaveF",V("PlayerName"))]+add_list("Look")+
    [addl("SaveF",V("Level")), addl("SaveF",V("XP")), addl("SaveF",V("Points"))]+add_list("Stats")+[addl("SaveF",V("Gold"))]+
    [setv("gI",1), repeat(10,[addl("SaveF",item("Owned",V("gI"))), chv("gI",1)])]+add_list("Equip")+[addl("SaveF",V("ActiveSlot")), addl("SaveF",V("QStep")), addl("SaveF",V("QActive")), addl("SaveF",V("QProg")), addl("SaveF",V("TrackPin")),
    # v0.11 island progress: discoveries + milestones as digit strings (leading 1 keeps the zeros)
    setv("gS","1"), setv("gI",1), repeat(len(DISCOVERIES),[setv("gS",join(V("gS"),item("Disc",V("gI")))), chv("gI",1)]), addl("SaveF",V("gS")),
    setv("gS","1"), setv("gI",1), repeat(len(MILESTONES),[setv("gS",join(V("gS"),item("Mile",V("gI")))), chv("gI",1)]), addl("SaveF",V("gS")),
    addl("SaveF",V("ChestOpen")), addl("SaveF",V("TitleSel")), addl("SaveF",V("KillsTotal")), addl("SaveF",V("MaxCombo")), addl("SaveF",V("BClaimed"))]+
    add_list("BState")+add_list("BProg")+[addl("SaveF",item("Owned",SHUSUI)), addl("SaveF",V("ShuQ")),
    call("checksum",sub(llen("SaveF"),2)), addl("SaveF",V("gA")),
    setv("SaveStr",item("SaveF",1)), setv("gI",2), repeat(sub(llen("SaveF"),1),[setv("SaveStr",join(V("SaveStr"),join("|",item("SaveF",V("gI"))))), chv("gI",1)]),
    clearl("SaveCode"), addl("SaveCode",V("SaveStr"))])
define(st,"checksum",["n"],[setv("gA",0), setv("gI",3), repeat(Arg("n"),[setv("gA",mod(add(V("gA"),mul(B("operator_round",{"NUM":item("SaveF",V("gI"))}),V("gI"))),9973)), chv("gI",1)])])
define(st,"load save code",["code"],[setv("LoadOK",0), clearl("SaveF"), setv("gS",""), setv("gI",1),
    repeat(lenstr(Arg("code")),[setv("gC",letter(V("gI"),Arg("code"))),
        ifelse(eq(V("gC"),"|"),[addl("SaveF",V("gS")), setv("gS","")],[if_(not_(eq(V("gC")," ")),[setv("gS",join(V("gS"),V("gC")))])]), chv("gI",1)]),
    addl("SaveF",V("gS")),
    # verify: SC1 = 32 fields, SC2 = 33, SC3 = 35; checksum covers fields 3..(last-1); older layouts get zeros for new items
    setv("gB",0),
    if_(and_(eq(llen("SaveF"),32),eq(item("SaveF",1),"SC1")),[call("checksum",29), if_(eq(V("gA"),item("SaveF",32)),[
        B("data_insertatlist",{"INDEX":25,"ITEM":0},{"LIST":LF("SaveF")}), setv("gB",2)])]),
    if_(and_(eq(llen("SaveF"),33),eq(item("SaveF",1),"SC2")),[call("checksum",30), if_(eq(V("gA"),item("SaveF",33)),[setv("gB",2)])]),
    if_(eq(V("gB"),2),[B("data_insertatlist",{"INDEX":26,"ITEM":0},{"LIST":LF("SaveF")}), B("data_insertatlist",{"INDEX":26,"ITEM":0},{"LIST":LF("SaveF")}), setv("gB",1)]),
    if_(and_(eq(llen("SaveF"),35),eq(item("SaveF",1),"SC3")),[call("checksum",32), if_(eq(V("gA"),item("SaveF",35)),[setv("gB",1)])]),
    if_(and_(eq(V("gB"),1),eq(llen("SaveF"),35)),[B("data_insertatlist",{"INDEX":35,"ITEM":0},{"LIST":LF("SaveF")})]),   # older codes: tracker off
    if_(and_(eq(llen("SaveF"),36),eq(item("SaveF",1),"SC4")),[call("checksum",33), if_(eq(V("gA"),item("SaveF",36)),[setv("gB",1)])]),
    # SC4 and older: no island progress yet -> fresh defaults in the SC5 slots
    if_(and_(eq(V("gB"),1),eq(llen("SaveF"),36)),[delitem("SaveF",36), addl("SaveF","1"+"0"*len(DISCOVERIES)), addl("SaveF","1"+"0"*len(MILESTONES))]+
        [addl("SaveF",0) for _ in range(11)]+[addl("SaveF",0)]),
    if_(and_(eq(llen("SaveF"),49),eq(item("SaveF",1),"SC5")),[call("checksum",46), if_(eq(V("gA"),item("SaveF",49)),[setv("gB",1)])]),
    # SC5 and older: Shusui not owned, side quest not started
    if_(and_(eq(V("gB"),1),eq(llen("SaveF"),49)),[delitem("SaveF",49), addl("SaveF",0), addl("SaveF",0), addl("SaveF",0)]),
    if_(and_(eq(llen("SaveF"),51),eq(item("SaveF",1),"SC6")),[call("checksum",48), if_(eq(V("gA"),item("SaveF",51)),[setv("gB",1)])]),
    if_(not_(eq(llen("SaveF"),51)),[setv("gB",0)]),
    if_(eq(V("gB"),1),[setv("LoadOK",1), setv("PlayerName",item("SaveF",2)),
        setv("gI",1), repeat(6,[replace("Look",V("gI"),item("SaveF",add(2,V("gI")))), chv("gI",1)]),
        setv("Level",item("SaveF",9)), setv("XP",item("SaveF",10)), setv("Points",item("SaveF",11)),
        setv("gI",1), repeat(5,[replace("Stats",V("gI"),item("SaveF",add(11,V("gI")))), chv("gI",1)]),
        setv("Gold",item("SaveF",17)),
        setv("gI",1), repeat(10,[replace("Owned",V("gI"),item("SaveF",add(17,V("gI")))), chv("gI",1)]),
        setv("gI",1), repeat(3,[replace("Equip",V("gI"),item("SaveF",add(27,V("gI")))), chv("gI",1)]),
        setv("ActiveSlot",item("SaveF",31)), setv("QStep",item("SaveF",32)), setv("QActive",item("SaveF",33)), setv("QProg",item("SaveF",34)), setv("TrackPin",item("SaveF",35)),
        setv("gI",1), repeat(len(DISCOVERIES),[replace("Disc",V("gI"),letter(add(V("gI"),1),item("SaveF",36))), chv("gI",1)]),
        setv("gI",1), repeat(len(MILESTONES),[replace("Mile",V("gI"),letter(add(V("gI"),1),item("SaveF",37))), chv("gI",1)]),
        setv("ChestOpen",item("SaveF",38)), setv("TitleSel",item("SaveF",39)), setv("KillsTotal",item("SaveF",40)), setv("MaxCombo",item("SaveF",41)),
        setv("BClaimed",item("SaveF",42)), setv("ChiefDown",item("Mile",5)),
        setv("gI",1), repeat(3,[replace("BState",V("gI"),item("SaveF",add(42,V("gI")))), replace("BProg",V("gI"),item("SaveF",add(45,V("gI")))), chv("gI",1)]),
        replace("Owned",SHUSUI,item("SaveF",49)), setv("ShuQ",item("SaveF",50)), if_(eq(V("ShuQ"),3),[replace("Owned",SHUSUI,1)])])])
st.script([recv("Make Save Code"), call("make save code")])

# ---- quest notifications: one queue, drawn by the HUD "note" clone (slides in from the right, holds, slides out) ----
# progress cards merge (a newer count replaces a queued/visible one); completion + reward cards jump ahead of everything lower
define(st,"notify",["cos","pri"],[
    ifelse(eq(Arg("pri"),0),[
        if_(and_(eq(V("NoteShowP"),0),or_(eq(V("NoteState"),1),eq(V("NoteState"),2))),[setv("NoteUpd",Arg("cos")), stop_script()]),
        setv("gI",llen("NoteP")), repeat(llen("NoteP"),[if_(eq(item("NoteP",V("gI")),0),[delitem("NoteQ",V("gI")), delitem("NoteP",V("gI"))]), chv("gI",-1)]),
        addl("NoteQ",Arg("cos")), addl("NoteP",0)],[
        setv("gK",0), setv("gI",1), repeat(llen("NoteP"),[if_(and_(eq(V("gK"),0),lt(item("NoteP",V("gI")),Arg("pri"))),[setv("gK",V("gI"))]), chv("gI",1)]),
        ifelse(eq(V("gK"),0),[addl("NoteQ",Arg("cos")), addl("NoteP",Arg("pri"))],
            [B("data_insertatlist",{"INDEX":V("gK"),"ITEM":Arg("cos")},{"LIST":LF("NoteQ")}), B("data_insertatlist",{"INDEX":V("gK"),"ITEM":Arg("pri")},{"LIST":LF("NoteP")})]),
        # a completion/reward cuts a progress card that is on screen short
        if_(and_(eq(Arg("pri"),2),and_(eq(V("NoteShowP"),0),gt(V("NoteState"),0))),[setv("NoteCut",1)])])])
define(st,"complete quest",[],[setv("QActive",0), call("notify",join("nr_",V("QStep")),2), call("add xp",item("QXP",V("QStep"))), chv("Gold",item("QGold",V("QStep"))),
    chv("QStep",1), setv("LastQA",0), setv("LastAvail",0),
    if_(eq(item("Settings",7),1),[call("make save code")])])


# ---- per-frame game update ----
def mv(arrow,letter_):
    return or_(and_(key(arrow),not_(eq(item("Settings",10),2))),and_(key(letter_),not_(eq(item("Settings",10),3))))
def edge(k_,var,act): return ifelse(key(k_),[if_(eq(V(var),0),act), setv(var,1)],[setv(var,0)])
can_act=lambda: and_(eq(V("UIMode"),""),eq(V("Busy"),0))
define(st,"game tick",[],[
    ifelse(or_(not_(eq(V("UIMode"),"")),eq(V("Busy"),1)),[setv("Paused",1)],[setv("Paused",0)]),
    # input edges are tracked every frame so a key held while a panel closes never double-fires
    edge("e","EdgeE",[if_(and_(can_act(),gt(V("NearNPC"),0)),[call("interact",V("NearNPC"))])]),
    # a click on an NPC, the ship or a stand (set by the NPC sprite) is handled here so it shares the E path
    if_(gt(V("IReq"),0),[if_(and_(can_act(),gt(V("HP"),0)),[call("interact",V("IReq"))]), setv("IReq",0)]),
    edge("p","EdgeC",[if_(can_act(),open_panel("stats"))]),
    edge("l","EdgeL",[if_(and_(can_act(),gt(timer(),add(V("CloseT"),0.25))),open_panel("journal"))]),
    if_(eq(V("OpenJ"),1),[if_(can_act(),open_panel("journal")), setv("OpenJ",0)]),
    edge("m","EdgeM",[if_(can_act(),open_panel("pause"))]),
    edge("1","Edge1",[if_(can_act(),[setv("ActiveSlot",1)])]),
    edge("2","Edge2",[if_(can_act(),[ifelse(gt(item("Equip",2),0),[setv("ActiveSlot",2)],toast("noslot"))])]),
    edge("3","Edge3",[if_(can_act(),[ifelse(gt(item("Equip",3),0),[setv("ActiveSlot",3)],toast("noslot"))])]),
    # fruit moves Z X C V + Haki Q F R (edge-triggered: one cast per press)
    edge("z","EdgeZ",[if_(and_(can_act(),gt(V("HP"),0)),[ifelse(gt(V("MSet"),4),[call("sword move",1)],[call("player move",1)])])]),
    edge("x","EdgeX",[if_(and_(can_act(),gt(V("HP"),0)),[ifelse(gt(V("MSet"),4),[call("sword move",2)],[call("player move",2)])])]),
    edge("c","EdgeCc",[if_(and_(can_act(),gt(V("HP"),0)),[ifelse(gt(V("MSet"),4),[call("sword move",3)],[call("player move",3)])])]),
    edge("v","EdgeV",[if_(and_(can_act(),gt(V("HP"),0)),[ifelse(gt(V("MSet"),4),[call("sword move",4)],[call("player move",4)])])]),
    edge("q","EdgeQ",[if_(and_(can_act(),gt(V("HP"),0)),[call("haki observation")])]),
    edge("f","EdgeF",[if_(and_(can_act(),gt(V("HP"),0)),[call("haki armament")])]),
    edge("r","EdgeR",[if_(and_(can_act(),gt(V("HP"),0)),[call("haki conqueror")])]),
    # dodge roll: tap Space (hold it to keep running). Same dash/i-frame path the fruit dashes use.
    ifelse(key("space"),[if_(eq(V("EdgeSp"),0),[setv("SpT",timer())]), setv("EdgeSp",1)],[
        if_(and_(eq(V("EdgeSp"),1),lt(sub(timer(),V("SpT")),0.22)),[
            if_(and_(and_(can_act(),gt(V("HP"),0)),and_(gt(timer(),V("DodgeCD")),eq(V("DashN"),0))),[
                setv("gDX",DIRX()), setv("gDY",DIRY())]+dash(6,13)+[setv("Invuln",add(timer(),0.32)), setv("DodgeCD",add(timer(),0.7)), setv("RollEnd",add(timer(),0.22)),
                call("fx","ddust",V("PX"),V("PY"),0,V("PDir"))])]), setv("EdgeSp",0)]),
    # hit-stop: a landed hit freezes the player for ~2 frames so impacts feel heavy
    if_(and_(and_(eq(V("Paused"),0),gt(V("HP"),0)),gt(timer(),V("HitStopT"))),[
        setv("gDX",0), setv("gDY",0), setv("PMov",0),
        if_(mv("right arrow","d"),[chv("gDX",1)]), if_(mv("left arrow","a"),[chv("gDX",-1)]),
        if_(mv("up arrow","w"),[chv("gDY",1)]), if_(mv("down arrow","s"),[chv("gDY",-1)]),
        if_(not_(and_(eq(V("gDX"),0),eq(V("gDY"),0))),[
            ifelse(or_(eq(item("Settings",13),2),key("space")),[setv("gSpd",5)],[setv("gSpd",3.4)]),
            if_(not_(or_(eq(V("gDX"),0),eq(V("gDY"),0))),[setv("gSpd",mul(V("gSpd"),0.707))]),
            call("move player",mul(V("gDX"),V("gSpd")),mul(V("gDY"),V("gSpd"))), ifelse(gt(V("gSpd"),4),[setv("PMov",2)],[setv("PMov",1)]),
            ifelse(eq(V("gDX"),0),[ifelse(gt(V("gDY"),0),[setv("PDir",0)],[setv("PDir",180)])],
                   [setv("PDir",sub(90,mathop("atan",div(V("gDY"),V("gDX"))))), if_(lt(V("gDX"),0),[chv("PDir",180)])])]),
        # a click that closed a panel must not also swing the weapon
        if_(and_(or_(key("j"),and_(mousedown(),and_(gt(timer(),add(V("CloseT"),0.25)),gt(timer(),add(V("HoverT"),0.15))))),gt(timer(),V("NextAtk"))),[
            if_(mousedown(),[setv("gA",sub(add(mousex(),V("CamX")),V("PX"))), setv("gB",sub(add(mousey(),V("CamY")),V("PY"))),
                ifelse(eq(V("gA"),0),[ifelse(gt(V("gB"),0),[setv("PDir",0)],[setv("PDir",180)])],
                       [setv("PDir",sub(90,mathop("atan",div(V("gB"),V("gA"))))), if_(lt(V("gA"),0),[chv("PDir",180)])])]),
            call("player attack")]),
        if_(and_(key("k"),gt(timer(),V("NextSkill"))),[call("player skill")]),
        # dash i-frames, Observation dodges, Armament guard
        if_(and_(gt(V("PDmgIn"),0),lt(timer(),V("RipT"))),[setv("PDmgIn",0), setv("RipHit",1)]),
        if_(gt(V("PDmgIn"),0),[ifelse(lt(timer(),V("Invuln")),[setv("PDmgIn",0)],[
            ifelse(and_(eq(V("ObsOn"),1),gt(V("ObsDodge"),0)),[chv("ObsDodge",-1), setv("PDmgIn",0), setv("Invuln",add(timer(),0.45)),
                call("fx","after",V("PX"),V("PY"),0,V("PDir")), setv("gA",add(V("PDir"),mul(90,sub(mul(2,rnd(0,1)),1)))),
                repeat(4,[call("move player",mul(SIN(V("gA")),9),mul(COS(V("gA")),9))]),
                call("fx","dstreak",V("PX"),V("PY"),0,add(V("gA"),180)), call("fx","dodge",V("PX"),add(V("PY"),34),0,90)],[
            if_(eq(V("ArmOn"),1),[setv("PDmgIn",rround(mul(V("PDmgIn"),0.8)))])])])]),
        if_(gt(V("PDmgIn"),0),[chv("HP",mul(-1,V("PDmgIn"))), setv("PDmgIn",0), setv("LastHurt",timer()), setv("ComboN",0), setv("ComboT",-9),
            if_(eq(item("Settings",12),1),[setv("ShakeT",add(timer(),0.15))])]),
        if_(gt(timer(),add(V("LastHurt"),5)),[chv("HP",mul(V("MaxHP"),0.0015)), if_(gt(V("HP"),V("MaxHP")),[setv("HP",V("MaxHP"))])]),
        if_(lt(V("HP"),1),[setv("HP",0), setv("Busy",1), bcast("Player Died")]),
        # dash movement, energy regen, Haki timers
        if_(gt(V("DashN"),0),[call("move player",V("DashDX"),V("DashDY")), chv("DashN",-1)]),
        if_(lt(V("Energy"),V("MaxEnergy")),[chv("Energy",0.4), if_(gt(V("Energy"),V("MaxEnergy")),[setv("Energy",V("MaxEnergy"))])]),
        if_(and_(eq(V("ArmOn"),1),gt(timer(),V("ArmEnd"))),[setv("ArmOn",0), setv("ArmOffT",add(timer(),0.25)), setv("ArmCD",add(timer(),8))]),
        if_(and_(eq(V("ObsOn"),1),or_(gt(timer(),V("ObsEnd")),eq(V("ObsDodge"),0))),[setv("ObsOn",0), setv("ObsCD",add(timer(),18))])]),
    if_(gt(V("KillXP"),0),[call("add xp",V("KillXP")), setv("KillXP",0)]),
    if_(eq(V("NeedRecalc"),1),[call("recalc stats"), setv("NeedRecalc",0)]),
    # objective done -> report back to Captain Rook to collect the reward
    if_(and_(eq(V("QActive"),1),not_(lt(V("QProg"),item("QTarget",V("QStep"))))),[setv("QActive",2), setv("QProg",item("QTarget",V("QStep"))),
        call("notify",join("nc_",V("QStep")),2)]),
    # quest events -> notifications: accepted, progress (counts merge), newly available
    if_(and_(eq(V("QActive"),1),eq(V("LastQA"),0)),[call("notify",join("nq_",V("QStep")),1), setv("LastProg",V("QProg"))]),
    setv("LastQA",V("QActive")),
    if_(and_(eq(V("QActive"),1),not_(eq(V("QProg"),V("LastProg")))),[if_(gt(V("QProg"),V("LastProg")),[call("notify",join("np_",join(V("QStep"),join("_",V("QProg")))),0)]), setv("LastProg",V("QProg"))]),
    setv("gB",0), if_(and_(and_(eq(V("QActive"),0),lt(V("QStep"),4)),not_(lt(V("Level"),item("QLevel",V("QStep"))))),[setv("gB",1)]),
    if_(and_(eq(V("gB"),1),eq(V("LastAvail"),0)),[call("notify",join("nv_",V("QStep")),1)]), setv("LastAvail",V("gB")),
    # nearest NPC within reach
    # NearNPC = closest actor in E range (60 px); NameI = closest NPC within 180 px (the only nameplate shown)
    setv("NearNPC",0), setv("gA",3600), setv("NameI",0), setv("NameD",180*180), setv("gI",1), repeat(len(ACTORS),[
        setv("gB",add(sq(sub(item("NX",V("gI")),V("PX"))),sq(sub(item("NY",V("gI")),V("PY"))))),
        if_(and_(lt(V("gB"),V("gA")),or_(not_(eq(V("gI"),SEAL_I)),eq(V("ShuQ"),1))),[setv("NearNPC",V("gI")), setv("gA",V("gB"))]),
        if_(and_(not_(gt(V("gI"),NPC_COUNT)),lt(V("gB"),V("NameD"))),[setv("NameI",V("gI")), setv("NameD",V("gB"))]), chv("gI",1)]),
    # discoveries (4x a second): first visit -> notification + reward
    if_(gt(timer(),V("DiscT")),[setv("DiscT",add(timer(),0.25)), setv("gD",1), repeat(len(DISCOVERIES),[
        if_(and_(eq(item("Disc",V("gD")),0),lt(add(sq(sub(item("DiscX",V("gD")),V("PX"))),sq(sub(item("DiscY",V("gD")),V("PY")))),sq(item("DiscR",V("gD"))))),[
            replace("Disc",V("gD"),1), call("notify",join("nd_",V("gD")),1),
            if_(eq(item("DiscKind",V("gD")),"gold"),[chv("Gold",item("DiscAmt",V("gD")))]),
            if_(eq(item("DiscKind",V("gD")),"xp"),[call("add xp",item("DiscAmt",V("gD")))]),
            if_(eq(item("DiscKind",V("gD")),"point"),[chv("Points",item("DiscAmt",V("gD")))])]), chv("gD",1)])]),
    # bounties: progress cards while active, completion card when the target is met
    setv("gQ",1), repeat(3,[if_(and_(eq(item("BState",V("gQ")),1),not_(eq(item("BProg",V("gQ")),item("LastBP",V("gQ"))))),[
        ifelse(not_(lt(item("BProg",V("gQ")),item("BTarget",V("gQ")))),[replace("BProg",V("gQ"),item("BTarget",V("gQ"))), replace("BState",V("gQ"),2), call("notify",join("nbc_",V("gQ")),2)],
            [call("notify",join("nbp_",join(V("gQ"),join("_",item("BProg",V("gQ"))))),0)])]),
        replace("LastBP",V("gQ"),item("BProg",V("gQ"))), chv("gQ",1)]),
    # milestones (twice a second): unlock titles, keep the journal progress text current
    if_(gt(timer(),V("MileT")),[setv("MileT",add(timer(),0.5)), setv("DiscCount",0), setv("gI",1), repeat(len(DISCOVERIES),[chv("DiscCount",item("Disc",V("gI"))), chv("gI",1)])]+
        [ifelse(eq(item("Mile",k_+1),1),[replace("TextVal",18+k_,"done")],[replace("TextVal",18+k_,v_)]) for k_,v_ in enumerate(MILE_PROG)]+
        [if_(and_(eq(item("Mile",k_+1),0),c_),[replace("Mile",k_+1,1), call("notify","nm_%d"%(k_+1),1)]) for k_,c_ in enumerate(MILE_COND)]),
    # combo text + equipped title
    ifelse(and_(gt(V("ComboN"),1),lt(sub(timer(),V("ComboT")),2)),[replace("TextVal",16,V("ComboN"))],[replace("TextVal",16,""), if_(gt(sub(timer(),V("ComboT")),2),[setv("ComboN",0)])]),
    ifelse(gt(V("TitleSel"),0),[replace("TextVal",17,item("TitleNames",V("TitleSel")))],[replace("TextVal",17,"")]),
    # sold-out fruits come back after a while
    setv("gI",1), repeat(len(ITEMS),[if_(and_(eq(item("ItemStock",V("gI")),0),gt(timer(),item("RestockT",V("gI")))),
        [replace("ItemStock",V("gI"),item("StockMax",V("gI")))]), chv("gI",1)]),
    # camera: clamped to the map; inside Kade's house it locks on the room (the room fits the screen, and the
    # house sits near the world edge, where the clamp would push it off centre)
    ifelse(eq(V("InDoor"),1),[setv("CamX",RCX), setv("CamY",RCY)],[
    setv("CamX",V("PX")), if_(gt(V("CamX"),M.HW-SCR_HW),[setv("CamX",M.HW-SCR_HW)]), if_(lt(V("CamX"),SCR_HW-M.HW),[setv("CamX",SCR_HW-M.HW)]),
    setv("CamY",V("PY")), if_(gt(V("CamY"),M.HH-SCR_HH),[setv("CamY",M.HH-SCR_HH)]), if_(lt(V("CamY"),SCR_HH-M.HH),[setv("CamY",SCR_HH-M.HH)])]),
    call("roof check"),
    ifelse(eq(V("RoofOn"),1),[chv("RoofG",-11), if_(lt(V("RoofG"),ROOF_GHOST),[setv("RoofG",ROOF_GHOST)])],[chv("RoofG",11), if_(gt(V("RoofG"),100),[setv("RoofG",100)])]),
    # zone banner: the last matching zone in the list wins, so specific zones override the big village circle (zone 1)
    setv("ZoneNow",0), setv("gI",1), repeat(len(M.ZONES),[
        if_(lt(add(sq(sub(item("ZX",V("gI")),V("PX"))),sq(sub(item("ZY",V("gI")),V("PY")))),sq(item("ZR",V("gI")))),[setv("ZoneNow",V("gI"))]), chv("gI",1)]),
    if_(and_(not_(eq(V("ZoneNow"),V("ZoneLast"))),gt(V("ZoneNow"),0)),[setv("ZoneShow",V("ZoneNow")), setv("ZoneT",timer())]),
    setv("ZoneLast",V("ZoneNow")),
    # objective marker for the minimap
    ifelse(or_(eq(V("QActive"),1),and_(and_(eq(V("QActive"),0),lt(V("QStep"),4)),lt(V("Level"),item("QLevel",V("QStep"))))),[setv("ObjX",OBJ_CAMP[0]),setv("ObjY",OBJ_CAMP[1])],[
        ifelse(eq(V("QStep"),4),[setv("ObjX",OBJ_SHIP[0]),setv("ObjY",OBJ_SHIP[1])],[setv("ObjX",OBJ_ROOK[0]),setv("ObjY",OBJ_ROOK[1])])]),
    if_(lt(timer(),V("ShakeT")),[chv("CamX",rnd(-4,4)), chv("CamY",rnd(-4,4))]),
    if_(and_(eq(V("InDoor"),1),and_(lt(V("PY"),RCY-ROOM_HH+8),gt(V("PY"),RCY-ROOM_HH-40))),[call("leave house")]),
    # side quest cards: accepted, seal found, complete
    if_(gt(V("ShuQ"),V("LastShuQ")),[call("notify",join("ns_",V("ShuQ")),2), setv("LastShuQ",V("ShuQ"))]),
    # gear layer + HUD text
    setv("gItem",item("Equip",V("ActiveSlot"))),
    # ---- v0.12 sword state: active blade, move set for the Z X C V bar, pose for the Avatar sword layer
    setv("gS",item("SwOf",item("Equip",2))), if_(not_(eq(V("gS"),V("SwIdx"))),[setv("SwIdx",V("gS")), setv("SwStep",0),
        setv("gI",1), repeat(4,[replace("SwCD",V("gI"),0), chv("gI",1)])]),
    ifelse(and_(eq(V("ActiveSlot"),2),gt(V("SwIdx"),0)),[setv("MSet",add(4,V("SwIdx")))],[setv("MSet",V("FruitIdx"))]),
    setv("SwSpin",0),
    ifelse(eq(V("SwAway"),1),[setv("SwPose","e")],[setv("gP",div(sub(timer(),V("SwT0")),V("SwDur"))),
        ifelse(and_(gt(V("SwA"),0),lt(V("gP"),1)),[setv("gE",sub(1,mul(sub(1,V("gP")),sub(1,V("gP"))))),
            if_(eq(V("SwA"),1),[setv("gTh",sub(100,mul(200,V("gE"))))]), if_(eq(V("SwA"),2),[setv("gTh",add(-100,mul(200,V("gE"))))]),
            if_(eq(V("SwA"),4),[setv("gTh",sub(120,mul(240,V("gE"))))]), if_(eq(V("SwA"),5),[setv("gTh",sub(150,mul(270,V("gE"))))]),
            if_(gt(V("gTh"),120),[setv("gTh",120)]), if_(lt(V("gTh"),-120),[setv("gTh",-120)]),
            setv("SwPose",join("s",add(rround(div(add(V("gTh"),120),15)),1))),
            if_(eq(V("SwA"),3),[setv("SwPose",join("t",add(1,mathop("floor",mul(V("gE"),3.99)))))]),
            if_(eq(V("SwA"),6),[ifelse(eq(V("SwIdx"),4),[setv("SwPose","hg")],[setv("SwPose","hw")])]),
            if_(eq(V("SwA"),7),[setv("SwPose","s9"), setv("SwSpin",mul(V("gP"),720))])],[
            setv("SwA",0),
            ifelse(eq(V("PMov"),2),[setv("SwPose","r")],[ifelse(eq(V("PMov"),1),[setv("SwPose",join("w",add(1,mod(mathop("floor",mul(timer(),8)),4))))],[setv("SwPose","i")])])])]),
    ifelse(eq(V("ActiveSlot"),1),[setv("GearCos","g_fist")],[setv("GearCos",join("g_",V("gItem")))]),
    replace("TextVal",1,V("PlayerName")), replace("TextVal",2,join("Lv ",V("Level"))),
    replace("TextVal",3,join(mathop("ceiling",V("HP")),join("/",V("MaxHP")))), replace("TextVal",4,join(V("XP"),join(" / ",join(V("XPNeed")," XP")))),
    replace("TextVal",5,V("Gold")),
    ifelse(gt(V("QActive"),0),[replace("TextVal",6,join(V("QProg"),join("/",item("QTarget",V("QStep")))))],[replace("TextVal",6,"")]),
    ifelse(lt(sub(timer(),V("LevelT")),2.6),[ifelse(eq(V("Level"),3),[replace("TextVal",14,"ARMAMENT HAKI unlocked! Press F")],[
        ifelse(eq(V("Level"),6),[replace("TextVal",14,"OBSERVATION HAKI unlocked: Q")],[replace("TextVal",14,join("Level ",join(V("Level"),"   +3 stat points (P)")))])])],
        [replace("TextVal",14,"")]),
    replace("TextVal",15,join(mathop("floor",V("Energy")),join("/",V("MaxEnergy")))),
    replace("TextVal",7,join("Points: ",V("Points"))), replace("TextVal",13,join("Level ",V("Level"))),
    setv("gI",1), repeat(5,[replace("TextVal",add(7,V("gI")),item("Stats",V("gI"))), chv("gI",1)])])

st.script([recv("Player Died")]+toast("dead")+[wait(1.2), bwait("Fade Out"), setv("PX",SPAWN_PT[0]), setv("PY",SPAWN_PT[1]),
    setv("HP",V("MaxHP")), setv("PDmgIn",0), bcast("Player Respawn"), bwait("Fade In"), setv("Busy",0)])
st.script([recv("Turn In Quest"), if_(eq(V("QActive"),2),[call("complete quest")])])
st.script([recv("New Game"), call("new game"), setv("Mode","open"), bcast("Open Game")])
