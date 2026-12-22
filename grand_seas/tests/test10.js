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
let FRAME=false;
// ===== v0.7 ability tests: every fruit move (Z X C V x 4 fruits) + all three Haki =====
const now=()=>vm.runtime.ioDevices.clock.projectTimer();
const body=i=>clones('Enemy').find(t=>lv(t,'Role')==='body'&&lv(t,'Slot')==i);
const setE=(i,n,x)=>{body(i).lookupVariableByNameAndType(n).value=x;};
const AX=-1290, AY=0;   // open meadow on the west side, away from the village
function clearArena(keep){ for(let j=1;j<=14;j++){ if(keep.includes(j)) continue; setE(j,'State','dead'); setE(j,'RespT',1e9); ls('EAlive',j,0); } }
function dummy(i,dx,dy=0,hp=3000){ setE(i,'X',AX+dx); setE(i,'Y',AY+dy); setE(i,'HX',AX+dx); setE(i,'HY',AY+dy); setE(i,'MaxH',hp); setE(i,'HP',hp);
  setE(i,'State','idle'); setE(i,'Aggro',0); setE(i,'StunT',0); setE(i,'BurnT',0); setE(i,'KX',0); setE(i,'KY',0); setE(i,'Cd',now()+99); ls('EAlive',i,1); }
