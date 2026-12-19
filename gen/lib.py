import json, hashlib, zipfile, math, sys

# ---------------- screen (stage) size: v0.13 widescreen. Every screen-space layout derives from these. ----------------
SCR_W, SCR_H = 960, 540          # TurboWarp custom stage size (16:9); vectors re-rasterize at display size, so fullscreen stays sharp
SCR_HW, SCR_HH = SCR_W//2, SCR_H//2

# ---------------- block DSL ----------------
class B:
    def __init__(s, op, inputs=None, fields=None, shadow=False, boolean=False, mutation=None):
        s.op=op; s.inputs=inputs or {}; s.fields=fields or {}; s.shadow=shadow; s.boolean=boolean; s.mutation=mutation
class V:  # variable reporter
    def __init__(s,n): s.n=n
class VF:
    def __init__(s,n): s.n=n
class LF:
    def __init__(s,n): s.n=n
class Msg:
    def __init__(s,n): s.n=n
class Menu:
    def __init__(s,op,field,val): s.op=op; s.field=field; s.val=val
class Dyn:
    def __init__(s,rep,menu): s.rep=rep; s.menu=menu

_ctr=[0]
def nid():
    _ctr[0]+=1; return "blk%05d"%_ctr[0]

BROADCASTS=set()

class Target:
    def __init__(s,name,stage=False):
        s.name=name; s.stage=stage; s.blocks={}; s.vars={}; s.lists={}; s.costumes=[]; s.y=0; s.comments={}
    def var(s,n,val=0):
        s.vars[n]=(("v_" if s.stage else "v_%s_"%s.name.replace(' ','_'))+n, val)
    def lst(s,n,vals):
        s.lists[n]=("l_"+n, vals)
    def costume(s,name,svgtxt,cx,cy):
        data=svgtxt.encode()
        md5=hashlib.md5(data).hexdigest()
        s.costumes.append(dict(name=name,data=data,md5=md5,cx=cx,cy=cy))
    def script(s,blocks,x=0):
        ser_stack(s,blocks,None,top=True,x=x,y=s.y)
        s.y+=60*count(blocks)+80

STAGE=Target("Stage",True)

def count(bl):
    n=0
    for b in bl:
        n+=1
        if isinstance(b,B):
            for v in b.inputs.values():
                if isinstance(v,list): n+=count(v)
    return n

def resolve_var(t,n):
    if n in t.vars: return t.vars[n][0]
    if n in STAGE.vars: return STAGE.vars[n][0]
    raise Exception("no var "+n+" in "+t.name)
def resolve_list(t,n):
    if n in t.lists: return t.lists[n][0]
    if n in STAGE.lists: return STAGE.lists[n][0]
    raise Exception("no list "+n)

def fmtnum(v):
    if isinstance(v,float) and v.is_integer(): v=int(v)
    return str(v)

def ser(t,b,parent,top=False,x=0,y=0):
    if hasattr(b,"resolve"): b.resolve()
    bid=nid()
    d={"opcode":b.op,"next":None,"parent":parent,"inputs":{},"fields":{},"shadow":b.shadow,"topLevel":top}
    if top: d["x"]=x; d["y"]=y
    t.blocks[bid]=d
    for k,v in b.inputs.items():
        r=ser_input(t,v,bid)
        if r is not None: d["inputs"][k]=r
    for k,v in b.fields.items():
        if isinstance(v,VF): d["fields"][k]=[v.n,resolve_var(t,v.n)]
        elif isinstance(v,LF): d["fields"][k]=[v.n,resolve_list(t,v.n)]
        else: d["fields"][k]=v
    if b.mutation: d["mutation"]=b.mutation
    return bid

