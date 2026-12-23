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
const part=(p,i)=>clones('NPC').find(t=>lv(t,'Part')===p&&lv(t,'Idx')==i);
const pPart=(p,i)=>clones('Panel').find(t=>lv(t,'Part')===p&&(i===undefined||lv(t,'Idx')==i));
const pclick=async t=>{ await sleep(220); click(t); };   // panels ignore clicks for 0.15 s after opening (by design)
async function clickActor(p,i){ const t=part(p,i); await sleep(80); const vis=t.visible; click(t); await sleep(250); return vis; }
async function leaveDialog(){ await pclick(pPart('opt',clones('Panel').filter(t=>lv(t,'Part')==='opt').length)); await sleep(250); }   // Leave is always the last option
const hudp=p=>clones('HUD').find(t=>lv(t,'Part')===p);
let noteLog=[], sampler=null;
function startNotes(){ noteLog=[]; const t0=Date.now(); sampler=setInterval(()=>{ const n=hudp('note'); if(!n) return;
  const c=n.visible?cn(n):'-'; const last=noteLog[noteLog.length-1];
  if(!last||last.c!==c) noteLog.push({c,t:Date.now()-t0,x:[n.x],y:n.y,q:L('NoteQ').length}); else { last.x.push(n.x); last.q=Math.max(last.q,L('NoteQ').length); } },15); }
function stopNotes(){ clearInterval(sampler); return noteLog.filter(e=>e.c!=='-'); }
function clearNotes(){ vm.runtime.getTargetForStage(); ['NoteQ','NoteP'].forEach(n=>{ const v=Object.values(vm.runtime.getTargetForStage().variables).find(v=>v.name===n); v.value=[]; });
  const n=hudp('note'); n.lookupVariableByNameAndType('NS').value=0; s('NoteUpd',''); s('NoteCut',0); }