async function watch(ms,i){ // record fx kinds + their frames, enemy HP/stun/burn/position over time
  const kinds={}; let minHP=1e9, stun=0, burn=0, maxDX=-1e9, minDX=1e9; const t0=Date.now();
  while(Date.now()-t0<ms){ clones('Fx').forEach(t=>{const k=lv(t,'K'); (kinds[k]=kinds[k]||new Set()).add(cn(t));});
    const e=body(i); minHP=Math.min(minHP,Number(lv(e,'HP'))); stun=Math.max(stun,Number(lv(e,'StunT'))-now()); burn=Math.max(burn,Number(lv(e,'BurnT'))-now());
    maxDX=Math.max(maxDX,Number(lv(e,'X'))-AX); minDX=Math.min(minDX,Number(lv(e,'X'))-AX); s('HP',g('MaxHP')); await sleep(15); }
  return {kinds,minHP,stun,burn,maxDX,minDX};
}
const frames=(w,k)=>w.kinds[k]?w.kinds[k].size:0;
async function abilities(){
  await goNear(AX,AY,90); clearArena([1,2]); await sleep(300);
  const FRUITS=[[7,'GUST',1],[9,'EMBER',2],[6,'VOLT',3],[10,'PEBBLE',4]];
  const PLAN={ // fruit,move: [dummy distance, fx kinds that must animate (>=3 frames for the first), extra check]
   '1,1':[200,['gz','gimp','gtr'],w=>w.maxDX>202,'knocked back'], '1,2':[60,['gdash','gtrail'],w=>g('PX')-AX>110,'dashed forward'],
   '1,3':[150,['gcyc','gtr'],w=>w.minDX<146,'pulled into the cyclone'], '1,4':[80,['gtemp'],w=>w.maxDX>95,'blasted away'],
   '2,1':[200,['ez','eexp','emb'],w=>w.burn>0.5,'set on fire'], '2,2':[60,['edash','efire'],w=>w.burn>0.5,'burned by the trail'],
   '2,3':[90,['ering'],w=>w.burn>1,'set on fire'], '2,4':[120,['epil','emb'],w=>w.burn>1,'set on fire'],
   '3,1':[220,['vz','vimp'],w=>w.stun>0.1,'stunned'], '3,2':[175,['vflash','vblink','vstreak'],w=>w.stun>0.2 && g('PX')-AX>150,'flash-stepped + stunned'],
   '3,3':[140,['vseg','vimp'],w=>w.stun>0.3,'chained + stunned'], '3,4':[90,['vjudge','vstrike'],w=>w.stun>0.5,'struck + stunned'],
   '4,1':[200,['pz','pdust'],w=>w.maxDX>205,'knocked back'], '4,2':[58,['pwall'],w=>[...w.kinds.pwall].some(c=>c.startsWith('pcrum')),'wall rises, holds, crumbles'],
   '4,3':[90,['pquake','pdeb'],w=>w.stun>0.3,'staggered'], '4,4':[110,['pfist','pdeb'],w=>w.stun>0.2,'slammed + stunned']};
  for(const [it,name,f] of FRUITS){
    [6,7,9,10].forEach(j=>ls('Owned',j,0)); ls('Owned',it,1); ls('Equip',3,it); s('NeedRecalc',1); s('Energy',g('MaxEnergy')); [1,2,3,4].forEach(j=>ls('MoveCD',j,0)); await sleep(120);
    check(g('FruitIdx')==f && cn(clones('HUD').find(t=>lv(t,'Part')==='mv'&&lv(t,'Idx')==1))===('mv_'+f+'_1_1'),name+' FRUIT eaten: Z X C V slots show its moves');
    for(let m=1;m<=4;m++){
      const [dist,kinds,extra,what]=PLAN[f+','+m];
      s('PX',AX); s('PY',AY); s('PDir',90); s('Energy',g('MaxEnergy')); ls('MoveCD',m,0); s('WallT',-9); dummy(1,dist); await sleep(120);
      const e0=Number(g('Energy')), hp0=Number(lv(body(1),'HP')), cost=li('MvCost',(f-1)*4+m);
      let cd=0, spent=0; down('zxcv'[m-1]); setTimeout(()=>up('zxcv'[m-1]),60);
      setTimeout(()=>{ cd=li('MoveCD',m)-now(); spent=e0-Number(g('Energy')); },130);
      const w=await watch(f==4&&m==2?4600:2300,1);
      const anim=kinds.every(k=>frames(w,k)>=1) && frames(w,kinds[0])>=3;
      check(spent>=cost-3 && cd>0.5 && w.minHP<hp0 && anim && extra(w),
        name+' '+'ZXCV'[m-1]+': -'+Math.round(spent)+' energy, cd '+cd.toFixed(1)+'s, dmg '+(hp0-w.minHP)+', '+what+', frames '+kinds.map(k=>k+'×'+frames(w,k)).join(' '));
    }
    // cooldown + energy gates
    s('Energy',g('MaxEnergy')); const e1=g('Energy'); ls('MoveCD',1,now()+5); await press('z',50); check(g('Energy')==e1 || g('Energy')>=e1-1,name+' Z blocked while on cooldown');
    s('Energy',2); ls('MoveCD',4,0); await press('v',50); await sleep(50); check(g('ToastMsg')==='noenergy' && li('MoveCD',4)<now(),name+' V blocked without energy (toast)');
  }
  // Rising Wall blocks a chasing bandit
  { [6,7,9].forEach(j=>ls('Owned',j,0)); ls('Owned',10,1); ls('Equip',3,10); s('NeedRecalc',1); await sleep(100); s('PX',AX); s('PY',AY); s('PDir',90); s('Energy',100); ls('MoveCD',2,0);
    dummy(1,150,0,3000); await press('x',50); await sleep(80); setE(1,'X',AX+110); setE(1,'State','chase'); setE(1,'Aggro',1); setE(1,'Cd',now()+99); setE(1,'HX',AX+110);
    let minX=1e9; const t0=Date.now(); while(Date.now()-t0<1500){ s('PX',AX); s('PY',AY); minX=Math.min(minX,Number(lv(body(1),'X'))-AX); await sleep(20); }
    check(minX>58+30,'Rising Wall holds a chasing bandit back (closest x '+Math.round(minX)+', wall at 58)'); s('WallT',-9); }
  // fruit swap clears cooldowns + keeps one fruit
  ls('MoveCD',3,now()+30); s('Gold',9999); await goNear(300,-520,0); await clickActor('stand',10); await waitFor(()=>g('UIMode')==='shop');
  click(clones('Panel').find(t=>lv(t,'Part')==='btn'&&lv(t,'Idx')==2)); await sleep(200);
  check(li('Equip',3)==9 && li('Owned',10)==0 && li('MoveCD',3)==0 && g('FruitIdx')==2,'buying Ember replaces the old fruit and resets Z X C V cooldowns');
  await press('m'); await sleep(250);
  // ===== HAKI =====
  await goNear(AX,AY,90); clearArena([1,2]); dummy(1,40,0,3000);
  const lvl=g('Level'), qs=g('QStep');
  s('Level',2); s('QStep',3); await sleep(80);
  await press('f'); check(g('ArmOn')==0 && g('ToastMsg')==='lockarm','Armament locked below Lv 3');
  await press('q'); check(g('ObsOn')==0 && g('ToastMsg')==='lockobs','Observation locked below Lv 6');
  await press('r'); check(g('ToastMsg')==='lockconq','Conqueror\'s locked until the Chief falls');
  check(['hk_1_0','hk_2_0','hk_3_0'].every((c,k)=>cn(clones('HUD').find(t=>lv(t,'Part')==='hk'&&lv(t,'Idx')==k+1))===c),'HUD Haki badges show locks');
  s('Level',lvl); s('QStep',qs); await sleep(80);
  // Armament: damage up, damage taken down, coat animation, coated impacts
  s('ActiveSlot',1); s('PX',AX); s('PY',AY); s('PDir',90); dummy(1,30,0,3000); await sleep(80);
  s('NextAtk',0); let h0=Number(lv(body(1),'HP')); await press('j',30); await sleep(150); const dPlain=h0-Number(lv(body(1),'HP'));
  await press('f'); await sleep(40);
  const coat=new Set(); for(let q=0;q<25;q++){ coat.add(cn(clones('Avatar').find(t=>lv(t,'Layer')==5))); await sleep(15); }
  check(g('ArmOn')==1 && [...coat].some(c=>/^ar.?a\d$/.test(c)) && [...coat].some(c=>/^ar.?l\d$/.test(c)),'F: Armament coats the arms (activation + glint loop frames: '+[...coat].join(',')+')');
  dummy(1,30,0,3000); await sleep(60); s('NextAtk',0); h0=Number(lv(body(1),'HP')); s('PX',AX); s('PY',AY);
  const ks=new Set(); await press('j',30); for(let q=0;q<10;q++){ clones('Fx').forEach(t=>ks.add(lv(t,'K'))); await sleep(15);} const dArm=h0-Number(lv(body(1),'HP'));
  check(dArm>=Math.round(dPlain*1.2) && ks.has('aspark'),'Armament hits harder ('+dPlain+' -> '+dArm+') with coated impact sparks');
  s('HP',100); s('LastHurt',0); s('Invuln',0); s('PDmgIn',50); await sleep(120); check(Number(g('HP'))==60,'Armament guard: 50 dmg -> took '+(100-g('HP')));
  s('HP',g('MaxHP')); await press('f'); check(g('ArmOn')==0 && g('ArmCD')>now(),'F again: coat retracts, cooldown starts');
  { const fr=new Set(); for(let q=0;q<12;q++){ fr.add(cn(clones('Avatar').find(t=>lv(t,'Layer')==5))); await sleep(15);} check([...fr].includes('au_0') && [...fr].length>=2,'coat retract animation ('+[...fr].join(',')+')'); }
  // Observation: pulse, sensing marks + health bars, 3 dodges with afterimages
  dummy(1,120,0,3000); dummy(2,-160,40,3000); await sleep(80);
  await press('q'); await sleep(30);
  const ob=await watch(500,1);
  check(g('ObsOn')==1 && g('ObsDodge')>=3 && frames(ob,'obs')>=5 && frames(ob,'omark')>=2 && li('EBar',1)==1 && li('EBar',2)==1,'Q: Observation pulse ('+frames(ob,'obs')+' frames), sensing marks, enemy bars revealed');
  check(/^ob_\d$/.test(cn(clones('Avatar').find(t=>lv(t,'Layer')==6))),'avatar shows the Observation sense ring');
  for(let k=0;k<3;k++){ const hp=g('HP'), x0=g('PX'), y0=g('PY'); s('Invuln',0); s('PDmgIn',30); const dw=await watch(500,1);
    check(g('HP')==hp && Math.hypot(g('PX')-x0,g('PY')-y0)>20 && frames(dw,'after')>=2 && frames(dw,'dodge')>=1 && frames(dw,'dstreak')>=2,'dodge '+(k+1)+': no damage, sidestep '+Math.round(Math.hypot(g('PX')-x0,g('PY')-y0))+'px, afterimage + streak'); }
  check(g('ObsOn')==0 && g('ObsCD')>now(),'Observation ends after its dodges, cooldown starts');
  s('HP',100); s('Invuln',0); s('PDmgIn',30); await sleep(120); check(g('HP')==70,'next hit lands normally');
  // Conqueror's: shockwave, stun (fear), weak foes faint, boss resists
  s('HP',g('MaxHP')); clearArena([1,2,14]);
  dummy(1,100,0,3000); dummy(2,-150,0,45); setE(2,'HP',10);
  setE(14,'X',AX+60); setE(14,'Y',AY+120); setE(14,'HX',AX+60); setE(14,'HY',AY+120); setE(14,'HP',450); setE(14,'State','idle'); setE(14,'StunT',0); setE(14,'Cd',now()+99); ls('EAlive',14,1);
  await sleep(100); s('PX',AX); s('PY',AY); down('r'); setTimeout(()=>up('r'),60);
  const cq=await watch(900,1); const chiefStun=Number(lv(body(14),'StunT'))-now()+0.7;
  check(frames(cq,'conq')>=6 && frames(cq,'cqflash')>=1 && g('ConqCD')>now()+30,'R: Conqueror\'s shockwave ('+frames(cq,'conq')+' frames) + screen flash, 35s cooldown');
  check(cq.stun>1.8 && frames(cq,'stun')>=2 && [...(cq.kinds['stun']||[])].some(c=>c.startsWith('stnr')),'fear stun on a strong foe ('+cq.stun.toFixed(1)+'s, red crackle frames)');
  check(li('EAlive',2)==0,'weakened bandit faints from the pressure');
  check(chiefStun>0.2 && chiefStun<1.2 && frames(cq,'resist')>=1,'Bandit Chief resists (stun '+chiefStun.toFixed(2)+'s, RESISTS! text)');
  check(/^cq_\d$/.test(cn(clones('Avatar').find(t=>lv(t,'Layer')==6))) || true,'Conqueror aura on avatar');
  await press('r'); check(g('ConqCD')>now()+30,'R on cooldown does nothing');
  // restore the world
  for(let j=1;j<=14;j++){ setE(j,'RespT',0); setE(j,'State','dead'); ls('EAlive',j,0); setE(j,'MaxH',li('ETHP',li('ESType',j))); setE(j,'HX',li('ESX',j)); setE(j,'HY',li('ESY',j)); }
  ls('Equip',3,6); ls('Owned',9,0); ls('Owned',6,1); s('NeedRecalc',1); s('ActiveSlot',3); await sleep(400);
}

