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

# ---- character kit: one drawing style for the player, NPCs and enemies (64x64 top-down, facing right, centre 32,32) ----
# Light comes from the top left. Every part is its shadow tone with the light tone shrunk toward the part's top left on
# top (so a cel shadow runs along the lower right), then one outline in a dark shade of the part's own colour.
CK_LW=1.5
def ck_ink(c): return shade(c,0.42)
def ck_cel(d,fill,ax,ay,k=0.86,line=None,sw=CK_LW,dark=0.78):
    """any convex path d: shadow tone, light tone scaled k toward (ax,ay) (a point inside, near its top left), outline"""
    return ('<path d="%s" fill="%s"/>'%(d,shade(fill,dark))+
            '<path d="%s" fill="%s" transform="translate(%g %g) scale(%g) translate(%g %g)"/>'%(d,fill,ax,ay,k,-ax,-ay)+
            '<path d="%s" fill="none" stroke="%s" stroke-width="%g" stroke-linejoin="round"/>'%(d,line or ck_ink(fill),sw))
def ck_ball(cx,cy,r,fill,line=None,sw=CK_LW,k=0.8,hl=True):
    """sphere-ish circle: lower-right shadow, a short rim highlight at the top left"""
    o=r*(1-k)*0.7071; lx,ly=cx-o,cy-o
    s='<circle cx="%g" cy="%g" r="%g" fill="%s"/>'%(cx,cy,r,shade(fill,0.78))
    s+='<circle cx="%.2f" cy="%.2f" r="%.2f" fill="%s"/>'%(lx,ly,r*k,fill)
    if hl:
        a1,a2=math.radians(198),math.radians(246); rr=r*k*0.7
        s+='<path d="M%.2f %.2f A%.2f %.2f 0 0 1 %.2f %.2f" stroke="%s" stroke-width="%.2f" fill="none" stroke-linecap="round"/>'%(
            lx+rr*math.cos(a1),ly+rr*math.sin(a1),rr,rr,lx+rr*math.cos(a2),ly+rr*math.sin(a2),shade(fill,1.45),max(0.9,r*0.16))
    return s+'<circle cx="%g" cy="%g" r="%g" fill="none" stroke="%s" stroke-width="%g"/>'%(cx,cy,r,line or ck_ink(fill),sw)
def ck_limb(x1,y1,x2,y2,w,fill,line=None):
    """a rounded tube (sleeve, forearm, strap) with its light side toward the top left"""
    d="M%.2f %.2f L%.2f %.2f"%(x1,y1,x2,y2); L=math.hypot(x2-x1,y2-y1) or 1
    nx,ny=-(y2-y1)/L,(x2-x1)/L
    if nx+ny>0: nx,ny=-nx,-ny
    o=w*0.17; dl="M%.2f %.2f L%.2f %.2f"%(x1+nx*o,y1+ny*o,x2+nx*o,y2+ny*o)
    return ('<path d="%s" stroke="%s" stroke-width="%g" stroke-linecap="round"/>'%(d,line or ck_ink(fill),w+2*CK_LW)+
            '<path d="%s" stroke="%s" stroke-width="%g" stroke-linecap="round"/>'%(d,shade(fill,0.78),w)+
            '<path d="%s" stroke="%s" stroke-width="%.2f" stroke-linecap="round"/>'%(dl,fill,w*0.6))
FIST_D="M-4.2 -3.4 Q-4.7 0 -4.2 3.4 Q-2 4.8 3.2 4.5 Q5.6 4.5 5 2.2 Q5.9 1.1 5.1 0 Q5.9 -1.1 5 -2.2 Q5.6 -4.5 3.2 -4.5 Q-2 -4.8 -4.2 -3.4 Z"
def ck_fist(cx,cy,skin,a=0,side=1,line=None,wrist=True):
    """a clenched fist seen from above: knuckle row toward angle a, thumb along the side given by side (+1/-1 of its own y)"""
    ln=line or shade(skin,0.5); g='<g transform="translate(%.2f %.2f) rotate(%g)">'%(cx,cy,a)
    if wrist: g+=ck_limb(-6.8,0,-3,0,5,skin,ln)
    g+=ck_cel(FIST_D,skin,-2.4,-2.6,k=0.84,line=ln)
    g+='<path d="M5 2.2 L3.3 2 M5.1 0 H3.3 M5 -2.2 L3.3 -2" stroke="%s" stroke-width="0.9" stroke-linecap="round"/>'%ln
    g+=ck_limb(-1.9,3.6*side,2.2,3.1*side,2.5,skin,ln)
    return g+'</g>'
