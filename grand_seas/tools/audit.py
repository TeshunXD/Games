import zipfile, json, sys, re
p=json.loads(zipfile.ZipFile(sys.argv[1]).read('project.json'))
HATS={'event_whenflagclicked','event_whenkeypressed','event_whenstageclicked','event_whenbroadcastreceived','event_whenthisspriteclicked','control_start_as_clone','procedures_definition'}
sent=set(); recv=set(); used_vars={}; used_lists=set(); issues=[]
decl={}
for t in p['targets']:
    for vid,(n,_) in t['variables'].items(): decl[vid]=(t['name'],n)
    for lid,(n,_) in t['lists'].items(): decl[lid]=(t['name'],'list:'+n)
for t in p['targets']:
    B=t['blocks']
    for bid,b in B.items():
        if isinstance(b,list): continue
        if b['topLevel'] and not b['shadow'] and b['opcode'] not in HATS:
            issues.append('orphan top-level block %s in %s'%(b['opcode'],t['name']))
        if b['parent'] and b['parent'] not in B: issues.append('dangling parent in '+t['name'])
        if b['next'] and b['next'] not in B: issues.append('dangling next in '+t['name'])
        for k,v in b['inputs'].items():
            for x in v[1:]:
                if isinstance(x,list):
                    if x[0]==11: sent.add(x[1])
                    if x[0]==12: used_vars[x[2]]=1
                elif isinstance(x,str) and x not in B: issues.append('dangling input %s.%s in %s'%(b['opcode'],k,t['name']))
        f=b['fields']
        if 'BROADCAST_OPTION' in f: recv.add(f['BROADCAST_OPTION'][0])
        if 'VARIABLE' in f: used_vars[f['VARIABLE'][1]]=1
        if 'LIST' in f: used_lists.add(f['LIST'][1])
        if b['opcode'] in ('looks_switchbackdropto',):
            pass
for vid,(tn,n) in decl.items():
    if not n.startswith('list:') and vid not in used_vars: issues.append('unused variable %s.%s'%(tn,n))
    if n.startswith('list:') and vid not in used_lists: issues.append('unused %s.%s'%(tn,n))
defs={}; calls=set()
for t in p['targets']:
    for b in t['blocks'].values():
        if b['opcode']=='procedures_prototype': defs[(t['name'],b['mutation']['proccode'])]=1
        if b['opcode']=='procedures_call':
            calls.add((t['name'],b['mutation']['proccode']))
for d in defs:
    if d not in calls: issues.append('custom block defined but never used: %s.%s'%d)
for c in calls:
    if c not in defs: issues.append('call to missing custom block: %s.%s'%c)
for m in sorted(sent-recv): issues.append('broadcast sent but never received: '+m)
for m in sorted(recv-sent): issues.append('broadcast received but never sent: '+m)
# costume references by literal name
names={t['name']:{c['name'] for c in t['costumes']} for t in p['targets']}
for t in p['targets']:
    for b in t['blocks'].values():
        if b['opcode']=='looks_costume' and b['fields']['COSTUME'][0] and b['fields']['COSTUME'][0] not in names[t['name']] and b['parent'] and t['blocks'][b['parent']]['inputs']['COSTUME'][0]==1:
            issues.append('missing costume %s in %s'%(b['fields']['COSTUME'][0],t['name']))
print('targets:',[t['name'] for t in p['targets']])
print('\n'.join(issues) if issues else 'CLEAN: no orphan blocks, dangling refs, unused vars/lists, or one-sided broadcasts')