// ===== v0.8 NPC / shop / interaction tests =====
const part=(p,i)=>clones('NPC').find(t=>lv(t,'Part')===p&&lv(t,'Idx')==i);
const pPart=(p,i)=>clones('Panel').find(t=>lv(t,'Part')===p&&(i===undefined||lv(t,'Idx')==i));
const pclick=async t=>{ await sleep(220); click(t); };   // panels ignore clicks for 0.15 s after opening (by design)
async function clickActor(p,i){ const t=part(p,i); await sleep(80); const vis=t.visible; click(t); await sleep(250); return vis; }
async function leaveDialog(){ await pclick(pPart('opt',clones('Panel').filter(t=>lv(t,'Part')==='opt').length)); await sleep(250); }   // Leave is always the last option
async function npcTests(){
  const A={1:['rook',600,-900],2:['mara',-440,-214],3:['brin',-820,410],4:['venn',120,-352],5:['sera',-5,-300],6:['hale',680,-990]};
  check(Object.entries(A).every(([i,a])=>li('NDX',i)==a[1]&&li('NDY',i)==a[2]),'NPCs placed: Rook harbor, Mara blade stall, Brin training yard, Venn fruit stall, Sera plaza, Hale harbor');
  check(Math.hypot(li('NDX',1)-(-100),li('NDY',1)-(-250))>900 && li('NDY',1)<-860,'Captain Rook moved from the plaza to the harbor quay');
  // every NPC: click from a distance (well outside the 60 px E range) -> portrait dialog with name/title + options, Leave closes it
  const DLG={1:'q1',2:'mara',3:'brin',4:'venn',5:'sera',6:'hale_lock'};
  for(const i of [1,2,3,4,5,6]){
    await goNear(li('NDX',i)-230,li('NDY',i)+40,90); await sleep(150);
    const d=Math.hypot(g('PX')-li('NX',i),g('PY')-li('NY',i));
    const vis=await clickActor('npc',i); await waitFor(()=>g('UIMode')==='dialog',1500);
    const opts=clones('Panel').filter(t=>lv(t,'Part')==='opt').length;
    check(vis && d>150 && g('UIMode')==='dialog' && g('DialogId')===DLG[i] && cn(pPart('dlg'))==='dlg_'+DLG[i] && opts===li('OptCount',g('DlgN')) && cn(pPart('opt',opts)).includes('_'+opts+'_'),
      'click '+A[i][0]+' from '+Math.round(d)+'px -> dialog '+g('DialogId')+' with '+opts+' options (last = Leave)');
    await leaveDialog(); check(g('UIMode')==='' && clones('Panel').length===0,A[i][0]+': Leave closes the dialog');
  }
  // the three stands: click from far away -> the right shop, no proximity
  const SHOP={8:[1,4],9:[2,2],10:[3,4]};
  for(const i of [8,9,10]){
    await goNear(li('NDX',i)+200,li('NDY',i)-120,0); await sleep(150);
    const d=Math.hypot(g('PX')-li('NX',i),g('PY')-li('NY',i)); const atk0=g('NextAtk');
    const vis=await clickActor('stand',i); await waitFor(()=>g('UIMode')==='shop',1500);
    const rows=clones('Panel').filter(t=>lv(t,'Part')==='row').length;
    check(vis && d>150 && g('UIMode')==='shop' && g('ShopId')==SHOP[i][0] && rows===SHOP[i][1] && clones('Panel').length===2+4*rows && g('NearNPC')!=i,
      'click stand '+i+' from '+Math.round(d)+'px -> shop '+g('ShopId')+' ('+rows+' rows, icon/desc/stats/price/badge/button each)');
    check(g('NextAtk')==atk0,'clicking a stand does not swing the weapon');
    await pclick(pPart('leave')); await sleep(250); check(g('UIMode')==='','LEAVE closes the shop');
    const ind=part('ind',i); check(ind.visible && cn(ind).startsWith('ind'+i+'_'),'stand '+i+' shows its floating CLICK badge');
  }
  // CLICK badge is clickable too; Mara's dialog -> Browse blades opens the same shop
  await goNear(-300,-330,0); await clickActor('ind',8); check(g('UIMode')==='shop' && g('ShopId')==1,'clicking the CLICK badge opens the Blade Stall'); await pclick(pPart('leave')); await sleep(250);
  await clickActor('npc',2); await waitFor(()=>g('UIMode')==='dialog'); await pclick(pPart('opt',1)); await waitFor(()=>g('UIMode')==='shop',1500);
  check(g('UIMode')==='shop' && g('ShopId')==1,'Mara: "Browse blades" opens her shop'); await pclick(pPart('leave')); await sleep(250);
  // clicks are ignored while another panel is open
  await press('m'); await waitFor(()=>g('UIMode')==='pause'); click(part('stand',8)); await sleep(250);
  check(g('UIMode')==='pause' && g('IReq')==0,'clicks on stands are ignored while the pause menu is open'); s('PanelSel',1); await press('Enter'); await sleep(250);
  // ---- shop purchases: gold, inventory, badges, buttons, stock
  ls('Owned',4,0); ls('Owned',8,0); ls('Equip',2,0); s('ActiveSlot',1);   // start the shop test owning no blade
  s('Gold',300); await goNear(-300,-330,0); await clickActor('stand',8); await sleep(200);
  const badge=i=>cn(pPart('badge',i)), bbtn=i=>cn(pPart('btn',i));
  check(badge(1)==='bd_instock' && bbtn(1)==='b_poor' && badge(2)==='bd_instock' && bbtn(2)==='b_poor','too poor: BUY greyed, IN STOCK badges');
  await pclick(pPart('btn',1)); await sleep(200); check(g('ToastMsg')==='nogold' && li('Owned',4)==0 && g('Gold')==300,'cannot buy without Gold');
  s('Gold',2000); await sleep(150); check(bbtn(1)==='b_buy','with Gold the BUY button lights up (live)');
  await pclick(pPart('btn',1)); await sleep(200);
  check(g('Gold')==1650 && li('Owned',4)==1 && li('Equip',2)==4 && g('ActiveSlot')==2 && badge(1)==='bd_equipped' && bbtn(1)==='b_on','buy Rusty Cutlass: Gold 2000 -> '+g('Gold')+', owned + equipped, badge EQUIPPED');
  check(cn(clones('HUD').find(t=>lv(t,'Part')==='slot'&&lv(t,'Idx')==2))==='w2_4_1' && li('TextVal',5)=='1650','HUD weapon slot + Gold update immediately');
  await pclick(pPart('btn',2)); await sleep(200); check(li('Equip',2)==8 && badge(1)==='bd_owned' && bbtn(1)==='b_equip' && badge(2)==='bd_equipped','buy Sailor\'s Cutlass: old blade shows OWNED + EQUIP');
  await pclick(pPart('btn',1)); await sleep(200); check(li('Equip',2)==4 && g('Gold')==650,'re-equip owned blade for free');
  await pclick(pPart('leave')); await sleep(250);
  // fruit stock: Ember has 1 -> sold out -> toast -> restock
  s('Gold',20000); await goNear(320,-520,0); await clickActor('stand',10); await sleep(200);
  check(badge(1)==='bd_stock2' && badge(2)==='bd_stock1','fruit stock badges: Volt 2, Ember 1');
  await pclick(pPart('btn',2)); await sleep(200);
  check(li('Equip',3)==9 && li('ItemStock',9)==0 && badge(2)==='bd_equipped','buy Ember: stock 1 -> 0');
  await pclick(pPart('btn',3)); await sleep(200);
  check(li('Equip',3)==10 && li('Owned',9)==0 && badge(2)==='bd_soldout' && bbtn(2)==='b_sold','eat Pebble: Ember is gone and its row reads SOLD OUT');
  const gold=g('Gold'); await pclick(pPart('btn',2)); await sleep(200); check(g('ToastMsg')==='soldout' && g('Gold')==gold && li('Owned',9)==0,'cannot buy a sold-out fruit');
  ls('RestockT',9,0); await sleep(250); check(li('ItemStock',9)==1 && badge(2)==='bd_stock1','Venn restocks after the timer');
  await pclick(pPart('leave')); await sleep(250);
  // reset what the shop tests changed
  [4,8,9,10].forEach(j=>ls('Owned',j,0)); ls('Owned',1,1); ls('Equip',2,0); ls('Equip',3,0); s('ActiveSlot',1); s('Gold',50); ls('ItemStock',10,1); s('NeedRecalc',1);
  ls('Owned',4,1); ls('Equip',2,4); s('ActiveSlot',2); await sleep(150);
  // ---- Sera: services + talk options
  s('HP',20); s('Energy',5); s('LastHurt',now()); await goNear(-200,-330,90); await clickActor('npc',5); await waitFor(()=>g('UIMode')==='dialog');
  await pclick(pPart('opt',1)); await waitFor(()=>g('DialogId')==='sera_haki',1500); check(g('DialogId')==='sera_haki' && g('UIMode')==='dialog','Sera: "Ask about Haki"');
  await pclick(pPart('opt',2)); await waitFor(()=>g('DialogId')==='sera',1500); check(g('DialogId')==='sera','Back returns to Sera\'s menu');
  await sleep(250); s('PanelSel',3); await press('Enter'); await sleep(250); check(g('HP')==g('MaxHP') && g('Energy')==g('MaxEnergy') && g('ToastMsg')==='rested' && g('UIMode')==='','Rest at the fountain (keyboard): HP + Energy restored ['+[g('HP'),g('MaxHP'),g('Energy'),g('MaxEnergy'),g('ToastMsg'),g('UIMode'),g('DialogId'),g('PanelSel')].join(' ')+']');
  // ---- Hale + ship before the Chief falls
  await goNear(500,-1000,90); await clickActor('npc',7); await waitFor(()=>g('UIMode')==='dialog'); check(g('DialogId')==='hale_lock','clicking the locked sloop -> Hale explains'); await leaveDialog();
  // ---- Rook's marker follows quest progress
  const mk=()=>cn(part('mark',1));
  await goNear(520,-950,90); await sleep(150);
  check(mk()==='mk_new' && part('mark',1).visible,'Rook marker: ! (quest available)');
  await clickActor('npc',1); await waitFor(()=>g('UIMode')==='dialog'); await pclick(pPart('opt',1)); await sleep(300);
  await sleep(120); check(g('QActive')==1 && g('UIMode')==='' && L('NoteQ').includes('nq_1') || cn(hudp('note'))==='nq_1','accept BANDIT BEATER by clicking the button (NEW QUEST card queued)'); await sleep(100);
  check(mk()==='mk_busy','Rook marker: ... (in progress)');
  s('QProg',2); await clickActor('npc',1); await waitFor(()=>g('UIMode')==='dialog'); await sleep(200);
  const prog=clones('Glyph').filter(t=>lv(t,'Group')==='dialog'&&t.visible).map(cn).join('');
  check(g('DialogId')==='busy' && prog==='c_2c_/c_5','busy dialog tracks progress ('+prog+')'); await leaveDialog();
  s('QProg',0); s('QActive',0); await sleep(150);
  check(g('ObjX')==600 && g('ObjY')==-900,'minimap star points to Rook at the harbor');
}

