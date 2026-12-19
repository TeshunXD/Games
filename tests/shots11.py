import asyncio, base64, sys, os
from playwright.async_api import async_playwright
SB3=sys.argv[1]; OUT=sys.argv[2]; os.makedirs(OUT,exist_ok=True)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--use-gl=swiftshader","--enable-webgl","--ignore-gpu-blocklist"])
        pg = await b.new_page(viewport={"width":640,"height":480})
        await pg.goto(""+__import__("pathlib").Path(__file__).resolve().parent.joinpath("render.html").as_uri()+"")
        await pg.evaluate("b64=>boot(b64)", base64.b64encode(open(SB3,'rb').read()).decode())
        ev=pg.evaluate; wait=pg.wait_for_timeout
        await wait(2500)
        await ev("V('Look').value[5]=2; V('PlayerName').value='Rookie'; vm.runtime.startHats('event_whenbroadcastreceived',{BROADCAST_OPTION:'New Game'})"); await wait(9000)
        await ev("""window.now=()=>vm.runtime.ioDevices.clock.projectTimer(); window.body=i=>vm.runtime.targets.find(t=>!t.isOriginal&&t.sprite.name==='Enemy'&&t.lookupVariableByNameAndType('Role').value==='body'&&t.lookupVariableByNameAndType('Slot').value==i);
          window.setE=(i,n,x)=>{body(i).lookupVariableByNameAndType(n).value=x;}; V('Level').value=5; V('Gold').value=860; V('NoteQ').value=[]; V('NoteP').value=[];""")
        shot=lambda n: pg.screenshot(path=OUT+"/"+n+".png")
        # plaza: villagers, Sera, fountain shimmer
        await ev("V('PX').value=-100; V('PY').value=-350; V('PDir').value=0"); await wait(2500); await shot("a_plaza")
        # villager greeting
        await ev("const v=vm.runtime.targets.find(t=>!t.isOriginal&&t.sprite.name==='NPC'&&t.lookupVariableByNameAndType('Part').value==='vil'&&t.lookupVariableByNameAndType('Idx').value==2); V('PX').value=v.lookupVariableByNameAndType('VX').value-50; V('PY').value=v.lookupVariableByNameAndType('VY').value; V('PDir').value=90"); await wait(900); await shot("b_greet")
        # harbor + bounty board + lighthouse beacon
        await ev("V('PX').value=420; V('PY').value=-860; V('PDir').value=0"); await wait(1500); await shot("c_harbor_board")
        await ev("V('PX').value=900; V('PY').value=-760; V('PDir').value=0"); await wait(1500); await shot("d_lighthouse")
        # hidden chest + discovery card
        await ev("V('PX').value=740; V('PY').value=250; V('PDir').value=0"); await wait(1200); await shot("e_hollow_discovery")
        # shipwreck shore ocean fx
        await ev("V('PX').value=-1280; V('PY').value=-420; V('PDir').value=270"); await wait(2600); await shot("f_wreck")
        await ev("V('PX').value=1280; V('PY').value=-10; V('PDir').value=90"); await wait(2600); await shot("g_cove")
        await ev("V('PX').value=40; V('PY').value=900; V('PDir').value=0"); await wait(2600); await shot("h_lookout")
        await ev("V('PX').value=0; V('PY').value=520; V('PDir').value=0"); await wait(2600); await shot("i_shrine")
        await ev("V('PX').value=880; V('PY').value=420; V('PDir').value=0; for(let j=1;j<=14;j++){ setE(j,'State','dead'); setE(j,'RespT',1e9); V('EAlive').value[j-1]=0; }"); await wait(1500); await wait(2500); await shot("j_campfire")
        # combat: telegraph + combo + title
        await ev("""V('PX').value=-1290; V('PY').value=0; V('PDir').value=90; V('TitleSel').value=3; V('Mile').value[2]=1;
          setE(1,'X',-1262); setE(1,'Y',0); setE(1,'HX',-1262); setE(1,'HY',0); setE(1,'HP',3000); setE(1,'MaxH',3000); setE(1,'State','chase'); setE(1,'Aggro',1); setE(1,'Cd',0); V('EAlive').value[0]=1;
          V('ComboN').value=14; V('ComboT').value=now()+1.5;"""); await wait(330); await shot("k_telegraph_combo")
        await ev("setE(1,'HP',0); V('EDmg').value[0]=0;"); await wait(160); await shot("l_dying")
        await wait(120); await shot("m_poof")
        # bounty board panel
        await ev("V('BState').value[1]=1; V('BProg').value[1]=2; V('BState').value[0]=2; V('BProg').value[0]=6; V('PX').value=380; V('PY').value=-870; V('ComboT').value=-9"); await wait(600)
        await ev("V('IReq').value=12"); await wait(800); await shot("n_bounty_panel")
        await ev("V('UIMode').value=''; vm.runtime.startHats('event_whenbroadcastreceived',{BROADCAST_OPTION:'Panel Close'})"); await wait(500)
        # journal titles
        await ev("V('Mile').value=[1,1,1,0,0,1,0,0]; V('KillsTotal').value=27; V('MaxCombo').value=9; V('JTab').value=3; V('OpenJ').value=1"); await wait(1500); await shot("o_titles")
        await ev("V('UIMode').value=''; vm.runtime.startHats('event_whenbroadcastreceived',{BROADCAST_OPTION:'Panel Close'})"); await wait(500)
        # milestone / bounty notes
        await ev("V('NoteQ').value=['nm_3']; V('NoteP').value=[1]"); await wait(1300); await shot("p_milestone_note")
        await ev("V('NoteQ').value=['nbp_2_3']; V('NoteP').value=[0]"); await wait(5000); await wait(1300); await shot("q_bounty_note")
        await b.close()
asyncio.run(main())
