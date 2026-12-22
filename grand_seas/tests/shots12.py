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
          window.setE=(i,n,x)=>{body(i).lookupVariableByNameAndType(n).value=x;}; V('Level').value=8; V('NoteQ').value=[]; V('NoteP').value=[]; V('MaxEnergy').value=900; V('Energy').value=900;
          window.key=(k,d)=>vm.postIOData('keyboard',{key:k,isDown:d});
          window.dummies=()=>{ for(let j=1;j<=14;j++){ setE(j,'State','dead'); setE(j,'RespT',1e9); V('EAlive').value[j-1]=0; }
             [[1,55,0],[2,85,25],[3,90,-30]].forEach(([i,dx,dy])=>{ setE(i,'X',V('PX').value+dx); setE(i,'Y',V('PY').value+dy); setE(i,'HX',V('PX').value+dx); setE(i,'HY',V('PY').value+dy);
               setE(i,'HP',9999); setE(i,'MaxH',9999); setE(i,'State','idle'); setE(i,'Aggro',0); setE(i,'Cd',now()+99); V('EAlive').value[i-1]=1; }); };""")
        shot=lambda n: pg.screenshot(path=OUT+"/"+n+".png")
        items={1:4,2:8,3:5,4:11}
        for k in (1,2,3,4):
            await ev("V('Owned').value[%d]=1; V('Equip').value[1]=%d; V('ActiveSlot').value=2; V('PX').value=-1290; V('PY').value=0; V('PDir').value=90; V('ShuQ').value=%d"%(items[k]-1,items[k],3 if k==4 else 0))
            await wait(400); await ev("dummies()"); await wait(200)
            await ev("key('j',true)"); await wait(130 if k!=3 else 90); await shot("s%d_a_combo"%k); await wait(260); await shot("s%d_b_combo2"%k); await ev("key('j',false)"); await wait(800)
            await ev("V('NextSkill').value=0; key('k',true)"); await wait(80); await ev("key('k',false)"); await wait(250 if k!=4 else 520); await shot("s%d_c_heavy"%k); await wait(900)
            for m,kk in enumerate("zxc"[: (3 if k==4 else 2)]):
                await ev("dummies(); V('Energy').value=900; key('%s',true)"%kk); await wait(80); await ev("key('%s',false)"%kk); await wait([300,250,330][m] if k==4 else 280); await shot("s%d_d_move%d"%(k,m+1)); await wait(1300)
        # walking pose + sheath
        await ev("V('PX').value=-200; V('PY').value=-560; key('a',true)"); await wait(500); await shot("w_walk"); await ev("key('a',false); V('ActiveSlot').value=1"); await wait(300); await shot("w_sheath")
        # quest: house outside, interior, seal, shop, journal
        await ev("V('ActiveSlot').value=2; V('Equip').value[1]=4; V('Owned').value[10]=0; V('ShuQ').value=0; V('LastShuQ').value=0; V('PX').value=-605; V('PY').value=-500; V('PDir').value=0"); await wait(1500); await shot("q_house")
        await ev("V('IReq').value=14"); await wait(800); await shot("q_interior")
        await ev("V('IReq').value=13"); await wait(900); await shot("q_dialog")
        await ev("V('UIMode').value=''; vm.runtime.startHats('event_whenbroadcastreceived',{BROADCAST_OPTION:'Panel Close'}); V('ShuQ').value=1"); await wait(500)
        await ev("V('PX').value=-1215; V('PY').value=-600"); await wait(2500); await shot("q_seal")
        await ev("V('ShuQ').value=2; V('OpenJ').value=1; V('JTab').value=1"); await wait(1200); await shot("q_journal")
        await ev("V('UIMode').value=''; vm.runtime.startHats('event_whenbroadcastreceived',{BROADCAST_OPTION:'Panel Close'})"); await wait(400)
        await ev("V('ShopId').value=1; V('UIMode').value='shop'; vm.runtime.startHats('event_whenbroadcastreceived',{BROADCAST_OPTION:'Panel Open'})"); await wait(900); await shot("q_shop")
        await b.close()
asyncio.run(main())