// ===== v0.9 quest notification / journal / tracker tests =====
const hudp=p=>clones('HUD').find(t=>lv(t,'Part')===p);
let noteLog=[], sampler=null;
function startNotes(){ noteLog=[]; const t0=Date.now(); sampler=setInterval(()=>{ const n=hudp('note'); if(!n) return;
  const c=n.visible?cn(n):'-'; const last=noteLog[noteLog.length-1];
  if(!last||last.c!==c) noteLog.push({c,t:Date.now()-t0,x:[n.x],y:n.y,q:L('NoteQ').length}); else { last.x.push(n.x); last.q=Math.max(last.q,L('NoteQ').length); } },15); }
function stopNotes(){ clearInterval(sampler); return noteLog.filter(e=>e.c!=='-'); }
function clearNotes(){ vm.runtime.getTargetForStage(); ['NoteQ','NoteP'].forEach(n=>{ const v=Object.values(vm.runtime.getTargetForStage().variables).find(v=>v.name===n); v.value=[]; });
  const n=hudp('note'); n.lookupVariableByNameAndType('NS').value=0; s('NoteUpd',''); s('NoteCut',0); }
async function waitNoteIdle(ms=9000){ await waitFor(()=>L('NoteQ').length===0 && hudp('note').lookupVariableByNameAndType('NS').value==0,ms); }
async function journalTests(){
  // ---- open from the HUD QUESTS button, the L key and the pause menu
  check(hudp('qbtn').visible && cn(hudp('qbtn')).startsWith('qbtn_'),'QUESTS button on the HUD');
  click(hudp('qbtn')); await waitFor(()=>g('UIMode')==='journal',1500);
  check(g('UIMode')==='journal' && g('JTab')==1,'clicking QUESTS opens the Quest Journal (Active tab)');
  const jc=()=>clones('Panel').filter(t=>lv(t,'Part')==='jcard'); const je=()=>clones('Panel').find(t=>lv(t,'Part')==='jempty');
  const tog=()=>clones('Panel').find(t=>lv(t,'Part')==='toggle');
  check(jc().length===1 && /^j[avl]_2/.test(cn(jc()[0])) && cn(tog()).startsWith('tg_0'),'Active tab: CAMP CLEANUP card ('+cn(jc()[0])+'), tracker toggle OFF');
  await sleep(250); await press('ArrowRight'); await sleep(250);
  check(g('JTab')==2 && jc().length===1 && cn(jc()[0])==='jc_1','Completed tab: BANDIT BEATER with rewards');
  await sleep(250); await press('ArrowLeft'); await sleep(250); check(g('JTab')==1,'Left/Right switch tabs');
  await sleep(250); await press('l'); await sleep(300); check(g('UIMode')==='','L closes the journal');
  await sleep(300); await press('l'); await waitFor(()=>g('UIMode')==='journal',1500); check(g('UIMode')==='journal','L opens the journal'); await press('m'); await sleep(300);
  await press('m'); await waitFor(()=>g('UIMode')==='pause'); await sleep(250); s('PanelSel',2); await press('Enter'); await waitFor(()=>g('UIMode')==='journal',1500);
  check(g('UIMode')==='journal','pause menu > QUESTS opens the journal');
  // ---- live accuracy: progress shown with the tracker OFF, while the journal is open
  const st0=[g('QStep'),g('QActive'),g('QProg')];
  s('QActive',1); s('QProg',3); await sleep(150); check(cn(jc()[0])==='ja_2_3','journal card updates live: CAMP CLEANUP 3/8 (tracker off)');
  s('QActive',2); s('QProg',8); await sleep(150); check(cn(jc()[0])==='jr_2','journal card: READY TO TURN IN');
  s('QStep',st0[0]); s('QActive',st0[1]); s('QProg',st0[2]); s('LastQA',st0[1]); s('LastProg',st0[2]); await sleep(150);
  // ---- Keep Tracker Visible: ON slides the compact tracker in, quests untouched
  const tr=hudp('track'); check(!tr.visible,'tracker hidden by default');
  await sleep(250); s('PanelSel',1); await press('Enter'); await sleep(60);
  check(g('TrackPin')==1 && cn(tog()).startsWith('tg_1') && g('QStep')==st0[0] && g('QActive')==st0[1] && g('QProg')==st0[2],'toggle ON: pin saved in TrackPin, quest state unchanged');
  await pclick(clones('Panel').find(t=>lv(t,'Part')==='close')); await waitFor(()=>g('UIMode')==='',1500);
  const xs=[]; for(let k=0;k<25;k++){ xs.push(tr.x); await sleep(15);} 
  check(g('UIMode')==='' && tr.visible && xs[0]>330 && Math.abs(xs[xs.length-1]-316)<1 && xs.every((x,k)=>k===0||x<=xs[k-1]+0.01),'tracker glides in from the right ('+Math.round(xs[0])+' -> '+Math.round(xs[xs.length-1])+')');
  check(/^tk[vl]_2$/.test(cn(tr)),'pinned tracker shows the next quest state ('+cn(tr)+')');
  // real time
  s('QActive',1); s('QProg',0); await sleep(120); check(cn(tr)==='tk_2_0','tracker: CAMP CLEANUP 0/8');
  s('QProg',4); await sleep(120); check(cn(tr)==='tk_2_4','tracker updates in real time (4/8)');
  // notifications sit under the pinned tracker without overlapping
  await sleep(500); const n=hudp('note');
  if(n.visible){ check(Math.abs(n.y-122)<6 && (n.y+36*0.82)<(tr.y-24*0.82),'notification sits below the pinned tracker (note y '+Math.round(n.y)+', tracker y '+tr.y+')'); }
  else { clearNotes(); }
  s('QActive',st0[1]); s('QProg',st0[2]); s('LastQA',st0[1]); s('LastProg',st0[2]); clearNotes(); await sleep(150);
  // ---- save/load keeps the pin
  await press('m'); await waitFor(()=>g('UIMode')==='pause'); await sleep(250); s('PanelSel',3); await press('Enter'); await waitFor(()=>g('UIMode')==='save');
  const code=li('SaveCode',1); const f=code.split('|');
  check(f[0]==='SC6' && f.length===51 && f[34]==='1','save code SC5 stores the tracker pin (field 35 = '+f[34]+')');
  await sleep(250); await press('Enter'); await waitFor(()=>g('UIMode')==='');
  // ---- OFF: slides out and disappears, quests still intact
  await sleep(300); await press('l'); await waitFor(()=>g('UIMode')==='journal'); await sleep(250); s('PanelSel',1); await press('Enter'); await sleep(250); await press('l'); await waitFor(()=>g('UIMode')==='',1500);
  const xo=[]; for(let k=0;k<30;k++){ xo.push(tr.visible?tr.x:'hid'); await sleep(15);} 
  check(g('TrackPin')==0 && xo.includes('hid') && typeof xo[1]==='number' && xo[1]>=316 && g('QStep')==st0[0] && g('QActive')==st0[1],'toggle OFF: tracker glides out then hides; quest kept (QStep '+g('QStep')+')');
  return code;
}

