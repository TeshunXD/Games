t=open('test7.js').read()
def R(a,b,n=1):
    global t
    assert t.count(a)==n,(a[:90],t.count(a)); t=t.replace(a,b)
R("counts.HUD===33&&counts.Glyph===106","counts.HUD===35&&counts.Glyph===101")
t=t.replace("===106,'HUD text survives","===101,'HUD text survives")
R("check(g('QActive')==1 && g('UIMode')==='' && g('ToastMsg')==='accept','accept BANDIT BEATER by clicking the button');",
  "await sleep(120); check(g('QActive')==1 && g('UIMode')==='' && L('NoteQ').includes('nq_1') || cn(hudp('note'))==='nq_1','accept BANDIT BEATER by clicking the button (NEW QUEST card queued)');")
R("""  await npcTests();""","""  await npcTests(); clearNotes(); s('LastQA',0); s('LastProg',0);""")
R("""  check(cn(clones('HUD').find(t=>lv(t,'Part')==='quest'))==='q_rook','tracker says talk to Rook');""",
  """  check(!hudp('quest') && !hudp('track').visible && g('TrackPin')==0,'no permanent quest tracker (pin off by default)');
  await waitNoteIdle(12000);""")
R("""  await sleep(250); await press('Enter'); await sleep(200);
  check(g('QActive')==1 && g('UIMode')==='','Enter accepts quest');""","""  startNotes(); await sleep(250); await press('Enter'); await sleep(200);
  check(g('QActive')==1 && g('UIMode')==='','Enter accepts quest');
  await sleep(5600); { const log=stopNotes(); const e=log.find(x=>x.c==='nq_1');
    check(e && e.x[0]>320 && e.x.includes(316) && e.x.every((x,k)=>k===0||x<=e.x[k-1]+0.01||x>=316) ,'NEW QUEST card glides in from the right');
    const hold=e?e.x.filter(x=>x===316).length*15:0, end=e?e.x[e.x.length-1]:0;
    check(e && (log.length===1 || !hudp('note').visible) && !hudp('note').visible,'it glides out by itself after ~4.5 s (held ~'+(hold/1000).toFixed(1)+'s)'); }
  startNotes();""")
R("""  up('j'); await sleep(400);
  check(g('QStep')==1 && g('QActive')==2 && g('QProg')==5,""","""  up('j'); await sleep(400);
  { await sleep(4500); const log=stopNotes(); const seq=log.map(e=>e.c);
    const ip=seq.findIndex(c=>c.startsWith('np_1_')), ic=seq.indexOf('nc_1');
    check(ip>=0 && seq.filter(c=>c.startsWith('np_')).every(c=>/^np_1_[1-4]$/.test(c)),'smaller progress cards for kills ('+seq.join(' > ')+')');
    check(ic>ip && log.every(e=>e.q<=2),'OBJECTIVE COMPLETE card follows; progress cards merged (queue never over 2)');
    check(seq.filter(c=>c==='nc_1').length===1 && !seq.slice(ic+1).some(c=>c.startsWith('np_')),'no stale progress cards after completion'); }
  check(g('QStep')==1 && g('QActive')==2 && g('QProg')==5,""")
R("""  check(cn(clones('HUD').find(t=>lv(t,'Part')==='quest'))==='q_ready' && li('TextVal',6)==='5/5','tracker: RETURN TO CAPTAIN ROOK 5/5');""",
  """  check(li('TextVal',6)==='5/5' && !hudp('track').visible,'progress 5/5 tracked while the tracker stays hidden');""")
R("""  check(g('DialogId')==='turnin1','Rook turn-in dialog'); await sleep(250); await press('Enter'); await sleep(300);""",
  """  check(g('DialogId')==='turnin1','Rook turn-in dialog'); await waitNoteIdle(9000); startNotes(); await sleep(250); await press('Enter'); await sleep(300);""")
R("""  check(Number(g('Gold'))===goldPre+350,'Gold +350 on turn-in ('+goldPre+' -> '+g('Gold')+')');""",
  """  check(Number(g('Gold'))===goldPre+350,'Gold +350 on turn-in ('+goldPre+' -> '+g('Gold')+')');
  { await sleep(1000); const seq=stopNotes().map(e=>e.c); const q=L('NoteQ');
    check(seq[0]==='nr_1','QUEST COMPLETE reward card first ('+seq.join(',')+' | queued '+q.join(',')+')');
    check(g('Level')<3 || q.includes('nv_2') || seq.includes('nv_2'),'next quest availability queued behind the reward'); }""")