def ser_input(t,v,parent):
    if isinstance(v,list):
        if not v: return None
        return [2,ser_stack(t,v,parent)]
    if isinstance(v,Menu):
        return [1,ser(t,B(v.op,fields={v.field:[v.val,None]},shadow=True),parent)]
    if isinstance(v,Dyn):
        mid=ser(t,B(v.menu.op,fields={v.menu.field:[v.menu.val,None]},shadow=True),parent)
        if isinstance(v.rep,V): return [3,[12,v.rep.n,resolve_var(t,v.rep.n)],mid]
        return [3,ser(t,v.rep,parent),mid]
    if isinstance(v,B):
        rid=ser(t,v,parent)
        if v.boolean: return [2,rid]
        return [3,rid,[10,""]]
    if isinstance(v,V):
        return [3,[12,v.n,resolve_var(t,v.n)],[10,""]]
    if isinstance(v,Msg):
        BROADCASTS.add(v.n)
        return [1,[11,v.n,"b_"+v.n.replace(' ','_')]]
    if isinstance(v,(int,float)) and not isinstance(v,bool):
        return [1,[4,fmtnum(v)]]
    return [1,[10,str(v)]]

def ser_stack(t,bl,parent,top=False,x=0,y=0):
    first=None; prev=None
    for i,b in enumerate(bl):
        p = parent if prev is None else prev
        bid=ser(t,b,p,top=(top and i==0),x=x,y=y)
        if prev: t.blocks[prev]["next"]=bid
        else: first=bid
        prev=bid
    return first

# helpers
def flag(): return B("event_whenflagclicked")
def recv(m):
    BROADCASTS.add(m); return B("event_whenbroadcastreceived",fields={"BROADCAST_OPTION":[m,"b_"+m.replace(' ','_')]})
def clicked(): return B("event_whenthisspriteclicked")
def clone_start(): return B("control_start_as_clone")
def bcast(m): return B("event_broadcast",{"BROADCAST_INPUT":Msg(m)})
def bwait(m): return B("event_broadcastandwait",{"BROADCAST_INPUT":Msg(m)})
def forever(s): return B("control_forever",{"SUBSTACK":s})
def repeat(n,s): return B("control_repeat",{"TIMES":n,"SUBSTACK":s})
def if_(c,s): return B("control_if",{"CONDITION":c,"SUBSTACK":s})
def ifelse(c,s1,s2): return B("control_if_else",{"CONDITION":c,"SUBSTACK":s1,"SUBSTACK2":s2})
def wait(t): return B("control_wait",{"DURATION":t})
def clone(): return B("control_create_clone_of",{"CLONE_OPTION":Menu("control_create_clone_of_menu","CLONE_OPTION","_myself_")})
def delclone(): return B("control_delete_this_clone")
def setv(n,v): return B("data_setvariableto",{"VALUE":v},{"VARIABLE":VF(n)})
def chv(n,v): return B("data_changevariableby",{"VALUE":v},{"VARIABLE":VF(n)})
def item(l,i): return B("data_itemoflist",{"INDEX":i},{"LIST":LF(l)})
def replace(l,i,v): return B("data_replaceitemoflist",{"INDEX":i,"ITEM":v},{"LIST":LF(l)})
def addl(l,v): return B("data_addtolist",{"ITEM":v},{"LIST":LF(l)})
def clearl(l): return B("data_deletealloflist",{},{"LIST":LF(l)})
def eq(a,b): return B("operator_equals",{"OPERAND1":a,"OPERAND2":b},boolean=True)
def gt(a,b): return B("operator_gt",{"OPERAND1":a,"OPERAND2":b},boolean=True)
def lt(a,b): return B("operator_lt",{"OPERAND1":a,"OPERAND2":b},boolean=True)
def and_(a,b): return B("operator_and",{"OPERAND1":a,"OPERAND2":b},boolean=True)
def or_(a,b): return B("operator_or",{"OPERAND1":a,"OPERAND2":b},boolean=True)
def not_(a): return B("operator_not",{"OPERAND":a},boolean=True)
def add(a,b): return B("operator_add",{"NUM1":a,"NUM2":b})
def sub(a,b): return B("operator_subtract",{"NUM1":a,"NUM2":b})
def mul(a,b): return B("operator_multiply",{"NUM1":a,"NUM2":b})
def div(a,b): return B("operator_divide",{"NUM1":a,"NUM2":b})
def mod(a,b): return B("operator_mod",{"NUM1":a,"NUM2":b})
def join(a,b): return B("operator_join",{"STRING1":a,"STRING2":b})
def rnd(a,b): return B("operator_random",{"FROM":a,"TO":b})
def mathop(op,x): return B("operator_mathop",{"NUM":x},{"OPERATOR":[op,None]})
def gotoxy(x,y): return B("motion_gotoxy",{"X":x,"Y":y})
def setx(x): return B("motion_setx",{"X":x})
def changex(x): return B("motion_changexby",{"DX":x})
def point(d): return B("motion_pointindirection",{"DIRECTION":d})
def xpos(): return B("motion_xposition")
def rotstyle(s): return B("motion_setrotationstyle",fields={"STYLE":[s,None]})
def show(): return B("looks_show")
def hide(): return B("looks_hide")
def costume(c):
    if isinstance(c,str): return B("looks_switchcostumeto",{"COSTUME":Menu("looks_costume","COSTUME",c)})
    return B("looks_switchcostumeto",{"COSTUME":Dyn(c,Menu("looks_costume","COSTUME",""))})