def ck_head(skin,cx=34,cy=32,r=10,eye="#2b1a12",brow=None):
    """head from above: ears, skull, nose tip at the front, two eyes on the face side"""
    ln=shade(skin,0.5); s=''
    for ey in (cy-r+0.6,cy+r-0.6): s+='<ellipse cx="%g" cy="%g" rx="2.1" ry="2.6" fill="%s" stroke="%s" stroke-width="1.2"/>'%(cx-0.8,ey,shade(skin,0.88),ln)
    s+=ck_ball(cx,cy,r,skin,line=ln,k=0.82,hl=False)
    s+='<path d="M%g %g Q%g %g %g %g" stroke="%s" stroke-width="1.3" fill="%s" stroke-linecap="round"/>'%(cx+r-0.6,cy-1.8,cx+r+2.1,cy,cx+r-0.6,cy+1.8,ln,skin)
    for ey in (cy-3.5,cy+3.5):
        s+='<ellipse cx="%g" cy="%g" rx="1.15" ry="1.55" fill="%s"/>'%(cx+r*0.75,ey,eye)
        if brow: s+='<path d="M%g %g l1.6 %g" stroke="%s" stroke-width="1.2" stroke-linecap="round"/>'%(cx+r*0.48,ey-(1.5 if ey<cy else -1.5),0.6 if ey<cy else -0.6,brow)
    return s
def ck_shadow(rx=14,ry=20.5,cx=31,cy=32): return '<ellipse cx="%g" cy="%g" rx="%g" ry="%g" fill="#000" opacity="0.18"/>'%(cx,cy,rx,ry)
TORSO_D="M24 14.6 C28 11.6 35.6 12 38.8 15.6 C41.4 19.6 42 26 42 32 C42 38 41.4 44.4 38.8 48.4 C35.6 52 28 52.4 24 49.4 C20.2 45.6 19.6 38 19.6 32 C19.6 26 20.2 18.4 24 14.6 Z"
def ck_torso(fill,line=None): return ck_cel(TORSO_D,fill,25,20,k=0.88,line=line)
ARM_L=(28.5,15.6,37,16.3); ARM_R=(28.5,48.4,37,47.7)        # upper arms (shoulder -> elbow) on the body layer
FIST_L=(42.6,16.6); FIST_R=(42.6,47.4)                       # fist centres (the Armament coat and fist wraps line up with these)

HAIR=[("Black","#22212a"),("Brown","#6b3e1e"),("Blonde","#e8c35a"),("Red","#c0392b"),("Blue","#2f6fd6"),("White","#e6e6ee")]
SKIN=["#ffdbb5","#f1c08e","#d39b6a","#a8714a","#6e4630"]
OUTC=[("Red","#c8312f"),("Blue","#2a5db0"),("Green","#2f8f4e"),("Black","#2b2b33"),("White","#e8e8e8"),("Purple","#6d3fb3")]
HAIRSTYLES=["Spiky","Messy","Bandana","Tricorn"]
OUTFITS=["Vest","Long Coat","Shirt"]
STYLES=["Fruit User","Swordsman","Brawler"]