R("""  check(g('QStep')==4 && g('ToastMsg')==='conqdone','reward: ship unlocked + Conqueror\\'s Haki awakened');""",
  """  await sleep(150); check(g('QStep')==4 && (cn(hudp('note'))==='nr_3' || L('NoteQ').includes('nr_3')) && !L('NoteQ').slice(0,L('NoteQ').indexOf('nr_3')).some(c=>c.startsWith('np_')),'reward card queued: sloop + Conqueror\\'s Haki (showing '+cn(hudp('note'))+', queue '+L('NoteQ').join(',')+')');""")
R("""check(clones('Panel').length===4,'M opens pause menu');
  await sleep(250); s('PanelSel',2);""","""check(clones('Panel').length===5,'M opens pause menu (Resume, Quests, Save Code, Main Menu)');
  await sleep(250); s('PanelSel',3);""")
R("""code.startsWith('SC3|Teshun|') && code.split('|').length===35""","""code.startsWith('SC4|Teshun|') && code.split('|').length===36""")
t=t.replace("await waitFor(()=>g('UIMode')==='pause'); await sleep(250); s('PanelSel',3); await press('Enter');","await waitFor(()=>g('UIMode')==='pause'); await sleep(250); s('PanelSel',4); await press('Enter');")
R("""  check(clones('Enemy').length===28 && li('EAlive',14)==1,'after load: world rebuilt, Chief farmable post-quest');""",
  """  check(clones('Enemy').length===28 && li('EAlive',14)==1,'after load: world rebuilt, Chief farmable post-quest');
  // tracker pin round trip + SC3 compatibility (tracker off)
  { const f=globalThis.pinCode.split('|'); check(f[34]==='1','pinned code kept');
    await press('m'); await waitFor(()=>g('UIMode')==='pause'); await sleep(250); s('PanelSel',4); await press('Enter'); await waitFor(()=>g('GameState')==='menu'&&g('Busy')==0);
    s('MenuSel',3); await sleep(60); await press('Enter'); await sleep(300); vm.runtime.emit('ANSWER',globalThis.pinCode); await waitFor(()=>g('GameState')==='game'&&g('Busy')==0);
    await sleep(500); check(g('TrackPin')==1 && hudp('track').visible && String(g('QStep'))===f[31],'loading a pinned code: tracker pinned again, quest step '+g('QStep'));
    const s3=f.slice(0,34); s3[0]='SC3'; let a=0; for(let i=3;i<=34;i++) a=(a+Math.round(Number(s3[i-1]))*i)%9973; const sc3=s3.join('|')+'|'+a;
    await press('m'); await waitFor(()=>g('UIMode')==='pause'); await sleep(250); s('PanelSel',4); await press('Enter'); await waitFor(()=>g('GameState')==='menu'&&g('Busy')==0);
    s('MenuSel',3); await sleep(60); await press('Enter'); await sleep(300); vm.runtime.emit('ANSWER',sc3); await waitFor(()=>g('GameState')==='game'&&g('Busy')==0);
    await sleep(400); check(g('TrackPin')==0 && !hudp('track').visible && String(g('QStep'))===f[31] && String(g('QProg'))===f[33],'v0.8 SC3 code still loads (tracker off, quest kept)'); }""")
R("""  check(clones('HUD').find(t=>lv(t,'Part')==='lvlup').visible,'LEVEL UP banner shown');""",
  """  check(clones('HUD').find(t=>lv(t,'Part')==='lvlup').visible,'LEVEL UP banner shown');
  await waitNoteIdle(12000);
  { const before=[g('QStep'),g('QActive'),g('QProg')]; const code=await journalTests(); globalThis.pinCode=code;
    check(JSON.stringify(before)===JSON.stringify([g('QStep'),g('QActive'),g('QProg')]),'journal + tracker never changed quest progress'); }""")
R("""(async()=>{""",open('quest.js').read()+"""
(async()=>{""")
open('test8.js','w').write(t)
