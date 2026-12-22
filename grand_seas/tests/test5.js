const VM = require('scratch-vm'); const fs = require('fs');
const vm = new VM(); vm.setCompatibilityMode(true);
const sleep = ms => new Promise(r=>setTimeout(r,ms));
const st = ()=>vm.runtime.getTargetForStage();
const V = n => { const v=Object.values(st().variables).find(v=>v.name===n); if(!v) throw 'novar '+n; return v; };
const g = n => V(n).value; const s=(n,x)=>{V(n).value=x;};
const L = n => g(n); const li=(n,i)=>g(n)[i-1]; const ls=(n,i,x)=>{g(n)[i-1]=x;};
const sp = n => vm.runtime.targets.filter(t=>t.sprite && t.sprite.name===n);
const clones = n => sp(n).filter(t=>!t.isOriginal);
const lv=(t,n)=>t.lookupVariableByNameAndType(n).value;
const cn=t=>t.getCostumes()[t.currentCostume].name;
const down=k=>vm.postIOData('keyboard',{key:k,isDown:true}); const up=k=>vm.postIOData('keyboard',{key:k,isDown:false});
const press=async(k,ms=100)=>{down(k); await sleep(ms); up(k); await sleep(100);};
const click=t=>vm.runtime.startHats('event_whenthisspriteclicked',null,t);
let fail=0; const check=(c,m)=>{console.log((c?'PASS ':'FAIL ')+m); if(!c) fail++;};
const waitFor=async(f,ms=8000)=>{const t0=Date.now(); while(Date.now()-t0<ms){ if(f()) return true; await sleep(50);} return false;};
const goNear=async(x,y,dir=90)=>{ s('PX',x); s('PY',y); s('PDir',dir); await sleep(120); };
// fight: stand next to enemy slot i and attack until dead
const killSlot=async(i,maxMs=15000)=>{ const t0=Date.now();
  while(Date.now()-t0<maxMs){ if(li('EAlive',i)!=1){ return true; }
    const ex=li('EX',i), ey=li('EY',i); s('PX',ex-26); s('PY',ey); s('PDir',90); s('HP',g('MaxHP'));
    down('j'); await sleep(60); }
  up('j'); return li('EAlive',i)!=1; };
