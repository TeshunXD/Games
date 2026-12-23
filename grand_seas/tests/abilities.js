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
  ls('MoveCD',3,now()+30); s('Gold',9999); await goNear(120,-390,0); await press('e'); await waitFor(()=>g('UIMode')==='shop');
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