def backdrop(n): return B("looks_switchbackdropto",{"BACKDROP":Menu("looks_backdrops","BACKDROP",n)})
def setsize(n): return B("looks_setsizeto",{"SIZE":n})
def chsize(n): return B("looks_changesizeby",{"CHANGE":n})
def seteff(e,v): return B("looks_seteffectto",{"VALUE":v},{"EFFECT":[e,None]})
def cheff(e,v): return B("looks_changeeffectby",{"CHANGE":v},{"EFFECT":[e,None]})
def front(): return B("looks_gotofrontback",fields={"FRONT_BACK":["front",None]})
def say(m): return B("looks_say",{"MESSAGE":m})
def cname(): return B("looks_costumenumbername",fields={"NUMBER_NAME":["name",None]})
def size(): return B("looks_size")
def key(k): return B("sensing_keypressed",{"KEY_OPTION":Menu("sensing_keyoptions","KEY_OPTION",k)},boolean=True)
def touchmouse(): return B("sensing_touchingobject",{"TOUCHINGOBJECTMENU":Menu("sensing_touchingobjectmenu","TOUCHINGOBJECTMENU","_mouse_")},boolean=True)
def ask(q): return B("sensing_askandwait",{"QUESTION":q})
def answer(): return B("sensing_answer")
def timer(): return B("sensing_timer")
def lenstr(s): return B("operator_length",{"STRING":s})
def letter(i,s): return B("operator_letter_of",{"LETTER":i,"STRING":s})
def gs(x): return eq(V("GameState"),x)
def ypos(): return B("motion_yposition")
def mousex(): return B("sensing_mousex")
def mousey(): return B("sensing_mousey")
def llen(l): return B("data_lengthoflist",{},{"LIST":LF(l)})
def rround(x): return B("operator_round",{"NUM":x})

# ---------------- SVG helpers ----------------
def svg(w,h,body,extra_defs=""):
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="%s" height="%s" viewBox="0 0 %s %s">'%(w,h,w,h)
            + (('<defs>%s</defs>'%extra_defs) if extra_defs else '') + body + '</svg>')
def esc(s): return s.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;')
def txt(x,y,s,size,fill,font="Sans Serif",anchor="middle",stroke=None,sw=0,extra=""):
    out=""
    if stroke:
        out+='<text x="%s" y="%s" font-family="%s" font-size="%s" text-anchor="%s" fill="%s" stroke="%s" stroke-width="%s" stroke-linejoin="round" %s>%s</text>'%(x,y,font,size,anchor,stroke,stroke,sw,extra,esc(s))
    out+='<text x="%s" y="%s" font-family="%s" font-size="%s" text-anchor="%s" fill="%s" %s>%s</text>'%(x,y,font,size,anchor,fill,extra,esc(s))
    return out
def shade(h,f):
    h=h.lstrip('#'); r,g,b=[int(h[i:i+2],16) for i in (0,2,4)]
    if f<1: r,g,b=[int(c*f) for c in (r,g,b)]
    else: r,g,b=[int(c+(255-c)*(f-1)) for c in (r,g,b)]
    return '#%02x%02x%02x'%(r,g,b)