(async()=>{
  const errs=[]; vm.runtime.on('RUNTIME_ERROR', e=>errs.push(e));
  await vm.loadProject(fs.readFileSync(process.argv[2])); vm.start(); vm.greenFlag(); await sleep(2200);
  check(g('GameState')==='menu','boot to menu');
  s('MenuSel',2); await sleep(60); await press('Enter'); await waitFor(()=>g('GameState')==='creator' && g('Busy')==0);
  check(g('GameState')==='creator' && clones('Avatar').length===4,'Open Seas -> creator with avatar preview');
  ls('Look',6,2); s('PlayerName','Teshun'); await sleep(100);
  check(cn(clones('Avatar').find(t=>lv(t,'Layer')==3))==='g_4','creator gear shows Swordsman cutlass');
  click(clones('Button').find(t=>cn(t)==='sail')); await waitFor(()=>g('GameState')==='game' && g('Busy')==0);
  await sleep(600);
  check(g('GameState')==='game','Set Sail -> game');
  check(li('Owned',4)==1 && li('Equip',2)==4 && g('ActiveSlot')==2 && g('Gold')==50,'Swordsman starts with Rusty Cutlass, slot 2, 50 Gold');
  const counts={Map:clones('Map').length,NPC:clones('NPC').length,Enemy:clones('Enemy').length,Avatar:clones('Avatar').length,HUD:clones('HUD').length,Glyph:clones('Glyph').length};
  check(counts.Map===12&&counts.NPC===6&&counts.Enemy===28&&counts.Avatar===4&&counts.HUD===18&&counts.Glyph===97,'world built '+JSON.stringify(counts)+' total clones '+vm.runtime._cloneCounter);
  check(L('EAlive').slice(0,13).every(x=>x==1) && li('EAlive',14)==0,'bandits+raiders spawned, chief hidden: '+L('EAlive').join(''));
  // movement + collision: walk into the fountain from the south
  await goNear(-100,-380,0); down('w'); await sleep(1500); up('w');
  check(g('PY')< -290-9 && g('PY')>-380,'walking north stops at the fountain (PY='+Math.round(g('PY'))+')');
  // HUD text
  check(li('TextVal',1)==='Teshun' && li('TextVal',2)==='Lv 1','HUD text: '+li('TextVal',1)+' / '+li('TextVal',2));
  const nameGlyphs=clones('Glyph').filter(t=>lv(t,'Slot')==1&&t.visible).map(cn).join('');
  check(nameGlyphs==='c_Tc_ec_sc_hc_uc_n','name drawn by glyph clones ('+nameGlyphs+')');
  // zones + far-away bandits
  await goNear(900,450,90); await sleep(200); check(g('ZoneShow')==2,'zone banner: Bandit Camp');
  await goNear(-100,-330,0); await sleep(200); check(g('ZoneShow')==1,'zone banner: Driftwood Village');
  { const plaza=[-100,-250]; const near=[1,2,3,4,5,6,7,8].map(j=>Math.hypot(li('ESX',j)-plaza[0],li('ESY',j)-plaza[1])); check(Math.min(...near)>850,'bandits spawn far from town (closest '+Math.round(Math.min(...near))+'px)'); }
  // Quest 1
  await goNear(-5,-335,0); check(g('NearNPC')==1,'near Captain Rook');
  check(cn(clones('HUD').find(t=>lv(t,'Part')==='quest'))==='q_rook','tracker says talk to Rook');
  await press('e'); await waitFor(()=>g('UIMode')==='dialog');
  check(g('UIMode')==='dialog' && g('DialogId')==='q1','E opens BANDIT BEATER offer');
  await sleep(250); await press('Enter'); await sleep(200);
  check(g('QActive')==1 && g('UIMode')==='','Enter accepts quest');
  let gold0=Number(g('Gold'));
  { const bars=clones('Enemy').filter(t=>lv(t,'Role')==='bar'); await sleep(200);
    const idle=[1,2,3,4,5,6,7,8].filter(j=>{const b=clones('Enemy').find(t=>lv(t,'Role')==='body'&&lv(t,'Slot')==j); return lv(b,'Aggro')==0 && Number(lv(b,'HP'))==Number(lv(b,'MaxH'));});
    check(idle.length>0 && idle.every(j=>li('EBar',j)==0 && !bars.find(b=>lv(b,'Slot')==j).visible),'calm, unhurt bandits hide their health bars ('+idle.length+' checked)'); }
  { const i=1; const body=clones('Enemy').find(t=>lv(t,'Role')==='body'&&lv(t,'Slot')==i);
    s('PX',li('EX',i)-26); s('PY',li('EY',i)); s('PDir',90); s('NextAtk',0); await press('j',40); await sleep(150);
    check(lv(body,'Aggro')==1 && li('EBar',i)==1,'hit bandit shows its health bar');
    check(Number(lv(body,'HP'))<45,'hit damages bandit (HP '+lv(body,'HP')+')'); }
  for(let k=0;k<5;k++){ const i=[1,2,3,4,5,6,7,8].find(j=>li('EAlive',j)==1); await killSlot(i); await sleep(80); }
  up('j'); await sleep(400);
  check(g('QStep')==1 && g('QActive')==2 && g('QProg')==5,'5 bandits -> objective done, return to Rook (QActive '+g('QActive')+')');
  check(cn(clones('HUD').find(t=>lv(t,'Part')==='quest'))==='q_ready' && li('TextVal',6)==='5/5','tracker: RETURN TO CAPTAIN ROOK 5/5');
  check(g('ObjX')==-5,'minimap star points back to Rook');
  const goldPre=Number(g('Gold'));
  await goNear(-5,-335,0); await press('e'); await waitFor(()=>g('UIMode')==='dialog');
  check(g('DialogId')==='turnin1','Rook turn-in dialog'); await sleep(250); await press('Enter'); await sleep(300);
  check(g('QStep')==2 && g('QActive')==0,'reward collected -> next quest unlocked');
  check(Number(g('Gold'))===goldPre+350,'Gold +350 on turn-in ('+goldPre+' -> '+g('Gold')+')');
  check(Number(g('LevelT'))>0 && li('TextVal',14).startsWith('Level '),'level-up banner: '+li('TextVal',14));
  check(clones('HUD').find(t=>lv(t,'Part')==='lvlup').visible,'LEVEL UP banner shown');
  check(/^\d+ \/ \d+ XP$/.test(li('TextVal',4)),'readable XP text: '+li('TextVal',4));
  check(clones('HUD').find(t=>lv(t,'Part')==='pts').visible,'stat points reminder visible');
  check(g('Level')>=3,'Level '+g('Level')+' (XP '+g('XP')+'/'+g('XPNeed')+'), points '+g('Points'));
  // stats panel
  await press('c'); await waitFor(()=>g('UIMode')==='stats');
  check(g('UIMode')==='stats' && clones('Panel').length===17,'C opens stats panel ('+clones('Panel').length+' parts)');
  const pts=g('Points'); s('PanelSel',2); await sleep(250); await press('Enter'); await sleep(150);
  check(li('Stats',2)==1 && g('Points')==pts-1,'Enter adds Defense point');
  await sleep(100); check(g('MaxHP')==100+8*(g('Level')-1)+10,'MaxHP recalculated '+g('MaxHP'));
  click(clones('Panel').find(t=>lv(t,'Part')==='plus'&&lv(t,'Idx')==3)); await sleep(150);
  check(li('Stats',3)==1,'click + adds Sword point');
  while(g('Points')>0){ s('PanelSel',3); await press('Enter'); await sleep(60);} 
  await press('m'); await sleep(250); check(g('UIMode')==='' && clones('Panel').length===0,'M closes stats');
  check(clones('Glyph').filter(t=>lv(t,'Group')==='hud').length===97,'HUD text survives opening/closing a panel ('+clones('Glyph').filter(t=>lv(t,'Group')==='hud').length+')');
  // Quest 2
  await goNear(-5,-335,0); await press('e'); await waitFor(()=>g('UIMode')==='dialog');
  check(g('DialogId')==='q2','Rook offers CAMP CLEANUP at Lv3+'); await sleep(250); await press('Enter'); await sleep(150);
  for(let k=0;k<8;k++){ const i=[9,10,11,12,13,1,2,3,4,5,6,7,8].find(j=>li('EAlive',j)==1); await killSlot(i); await sleep(60); }
  up('j'); await sleep(400);
  check(g('QActive')==2,'8 bandits/raiders -> objective done (raiders counted)');
  await goNear(-5,-335,0); await press('e'); await waitFor(()=>g('UIMode')==='dialog'); check(g('DialogId')==='turnin2','turn-in 2');
  await sleep(250); await press('Enter'); await sleep(300); check(g('QStep')==3 && g('QActive')==0,'quest 2 reward collected');
  { const i=2; const body=clones('Enemy').find(t=>lv(t,'Role')==='body'&&lv(t,'Slot')==i);
    const setL=(n,x)=>{body.lookupVariableByNameAndType(n).value=x;};
    setL('X',560); setL('Y',-250); setL('HX',560); setL('HY',-250); setL('State','chase'); setL('Aggro',1);
    let minD=9999; const t0=Date.now(); while(Date.now()-t0<2500){ s('PX',-100); s('PY',-250); s('HP',g('MaxHP')); minD=Math.min(minD,Math.hypot(lv(body,'X')+100,lv(body,'Y')+250)); await sleep(20);} 
    check(minD>=640,'bandit stops at the village edge (closest '+Math.round(minD)+'px from plaza)'); 
    setL('HX',li('ESX',i)); setL('HY',li('ESY',i)); setL('State','return'); setL('Aggro',0); }
  // level gate for Q3
  s('Level',4); s('XP',0); await goNear(-5,-335,0); await press('e'); await waitFor(()=>g('UIMode')==='dialog');
  check(g('DialogId')==='lock3','Level gate: Rook asks for Level 6'); await sleep(250); await press('Enter'); await sleep(150);
  s('KillXP',2000); await sleep(200); check(g('Level')>=6,'XP -> Level '+g('Level'));
  await press('c'); await sleep(250); while(g('Points')>0){ s('PanelSel',3); await press('Enter'); await sleep(40);} await press('m'); await sleep(250);
  await goNear(-5,-335,0); await press('e'); await waitFor(()=>g('UIMode')==='dialog'); await sleep(250); await press('Enter'); await sleep(300);
  check(g('QActive')==1 && g('QStep')==3,'THE CHIEF\'S ORDERS accepted');
  await waitFor(()=>li('EAlive',14)==1,3000);
  check(li('EAlive',14)==1 && g('ToastMsg')==='chief','Bandit Chief spawns + toast');
  // let the chief attack to see both patterns
  const chief=clones('Enemy').find(t=>lv(t,'Role')==='body'&&lv(t,'Slot')==14);
  const seen=new Set(); let t0=Date.now(); const fxSeen=new Set();
  while(Date.now()-t0<14000 && !['hwind','cwind'].every(x=>seen.has(x))){ seen.add(lv(chief,'State')); s('HP',g('MaxHP')); s('PX',890); s('PY',440);
     clones('Fx').forEach(t=>fxSeen.add(lv(t,'K'))); await sleep(25);} 
  check(['hwind','cwind'].every(x=>seen.has(x)) && !seen.has('swind') && fxSeen.has('arc') && fxSeen.has('line'),'Chief: Heavy Swing + Charge with red telegraphs: '+[...seen].join(',')+' fx:'+[...fxSeen].join(','));
  check(Number(lv(chief,'MaxH'))===450,'Chief has 450 HP');
  check(g('BossOn')==1 && cn(clones('HUD').find(t=>lv(t,'Part')==='boss')).startsWith('bb_'),'boss bar shown');
  { const goldB=Number(g('Gold'));
    await killSlot(14,40000); up('j'); await sleep(500);
    check(Number(li('ETGold',3))===500 && Number(li('ETXP',3))===250 && Number(g('Gold'))-goldB>=500,'Chief pays 250 XP + 500 Gold (+'+(Number(g('Gold'))-goldB)+' Gold incl. stray bandits)'); }
  check(g('QActive')==2 && g('QStep')==3,'Chief defeated -> return to Rook');
  await goNear(-5,-335,0); await press('e'); await waitFor(()=>g('UIMode')==='dialog'); check(g('DialogId')==='turnin3','turn-in 3');
  await sleep(250); await press('Enter'); await sleep(300);
  check(g('QStep')==4 && g('ToastMsg')==='shipdone','reward: ship unlocked');
  check(cn(clones('NPC').find(t=>lv(t,'Idx')==5&&lv(t,'Part')==='npc'))==='ship','ship sprite unlocked');
  // shops
  s('Gold',5000);
  await goNear(-440,-260,0); check(g('NearNPC')==2,'near Smith Hollis'); await press('e'); await waitFor(()=>g('UIMode')==='shop');
  check(g('ShopId')==1 && clones('Panel').length===11,'sword shop opens with 3 swords ('+clones('Panel').length+' parts)');
  check(clones('Panel').filter(t=>lv(t,'Part')==='row').map(cn).join(',')==='srow_4,srow_8,srow_5','rows: Rusty, Sailor\'s Cutlass, Steel Saber');
  s('Gold',1000); await sleep(250); await press('ArrowDown'); await press('Enter'); await sleep(150);
  check(li('Owned',8)==1 && li('Equip',2)==8 && Number(g('Gold'))===0 && g('GearCos')==='g_8','buy + equip Sailor\'s Cutlass for 1,000 Gold');
  check(cn(clones('HUD').find(t=>lv(t,'Part')==='slot'&&lv(t,'Idx')==2))==='w2_8_1','weapon slot shows the Sailor\'s Cutlass');
  s('Gold',5000); await press('ArrowDown'); await press('Enter'); await sleep(150);
  check(li('Owned',5)==1 && li('Equip',2)==5 && g('Gold')==3500,'buy Steel Saber (1500)');
  s('PanelSel',1); await press('Enter'); await sleep(150); check(li('Equip',2)==4 && g('Gold')==3500,'re-equip owned Rusty Cutlass free');
  await press('e'); await sleep(250); check(g('UIMode')==='','E closes shop');
  await goNear(120,-390,0); await press('e'); await waitFor(()=>g('UIMode')==='shop');
  check(g('ShopId')==3,'fruit dealer opens'); await sleep(250);
  click(clones('Panel').find(t=>lv(t,'Part')==='btn'&&lv(t,'Idx')==1)); await sleep(150);
  check(li('Owned',6)==1 && li('Equip',3)==6 && g('ActiveSlot')==3 && g('Gold')==2300,'click BUY Spark Fruit');
  s('Gold',100); click(clones('Panel').find(t=>lv(t,'Part')==='btn'&&lv(t,'Idx')==2)); await sleep(150);
  check(li('Owned',7)==0 && g('ToastMsg')==='nogold','cannot afford Gust Fruit');
  await press('m'); await sleep(250);
  await goNear(-800,380,0); await press('e'); await waitFor(()=>g('UIMode')==='shop'); check(g('ShopId')==2,'fighting style shop opens'); await press('m'); await sleep(250);
  // fruit projectile damages an enemy
  const b=[1,2,3,4,5,6,7,8].find(j=>li('EAlive',j)==1); s('PX',li('EX',b)-120); s('PY',li('EY',b)); s('PDir',90);
  const hp0=lv(clones('Enemy').find(t=>lv(t,'Role')==='body'&&lv(t,'Slot')==b),'HP');
  await press('j',60); await sleep(50);
  let sawBolt=false; const ks=new Set(); for(let q=0;q<30;q++){ clones('Fx').forEach(t=>ks.add(lv(t,'K'))); if(clones('Fx').some(t=>lv(t,'K')==='p6')) sawBolt=true; await sleep(30);}
  const hp1=lv(clones('Enemy').find(t=>lv(t,'Role')==='body'&&lv(t,'Slot')==b),'HP');
  check((hp1<hp0 || li('EAlive',b)!=1),'Spark bolt flies and hits (HP '+hp0+' -> '+hp1+') fx seen: '+[...ks].join(','));
  s('NextSkill',0); await press('k'); await sleep(100); check(g('NextSkill')>0,'K skill fires (Triple Bolt)');
  // ship
  await goNear(680,-1100,180); check(g('NearNPC')==5,'at the dock'); await press('e'); await waitFor(()=>g('UIMode')==='dialog');
  check(g('DialogId')==='sail','ship offers to set sail'); await sleep(250); await press('Enter'); await waitFor(()=>g('UIMode')==='sail');
  check(g('UIMode')==='sail','sailing placeholder screen'); await sleep(250); await press('Enter'); await sleep(250);
  check(g('UIMode')==='','return to Driftwood Cay');
  // death + respawn
  s('PX',0); s('PY',0); s('PDmgIn',9999); await waitFor(()=>g('Busy')==1,2000); await waitFor(()=>g('Busy')==0,6000);
  check(g('HP')==g('MaxHP') && g('PX')==-100,'death -> respawn in village with full HP');
  // save code round trip
  const snap={lv:String(g('Level')),xp:String(g('XP')),gold:String(g('Gold')),stats:L('Stats').join(','),owned:L('Owned').join(','),equip:L('Equip').join(','),q:String(g('QStep')),name:g('PlayerName'),look:L('Look').join(',')};
  await press('m'); await waitFor(()=>g('UIMode')==='pause'); check(clones('Panel').length===4,'M opens pause menu');
  await sleep(250); s('PanelSel',2); await press('Enter'); await waitFor(()=>g('UIMode')==='save');
  const code=li('SaveCode',1); check(typeof code==='string' && code.startsWith('SC2|Teshun|') && code.split('|').length===33,'save code: '+code);
  await sleep(300); const mon=vm.runtime._monitorState.find(m=>m.get('opcode')==='data_listcontents'); check(mon && mon.get('visible'),'save code list box shown');
  await press('Enter'); await waitFor(()=>g('UIMode')==='');
  await press('m'); await waitFor(()=>g('UIMode')==='pause'); await sleep(250); s('PanelSel',3); await press('Enter');
  await waitFor(()=>g('GameState')==='menu' && g('Busy')==0);
  check(g('GameState')==='menu' && clones('Enemy').length===0 && clones('Glyph').length===0,'Main Menu from pause, game clones removed');
  // wipe state then load
  s('Level',1); s('Gold',0); s('PlayerName','x'); s('QStep',1);
  s('MenuSel',3); await sleep(60); await press('Enter'); await sleep(300);
  vm.runtime.emit('ANSWER','junk|code'); await sleep(600);
  check(g('GameState')==='menu' && g('MenuToast')==='bad','invalid code rejected');
  const bad=code.replace('|'+snap.gold+'|','|'+(Number(snap.gold)+999999)+'|');
  s('MenuSel',3); await sleep(1500); await press('Enter'); await sleep(300); vm.runtime.emit('ANSWER',bad); await sleep(600);
  check(g('GameState')==='menu','tampered Gold rejected by checksum');
  await sleep(1500); await press('Enter'); await sleep(300); vm.runtime.emit('ANSWER',code); 
  await waitFor(()=>g('GameState')==='game' && g('Busy')==0);
  const now={lv:String(g('Level')),xp:String(g('XP')),gold:String(g('Gold')),stats:L('Stats').join(','),owned:L('Owned').join(','),equip:L('Equip').join(','),q:String(g('QStep')),name:g('PlayerName'),look:L('Look').join(',')};
  check(JSON.stringify(now)===JSON.stringify(snap),'load restores everything: '+JSON.stringify(now));
  check(clones('Enemy').length===28 && li('EAlive',14)==1,'after load: world rebuilt, Chief farmable post-quest');
  await press('m'); await waitFor(()=>g('UIMode')==='pause'); await sleep(250); s('PanelSel',3); await press('Enter'); await waitFor(()=>g('GameState')==='menu'&&g('Busy')==0);
  s('MenuSel',3); await sleep(60); await press('Enter'); await sleep(300); vm.runtime.emit('ANSWER','SC1|Teshun|1|1|2|1|1|2|12|40|6|0|1|32|0|0|112|1|0|0|1|1|1|0|1|4|6|3|4|0|1|3591');
  await waitFor(()=>g('GameState')==='game' && g('Busy')==0);
  check(g('GameState')==='game' && String(g('Level'))==='12' && L('Owned').join(',')==='1,0,0,1,1,1,0,0' && L('Equip').join(',')==='1,4,6','old SC1 save code still loads (Owned '+L('Owned').join(',')+')');
  // Story Mode + Credits
  await press('m'); await waitFor(()=>g('UIMode')==='pause'); await sleep(250); s('PanelSel',3); await press('Enter'); await waitFor(()=>g('GameState')==='menu'&&g('Busy')==0);
  s('MenuSel',1); await sleep(60); await press('Enter'); await sleep(200);
  const toastC=clones('MainMenu').find(t=>lv(t,'Part')==='toast'); check(toastC.visible && cn(toastC)==='toast_soon','Story Mode shows coming soon');
  await sleep(1600); s('MenuSel',5); await sleep(60); await press('Enter'); await sleep(200); check(cn(toastC)==='toast_credits'&&toastC.visible,'Credits card');
  check(errs.length===0,'no runtime errors '+errs.slice(0,3).join(' | '));
  console.log(fail? fail+' FAILURES':'ALL PASS'); process.exit(0);
})();