# ---- player layers (64x64, facing right, centre 32,32): body (outfit + upper arms), skin (head + fists), hair ----
def body_svg(style,col):
    d=ck_ink(col); lt=shade(col,1.35); b=ck_shadow()
    if style==1:    # vest over a cream shirt: puffed shirt sleeves come out of the armholes
        sh="#f1ece0"
        b+=ck_torso(sh)
        for x1,y1,x2,y2 in (ARM_L,ARM_R): b+=ck_limb(x1,y1,x2,y2,7.6,sh)
        vest="M24.5 16.4 C28.5 14 33.5 14.4 36.4 17.2 C39.6 21 40.6 26 40.6 32 C40.6 38 39.6 43 36.4 46.8 C33.5 49.6 28.5 50 24.5 47.6 C21 44.6 20.6 38 20.6 32 C20.6 26 21 19.4 24.5 16.4 Z"
        b+=ck_cel(vest,col,26,21,k=0.88,line=d)
        b+='<path d="M24.5 19.2 Q31 18 37.4 21.4 M24.5 44.8 Q31 46 37.4 42.6" stroke="%s" stroke-width="1.3" fill="none" stroke-linecap="round"/>'%lt
        b+='<path d="M22.4 26 Q21.6 32 22.4 38" stroke="%s" stroke-width="1" fill="none" stroke-dasharray="1.6 1.4"/>'%lt
    elif style==2:  # long coat: flared split tails, raised collar, cuffs and gold epaulettes
        tail="M25 19 L10.2 21.6 Q7.6 32 10.2 42.4 L25 45 Z"
        b+=ck_cel(tail,shade(col,0.86),20,24,k=0.9,line=d)
        b+='<path d="M10 32 H21" stroke="%s" stroke-width="1.3"/>'%d
        b+=ck_torso(col,d)
        for x1,y1,x2,y2 in (ARM_L,ARM_R):
            b+=ck_limb(x1,y1,x2,y2,7.8,col,d)
            b+=ck_limb(x2-1.6,y2+(y2-y1)*0.0,x2+0.2,y2,8.4,"#e3b74a")
        b+='<path d="M23.6 22 Q20 32 23.6 42" stroke="%s" stroke-width="3.4" fill="none" stroke-linecap="round"/><path d="M23.6 22 Q20 32 23.6 42" stroke="%s" stroke-width="1.6" fill="none" stroke-linecap="round"/>'%(d,shade(col,0.88))
        for ey,s in ((14.6,1),(49.4,-1)):
            b+=ck_cel("M24.6 %g Q30.5 %g 35.2 %g Q30.5 %g 24.6 %g Z"%(ey,ey-3.6*s,ey,ey+3.6*s,ey),"#e9c24f",27,ey-1.5*s,k=0.82,line="#7a5414",sw=1.2)
            b+=''.join('<path d="M%g %g v%g" stroke="#7a5414" stroke-width="0.9"/>'%(x,ey+2.6*s,1.6*s) for x in (27,29.4,31.8))
    else:           # shirt: rolled sleeves, shoulder seams, collar points beside the neck
        b+=ck_torso(col,d)
        for x1,y1,x2,y2 in (ARM_L,ARM_R):
            b+=ck_limb(x1,y1,x2-2.2,y2,7.4,col,d)
            b+=ck_limb(x2-3.4,y2,x2-1.6,y2,8,lt,d)
        b+='<path d="M26.5 15.6 Q31 21 37.6 22.6 M26.5 48.4 Q31 43 37.6 41.4" stroke="%s" stroke-width="1.1" fill="none" stroke-linecap="round"/>'%d
        b+='<path d="M36 22.2 L40.4 24.6 L37.6 26.4 Z M36 41.8 L40.4 39.4 L37.6 37.6 Z" fill="%s" stroke="%s" stroke-width="1" stroke-linejoin="round"/>'%(lt,d)
    return svg(64,64,b)
def skin_svg(c,sword=False):
    """head + fists. sword=True leaves out the right fist: the held-sword frame draws that hand gripping the hilt"""
    b=ck_fist(FIST_L[0],FIST_L[1],c,side=1)
    if not sword: b+=ck_fist(FIST_R[0],FIST_R[1],c,side=-1)
    b+=ck_head(c)
    return svg(64,64,b)