HAIR=[("Black","#22212a"),("Brown","#6b3e1e"),("Blonde","#e8c35a"),("Red","#c0392b"),("Blue","#2f6fd6"),("White","#e6e6ee")]
SKIN=["#ffdbb5","#f1c08e","#d39b6a","#a8714a","#6e4630"]
OUTC=[("Red","#c8312f"),("Blue","#2a5db0"),("Green","#2f8f4e"),("Black","#2b2b33"),("White","#e8e8e8"),("Purple","#6d3fb3")]
HAIRSTYLES=["Spiky","Messy","Bandana","Tricorn"]
OUTFITS=["Vest","Long Coat","Shirt"]
STYLES=["Fruit User","Swordsman","Brawler"]

# ---- character parts (64x64, facing right, center 32,32) ----
def body_svg(style,col):
    d=shade(col,0.6); b=""
    if style==1:  # vest: white shirt sleeves + vest body
        b+='<ellipse cx="32" cy="32" rx="11" ry="18" fill="#f2efe6" stroke="#8a8578" stroke-width="1.5"/>'
        b+='<ellipse cx="31" cy="32" rx="11" ry="13.5" fill="%s" stroke="%s" stroke-width="1.5"/>'%(col,d)
        b+='<path d="M37 26 L42 32 L37 38" fill="none" stroke="%s" stroke-width="1.5"/>'%d
    elif style==2:  # long coat with tails + gold epaulettes
        b+='<path d="M24 20 L8 24 L10 40 L24 44 Z" fill="%s" stroke="%s" stroke-width="1.5" stroke-linejoin="round"/>'%(shade(col,0.8),d)
        b+='<ellipse cx="32" cy="32" rx="13" ry="20" fill="%s" stroke="%s" stroke-width="1.6"/>'%(col,d)
        b+='<ellipse cx="31" cy="14.5" rx="5" ry="3.5" fill="#e9c24f" stroke="#9a7420" stroke-width="1"/>'
        b+='<ellipse cx="31" cy="49.5" rx="5" ry="3.5" fill="#e9c24f" stroke="#9a7420" stroke-width="1"/>'
    else:  # shirt with collar
        b+='<ellipse cx="32" cy="32" rx="11" ry="18" fill="%s" stroke="%s" stroke-width="1.5"/>'%(col,d)
        b+='<path d="M27 24 Q34 32 27 40" fill="none" stroke="%s" stroke-width="2.2" stroke-linecap="round"/>'%shade(col,1.35)
    return svg(64,64,b)
def skin_svg(c):
    d=shade(c,0.7)
    b='<circle cx="43" cy="17" r="4.5" fill="%s" stroke="%s" stroke-width="1.2"/>'%(c,d)
    b+='<circle cx="43" cy="47" r="4.5" fill="%s" stroke="%s" stroke-width="1.2"/>'%(c,d)
    b+='<circle cx="34" cy="32" r="10" fill="%s" stroke="%s" stroke-width="1.4"/>'%(c,d)
    b+='<circle cx="41.8" cy="28.6" r="1.3" fill="#2b1a12"/><circle cx="41.8" cy="35.4" r="1.3" fill="#2b1a12"/>'
    return svg(64,64,b)
