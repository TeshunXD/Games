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
  if(n.visible){ check(Math.abs(n.y-130)<6 && (n.y+36*0.82)<(tr.y-24*0.82),'notification sits below the pinned tracker (note y '+Math.round(n.y)+', tracker y '+tr.y+')'); }
  else { clearNotes(); }
  s('QActive',st0[1]); s('QProg',st0[2]); s('LastQA',st0[1]); s('LastProg',st0[2]); clearNotes(); await sleep(150);
  // ---- save/load keeps the pin
  await press('m'); await waitFor(()=>g('UIMode')==='pause'); await sleep(250); s('PanelSel',3); await press('Enter'); await waitFor(()=>g('UIMode')==='save');
  const code=li('SaveCode',1); const f=code.split('|');
  check(f[0]==='SC4' && f.length===36 && f[34]==='1','save code SC4 stores the tracker pin (field 35 = '+f[34]+')');
  await sleep(250); await press('Enter'); await waitFor(()=>g('UIMode')==='');
  // ---- OFF: slides out and disappears, quests still intact
  await sleep(300); await press('l'); await waitFor(()=>g('UIMode')==='journal'); await sleep(250); s('PanelSel',1); await press('Enter'); await sleep(250); await press('l'); await waitFor(()=>g('UIMode')==='',1500);
  const xo=[]; for(let k=0;k<30;k++){ xo.push(tr.visible?tr.x:'hid'); await sleep(15);} 
  check(g('TrackPin')==0 && xo.includes('hid') && typeof xo[1]==='number' && xo[1]>=316 && g('QStep')==st0[0] && g('QActive')==st0[1],'toggle OFF: tracker glides out then hides; quest kept (QStep '+g('QStep')+')');
  return code;
}
