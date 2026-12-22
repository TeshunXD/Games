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
  const SHOP={8:[1,3],9:[2,2],10:[3,4]};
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
  await pclick(pPart('opt',1)); await waitFor(()=>g('DialogId')==='sera',1500); check(g('DialogId')==='sera','Back returns to Sera\'s menu');
  await sleep(250); s('PanelSel',3); await press('Enter'); await sleep(250); check(g('HP')==g('MaxHP') && g('Energy')==g('MaxEnergy') && g('ToastMsg')==='rested' && g('UIMode')==='','Rest at the fountain (keyboard): HP + Energy restored ['+[g('HP'),g('MaxHP'),g('Energy'),g('MaxEnergy'),g('ToastMsg'),g('UIMode'),g('DialogId'),g('PanelSel')].join(' ')+']');
  // ---- Hale + ship before the Chief falls
  await goNear(500,-1000,90); await clickActor('npc',7); await waitFor(()=>g('UIMode')==='dialog'); check(g('DialogId')==='hale_lock','clicking the locked sloop -> Hale explains'); await leaveDialog();
  // ---- Rook's marker follows quest progress
  const mk=()=>cn(part('mark',1));
  await goNear(520,-950,90); await sleep(150);
  check(mk()==='mk_new' && part('mark',1).visible,'Rook marker: ! (quest available)');
  await clickActor('npc',1); await waitFor(()=>g('UIMode')==='dialog'); await pclick(pPart('opt',1)); await sleep(300);
  check(g('QActive')==1 && g('UIMode')==='' && g('ToastMsg')==='accept','accept BANDIT BEATER by clicking the button'); await sleep(100);
  check(mk()==='mk_busy','Rook marker: ... (in progress)');
  s('QProg',2); await clickActor('npc',1); await waitFor(()=>g('UIMode')==='dialog'); await sleep(200);
  const prog=clones('Glyph').filter(t=>lv(t,'Group')==='dialog'&&t.visible).map(cn).join('');
  check(g('DialogId')==='busy' && prog==='c_2c_/c_5','busy dialog tracks progress ('+prog+')'); await leaveDialog();
  s('QProg',0); s('QActive',0); await sleep(150);
  check(g('ObjX')==600 && g('ObjY')==-900,'minimap star points to Rook at the harbor');
}