def hair_svg(style,c):
    d=shade(c,0.6) if c!="#22212a" else "#000000"; b=""
    if style==1:
        pts=[]
        n=7
        for i in range(n*2+1):
            a=math.radians(95+170*i/(n*2))
            r=15.5 if i%2==1 else 9
            pts.append("%.1f,%.1f"%(30+r*math.cos(a),32-r*math.sin(a)))
        b+='<polygon points="%s" fill="%s" stroke="%s" stroke-width="1.3" stroke-linejoin="round"/>'%(" ".join(pts),c,d)
        b+='<circle cx="30" cy="32" r="10" fill="%s" stroke="%s" stroke-width="1.3"/>'%(c,d)
        b+='<path d="M37 24 L41 27 M37 40 L41 37" stroke="%s" stroke-width="1.2"/>'%d
    elif style==2:
        for a in (120,155,190,225,260,95,285):
            r=math.radians(a); b+='<circle cx="%.1f" cy="%.1f" r="4" fill="%s" stroke="%s" stroke-width="1.1"/>'%(30+9*math.cos(r),32-9*math.sin(r),c,d)
        b+='<circle cx="30" cy="32" r="10" fill="%s"/>'%c
        b+='<path d="M38 26 Q41 30 38 33" fill="none" stroke="%s" stroke-width="1.4"/>'%d
    elif style==3:
        b+='<circle cx="31" cy="23" r="3.2" fill="%s" stroke="%s"/><circle cx="31" cy="41" r="3.2" fill="%s" stroke="%s"/>'%(c,d,c,d)
        b+='<path d="M21 31 L11 25 L13 32 L11 39 L21 33 Z" fill="#c9302c" stroke="#7d1a17" stroke-width="1.1" stroke-linejoin="round"/>'
        b+='<ellipse cx="31" cy="32" rx="9.8" ry="10.3" fill="#d63c3c" stroke="#7d1a17" stroke-width="1.3"/>'
        for (x,y) in ((27,27),(33,30),(28,36),(34,37),(31,32)):
            b+='<circle cx="%s" cy="%s" r="1" fill="#ffe9e6"/>'%(x,y)
    else:
        b+='<path d="M24 32 L15 32" stroke="%s" stroke-width="3" stroke-linecap="round"/><circle cx="14" cy="32" r="3.2" fill="%s" stroke="%s"/>'%(c,c,d)
        b+='<path d="M44 32 L21 14 Q18 32 21 50 Z" fill="#2a2321" stroke="#e0b84a" stroke-width="2" stroke-linejoin="round"/>'
        b+='<circle cx="29" cy="32" r="7" fill="#3a302c" stroke="#1a1514"/>'
        b+='<circle cx="29" cy="32" r="2" fill="#e0b84a"/>'
    return svg(64,64,b)
def gear_svg(i):
    if i==1:
        b='<circle cx="32" cy="32" r="24" fill="#b06bff" opacity="0.10"/>'
        b+='<circle cx="32" cy="32" r="27" fill="none" stroke="#b06bff" stroke-width="2" stroke-dasharray="5 4" opacity="0.7"/>'
    elif i==2:
        b='<path d="M17 54 L29 12" stroke="#2a1f1a" stroke-width="4" stroke-linecap="round"/>'
        b+='<path d="M17 54 L29 12" stroke="#5a4636" stroke-width="2" stroke-linecap="round"/>'
        b+='<path d="M26.5 14.5 L33.5 16.5" stroke="#d9b04a" stroke-width="2.6" stroke-linecap="round"/>'
        b+='<path d="M30 11 L32.5 3" stroke="#e8e2d2" stroke-width="3.4" stroke-linecap="round"/>'
        b+='<path d="M30 11 L32.5 3" stroke="#9b2b2b" stroke-width="3.4" stroke-dasharray="1.4 1.4"/>'
    else:
        b='<circle cx="43" cy="17" r="5" fill="none" stroke="#f6f2e6" stroke-width="2.4"/>'
        b+='<circle cx="43" cy="47" r="5" fill="none" stroke="#f6f2e6" stroke-width="2.4"/>'
        b+='<path d="M40 14 L46 20 M40 44 L46 50" stroke="#cfc8b6" stroke-width="1"/>'
    return svg(64,64,b)

# ---- UI ----
def plate(w,h,fill,label,font_size=24,txtfill="#2b1606"):
    d=shade(fill,0.55)
    b='<rect x="3" y="6" width="%s" height="%s" rx="14" fill="#000" opacity="0.35"/>'%(w-6,h-8)
    b+='<rect x="3" y="2" width="%s" height="%s" rx="14" fill="%s" stroke="%s" stroke-width="3"/>'%(w-6,h-8,fill,d)
    b+='<rect x="10" y="6" width="%s" height="%s" rx="9" fill="#fff" opacity="0.25"/>'%(w-20,(h-8)*0.38)
    b+=txt(w/2,h/2+font_size*0.33-2,label,font_size,txtfill,font="Marker")
    return svg(w,h,b)