async function waitNoteIdle(ms=9000){ await waitFor(()=>L('NoteQ').length===0 && hudp('note').lookupVariableByNameAndType('NS').value==0,ms); }
// ===================== v0.11 island life + combat polish tests =====================
let seenNotes=new Set(), seenT=null;
function watchNotes(){ seenNotes=new Set(); seenT=setInterval(()=>{ const n=hudp('note'); if(n&&n.visible) seenNotes.add(cn(n)); L('NoteQ').forEach(c=>seenNotes.add(c)); },15); }
function stopWatch(){ clearInterval(seenT); return seenNotes; }
const hasCos=(spr,names)=>{ const have=new Set(sp(spr)[0].getCostumes().map(c=>c.name)); const miss=names.filter(n=>!have.has(n)); return miss; };
const fxSeen=async(ms,pred)=>{ const k=new Set(), c=new Set(); const t0=Date.now(); while(Date.now()-t0<ms){ clones('Fx').forEach(t=>{k.add(lv(t,'K')); c.add(cn(t));}); if(pred&&pred()) break; await sleep(15);} return {k,c}; };
const vil=i=>clones('NPC').find(t=>lv(t,'Part')==='vil'&&lv(t,'Idx')==i);
const avL=n=>clones('Avatar').find(t=>lv(t,'Layer')==n);
async function swordTests(){
  // costumes every dynamic name can reach
  const R=(a,b,f)=>{const o=[]; for(let i=a;i<=b;i++) o.push(f(i)); return o;};
  const poses=['i','w1','w2','w3','w4','r','hw','hg','e','t1','t2','t3','t4',...R(1,17,i=>'s'+i)];
  let miss=hasCos('Avatar',[1,2,3,4].flatMap(k=>poses.map(p=>'w'+k+'_'+p)).concat([1,2,3,4].map(k=>'sh'+k)));
  miss=miss.concat(hasCos('Fx',[1,2,3,4].flatMap(k=>'ABTWH'.split('').flatMap(t=>R(1,5,f=>'tr'+k+t+'_'+f))).concat([1,2,3,4].flatMap(k=>R(1,5,f=>'im'+k+'_'+f)))));
  miss=miss.concat(hasCos('HUD',['ms_1_1_1','ms_1_2_0','ms_2_2_1','ms_3_1_0','ms_4_3_1','skill_h1','skill_h0','ns_1','ns_2','ns_3','pr_13','pr_14','pr_15','pr_16','t_indoor','t_notsale','t_shusui']));
  miss=miss.concat(hasCos('NPC',['room','kade','door_0','door_1','mat','seal_1','seal_2']));
  miss=miss.concat(hasCos('Panel',['jsd_1','jsd_2','jsd_3','bd_legend','b_quest','dlg_kade_0','dlg_kade_gift','srow_11']));
  check(miss.length===0,'all sword costumes exist'+(miss.length?' MISSING '+miss.slice(0,12).join(','):''));
  await goNear(AX,AY,90); clearArena([]); s('Energy',500); s('MaxEnergy',500);
  const items={1:4,2:8,3:5,4:11};
  for(const k of [1,2,3,4]){
    ls('Owned',items[k],1); ls('Equip',2,items[k]); s('ActiveSlot',2); await sleep(200);
    check(g('SwIdx')==k && g('MSet')==4+k,'sword '+k+' equipped (MSet '+g('MSet')+')');
    // combo: steps cycle, poses animate, trails + impacts appear, damage lands
    dummy(1,30,0,99999); s('SwStep',0); s('SwEnd',-9); const steps=new Set(), pose=new Set(), fk=new Set(); let hp0=Number(lv(body(1),'HP'));
    down('j'); const t0=Date.now(); while(Date.now()-t0<1600){ steps.add(g('SwStep')); pose.add(cn(avL(3))); clones('Fx').forEach(t=>fk.add(lv(t,'K')+':'+cn(t).split('_')[0])); await sleep(15);} up('j');
    const n=li('CbN',k);
    check(steps.size>=n && pose.size>=6,'sword '+k+' combo cycles '+n+' steps, '+pose.size+' poses');
    check([...fk].some(x=>x.startsWith('trl:tr'+k)) && [...fk].some(x=>x.startsWith('imp:im'+k)) && Number(lv(body(1),'HP'))<hp0,'sword '+k+' trails + impacts + damage ('+[...fk].filter(x=>/^(trl|imp)/.test(x)).slice(0,4)+')');
    // heavy
    await sleep(700); s('NextSkill',0); dummy(1,32,0,99999); hp0=Number(lv(body(1),'HP'));
    const w=fxSeen(1400); await press('k',60); const hv=await w; const hp1=Number(lv(body(1),'HP'));
    check(hv.k.has('swh') && (k==3 || hp1<hp0),'sword '+k+' heavy attack ('+[...hv.k].join(',')+')');
    if(k==3){ // riposte: getting hit during the stance counters
      await sleep(900); s('NextSkill',0); dummy(1,40,0,99999); hp0=Number(lv(body(1),'HP')); const php=g('HP');
      await press('k',60); await sleep(150); s('PDmgIn',30); await sleep(700);
      check(g('HP')==php && Number(lv(body(1),'HP'))<hp0,'Steel Saber Riposte negates the hit and counters (hp '+php+'->'+g('HP')+' enemy '+hp0+'->'+lv(body(1),'HP')+' rip '+g('RipHit')+')');
    }
    // abilities
    for(let m=1;m<=li('SwMvN',k);m++){
      await sleep(400); clearArena([]); s('PX',AX); s('PY',AY); s('PDir',90); dummy(1,60,0,99999); dummy(2,95,10,99999); hp0=Number(lv(body(1),'HP'))+Number(lv(body(2),'HP'));
      const e0=g('Energy'); down(['z','x','c'][m-1]); await sleep(60); const e1=g('Energy'); up(['z','x','c'][m-1]); const w2=fxSeen(1600); const r=await w2; await sleep(300);
      const hp=Number(lv(body(1),'HP'))+Number(lv(body(2),'HP'));
      check(e1<e0 && li('SwCD',m)>now() && hp<hp0,'sword '+k+' technique '+'ZXC'[m-1]+' ('+[...r.k].filter(x=>x).join(',')+') dmg '+(hp0-hp)+' en '+e0+'->'+e1+' cd '+(li('SwCD',m)-now()).toFixed(1));
      const cdT=li('SwCD',m); await press(['z','x','c'][m-1],60); check(li('SwCD',m)===cdT,'  ...respects its cooldown');
    }
    if(li('SwMvN',k)<3){ const e0=g('Energy'); await press('c',60); check(g('Energy')===e0,'sword '+k+' has no C technique (slot empty)'); }
    check(cn(hudp('mv')).startsWith('ms_'+k) ,'HUD Z slot shows the sword technique ('+cn(hudp('mv'))+')');
  }
  check(g('SwAway')==0,'tossed cutlass returned to the hand');
  // sheath on the back when another slot is active; fruit keys back to fruit moves
  s('ActiveSlot',1); await sleep(150); check(cn(avL(7))==='sh4' && g('MSet')==g('FruitIdx'),'sheathed sword on the back when slot 1 is active');
  s('ActiveSlot',2); await sleep(150); check(cn(avL(7))==='au_0','sheath hidden while the sword is drawn');
  // reset ownership to test the quest from scratch
  ls('Owned',11,0); ls('Equip',2,4); s('ShuQ',0); s('LastShuQ',0); await sleep(150);
}
async function questTests(){
  clearNotes(); watchNotes();
  // the house door: E prompt, enter, Kade inside
  await goNear(-605,-485,0); await sleep(200);
  check(g('NearNPC')==14 && cn(hudp('prompt'))==='pr_14','door of the old house is interactable ("Knock on the door")');
  await press('e'); await sleep(300);
  check(g('InDoor')==1 && part('room',0).visible && part('prop',13).visible,'inside the house: room + Kade visible');
  // talk: accept
  await goNear(li('NX',13),li('NY',13),0); await sleep(200); await press('e'); await waitFor(()=>g('UIMode')==='dialog');
  check(g('DialogId')==='kade_0','Kade greets you');
  await pclick(pPart('opt',1)); await sleep(300); check(g('DialogId')==='kade_1','asking about the rack reveals the story');
  await pclick(pPart('opt',1)); await sleep(400); check(g('ShuQ')==1 && g('UIMode')==='','quest accepted (ShuQ 1)');
  await sleep(300); await press('e'); await waitFor(()=>g('UIMode')==='dialog'); check(g('DialogId')==='kade_hint','Kade gives the clue'); await leaveDialog();
  // leave by walking out through the doorway
  s('PY',li('NY',15)-6); await sleep(250); check(g('InDoor')==0 && Math.abs(Number(g('PX'))+605)<2,'walking through the doorway leaves the house ('+g('InDoor')+' '+g('PX')+','+g('PY')+')');
  // the seal: hidden until near, then dig it up
  const seal=part('prop',16); await goNear(-1215+300,-565,0); await sleep(200); check(!seal.visible,'seal hidden from afar');
  await goNear(-1215,-585,0); await sleep(250); check(seal.visible && g('NearNPC')==16 && cn(hudp('prompt'))==='pr_16','seal glints when you are close ("Dig up the glint")');
  await press('e'); await sleep(300); check(g('ShuQ')==2,'Captain\'s Seal found (ShuQ 2)');
  await press('e'); await sleep(200); check(g('ShuQ')==2,'digging again does nothing');
  // back to Kade: give the seal -> Shusui
  await goNear(-605,-485,0); await sleep(150); await press('e'); await sleep(250);
  await goNear(li('NX',13),li('NY',13),0); await sleep(200); await press('e'); await waitFor(()=>g('UIMode')==='dialog');
  check(g('DialogId')==='kade_ret','Kade recognises the seal');
  await pclick(pPart('opt',1)); await sleep(300); check(g('DialogId')==='kade_gift','completion dialog');
  const xp0=g('XP'), lv0=g('Level'); await pclick(pPart('opt',1)); await sleep(600);
  check(g('ShuQ')==3 && li('Owned',11)==1 && li('Equip',2)==11 && g('ActiveSlot')==2 && g('SwIdx')==4,'Shusui granted + equipped');
  check(g('XP')!=xp0 || g('Level')>lv0,'+300 XP paid');
  await sleep(300); await press('e'); await waitFor(()=>g('UIMode')==='dialog'); check(g('DialogId')==='kade_done','Kade afterwards: no second reward'); await leaveDialog();
  const ns=stopWatch(); check(ns.has('ns_1')&&ns.has('ns_2')&&ns.has('ns_3'),'side quest cards: new, objective, complete ('+[...ns].filter(c=>c.startsWith('ns'))+')');
  s('PY',li('NY',15)-6); await sleep(250);
  // journal shows it
  s('OpenJ',1); await waitFor(()=>g('UIMode')==='journal'); await sleep(250); s('JTab',2); vm.runtime.startHats('event_whenbroadcastreceived',{BROADCAST_OPTION:'Panel Open'}); await sleep(400);
  check(pPart('jside') && cn(pPart('jside'))==='jsd_3','journal Completed tab lists The Weight of the Past');
  await press('l'); await sleep(300);
  // shop: Shusui row, not buyable when not owned; equip when owned
  ls('Equip',2,4); s('ShopId',1); s('UIMode','shop'); vm.runtime.startHats('event_whenbroadcastreceived',{BROADCAST_OPTION:'Panel Open'}); await sleep(400);
  check(clones('Panel').filter(t=>lv(t,'Part')==='row').length===4,'Blade Stall lists 4 rows (Shusui last)');
  await pclick(pPart('btn',4)); await sleep(250); check(li('Equip',2)==11,'owned Shusui can be re-equipped from the stall');
  await press('m'); await sleep(300);
}
async function saveTests(){
  await press('m'); await waitFor(()=>g('UIMode')==='pause'); await sleep(250); s('PanelSel',3); await press('Enter'); await waitFor(()=>g('UIMode')==='save');
  const code=li('SaveCode',1); const f=String(code).split('|');
  check(f[0]==='SC6' && f.length===51 && f[48]==='1' && f[49]==='3','SC6 code stores Shusui + quest state');
  await press('Enter'); await waitFor(()=>g('UIMode')===''); return code;
}
(async()=>{
  const errs=[]; vm.runtime.on('RUNTIME_ERROR', e=>errs.push(e));
  await vm.loadProject(fs.readFileSync(process.argv[2])); Object.defineProperty(vm.runtime.constructor,'MAX_CLONES',{get:()=>400});
  vm.start(); vm.greenFlag(); await sleep(2200);
  s('MenuSel',2); await sleep(60); await press('Enter'); await waitFor(()=>g('GameState')==='creator' && g('Busy')==0);
  ls('Look',6,2); s('PlayerName','Teshun'); await sleep(100);
  click(clones('Button').find(t=>cn(t)==='sail')); await waitFor(()=>g('GameState')==='game' && g('Busy')==0); await sleep(600);
  console.log('clones total',vm.runtime._cloneCounter);
  await swordTests(); await questTests();
  const code=await saveTests();
  const toMenu=async()=>{ await press('m'); await waitFor(()=>g('UIMode')==='pause'); await sleep(250); s('PanelSel',4); await press('Enter'); await waitFor(()=>g('GameState')==='menu'&&g('Busy')==0); };
  const loadCode=async c=>{ s('MenuSel',3); await sleep(60); await press('Enter'); await sleep(300); vm.runtime.emit('ANSWER',c); await waitFor(()=>g('GameState')==='game'&&g('Busy')==0); await sleep(600); };
  await toMenu(); ls('Owned',11,0); s('ShuQ',0); await loadCode(code);
  check(li('Owned',11)==1 && g('ShuQ')==3 && li('Equip',2)==11,'SC6 load restores Shusui + quest');
  const f=code.split('|').slice(0,48); f[0]='SC5'; let cs=0; for(let i=3;i<=48;i++) cs=(cs+Math.round(Number(f[i-1]))*i)%9973; const c5=f.join('|')+'|'+cs;
  await toMenu(); await loadCode(c5);
  check(g('GameState')==='game' && li('Owned',11)==0 && g('ShuQ')==0 && g('LoadOK')==1,'v0.11 SC5 code still loads (no Shusui yet)');
  check(errs.length===0,'no runtime errors '+errs.slice(0,3).join(' | '));
  console.log(fail? fail+' FAILURES':'ALL PASS'); process.exit(0);
})();
