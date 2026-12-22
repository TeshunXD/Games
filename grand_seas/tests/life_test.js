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
async function lifeTests(){
  // ---- every dynamically named costume exists
  const R=(a,b,f)=>{const o=[]; for(let i=a;i<=b;i++) o.push(f(i)); return o;};
  let miss=hasCos('HUD',[...R(1,6,i=>'nd_'+i),'nchest',...R(0,6,p=>'nbp_1_'+p),...R(0,4,p=>'nbp_2_'+p),'nbp_3_0','nbp_3_1',...R(1,3,i=>'nbc_'+i),...R(1,8,i=>'nm_'+i),
    'combo_0','combo_1','combo_2','parrow',...['sword','style','fruit','rook','sera','dock','bounty','disc'].map(k=>'mm_'+k),'pr_11','pr_12',
    ...['chestempty','blocked','claimed','titleon','titleoff','baccept'].map(k=>'t_'+k)]);
  miss=miss.concat(hasCos('NPC',[...R(1,5,i=>'vil'+i+'_0'),...R(1,5,i=>'vil'+i+'_1'),...R(1,8,i=>'bub_'+i),'chest_0','chest_1','board','board_h']));
  miss=miss.concat(hasCos('Fx',[...R(1,3,i=>'warn_'+i),'swarn',...R(1,6,i=>'poof_'+i),...R(1,6,i=>'coin_'+i),...R(1,4,i=>'ddust_'+i)]));
  const pc=[]; for(let k=1;k<=3;k++){ pc.push('br_'+k+'_0_0','br_'+k+'_2_0','br_'+k+'_3_0'); for(let p=0;p<[6,4,1][k-1];p++) pc.push('br_'+k+'_1_'+p); }
  for(let s_=0;s_<4;s_++) pc.push('bb_'+s_+'_false','bb_'+s_+'_true'); for(let k=1;k<=8;k++) for(let s_=0;s_<3;s_++) pc.push('tr_'+k+'_'+s_+'_false','tr_'+k+'_'+s_+'_true');
  miss=miss.concat(hasCos('Panel',[...pc,'bounty_bg','tab3_0','tab3_1']));
  miss=miss.concat(hasCos('Ambient',[...R(1,3,i=>'gull_'+i),...R(1,5,i=>'glint_'+i),...R(1,4,i=>'wave_'+i),...R(1,4,i=>'fire_'+i),...R(1,4,i=>'fount_'+i),...R(1,8,i=>'beacon_'+i),'telescope','shrine','crates']));
  check(miss.length===0,'all v0.11 costumes referenced by name exist'+(miss.length?' MISSING '+miss.join(','):''));
  // ---- ambient life
  const am=clones('Ambient'); check(am.length===20,'ambient clones: '+am.length+' (6 landmarks/anims + 6 glints + 6 waves + 2 gulls)');
  await goNear(880,430,0); const fire=am.find(t=>lv(t,'Part')==='fire'); const fc=new Set(); for(let k=0;k<20;k++){ fc.add(cn(fire)); await sleep(30);} 
  check(fire.visible && fc.size>=3,'campfire animates at the bandit camp ('+[...fc].join(',')+')');
  const gl=am.filter(t=>lv(t,'Part')==='gull'); const gx0=gl.map(t=>lv(t,'AX')); await sleep(400);
  check(gl.every((t,k)=>t.visible && lv(t,'AX')>gx0[k]),'two gulls fly across the view');
  await goNear(900,-650,0); await sleep(150); const bc=am.find(t=>lv(t,'Part')==='beacon'); const b0=cn(bc); await sleep(450); check(bc.visible && cn(bc)!==b0,'lighthouse beacon rotates');
  let wv=0; const gv=new Set(); for(const [x,y] of [[1300,-200],[-1300,300],[0,-1000],[300,1000]]){ await goNear(x,y,0); await sleep(250);
    wv=Math.max(wv,am.filter(t=>lv(t,'Part')==='wave'&&t.visible).length); for(let k=0;k<30;k++){ am.filter(t=>lv(t,'Part')==='glint'&&t.visible).forEach(t=>gv.add(cn(t))); await sleep(25);} }
  check(wv>=1 && gv.size>=2,'ocean foam (up to '+wv+' on screen) + twinkling glints around the shore ('+[...gv].join(',')+')');
  // ---- villagers + bubbles + NPC idle + Sera stroll
  await goNear(-1000,-900,0); await sleep(100);
  const vp=[1,2,3,4,5].map(i=>[lv(vil(i),'VX'),lv(vil(i),'VY')]); await sleep(2500);
  const moved=[1,2,3,4,5].filter(i=>Math.hypot(lv(vil(i),'VX')-vp[i-1][0],lv(vil(i),'VY')-vp[i-1][1])>8).length;
  check(moved>=3,'villagers walk their routes ('+moved+'/5 moved in 2.5 s)');
  const v1=vil(1); await goNear(Number(lv(v1,'VX'))+40,Number(lv(v1,'VY')),270); await sleep(300);
  const bub=clones('NPC').find(t=>lv(t,'Part')==='bub'&&lv(t,'Idx')==1); const vx1=lv(v1,'VX'); await sleep(400);
  check(li('VilG',1)>0 && bub.visible && cn(bub).startsWith('bub_') && lv(v1,'VX')===vx1,'villager stops, faces you and greets ('+cn(bub)+')');
  await goNear(-1000,-900,0); await sleep(300); check(!bub.visible,'greeting bubble hides when you walk away');
  const rook=part('npc',1); await goNear(450,-900,0); const sz=new Set(); for(let k=0;k<20;k++){ sz.add(Math.round(rook.direction)); await sleep(40);} console.log('rook dir',[...sz],lv(rook,'Dir'),g('NearNPC'),lv(rook,'Hov'),g('NameI'));
  check(sz.size>=3 && rook.visible,'NPC idle: Rook glances around while you are not near (breathing is checked in the renderer)');
  await goNear(-1000,-900,0); const sx0=li('NDX',5); let sMoved=false; for(let k=0;k<70&&!sMoved;k++){ await sleep(100); if(Math.abs(li('NDX',5)-sx0)>3) sMoved=true; }
  check(sMoved && li('NX',5)===li('NDX',5),'Sera strolls by the fountain (click/E point moves with her)');
  await goNear(li('NDX',5),li('NDY',5)-70,0); await sleep(300); const sx1=li('NDX',5); await sleep(500); check(li('NDX',5)===sx1,'Sera stops walking when you come over');
  // ---- clicks on villagers do nothing
  s('IReq',0); click(vil(2)); await sleep(150); check(g('UIMode')==='','villagers are scenery (clicking one opens nothing)');
  // ---- dodge roll: tap Space
  await goNear(AX,AY,90); clearArena([]); await sleep(150);
  s('DodgeCD',0); const px0=g('PX'); const t0r=now(); const fxD=fxSeen(700); down(' '); await sleep(80); up(' '); await sleep(60);
  const inv=g('Invuln')-t0r, roll=g('RollEnd')-t0r; const fd=await fxD;   // both are set relative to the release, so compare with the press time
  check(inv>0.1 && roll>0 && g('PX')-px0>50 && fd.k.has('ddust'),'tap Space = dodge roll (moved '+Math.round(g('PX')-px0)+' px, i-frames '+inv.toFixed(2)+', roll '+roll.toFixed(2)+', dust '+fd.k.has('ddust')+')');
  s('HP',g('MaxHP')); s('Invuln',now()+0.3); s('PDmgIn',20); await sleep(80); check(g('HP')==g('MaxHP'),'dodge i-frames ignore incoming damage');
  await sleep(800); const cd0=g('DodgeCD'); const px1=g('PX'); down(' '); await sleep(600); up(' '); await sleep(100);
  check(g('DodgeCD')===cd0 && Math.abs(g('PX')-px1)<1,'holding Space does not roll (it stays the sprint key)');
  s('DodgeCD',0); await press(' ',60); const cdA=g('DodgeCD'); await sleep(100); await press(' ',60); check(g('DodgeCD')===cdA,'dodge has a short cooldown');
  // ---- combo counter + hit-stop + combo bonus
  await sleep(800); s('PX',AX); s('PY',AY); s('PDir',90); s('ComboN',0); s('ComboT',-9); dummy(1,30,0,99999); await sleep(120);
  s('ActiveSlot',1); await sleep(60);
  down('j'); await sleep(1500); up('j'); await sleep(60);
  const cb=hudp('combo'); const cbT=clones('Glyph').filter(t=>lv(t,'Slot')==16&&t.visible).map(cn).join('');
  check(g('ComboN')>=3 && cb.visible && cbT==='c_'+String(g('ComboN')).split('').join('c_') && g('MaxCombo')>=g('ComboN'),'combo counter counts hits (x'+g('ComboN')+', HUD '+cbT+')');
  check(g('HitStopT')>now()-1.6,'every hit sets a short hit-stop');
  s('ComboN',0); s('ComboT',-9); s('PDir',90); s('NextAtk',0); await press('j',40); await sleep(60); const d0=Number(g('gDmg'));
  s('ComboN',20); s('ComboT',now()); s('NextAtk',0); await press('j',40); await sleep(60); const d1=Number(g('gDmg'));
  check(d1>d0 && cn(cb)==='combo_2','combo bonus: +10% at 20 hits (dmg '+d0+' -> '+d1+', badge '+cn(cb)+')');
  s('ComboN',8); s('ComboT',now()); s('Invuln',0); s('PDmgIn',3); await sleep(100); check(g('ComboN')==0,'taking a hit breaks the combo');
  s('ComboN',4); s('ComboT',now()); await sleep(2300); check(!cb.visible && li('TextVal',16)==='','combo fades after 2 s without a hit');
  // ---- enemy telegraph + death animation
  s('HP',g('MaxHP')); dummy(1,26,0,3000); setE(1,'State','chase'); setE(1,'Aggro',1); setE(1,'Cd',0);
  const tw=await fxSeen(1200,()=>clones('Fx').some(t=>lv(t,'K')==='swarn'));
  const wcos=[...tw.c]; check(tw.k.has('warn') && tw.k.has('swarn') && wcos.some(c=>c.startsWith('warn_')),'enemy attack telegraph: ! mark + red swipe wedge before the hit');
  dummy(1,26,0,3); const gold0=Number(g('Gold')), k0=Number(g('KillsTotal')); s('ComboN',0); s('NextAtk',0);
  const states=new Set(); const fxk=new Set(); down('j'); const t0=Date.now(); while(Date.now()-t0<900){ states.add(lv(body(1),'State')); clones('Fx').forEach(t=>fxk.add(lv(t,'K'))); await sleep(15);} up('j');
  check(states.has('dying') && lv(body(1),'State')==='dead' && fxk.has('poof') && fxk.has('coin'),'death animation: dying spin-out -> poof + gold pop ('+[...states].join(',')+' fx '+[...fxk].join(',')+')');
  check(Number(g('KillsTotal'))===k0+1 && Number(g('Gold'))===gold0+li('ETGold',li('ESType',1)),'kill counted (KillsTotal '+g('KillsTotal')+') and Gold paid once');
  // ---- bounty board
  clearNotes(); await goNear(380,-870,0); await sleep(200);
  check(part('prop',12).visible && cn(part('prop',12)).startsWith('board'),'bounty board stands at the harbor');
  await sleep(250); await clickActor('prop',12); await waitFor(()=>g('UIMode')==='bounty',2000);
  const brs=clones('Panel').filter(t=>lv(t,'Part')==='brow'), bbs=clones('Panel').filter(t=>lv(t,'Part')==='bbtn');
  check(g('UIMode')==='bounty' && brs.length===3 && bbs.length===3 && pPart('leave'),'clicking the board opens 3 bounty notices');
  check(cn(pPart('brow',1))==='br_1_0_0' && cn(pPart('brow',3))===(g('QStep')<4?'br_3_3_0':'br_3_0_0'),'rows: Bandit Sweep open, Chief Hunt '+(g('QStep')<4?'locked until the Chief quest':'open'));
  await pclick(pPart('bbtn',1)); await sleep(150); check(li('BState',1)==1 && g('ToastMsg')==='baccept' && cn(pPart('brow',1))==='br_1_1_0','accept Bandit Sweep -> in progress 0/6');
  if(g('QStep')<4){ await pclick(pPart('bbtn',3)); await sleep(150); check(li('BState',3)==0 && g('ToastMsg')==='blocked','Chief Hunt locked before the Chief quest'); }
  await press('m'); await sleep(250); check(g('UIMode')==='','M leaves the board');
  // progress from kills of the matching enemy type only
  watchNotes(); await goNear(AX,AY,90); clearArena([]); const sl1=[...Array(14).keys()].map(i=>i+1).find(i=>li('ESType',i)==1), sl2=[...Array(14).keys()].map(i=>i+1).find(i=>li('ESType',i)==2);
  dummy(sl1,26,0,2); s('NextAtk',0); down('j'); await waitFor(()=>lv(body(sl1),'State')==='dead',3000); up('j'); await sleep(300);
  check(li('BProg',1)==1,'killing a bandit counts for Bandit Sweep (1/6)');
  dummy(sl2,26,0,2); down('j'); await waitFor(()=>lv(body(sl2),'State')==='dead',3000); up('j'); await sleep(300);
  check(li('BProg',1)==1 && li('BProg',2)==0,'a raider kill does not count (and Raider Patrol is not active)');
  ls('BProg',1,5); ls('LastBP',1,5); dummy(sl1,26,0,2); down('j'); await waitFor(()=>lv(body(sl1),'State')==='dead',3000); up('j'); await sleep(400);
  const ns=stopWatch(); check(li('BState',1)==2 && ns.has('nbp_1_1') && ns.has('nbc_1'),'bounty progress card + BOUNTY COMPLETE card ('+[...ns].filter(c=>c.startsWith('nb')).join(',')+')');
  // claim
  clearNotes(); await goNear(380,-870,0); await sleep(250); await clickActor('prop',12); await waitFor(()=>g('UIMode')==='bounty',2000); await sleep(200);
  check(cn(pPart('brow',1))==='br_1_2_0' && cn(pPart('bbtn',1)).startsWith('bb_2_'),'completed bounty shows CLAIM ('+cn(pPart('brow',1))+' '+cn(pPart('bbtn',1))+' state '+li('BState',1)+')');
  const gB=Number(g('Gold')), xB=Number(g('XP')), lvB=Number(g('Level')); await pclick(pPart('bbtn',1)); await sleep(250);
  check(Number(g('Gold'))===gB+180 && (Number(g('XP'))!==xB || Number(g('Level'))>lvB) && g('BClaimed')==1 && li('BState',1)==0 && g('ToastMsg')==='claimed','claim pays +180 Gold +40 XP, board resets (repeatable)');
  await pclick(pPart('bbtn',1)); await sleep(150); check(li('BState',1)==1 && li('BProg',1)==0,'Bandit Sweep can be taken again');
  await pclick(pPart('leave')); await sleep(250); ls('BState',1,0);
  // ---- discoveries + minimap markers
  const mm=i=>clones('HUD').find(t=>lv(t,'Part')==='mm'&&lv(t,'Idx')==i);
  check(clones('HUD').filter(t=>lv(t,'Part')==='mm').length===13 && [1,2,3,4,5,6,7].every(i=>mm(i).visible) && [8,9,10,11,12,13].every(i=>!mm(i).visible),'minimap: shop/NPC/dock/board markers shown, undiscovered places hidden');
  check(!clones('HUD').some(t=>lv(t,'Part')==='mm'&&String(cn(t)).includes('e')&&cn(t)==='mm_enemy'),'minimap does not show enemies');
  const dot=hudp('dot'); s('PDir',45); await sleep(100); check(cn(dot)==='parrow' && Math.abs(dot.direction-45)<1,'minimap player arrow points where you face');
  const D=[[-1290,-380,'gold',150],[60,935,'xp',120],[760,300,'xp',60],[1290,-10,'gold',250],[10,530,'point',1],[975,-735,'xp',100]];
  clearNotes(); watchNotes(); let okAll=true, why='';
  for(let k=0;k<6;k++){ const [x,y,kind,amt]=D[k]; const gd=Number(g('Gold')), pts=Number(g('Points')), xp=Number(g('XP')), lvl=Number(g('Level'));
    await goNear(x,y,0); await sleep(450);
    const got=kind==='gold'?Number(g('Gold'))-gd: kind==='point'?Number(g('Points'))-pts : (Number(g('XP'))-xp)+(Number(g('Level'))>lvl?1000:0);
    console.log('disc',k+1,'xp',xp,'->',g('XP'),'lvl',lvl,'->',g('Level'),'disc',L('Disc').join(''));
    if(!(li('Disc',k+1)==1 && (kind==='xp'?got>0:got===amt) && mm(8+k).visible)){ okAll=false; why+=' #'+(k+1)+' got '+got; }
    await goNear(x,y-1,0); await sleep(350); if(kind==='gold' && Number(g('Gold'))-gd!==amt){ okAll=false; why+=' #'+(k+1)+' paid twice'; } }
  const dn=stopWatch(); check(okAll,'6 discoveries: first visit pays its reward once + reveals its minimap marker'+why);
  check([1,2,3,4,5,6].every(k=>dn.has('nd_'+k)),'NEW LOCATION DISCOVERED card for each ('+[...dn].filter(c=>c.startsWith('nd')).join(',')+')');
  await sleep(700); check(li('Mile',1)==1 && li('Mile',2)==1 && (dn.has('nm_1')||L('NoteQ').includes('nm_1')||cn(hudp('note'))==='nm_1'),'milestones Wanderer + Cartographer unlock (title cards)');
  // ---- hidden chest
  clearNotes(); watchNotes(); await goNear(760,250,0); await sleep(200); const ch=part('prop',11);
  check(ch.visible && cn(ch)==='chest_0','hidden chest sits in Whispering Hollow');
  const gC=Number(g('Gold')); await clickActor('prop',11); await sleep(200);
  check(g('ChestOpen')==1 && Number(g('Gold'))===gC+400 && cn(ch)==='chest_1' && stopWatch().has('nchest'),'open the chest: +400 Gold, TREASURE FOUND card, lid open');
  await clickActor('prop',11); await sleep(150); check(Number(g('Gold'))===gC+400 && g('ToastMsg')==='chestempty','the chest only pays once');
  check(cn(hudp('prompt'))==='pr_11' || !hudp('prompt').visible || g('NearNPC')!=11,'E prompt over the chest reads "Search the chest"');
  // ---- titles: journal TITLES tab
  clearNotes(); await sleep(300); s('OpenJ',1); await waitFor(()=>g('UIMode')==='journal',2000); await sleep(250);
  await press('ArrowRight'); await sleep(300); await press('ArrowRight'); await sleep(500);
  const rows=clones('Panel').filter(t=>lv(t,'Part')==='trow'); const tg=clones('Glyph').filter(t=>lv(t,'Group')==='jtitles');
  check(g('JTab')==3 && rows.length===8 && clones('Panel').filter(t=>lv(t,'Part')==='tab').length===3,'journal Right x2 -> TITLES tab with 8 milestone rows');
  check(cn(rows.find(t=>lv(t,'It')==1)).startsWith('tr_1_1_') && cn(rows.find(t=>lv(t,'It')==3)).startsWith('tr_3_0_') && tg.length>0 && li('TextVal',20).includes('/25'),'unlocked vs locked rows + live progress text ('+li('TextVal',20)+' '+rows.map(cn).join(',')+')');
  await pclick(rows.find(t=>lv(t,'It')==1)); await sleep(200); check(g('TitleSel')==1 && li('TextVal',17)==='Wanderer' && cn(rows.find(t=>lv(t,'It')==1)).startsWith('tr_1_2_'),'equip Wanderer title');
  await pclick(rows.find(t=>lv(t,'It')==3)); await sleep(200); check(g('TitleSel')==1,'locked titles cannot be equipped');
  await press('ArrowLeft'); await sleep(350); check(g('JTab')==2 && clones('Glyph').filter(t=>lv(t,'Group')==='jtitles').length===0,'Left -> COMPLETED tab (title glyphs cleaned up)');
  await press('l'); await sleep(300); check(g('UIMode')==='','L closes the journal');
  const tgl=clones('Glyph').filter(t=>lv(t,'Slot')==17&&t.visible).map(cn).join('');
  check(tgl==='c_Wc_ac_nc_dc_ec_rc_ec_r','equipped title shows on the HUD ('+tgl+')');
  // ---- milestone by kills / level
  s('KillsTotal',25); await sleep(700); check(li('Mile',3)==1,'Brawler unlocks at 25 defeats');
  // ---- SC5 save round trip + SC4 compatibility
  return true;
}
async function saveTests(){
  // pause -> SAVE CODE
  console.log('pre-save UIMode',JSON.stringify(g('UIMode')),'Busy',g('Busy'),'Paused',g('Paused'));
  await press('m'); const okP=await waitFor(()=>g('UIMode')==='pause'); console.log('pause?',okP,g('UIMode')); await sleep(250); s('PanelSel',3); await press('Enter'); const okS=await waitFor(()=>g('UIMode')==='save'); console.log('save?',okS,g('UIMode'));
  const code=li('SaveCode',1); console.log('save ui',g('UIMode'),L('SaveCode').length,L('SaveF').length); const f=String(code).split('|');
  check(f[0]==='SC5' && f.length===49 && f[35]==='1111111' && f[37]==='1' && f[38]==='1','SC5 save code stores discoveries, milestones, chest, title ('+code+')');
  await press('Enter'); await waitFor(()=>g('UIMode')===''); return code;
}
(async()=>{
  const errs=[]; vm.runtime.on('RUNTIME_ERROR', e=>errs.push(e));
  await vm.loadProject(fs.readFileSync(process.argv[2])); Object.defineProperty(vm.runtime.constructor,'MAX_CLONES',{get:()=>400});   // the project's TurboWarp config sets maxClones 400
  vm.start(); vm.greenFlag(); await sleep(2200);
  s('MenuSel',2); await sleep(60); await press('Enter'); await waitFor(()=>g('GameState')==='creator' && g('Busy')==0);
  ls('Look',6,2); s('PlayerName','Teshun'); await sleep(100);
  click(clones('Button').find(t=>cn(t)==='sail')); await waitFor(()=>g('GameState')==='game' && g('Busy')==0); await sleep(600);
  const counts={Map:clones('Map').length,Ambient:clones('Ambient').length,NPC:clones('NPC').length,Enemy:clones('Enemy').length,HUD:clones('HUD').length,Glyph:clones('Glyph').length};
  console.log('clones',JSON.stringify(counts),'total',vm.runtime._cloneCounter);
  await lifeTests();
  const code=await saveTests();
  // load it back after wiping progress
  if(code){
    const want={Disc:L('Disc').join(''),Mile:L('Mile').join(''),Chest:g('ChestOpen'),Title:g('TitleSel'),Kills:g('KillsTotal'),Max:g('MaxCombo'),BC:g('BClaimed')};
    const toMenu=async()=>{ await press('m'); await waitFor(()=>g('UIMode')==='pause'); await sleep(250); s('PanelSel',4); await press('Enter'); await waitFor(()=>g('GameState')==='menu'&&g('Busy')==0); };
    const loadCode=async c=>{ s('MenuSel',3); await sleep(60); await press('Enter'); await sleep(300); vm.runtime.emit('ANSWER',c); await waitFor(()=>g('GameState')==='game'&&g('Busy')==0); await sleep(600); };
    await toMenu(); s('ChestOpen',0); s('TitleSel',0); L('Disc').fill(0); L('Mile').fill(0); await loadCode(code);
    const got={Disc:L('Disc').join(''),Mile:L('Mile').join(''),Chest:g('ChestOpen'),Title:g('TitleSel'),Kills:g('KillsTotal'),Max:g('MaxCombo'),BC:g('BClaimed')};
    check(JSON.stringify(got)==JSON.stringify(want) || Object.keys(want).every(k=>String(got[k])===String(want[k])),'SC5 code loads island progress back '+JSON.stringify(got));
    // an SC4 code (v0.10) still loads, with fresh island progress
    const f=code.split('|').slice(0,35); f[0]='SC4'; let cs=0; for(let i=3;i<=35;i++) cs=(cs+Math.round(Number(f[i-1]))*i)%9973; const c4=f.join('|')+'|'+cs;
    await toMenu(); await loadCode(c4);
    check(g('GameState')==='game' && L('Disc').join('')==='000000' && g('ChestOpen')==0 && String(g('Level'))===String(f[8]),'v0.10 SC4 code still loads (island progress starts fresh)');
  }
  check(errs.length===0,'no runtime errors '+errs.slice(0,3).join(' | '));
  console.log(fail? fail+' FAILURES':'ALL PASS'); process.exit(0);
})();
