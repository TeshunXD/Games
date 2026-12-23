t=open('test5.js').read()
def R(a,b,n=1):
    global t
    assert t.count(a)==n,(a[:90],t.count(a)); t=t.replace(a,b)
# frame-accurate stepping: behave like the real renderer (one loop iteration per frame per thread)
R("""await vm.loadProject(fs.readFileSync(process.argv[2])); vm.start();""",
  """await vm.loadProject(fs.readFileSync(process.argv[2]));
  { const sq=vm.runtime.sequencer, o=sq.stepThread.bind(sq); sq.stepThread=th=>{ o(th); if(FRAME) vm.runtime.redrawRequested=true; }; } vm.start();""")
R("""counts.Avatar===4&&counts.HUD===18&&counts.Glyph===97""","""counts.Avatar===6&&counts.HUD===33&&counts.Glyph===106""")
R("""await press('c'); await waitFor(()=>g('UIMode')==='stats');
  check(g('UIMode')==='stats' && clones('Panel').length===17,'C opens stats panel""","""await press('p'); await waitFor(()=>g('UIMode')==='stats');
  check(g('UIMode')==='stats' && clones('Panel').length===17,'P opens stats panel""")
R("""=== 97,'HUD text survives""".replace("=== 97","===97"),"""===106,'HUD text survives""")
R("""await press('c'); await sleep(250); while""","""await press('p'); await sleep(250); while""")
R("""check(Number(g('LevelT'))>0 && li('TextVal',14).startsWith('Level '),""","""check(Number(g('LevelT'))>0 && (li('TextVal',14).startsWith('Level ')||li('TextVal',14).startsWith('ARMAMENT')),""")
R("""check(g('QStep')==4 && g('ToastMsg')==='shipdone','reward: ship unlocked');""","""check(g('QStep')==4 && g('ToastMsg')==='conqdone','reward: ship unlocked + Conqueror\\'s Haki awakened');""")
R("""check(li('Owned',6)==1 && li('Equip',3)==6 && g('ActiveSlot')==3 && g('Gold')==2300,'click BUY Spark Fruit');
  s('Gold',100); click(clones('Panel').find(t=>lv(t,'Part')==='btn'&&lv(t,'Idx')==2)); await sleep(150);
  check(li('Owned',7)==0 && g('ToastMsg')==='nogold','cannot afford Gust Fruit');""",
"""check(li('Owned',6)==1 && li('Equip',3)==6 && g('ActiveSlot')==3 && g('Gold')==2300 && g('FruitIdx')==3,'click BUY Volt Fruit (fruit index '+g('FruitIdx')+')');
  check(clones('Panel').filter(t=>lv(t,'Part')==='row').map(cn).join(',')==='srow_6,srow_9,srow_10,srow_7','fruit dealer rows: Volt, Ember, Pebble, Gust');
  { const ys=clones('Panel').filter(t=>lv(t,'Part')==='rowsel').map(t=>t.y); const cl=clones('Panel').find(t=>lv(t,'Part')==='close');
    check(ys.length===4 && Math.min(...ys)-33>cl.y+17 && cl.y-17>-205 && Math.max(...ys)+33<160,'4 shop rows + Close fit inside the panel (rows '+ys.join(',')+' close '+cl.y+')'); }
  s('Gold',100); click(clones('Panel').find(t=>lv(t,'Part')==='btn'&&lv(t,'Idx')==2)); await sleep(150);
  check(li('Owned',9)==0 && g('ToastMsg')==='nogold','cannot afford Ember Fruit');""")
R("""  s('NextSkill',0); await press('k'); await sleep(100); check(g('NextSkill')>0,'K skill fires (Triple Bolt)');""",
  """  s('NextSkill',0); await press('k'); await sleep(100); check(g('ToastMsg')==='fruitkeys','K on the fruit slot points to Z X C V');
  FRAME=true; await abilities(); FRAME=false;""")
R("""code.startsWith('SC2|Teshun|') && code.split('|').length===33""","""code.startsWith('SC3|Teshun|') && code.split('|').length===35""")
R("""L('Owned').join(',')==='1,0,0,1,1,1,0,0' &&""","""L('Owned').join(',')==='1,0,0,1,1,1,0,0,0,0' &&""")
# SC2 compatibility: build a valid v0.6 code
R("""  // Story Mode + Credits""","""  { const f=['SC2','Teshun',1,1,2,1,1,2,9,30,3,0,1,2,0,4,800,1,0,0,1,0,0,1,1,1,4,7,3,3,1,0];
    let a=0; for(let i=3;i<=32;i++) a=(a+Math.round(Number(f[i-1]))*i)%9973; const sc2=f.join('|')+'|'+a;
    await press('m'); await waitFor(()=>g('UIMode')==='pause'); await sleep(250); s('PanelSel',3); await press('Enter'); await waitFor(()=>g('GameState')==='menu'&&g('Busy')==0);
    s('MenuSel',3); await sleep(60); await press('Enter'); await sleep(300); vm.runtime.emit('ANSWER',sc2);
    await waitFor(()=>g('GameState')==='game' && g('Busy')==0);
    check(String(g('Level'))==='9' && L('Owned').join(',')==='1,0,0,1,0,0,1,1,0,0' && L('Equip').join(',')==='1,4,7' && String(g('QStep'))==='3' && g('FruitIdx')==1,
      'v0.6 SC2 save code loads into v0.7 (Owned '+L('Owned').join(',')+', Gust fruit index '+g('FruitIdx')+')'); }
  // Story Mode + Credits""")
ABIL='let FRAME=false;\n'+open('abilities.js').read()
R("""(async()=>{""",ABIL+"""
(async()=>{""")
open('test6.js','w').write(t)
