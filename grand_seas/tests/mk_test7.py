import re
t=open('test6.js').read()
def R(a,b,n=1):
    global t
    assert t.count(a)==n,(a[:90],t.count(a)); t=t.replace(a,b)
R("counts.NPC===6&&","counts.NPC===21&&")
R("""  // movement + collision""","""  await npcTests();
  // movement + collision""")
R("goNear(-5,-335,0); check(g('NearNPC')==1,'near Captain Rook');","goNear(600,-935,0); check(g('NearNPC')==1,'near Captain Rook (harbor)');")
t=t.replace("goNear(-5,-335,0)","goNear(600,-935,0)")
R("check(g('ObjX')==-5,","check(g('ObjX')==600,")
R("""  await goNear(-440,-260,0); check(g('NearNPC')==2,'near Smith Hollis'); await press('e'); await waitFor(()=>g('UIMode')==='shop');
  check(g('ShopId')==1 && clones('Panel').length===11,'sword shop opens with 3 swords ('+clones('Panel').length+' parts)');""",
"""  await goNear(-372,-245,0); check(g('NearNPC')==8,'E range: at the Blade Stall'); await press('e'); await waitFor(()=>g('UIMode')==='shop');
  check(g('ShopId')==1 && clones('Panel').length===14,'E at the stand opens the Blade Stall ('+clones('Panel').length+' parts)');""")
R("""  await goNear(120,-390,0); await press('e'); await waitFor(()=>g('UIMode')==='shop');""","""  await goNear(300,-520,0); await clickActor('stand',10); await waitFor(()=>g('UIMode')==='shop');""")
R("""  await goNear(-800,380,0); await press('e'); await waitFor(()=>g('UIMode')==='shop'); check(g('ShopId')==2,'fighting style shop opens'); await press('m');""",
  """  await goNear(-700,300,0); await clickActor('stand',9); await waitFor(()=>g('UIMode')==='shop'); check(g('ShopId')==2,'fighting style shop opens'); await press('m');""")
R("""await goNear(680,-1100,180); check(g('NearNPC')==5,'at the dock');""","""await goNear(680,-1110,180); check(g('NearNPC')==7,'at the sloop');""")
R("""check(g('DialogId')==='sail','ship offers to set sail');""","""check(g('DialogId')==='hale_sail','Hale offers to set sail');""")
R("""ls('MoveCD',3,now()+30); s('Gold',9999); await goNear(120,-390,0); await press('e'); await waitFor(()=>g('UIMode')==='shop');""",
  """ls('MoveCD',3,now()+30); s('Gold',9999); await goNear(300,-520,0); await clickActor('stand',10); await waitFor(()=>g('UIMode')==='shop');""")
R("""cn(clones('NPC').find(t=>lv(t,'Idx')==5&&lv(t,'Part')==='npc'))==='ship'""","""cn(clones('NPC').find(t=>lv(t,'Idx')==7&&lv(t,'Part')==='npc'))==='ship'""")
R("""const cl=clones('Panel').find(t=>lv(t,'Part')==='close');""","""const cl=clones('Panel').find(t=>lv(t,'Part')==='leave');""")
R("""4 shop rows + Close fit""","""4 shop rows + Leave fit""")
R("""(async()=>{""",open('npc.js').read()+"""
(async()=>{""")
open('test7.js','w').write(t)