def arrow_svg(left):
    b='<circle cx="15" cy="15" r="13" fill="#f2c14e" stroke="#7a4a12" stroke-width="2.2"/>'
    b+='<circle cx="15" cy="11" r="8" fill="#fff" opacity="0.25"/>'
    if left: b+='<path d="M18 8 L10 15 L18 22 Z" fill="#4a2a08"/>'
    else: b+='<path d="M12 8 L20 15 L12 22 Z" fill="#4a2a08"/>'
    return svg(30,30,b)
def value_svg(text,swatch=None):
    b='<rect x="1" y="1" width="108" height="26" rx="8" fill="#12223f" stroke="#3b6ab0" stroke-width="2"/>'
    if swatch:
        b+='<rect x="7" y="6" width="22" height="16" rx="4" fill="%s" stroke="#ffffff" stroke-width="1.4"/>'%swatch
        b+=txt(68,19,text,13,"#ffffff")
    else:
        b+=txt(55,19,text,14,"#ffffff")
    return svg(110,28,b)

LABELS=["HAIR STYLE","HAIR COLOR","SKIN TONE","OUTFIT","OUTFIT COLOR","FIGHTING STYLE"]
def creator_bd(prev,col,rows,vh):
    """Character-creator backdrop, SCR_W x SCR_H. prev = preview centre x,y + ring radius (stage coords);
    col = choices column centre x + width; rows = value-box centre y per choice row; vh = value-box height
    (each label sits just above its value box)."""
    W,H=SCR_W,SCR_H; X=lambda x: x+SCR_HW; Y=lambda y: SCR_HH-y
    defs='<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0c1a36"/><stop offset="1" stop-color="#06101f"/></linearGradient>'
    b='<rect width="%d" height="%d" fill="url(#bg)"/>'%(W,H)
    for i in range(H//38+1):
        b+='<path d="M0 %d q40 -8 80 0%s" fill="none" stroke="#18305a" stroke-width="2"/>'%(60+i*38," t80 0"*(W//80))
    b+='<rect x="8" y="8" width="%d" height="%d" rx="16" fill="none" stroke="#c99a3e" stroke-width="3" stroke-dasharray="10 6" opacity="0.6"/>'%(W-16,H-16)
    b+=txt(W/2,58,"CREATE YOUR PIRATE",40,"#ffd34d",font="Marker",stroke="#3a1d0a",sw=9)
    px,py,r=prev; cx,cy=X(px),Y(py)
    b+='<circle cx="%s" cy="%s" r="%s" fill="#123063" opacity="0.8"/>'%(cx,cy,r)
    b+='<circle cx="%s" cy="%s" r="%s" fill="none" stroke="#f2c14e" stroke-width="3"/>'%(cx,cy,r)
    b+='<circle cx="%s" cy="%s" r="%s" fill="none" stroke="#f2c14e" stroke-width="1.2" opacity="0.5" stroke-dasharray="3 5"/>'%(cx,cy,r-12)
    for a in range(0,360,45):
        t=math.radians(a); b+='<circle cx="%.1f" cy="%.1f" r="3.5" fill="#f2c14e"/>'%(cx+r*math.cos(t),cy+r*math.sin(t))
    b+=txt(cx,cy+r+34,"Arrows change your look  \u2022  M = back to menu",14,"#8aa6d6")
    ccx,cw=col; top=Y(rows[0])-vh/2-38; bot=Y(rows[-1])+vh/2+18
    b+='<rect x="%s" y="%s" width="%s" height="%s" rx="14" fill="#081428" opacity="0.85" stroke="#2c4c80" stroke-width="2"/>'%(X(ccx-cw/2),top,cw,bot-top)
    for i,lab in enumerate(LABELS):
        b+=txt(X(ccx),Y(rows[i])-vh/2-7,lab,13,"#9fc3ff",extra='letter-spacing="2"')
    return svg(W,H,b,defs)


# ---------------- custom blocks (procedures) + extra blocks ----------------
class Arg:
    def __init__(s,n): s.n=n
PROCS={}
_orig_ser_input=ser_input
def ser_input(t,v,parent):
    if isinstance(v,Arg):
        bid=nid()
        t.blocks[bid]={"opcode":"argument_reporter_string_number","next":None,"parent":parent,"inputs":{},
                       "fields":{"VALUE":[v.n,None]},"shadow":False,"topLevel":False}
        return [3,bid,[10,""]]
    return _orig_ser_input(t,v,parent)
def define(t,name,args,body,warp=True):
    """Custom block. name must be unique project-wide. warp = run without screen refresh."""
    proccode=name+"".join(" %s" for _ in args)
    ids=["%s_a%d"%(name.replace(' ','_'),i) for i in range(len(args))]
    did=nid(); pid=nid()
    t.blocks[did]={"opcode":"procedures_definition","next":None,"parent":None,"inputs":{"custom_block":[1,pid]},
                   "fields":{},"shadow":False,"topLevel":True,"x":900,"y":t.y}
    inputs={}
    for aid,an in zip(ids,args):
        rid=nid()
        t.blocks[rid]={"opcode":"argument_reporter_string_number","next":None,"parent":pid,"inputs":{},
                       "fields":{"VALUE":[an,None]},"shadow":True,"topLevel":False}
        inputs[aid]=[1,rid]
    t.blocks[pid]={"opcode":"procedures_prototype","next":None,"parent":did,"inputs":inputs,"fields":{},"shadow":True,"topLevel":False,
        "mutation":{"tagName":"mutation","children":[],"proccode":proccode,"argumentids":json.dumps(ids),
                    "argumentnames":json.dumps(args),"argumentdefaults":json.dumps([""]*len(args)),"warp":"true" if warp else "false"}}
    PROCS[name]=(proccode,ids,warp)
    PENDING.append((t,did,body))
    t.y+=40*count(body)+80
def flush_procs():
    for t,did,body in PENDING: t.blocks[did]["next"]=ser_stack(t,body,did) if body else None
    PENDING.clear()
PENDING=[]
class LazyCall(B):
    """procedures_call resolved when serialized, so custom blocks can be defined in any order."""
    def __init__(s,name,args):
        B.__init__(s,"procedures_call"); s.pname=name; s.pargs=args
    def resolve(s):
        pc,ids,warp=PROCS[s.pname]
        s.inputs={aid:a for aid,a in zip(ids,s.pargs)}
        s.mutation={"tagName":"mutation","children":[],"proccode":pc,"argumentids":json.dumps(ids),"warp":"true" if warp else "false"}
def call(name,*args): return LazyCall(name,args)
def stop_script(): return B("control_stop",fields={"STOP_OPTION":["this script",None]},mutation={"tagName":"mutation","children":[],"hasnext":"false"})
def until(c,s): return B("control_repeat_until",{"CONDITION":c,"SUBSTACK":s})
def wait_until(c): return B("control_wait_until",{"CONDITION":c})
def mousedown(): return B("sensing_mousedown",boolean=True)
def back(): return B("looks_gotofrontback",fields={"FRONT_BACK":["back",None]})
def forward(n): return B("looks_goforwardbackwardlayers",{"NUM":n},{"FORWARD_BACKWARD":["forward",None]})
def showlist(l): return B("data_showlist",{},{"LIST":LF(l)})
def hidelist(l): return B("data_hidelist",{},{"LIST":LF(l)})
def delitem(l,i): return B("data_deleteoflist",{"INDEX":i},{"LIST":LF(l)})
def contains(a,b): return B("operator_contains",{"STRING1":a,"STRING2":b},boolean=True)
def clone_of(sprite): return B("control_create_clone_of",{"CLONE_OPTION":Menu("control_create_clone_of_menu","CLONE_OPTION",sprite)})
def le(a,b): return not_(gt(a,b))
def ge(a,b): return not_(lt(a,b))
def setxy_world(x,y): return gotoxy(sub(x,V("CamX")),sub(y,V("CamY")))
