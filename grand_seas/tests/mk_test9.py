t=open('test8.js').read()
def R(a,b,n=1):
    global t
    assert t.count(a)==n,(a[:90],t.count(a)); t=t.replace(a,b)
R("counts.NPC===21&&counts.Enemy===28&&counts.Avatar===6&&counts.HUD===35&&counts.Glyph===101","counts.NPC===33&&counts.Enemy===28&&counts.Avatar===6&&counts.HUD===49&&counts.Glyph===122")
t=t.replace("===101,'HUD text survives","===122,'HUD text survives")
R("check(f[0]==='SC4' && f.length===36 && f[34]==='1','save code SC4","check(f[0]==='SC5' && f.length===49 && f[34]==='1','save code SC5")
R("code.startsWith('SC4|Teshun|') && code.split('|').length===36","code.startsWith('SC5|Teshun|') && code.split('|').length===49")
R("await vm.loadProject(fs.readFileSync(process.argv[2]));","await vm.loadProject(fs.readFileSync(process.argv[2])); Object.defineProperty(vm.runtime.constructor,'MAX_CLONES',{get:()=>400});")
R("Math.abs(n.y-130)<6 && (n.y+36)<(tr.y-24)","Math.abs(n.y-122)<6 && (n.y+36*0.82)<(tr.y-24*0.82)")
open('test9.js','w').write(t)