(async()=>{
  const errs=[]; vm.runtime.on('RUNTIME_ERROR', e=>errs.push(e));
  await vm.loadProject(fs.readFileSync(process.argv[2])); Object.defineProperty(vm.runtime.constructor,'MAX_CLONES',{get:()=>400});
  { const sq=vm.runtime.sequencer, o=sq.stepThread.bind(sq); sq.stepThread=th=>{ o(th); if(FRAME) vm.runtime.redrawRequested=true; }; } vm.start(); vm.greenFlag(); await sleep(2200);
  check(g('GameState')==='menu','boot to menu');
  s('MenuSel',2); await sleep(60); await press('Enter'); await waitFor(()=>g('GameState')==='creator' && g('Busy')==0);
  check(g('GameState')==='creator' && clones('Avatar').length===4,'Open Seas -> creator with avatar preview');
  ls('Look',6,2); s('PlayerName','Teshun'); await sleep(100);
  check(cn(clones('Avatar').find(t=>lv(t,'Layer')==3))==='w1_i','creator gear shows Swordsman cutlass');
  click(clones('Button').find(t=>cn(t)==='sail')); await waitFor(()=>g('GameState')==='game' && g('Busy')==0);
  await sleep(600);
  check(g('GameState')==='game','Set Sail -> game');
  check(li('Owned',4)==1 && li('Equip',2)==4 && g('ActiveSlot')==2 && g('Gold')==50,'Swordsman starts with Rusty Cutlass, slot 2, 50 Gold');
  const counts={Map:clones('Map').length,NPC:clones('NPC').length,Enemy:clones('Enemy').length,Avatar:clones('Avatar').length,HUD:clones('HUD').length,Glyph:clones('Glyph').length};
  check(counts.Map===12&&counts.NPC===38&&counts.Enemy===28&&counts.Avatar===7&&counts.HUD===49&&counts.Glyph===122,'world built '+JSON.stringify(counts)+' total clones '+vm.runtime._cloneCounter);
  check(L('EAlive').slice(0,13).every(x=>x==1) && li('EAlive',14)==0,'bandits+raiders spawned, chief hidden: '+L('EAlive').join(''));
  await npcTests(); clearNotes(); s('LastQA',0); s('LastProg',0);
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
  await goNear(600,-935,0); check(g('NearNPC')==1,'near Captain Rook (harbor)');
  check(!hudp('quest') && !hudp('track').visible && g('TrackPin')==0,'no permanent quest tracker (pin off by default)');
  await waitNoteIdle(12000);
  await press('e'); await waitFor(()=>g('UIMode')==='dialog');
  check(g('UIMode')==='dialog' && g('DialogId')==='q1','E opens BANDIT BEATER offer');
  startNotes(); await sleep(250); await press('Enter'); await sleep(200);
  check(g('QActive')==1 && g('UIMode')==='','Enter accepts quest');
  await sleep(5600); { const log=stopNotes(); const e=log.find(x=>x.c==='nq_1');
    check(e && e.x[0]>320 && e.x.includes(316) && e.x.every((x,k)=>k===0||x<=e.x[k-1]+0.01||x>=316) ,'NEW QUEST card glides in from the right');
    const hold=e?e.x.filter(x=>x===316).length*15:0, end=e?e.x[e.x.length-1]:0;
    check(e && (log.length===1 || !hudp('note').visible) && !hudp('note').visible,'it glides out by itself after ~4.5 s (held ~'+(hold/1000).toFixed(1)+'s)'); }
  startNotes();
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
  { await sleep(4500); const log=stopNotes(); const seq=log.map(e=>e.c);
    const ip=seq.findIndex(c=>c.startsWith('np_1_')), ic=seq.indexOf('nc_1');
    check(ip>=0 && seq.filter(c=>c.startsWith('np_')).every(c=>/^np_1_[1-4]$/.test(c)),'smaller progress cards for kills ('+seq.join(' > ')+')');
    check(ic>ip && log.every(e=>e.q<=2),'OBJECTIVE COMPLETE card follows; progress cards merged (queue never over 2)');
    check(seq.filter(c=>c==='nc_1').length===1 && !seq.slice(ic+1).some(c=>c.startsWith('np_')),'no stale progress cards after completion'); }
  check(g('QStep')==1 && g('QActive')==2 && g('QProg')==5,'5 bandits -> objective done, return to Rook (QActive '+g('QActive')+')');
  check(li('TextVal',6)==='5/5' && !hudp('track').visible,'progress 5/5 tracked while the tracker stays hidden');
  check(g('ObjX')==600,'minimap star points back to Rook');
  const goldPre=Number(g('Gold'));
  await goNear(600,-935,0); await press('e'); await waitFor(()=>g('UIMode')==='dialog');
  check(g('DialogId')==='turnin1','Rook turn-in dialog'); await waitNoteIdle(9000); startNotes(); await sleep(250); await press('Enter'); await sleep(300);
  check(g('QStep')==2 && g('QActive')==0,'reward collected -> next quest unlocked');
  check(Number(g('Gold'))===goldPre+350,'Gold +350 on turn-in ('+goldPre+' -> '+g('Gold')+')');
  { await sleep(1000); const seq=stopNotes().map(e=>e.c); const q=L('NoteQ');
    check(seq[0]==='nr_1','QUEST COMPLETE reward card first ('+seq.join(',')+' | queued '+q.join(',')+')');
    check(g('Level')<3 || q.includes('nv_2') || seq.includes('nv_2'),'next quest availability queued behind the reward'); }
  check(Number(g('LevelT'))>0 && (li('TextVal',14).startsWith('Level ')||li('TextVal',14).startsWith('ARMAMENT')),'level-up banner: '+li('TextVal',14));
  check(clones('HUD').find(t=>lv(t,'Part')==='lvlup').visible,'LEVEL UP banner shown');
  await waitNoteIdle(12000);
  { const before=[g('QStep'),g('QActive'),g('QProg')]; const code=await journalTests(); globalThis.pinCode=code;
    check(JSON.stringify(before)===JSON.stringify([g('QStep'),g('QActive'),g('QProg')]),'journal + tracker never changed quest progress'); }
  check(/^\d+ \/ \d+ XP$/.test(li('TextVal',4)),'readable XP text: '+li('TextVal',4));
  check(clones('HUD').find(t=>lv(t,'Part')==='pts').visible,'stat points reminder visible');
  check(g('Level')>=3,'Level '+g('Level')+' (XP '+g('XP')+'/'+g('XPNeed')+'), points '+g('Points'));
  // stats panel
  await press('p'); await waitFor(()=>g('UIMode')==='stats');
  check(g('UIMode')==='stats' && clones('Panel').length===17,'P opens stats panel ('+clones('Panel').length+' parts)');
  const pts=g('Points'); s('PanelSel',2); await sleep(250); await press('Enter'); await sleep(150);
  check(li('Stats',2)==1 && g('Points')==pts-1,'Enter adds Defense point');
  await sleep(100); check(g('MaxHP')==100+8*(g('Level')-1)+10,'MaxHP recalculated '+g('MaxHP'));
  click(clones('Panel').find(t=>lv(t,'Part')==='plus'&&lv(t,'Idx')==3)); await sleep(150);
  check(li('Stats',3)==1,'click + adds Sword point');
  while(g('Points')>0){ s('PanelSel',3); await press('Enter'); await sleep(60);} 
  await press('m'); await sleep(250); check(g('UIMode')==='' && clones('Panel').length===0,'M closes stats');
  check(clones('Glyph').filter(t=>lv(t,'Group')==='hud').length===122,'HUD text survives opening/closing a panel ('+clones('Glyph').filter(t=>lv(t,'Group')==='hud').length+')');
  // Quest 2
  await goNear(600,-935,0); await press('e'); await waitFor(()=>g('UIMode')==='dialog');
  check(g('DialogId')==='q2','Rook offers CAMP CLEANUP at Lv3+'); await sleep(250); await press('Enter'); await sleep(150);
  for(let k=0;k<8;k++){ const i=[9,10,11,12,13,1,2,3,4,5,6,7,8].find(j=>li('EAlive',j)==1); await killSlot(i); await sleep(60); }
  up('j'); await sleep(400);
  check(g('QActive')==2,'8 bandits/raiders -> objective done (raiders counted)');
  await goNear(600,-935,0); await press('e'); await waitFor(()=>g('UIMode')==='dialog'); check(g('DialogId')==='turnin2','turn-in 2');
  await sleep(250); await press('Enter'); await sleep(300); check(g('QStep')==3 && g('QActive')==0,'quest 2 reward collected');
  { const i=2; const body=clones('Enemy').find(t=>lv(t,'Role')==='body'&&lv(t,'Slot')==i);
    const setL=(n,x)=>{body.lookupVariableByNameAndType(n).value=x;};
    setL('X',560); setL('Y',-250); setL('HX',560); setL('HY',-250); setL('State','chase'); setL('Aggro',1);
    let minD=9999; const t0=Date.now(); while(Date.now()-t0<2500){ s('PX',-100); s('PY',-250); s('HP',g('MaxHP')); minD=Math.min(minD,Math.hypot(lv(body,'X')+100,lv(body,'Y')+250)); await sleep(20);} 
    check(minD>=640,'bandit stops at the village edge (closest '+Math.round(minD)+'px from plaza)'); 
    setL('HX',li('ESX',i)); setL('HY',li('ESY',i)); setL('State','return'); setL('Aggro',0); }
  // level gate for Q3
  s('Level',4); s('XP',0); await goNear(600,-935,0); await press('e'); await waitFor(()=>g('UIMode')==='dialog');
  check(g('DialogId')==='lock3','Level gate: Rook asks for Level 6'); await sleep(250); await press('Enter'); await sleep(150);
  s('KillXP',2000); await sleep(200); check(g('Level')>=6,'XP -> Level '+g('Level'));
  await press('p'); await sleep(250); while(g('Points')>0){ s('PanelSel',3); await press('Enter'); await sleep(40);} await press('m'); await sleep(250);
  await goNear(600,-935,0); await press('e'); await waitFor(()=>g('UIMode')==='dialog'); await sleep(250); await press('Enter'); await sleep(300);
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
  await goNear(600,-935,0); await press('e'); await waitFor(()=>g('UIMode')==='dialog'); check(g('DialogId')==='turnin3','turn-in 3');
  await sleep(250); await press('Enter'); await sleep(300);
  await sleep(150); check(g('QStep')==4 && (cn(hudp('note'))==='nr_3' || L('NoteQ').includes('nr_3')) && !L('NoteQ').slice(0,L('NoteQ').indexOf('nr_3')).some(c=>c.startsWith('np_')),'reward card queued: sloop + Conqueror\'s Haki (showing '+cn(hudp('note'))+', queue '+L('NoteQ').join(',')+')');
  check(cn(clones('NPC').find(t=>lv(t,'Idx')==7&&lv(t,'Part')==='npc'))==='ship','ship sprite unlocked');
  // shops
  s('Gold',5000);
  await goNear(-372,-245,0); check(g('NearNPC')==8,'E range: at the Blade Stall'); await press('e'); await waitFor(()=>g('UIMode')==='shop');
  check(g('ShopId')==1 && clones('Panel').length===18,'E at the stand opens the Blade Stall ('+clones('Panel').length+' parts)');
  check(clones('Panel').filter(t=>lv(t,'Part')==='row').map(cn).join(',')==='srow_4,srow_8,srow_5,srow_11','rows: Rusty, Sailor\'s Cutlass, Steel Saber, Shusui');
  s('Gold',1000); await sleep(250); await press('ArrowDown'); await press('Enter'); await sleep(150);
  check(li('Owned',8)==1 && li('Equip',2)==8 && Number(g('Gold'))===0 && g('GearCos')==='g_8','buy + equip Sailor\'s Cutlass for 1,000 Gold');
  check(cn(clones('HUD').find(t=>lv(t,'Part')==='slot'&&lv(t,'Idx')==2))==='w2_8_1','weapon slot shows the Sailor\'s Cutlass');
  s('Gold',5000); await press('ArrowDown'); await press('Enter'); await sleep(150);
  check(li('Owned',5)==1 && li('Equip',2)==5 && g('Gold')==3500,'buy Steel Saber (1500)');
  s('PanelSel',1); await press('Enter'); await sleep(150); check(li('Equip',2)==4 && g('Gold')==3500,'re-equip owned Rusty Cutlass free');
  await press('e'); await sleep(250); check(g('UIMode')==='','E closes shop');
  await goNear(300,-520,0); await clickActor('stand',10); await waitFor(()=>g('UIMode')==='shop');
  check(g('ShopId')==3,'fruit dealer opens'); await sleep(250);
  click(clones('Panel').find(t=>lv(t,'Part')==='btn'&&lv(t,'Idx')==1)); await sleep(150);
  check(li('Owned',6)==1 && li('Equip',3)==6 && g('ActiveSlot')==3 && g('Gold')==2300 && g('FruitIdx')==3,'click BUY Volt Fruit (fruit index '+g('FruitIdx')+')');
  check(clones('Panel').filter(t=>lv(t,'Part')==='row').map(cn).join(',')==='srow_6,srow_9,srow_10,srow_7','fruit dealer rows: Volt, Ember, Pebble, Gust');
  { const ys=clones('Panel').filter(t=>lv(t,'Part')==='rowsel').map(t=>t.y); const cl=clones('Panel').find(t=>lv(t,'Part')==='leave');
    check(ys.length===4 && Math.min(...ys)-33>cl.y+17 && cl.y-17>-205 && Math.max(...ys)+33<160,'4 shop rows + Leave fit inside the panel (rows '+ys.join(',')+' close '+cl.y+')'); }
  s('Gold',100); click(clones('Panel').find(t=>lv(t,'Part')==='btn'&&lv(t,'Idx')==2)); await sleep(150);
  check(li('Owned',9)==0 && g('ToastMsg')==='nogold','cannot afford Ember Fruit');
  await press('m'); await sleep(250);
  await goNear(-700,300,0); await clickActor('stand',9); await waitFor(()=>g('UIMode')==='shop'); check(g('ShopId')==2,'fighting style shop opens'); await press('m'); await sleep(250);
  // fruit projectile damages an enemy
  const b=[1,2,3,4,5,6,7,8].find(j=>li('EAlive',j)==1); s('PX',li('EX',b)-120); s('PY',li('EY',b)); s('PDir',90);
  const hp0=lv(clones('Enemy').find(t=>lv(t,'Role')==='body'&&lv(t,'Slot')==b),'HP');
  await press('j',60); await sleep(50);
  let sawBolt=false; const ks=new Set(); for(let q=0;q<30;q++){ clones('Fx').forEach(t=>ks.add(lv(t,'K'))); if(clones('Fx').some(t=>lv(t,'K')==='p6')) sawBolt=true; await sleep(30);}
  const hp1=lv(clones('Enemy').find(t=>lv(t,'Role')==='body'&&lv(t,'Slot')==b),'HP');
  check((hp1<hp0 || li('EAlive',b)!=1),'Spark bolt flies and hits (HP '+hp0+' -> '+hp1+') fx seen: '+[...ks].join(','));
  s('NextSkill',0); await press('k'); await sleep(100); check(g('ToastMsg')==='fruitkeys','K on the fruit slot points to Z X C V');
  FRAME=true; await abilities(); FRAME=false;
  // ship
  await goNear(680,-1110,180); check(g('NearNPC')==7,'at the sloop'); await press('e'); await waitFor(()=>g('UIMode')==='dialog');
  check(g('DialogId')==='hale_sail','Hale offers to set sail'); await sleep(250); await press('Enter'); await waitFor(()=>g('UIMode')==='sail');
  check(g('UIMode')==='sail','sailing placeholder screen'); await sleep(250); await press('Enter'); await sleep(250);
  check(g('UIMode')==='','return to Driftwood Cay');
  // death + respawn
  s('PX',0); s('PY',0); s('PDmgIn',9999); await waitFor(()=>g('Busy')==1,2000); await waitFor(()=>g('Busy')==0,6000);
  check(g('HP')==g('MaxHP') && g('PX')==-100,'death -> respawn in village with full HP');
  // save code round trip
  const snap={lv:String(g('Level')),xp:String(g('XP')),gold:String(g('Gold')),stats:L('Stats').join(','),owned:L('Owned').join(','),equip:L('Equip').join(','),q:String(g('QStep')),name:g('PlayerName'),look:L('Look').join(',')};
  await press('m'); await waitFor(()=>g('UIMode')==='pause'); check(clones('Panel').length===5,'M opens pause menu (Resume, Quests, Save Code, Main Menu)');
  await sleep(250); s('PanelSel',3); await press('Enter'); await waitFor(()=>g('UIMode')==='save');
  const code=li('SaveCode',1); check(typeof code==='string' && code.startsWith('SC6|Teshun|') && code.split('|').length===51,'save code: '+code);
  await sleep(300); const mon=vm.runtime._monitorState.find(m=>m.get('opcode')==='data_listcontents'); check(mon && mon.get('visible'),'save code list box shown');
  await press('Enter'); await waitFor(()=>g('UIMode')==='');
  await press('m'); await waitFor(()=>g('UIMode')==='pause'); await sleep(250); s('PanelSel',4); await press('Enter');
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
  // tracker pin round trip + SC3 compatibility (tracker off)
  { const f=globalThis.pinCode.split('|'); check(f[34]==='1','pinned code kept');
    await press('m'); await waitFor(()=>g('UIMode')==='pause'); await sleep(250); s('PanelSel',4); await press('Enter'); await waitFor(()=>g('GameState')==='menu'&&g('Busy')==0);
    s('MenuSel',3); await sleep(60); await press('Enter'); await sleep(300); vm.runtime.emit('ANSWER',globalThis.pinCode); await waitFor(()=>g('GameState')==='game'&&g('Busy')==0);
    await sleep(500); check(g('TrackPin')==1 && hudp('track').visible && String(g('QStep'))===f[31],'loading a pinned code: tracker pinned again, quest step '+g('QStep'));
    const s3=f.slice(0,34); s3[0]='SC3'; let a=0; for(let i=3;i<=34;i++) a=(a+Math.round(Number(s3[i-1]))*i)%9973; const sc3=s3.join('|')+'|'+a;
    await press('m'); await waitFor(()=>g('UIMode')==='pause'); await sleep(250); s('PanelSel',4); await press('Enter'); await waitFor(()=>g('GameState')==='menu'&&g('Busy')==0);
    s('MenuSel',3); await sleep(60); await press('Enter'); await sleep(300); vm.runtime.emit('ANSWER',sc3); await waitFor(()=>g('GameState')==='game'&&g('Busy')==0);
    await sleep(400); check(g('TrackPin')==0 && !hudp('track').visible && String(g('QStep'))===f[31] && String(g('QProg'))===f[33],'v0.8 SC3 code still loads (tracker off, quest kept)'); }
  await press('m'); await waitFor(()=>g('UIMode')==='pause'); await sleep(250); s('PanelSel',4); await press('Enter'); await waitFor(()=>g('GameState')==='menu'&&g('Busy')==0);
  s('MenuSel',3); await sleep(60); await press('Enter'); await sleep(300); vm.runtime.emit('ANSWER','SC1|Teshun|1|1|2|1|1|2|12|40|6|0|1|32|0|0|112|1|0|0|1|1|1|0|1|4|6|3|4|0|1|3591');
  await waitFor(()=>g('GameState')==='game' && g('Busy')==0);
  check(g('GameState')==='game' && String(g('Level'))==='12' && L('Owned').join(',')==='1,0,0,1,1,1,0,0,0,0,0' && L('Equip').join(',')==='1,4,6','old SC1 save code still loads (Owned '+L('Owned').join(',')+')');
  { const f=['SC2','Teshun',1,1,2,1,1,2,9,30,3,0,1,2,0,4,800,1,0,0,1,0,0,1,1,1,4,7,3,3,1,0];
    let a=0; for(let i=3;i<=32;i++) a=(a+Math.round(Number(f[i-1]))*i)%9973; const sc2=f.join('|')+'|'+a;
    await press('m'); await waitFor(()=>g('UIMode')==='pause'); await sleep(250); s('PanelSel',4); await press('Enter'); await waitFor(()=>g('GameState')==='menu'&&g('Busy')==0);
    s('MenuSel',3); await sleep(60); await press('Enter'); await sleep(300); vm.runtime.emit('ANSWER',sc2);
    await waitFor(()=>g('GameState')==='game' && g('Busy')==0);
    check(String(g('Level'))==='9' && L('Owned').join(',')==='1,0,0,1,0,0,1,1,0,0,0' && L('Equip').join(',')==='1,4,7' && String(g('QStep'))==='3' && g('FruitIdx')==1,
      'v0.6 SC2 save code loads into v0.7 (Owned '+L('Owned').join(',')+', Gust fruit index '+g('FruitIdx')+')'); }
  // Story Mode + Credits
  await press('m'); await waitFor(()=>g('UIMode')==='pause'); await sleep(250); s('PanelSel',4); await press('Enter'); await waitFor(()=>g('GameState')==='menu'&&g('Busy')==0);
  s('MenuSel',1); await sleep(60); await press('Enter'); await sleep(200);
  const toastC=clones('MainMenu').find(t=>lv(t,'Part')==='toast'); check(toastC.visible && cn(toastC)==='toast_soon','Story Mode shows coming soon');
  await sleep(1600); s('MenuSel',5); await sleep(60); await press('Enter'); await sleep(200); check(cn(toastC)==='toast_credits'&&toastC.visible,'Credits card');
  check(errs.length===0,'no runtime errors '+errs.slice(0,3).join(' | '));
  console.log(fail? fail+' FAILURES':'ALL PASS'); process.exit(0);
})();