def _hair_hl(c): return shade(c,1.5) if c!="#e6e6ee" else "#ffffff"
def hair_svg(style,c):
    d=shade(c,0.45) if c!="#22212a" else "#000000"; hl=_hair_hl(c); b=""
    if style==1:    # spiky: a crown of swept-back spikes, three short spikes over the brow
        pts=[]
        for i in range(17):
            a=math.radians(78+204*i/16); r=16.2 if i%2 else 10.6
            pts.append("%.1f,%.1f"%(31+r*math.cos(a),32+r*math.sin(a)))
        star="M"+" L".join(pts)+" Z"
        b+=ck_cel(star,c,26,24,k=0.88,line=d)
        b+=ck_cel("M24 32 Q24 22 33 21.6 L41 25.4 L37.6 28.6 L41.4 32 L37.6 35.4 L41 38.6 L33 42.4 Q24 42 24 32 Z",c,28,26,k=0.86,line=d)
        b+='<path d="M27 26 Q30 23.6 34 23.8 M26 30.4 Q27.4 27.6 30 26.8" stroke="%s" stroke-width="1.2" fill="none" stroke-linecap="round"/>'%hl
    elif style==2:  # messy: lumpy locks all round the back, a curl falling over the brow
        lobes=[]
        n=9
        for i in range(n+1):
            a=math.radians(70+220*i/n); lobes.append((31.5+12.6*math.cos(a),32+12.6*math.sin(a)))
        dd="M%.1f %.1f"%lobes[0]
        for i in range(n):
            a=math.radians(70+220*(i+0.5)/n); dd+=" Q%.1f %.1f %.1f %.1f"%(31.5+17*math.cos(a),32+17*math.sin(a),*lobes[i+1])
        dd+=" Q38.8 36 40.6 32 Q38.8 28 %.1f %.1f Z"%lobes[0]
        b+=ck_cel(dd,c,27,25,k=0.88,line=d)
        b+='<path d="M33 23.4 Q39 25 40.4 29.6 Q37.4 28 35 28.6" fill="%s" stroke="%s" stroke-width="1.1" stroke-linejoin="round"/>'%(c,d)
        b+='<path d="M22 27 Q25 30 23.6 34 M26.4 21.4 Q28 25 32 25.6 M26 42 Q27.6 38.6 31.4 38" stroke="%s" stroke-width="1" fill="none" stroke-linecap="round"/>'%d
        b+='<path d="M25.6 25.4 Q28 22.6 31.6 22.4" stroke="%s" stroke-width="1.2" fill="none" stroke-linecap="round"/>'%hl
    elif style==3:  # bandana: red cloth tied at the back with two tails; hair shows at the temples and the nape
        red="#c9302c"; rd="#5e1310"
        b+=ck_cel("M24 26 Q19 32 24 38 L15.6 41.6 Q14.2 38 12 37.6 Q16.6 34 14.6 32.6 Z",c,20,30,k=0.9,line=d)
        b+=ck_cel("M22.6 31.4 L12.6 26.4 Q11 29.6 13.2 32.2 Z",red,16,28,k=0.86,line=rd)
        b+=ck_cel("M22.6 32.6 L13 38.2 Q11.6 34.8 13.8 32.6 Z",shade(red,0.88),16,34,k=0.86,line=rd)
        for ey,s in ((22.6,1),(41.4,-1)): b+='<path d="M33 %g q3.4 %g 6.2 %g" stroke="%s" stroke-width="3" fill="none" stroke-linecap="round"/>'%(ey,1.2*s,3.4*s,c)
        b+=ck_cel("M24.2 32 Q24.2 22.2 33.4 21.6 Q38.6 22 39.8 27.4 Q40.6 32 39.8 36.6 Q38.6 42 33.4 42.4 Q24.2 41.8 24.2 32 Z",red,28,26,k=0.88,line=rd)
        b+='<path d="M37.2 23.6 Q39.6 32 37.2 40.4" stroke="%s" stroke-width="1.3" fill="none"/>'%rd
        b+=''.join('<circle cx="%g" cy="%g" r="0.95" fill="#f6ddd6"/>'%p for p in ((28,26),(33,25.6),(29.4,31.6),(34.4,32),(28,37.6),(33,38.2)))
        b+=ck_ball(22.4,32,2.6,red,line=rd,hl=False)
    else:           # tricorn: three-cornered hat from above, gold-trimmed brim, crown, a tied ponytail behind
        b+=ck_limb(13,32,22,32,4.6,c,d)+'<path d="M19.4 29.6 V34.4" stroke="#c9302c" stroke-width="2.2"/>'
        brim="M45 32 Q42 26.2 21.6 14.2 Q16.6 13 17 19 Q15 32 17 45 Q16.6 51 21.6 49.8 Q42 37.8 45 32 Z"
        b+=ck_cel(brim,"#2e2622",28,24,k=0.9,line="#120e0c")
        b+='<path d="M42.2 32 Q39.6 27.6 22.2 17.4 Q19.8 17 19.8 20.2 Q18.2 32 19.8 43.8 Q19.8 47 22.2 46.6 Q39.6 36.4 42.2 32 Z" fill="none" stroke="#d9b04a" stroke-width="1.3" stroke-linejoin="round"/>'
        b+=ck_ball(28.4,32,7.4,"#3d332e",line="#120e0c",k=0.82)
        b+='<path d="M24.6 27.2 Q28.4 25.4 32 27.2" stroke="#5a4a42" stroke-width="1" fill="none"/>'
        b+='<circle cx="37.8" cy="32" r="1.6" fill="#e9c24f" stroke="#7a5414" stroke-width="0.8"/>'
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
