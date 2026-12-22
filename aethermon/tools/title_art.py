#!/usr/bin/env python3
"""Title art for Aethermon. Regenerates everything in gen/art/title/ except the owner's Jockstar logo.

    python3 -m venv v && v/bin/pip install pillow numpy shapely skia-python bpy
    v/bin/python tools/title_art.py                 # everything (about six minutes on two threads)
    v/bin/python tools/title_art.py logo loader     # only these
    v/bin/python tools/title_art.py --sheet out.png # contact sheet of what is there

Blender (bpy) also needs the system library libEGL (apt: libegl1 libxkbcommon0 libxi6 libxfixes3).
No font is used: every letter below is drawn here, as an outline in a box 100 units tall.
"""
import json, math, os, re, sys, tempfile
import numpy as np
import skia
from PIL import Image
from shapely import affinity as AF
from shapely.geometry import Point, Polygon
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from shapely.validation import make_valid

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gen', 'art', 'title')


# ---------------------------------------------------------------- outlines
def ring(s,n=14):
    t=re.findall(r'[MLQCZ]|-?\d+\.?\d*',s);out=[];cur=[];p=None;i=0;cmd=None
    while i<len(t):
        if t[i] in 'MLQCZ':
            cmd=t[i];i+=1
            if cmd=='Z':
                out.append(cur);cur=[]
                continue
        k={'M':1,'L':1,'Q':2,'C':3}[cmd]
        q=[(float(t[i+2*j]),float(t[i+2*j+1])) for j in range(k)];i+=2*k
        if cmd in 'ML': cur.append(q[0])
        else:
            P=[p]+q
            for a in range(1,n+1):
                u=a/n;v=1-u
                w=[v*v,2*u*v,u*u] if k==2 else [v**3,3*u*v*v,3*u*u*v,u**3]
                cur.append((sum(c*x[0] for c,x in zip(w,P)),sum(c*x[1] for c,x in zip(w,P))))
        p=q[-1]
        if cmd=='M':cmd='L'
    if cur: out.append(cur)
    return out
def shape(s,holes=()):
    r=[make_valid(Polygon(x)) for x in ring(s)]
    g=unary_union(r)
    for h in holes:
        g=g.difference(unary_union([make_valid(Polygon(x)) for x in ring(h)]))
    return g
def polys(g):
    if g.is_empty:return []
    if g.geom_type=='Polygon':return [g]
    return [p for q in g.geoms for p in polys(q)] if hasattr(g,'geoms') else []
def clean(g): return unary_union(polys(g))
def warp(g,f,step=2.0):
    def rr(c):
        c=np.array(c);o=[]
        for a,b in zip(c[:-1],c[1:]):
            n=max(1,int(np.hypot(*(b-a))//step))
            for k in range(n): o.append(a+(b-a)*k/n)
        return [f(*p) for p in o]
    return clean(unary_union([make_valid(Polygon(rr(p.exterior.coords),[rr(h.coords) for h in p.interiors])) for p in polys(g)]))
def path(g):
    P=skia.Path();P.setFillType(skia.PathFillType.kEvenOdd)
    for p in polys(g):
        for r in [p.exterior,*p.interiors]:
            c=list(r.coords);P.moveTo(*c[0])
            for q in c[1:-1]:P.lineTo(*q)
            P.close()
    return P
def hexc(h,a=255):
    h=h.lstrip('#');return skia.Color(int(h[0:2],16),int(h[2:4],16),int(h[4:6],16),a)
def fill(c,g,col):
    c.drawPath(path(g),skia.Paint(Color=hexc(col),AntiAlias=True))
def extr_quads(g,off):
    """off(x,y)->(x2,y2) back copy. returns [(key,normal angle,poly pts)] back to front, front-facing walls"""
    Q=[]
    for p in polys(g):
        p=orient(p,1.0)
        for r in [p.exterior,*p.interiors]:
            c=list(r.coords)
            for a,b in zip(c[:-1],c[1:]):
                ex,ey=b[0]-a[0],b[1]-a[1];L=math.hypot(ex,ey)
                if L<1e-6: continue
                nx,ny=ey/L,-ex/L
                m=((a[0]+b[0])/2,(a[1]+b[1])/2);o=off(*m);d=(o[0]-m[0],o[1]-m[1])
                if nx*d[0]+ny*d[1]>1e-6:
                    Q.append((m[0]*d[0]+m[1]*d[1],(nx,ny),[a,b,off(*b),off(*a)]))
    Q.sort(key=lambda q:q[0]);return Q
def draw_extr(c,g,off,tone):
    for _,n,pts in extr_quads(g,off):
        P=skia.Path();P.moveTo(*pts[0]);[P.lineTo(*q) for q in pts[1:]];P.close()
        col=hexc(tone(n))
        c.drawPath(P,skia.Paint(Color=col,AntiAlias=True))
        c.drawPath(P,skia.Paint(Color=col,AntiAlias=True,Style=skia.Paint.kStroke_Style,StrokeWidth=1.2,StrokeJoin=skia.Paint.kRound_Join))
def surf(w,h): 
    s=skia.Surface(int(w),int(h));s.getCanvas().clear(0);return s
def arr(s): 
    a=s.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)
    return Image.fromarray(a,'RGBA')
def kern(gs,gaps,start=0):
    """place shapes left to right so the smallest horizontal distance between neighbours is gap"""
    out=[]
    for i,g in enumerate(gs):
        if not out: out.append(AF.translate(g,start-g.bounds[0]));continue
        prev=out[-1];gap=gaps[i-1] if hasattr(gaps,'__len__') else gaps
        lo,hi=prev.bounds[0],prev.bounds[2]+60
        for _ in range(26):
            m=(lo+hi)/2;t=AF.translate(g,m-g.bounds[0])
            if t.distance(prev)<gap or t.intersects(prev): lo=m
            else: hi=m
        out.append(AF.translate(g,hi-g.bounds[0]))
    return out


# ---------------------------------------------------------------- files
def even(im):
    """whole stage units: both sides even, nothing added but clear pixels"""
    j=Image.new('RGBA',(im.width+im.width%2,im.height+im.height%2));j.paste(im,(0,0));return j
def save(name,im):
    os.makedirs(OUT,exist_ok=True);im.save(os.path.join(OUT,name+'.png'),optimize=True)
    p=os.path.join(OUT,'index.json');d=json.load(open(p)) if os.path.exists(p) else {}
    w,h=im.width/2,im.height/2;d[name]={'file':name+'.png','w':w,'h':h,'ax':w/2,'ay':h/2}
    json.dump(dict(sorted(d.items())),open(p,'w'),indent=1);print(name,im.size)


# ---------------------------------------------------------------- AETHERMON
# The word is an animal: the A stands on a clawed foot, the N ends in a tail. The T
# roofs its neighbours and the slit in the O is a pupil.
CREAM, GREEN, SIDE, UNDER, LIP = 'F6EAD0', '2C8C62', '18634A', '0F4736', 'D3BE93'
LET = {
    'A': shape('M 26 0 L 64 -5 Q 71 50 92 98 L 57 104 L 52 81 L 35 82 Q 34 92 37 104 Q 26 101 21 92 Q 16 104 4 110 Q 4 101 1 93 Q -9 103 -24 104 Q -8 86 4 62 Q 18 32 26 0 Z',['M 39 59 L 50 58 L 45 26 Z']),
    'E': shape('M 3 0 L 58 -3 L 54 23 L 32 25 L 32 38 L 53 35 L 50 60 L 32 61 L 33 76 L 64 71 L 66 99 L 0 102 Q 7 50 3 0 Z'),
    'T': shape('M -8 4 L 98 -10 L 92 18 L 62 21 Q 59 62 65 101 L 29 104 Q 34 62 32 25 L -2 30 Z'),
    'H': shape('M 3 0 L 32 -2 Q 30 20 31 37 L 48 35 Q 48 18 46 -3 L 76 -6 Q 72 48 80 98 L 48 102 Q 50 80 48 61 L 31 63 Q 30 82 34 101 L 0 103 Q 7 50 3 0 Z'),
    'R': shape('M 2 0 L 40 -3 Q 74 0 74 30 Q 74 50 59 60 L 92 95 L 53 107 L 33 70 L 34 101 L 0 103 Q 6 50 2 0 Z',['M 32 22 L 32 47 Q 46 46 46 34 Q 46 21 32 22 Z']),
    'M': shape('M 7 0 L 37 -3 L 51 40 L 64 -5 L 95 -8 Q 93 50 102 98 L 69 102 L 66 52 L 57 80 L 43 81 L 33 52 L 31 101 L -3 103 Q 7 50 7 0 Z'),
    'O': shape('M 42 -4 C 72 -5 85 20 84 49 C 83 82 67 104 40 104 C 14 104 0 80 0 50 C 0 20 14 -3 42 -4 Z',['M 50 18 C 60 42 51 68 33 82 C 24 60 31 34 50 18 Z']),
    'N': shape('M 2 0 L 35 -2 L 55 46 L 53 2 Q 50 -30 66 -42 Q 80 -51 104 -46 Q 87 -36 86 -12 Q 83 48 90 99 L 59 103 L 33 56 L 35 101 L 0 103 Q 7 50 2 0 Z'),
}
# letter, width factor, height factor, drop
WORD = [('A', 1.04, 1.44, -2), ('E', .96, .98, 26), ('T', 1.0, 1.30, -24), ('H', 1, 1.0, 24), ('E', .98, .98, 22),
        ('R', 1, 1.04, 14), ('M', 1, 1.04, 12), ('O', 1.02, 1.06, 9), ('N', 1.05, 1.36, 4)]
GAPS = [5, 4, 4, 4.4, 4.4, 3, 4.4, 4.4]


def logo(W=1160, ow=6.5):
    gs = kern([AF.translate(AF.scale(LET[c], s*sx, s, origin=(0, 0)), 0, dy) for c, sx, s, dy in WORD], GAPS)
    full = gs[-1].bounds[2]

    def arc(x, y):
        x = x*660/full; u = (x-330)/330
        return x-(y-50)*.13*u, y+30*u*u

    def back(x, y):     # where the far end of the extrusion lies: down, and a little towards the middle
        return x+(330-x)*.035, y+17+(300-y)*.02
    faces = clean(unary_union([warp(g, arc, 1.5).buffer(-.5).buffer(.5) for g in gs]))
    o = clean(faces.buffer(ow, join_style=2, mitre_limit=2.4)).simplify(.05)
    o = clean(o.buffer(-2).buffer(3.6).buffer(-1.6))
    o = unary_union([Polygon(p.exterior, [h for h in p.interiors if Polygon(h).area > 30]) for p in polys(o)])
    solid = unary_union([Polygon(p.exterior) for p in polys(o)])
    b = unary_union([o, warp(o, back, 3)]).bounds
    k = (W-4)/(b[2]-b[0]); s = surf(W, (b[3]-b[1])*k+4); c = s.getCanvas()
    c.translate(2, 2); c.scale(k, k); c.translate(-b[0], -b[1])
    fill(c, solid.buffer(-1), UNDER)
    draw_extr(c, o, back, lambda n: UNDER if n[1] > abs(n[0])*.8 else SIDE)
    fill(c, o, GREEN); fill(c, faces, CREAM)
    fill(c, clean(faces.difference(AF.translate(faces, -1.3, -2.4))), LIP)
    im = even(arr(s))
    save('logo', im)
    for i in range(1, 9):   # hard wipe, left to right; the ninth step is the whole logo
        a = np.array(im); a[:, round(im.width*i/9):] = 0; save(f'logo_cut_{i}', Image.fromarray(a, 'RGBA'))


# ---------------------------------------------------------------- the creature in the flash
# A stone-breaker. It walks on its knuckles because its claws are too long to stand on, pulls up
# standing stones with a hooked trunk, and carries the ones it likes wedged in its back.
def limb(pts,n=10):
    """tapered limb: smooth spine through (x,y,r)"""
    p=np.array([pts[0]]+list(pts)+[pts[-1]],float);C=[]
    for i in range(1,len(p)-2):
        for t in np.linspace(0,1,n,endpoint=False):
            a,b,c,d=p[i-1],p[i],p[i+1],p[i+2]
            C.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    C.append(p[-2]);ds=[Point(x,y).buffer(max(r,.3),32) for x,y,r in C]
    return unary_union([unary_union([a,b]).convex_hull for a,b in zip(ds[:-1],ds[1:])])
def beast():
    body=limb([(172,150,46),(205,140,56),(262,190,52),(318,250,46),(340,268,36)])
    neck=limb([(198,132,52),(150,104,38),(112,84,28)])
    head=limb([(120,82,27),(88,84,24),(56,98,18),(34,120,13),(26,144,10),(34,162,5),(44,164,2)])
    jaw=limb([(112,100,19),(84,120,12),(66,128,6)])
    horn=unary_union([limb([(124,66,10),(146,44,13),(172,38,9),(194,46,.6)]),limb([(102,66,9),(104,42,12),(120,20,8),(140,12,.6)])])
    farm=limb([(184,168,38),(168,235,25),(178,300,19),(166,350,18),(150,370,16)])
    fc=[limb([(154,368,12),(164,392,8),(196,402,1)]),limb([(142,368,12),(134,394,8),(158,406,1)]),limb([(134,360,11),(106,386,8),(116,408,1)])]
    narm=limb([(198,156,44),(142,214,30),(96,240,21),(66,240,18)])
    nc=[limb([(68,232,12),(28,230,10),(2,258,6),(-4,296,.6)]),limb([(66,242,12),(36,256,10),(18,288,6),(22,326,.6)]),limb([(74,250,11),(56,274,9),(50,302,5),(62,330,.6)])]
    hind=limb([(322,258,44),(288,318,30),(318,354,16),(300,384,13),(276,394,10)])
    ht=[limb([(288,392,10),(262,396,7),(246,406,1)])]
    hind2=limb([(338,266,40),(358,322,27),(390,352,15),(378,384,12)])
    ht+=[limb([(380,388,11),(356,396,8),(336,406,1)])]
    tail=limb([(336,256,38),(394,274,25),(446,250,18),(470,196,13),(458,144,12),(426,120,9),(400,124,.6)])
    slabs=[Polygon([(190,120),(222,18),(238,2),(270,14),(288,34),(284,48),(300,58),(268,160)]).difference(Point(253,56).buffer(11,32)),
           Polygon([(278,160),(322,74),(352,68),(376,92),(372,104),(336,196)]),
           Polygon([(334,214),(380,150),(398,156),(410,178),(372,246)])]
    skin=unary_union([body,neck,head,jaw,horn,farm,*fc,narm,*nc,hind,*ht,hind2,tail])
    skin=clean(skin.buffer(2).buffer(-2))
    return unary_union([skin,*slabs]).buffer(.8).buffer(-.8)


def silhouette(H=800):
    g = beast(); b = g.bounds; k = (H-4)/(b[3]-b[1]); s = surf((b[2]-b[0])*k+4, H); c = s.getCanvas()
    c.translate(2, 2); c.scale(k, k); c.translate(-b[0], -b[1]); fill(c, g, '15131C'); save('silhouette', even(arr(s)))


# ---------------------------------------------------------------- loading emblem
def loader(N=256):
    """five shell plates round a five-sided middle; every seam leans the same way, so it shows its turning"""
    P = lambda r, a: (r*math.cos(math.radians(a)), r*math.sin(math.radians(a)))
    one = []
    for i in range(5):
        a = 72*i-90
        plate = Polygon([P(47, a), P(47, a+72), P(116, a+72+30), P(124, a+66), P(110, a+30)])
        one.append(plate.buffer(-9, join_style=2).buffer(4.5))
    mid = Polygon([P(42, 72*i-90) for i in range(5)]).buffer(-7, join_style=2).buffer(4.5)
    g = unary_union(one+[mid]); s = surf(N, N); c = s.getCanvas(); c.translate(N/2, N/2)
    r = max(math.hypot(x, y) for p in polys(g) for x, y in p.exterior.coords); c.scale((N/2-2)/r, (N/2-2)/r)
    fill(c, g, '8E8E92'); save('loader', arr(s))


# ---------------------------------------------------------------- Blender
try:
    import bpy, bmesh
    from mathutils import Euler, Matrix, Vector
except ImportError:
    bpy = None


def reset(w,h,samples=96,transform='Standard'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=samples
    s.cycles.use_denoising=True;s.render.threads_mode='FIXED';s.render.threads=2
    s.render.film_transparent=True;s.render.resolution_x=int(w);s.render.resolution_y=int(h);s.render.resolution_percentage=100
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA';s.render.image_settings.color_depth='8'
    s.view_settings.view_transform=transform
    w_=bpy.data.worlds.new('w');s.world=w_;w_.use_nodes=True
    return s
def cam(loc,look,lens=None,ortho=None):
    c=bpy.data.cameras.new('c');o=bpy.data.objects.new('c',c);bpy.context.collection.objects.link(o);o.location=loc
    o.rotation_euler=(Vector(look)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    if ortho:c.type='ORTHO';c.ortho_scale=ortho
    if lens:c.lens=lens
    bpy.context.scene.camera=o;return o
def area(loc,look,size,energy,col=(1,1,1),sy=None):
    l=bpy.data.lights.new('a','AREA');l.energy=energy;l.color=col;l.size=size
    if sy:l.shape='RECTANGLE';l.size_y=sy
    o=bpy.data.objects.new('a',l);bpy.context.collection.objects.link(o);o.location=loc
    o.rotation_euler=(Vector(look)-Vector(loc)).to_track_quat('-Z','Y').to_euler();return o
def slab(g,depth,bevel,mat,z=0,k=.01,res=0,flip=True):
    """shapely shape -> extruded, chamfered solid lying in XY, top facing +Z"""
    o=None
    for p in polys(g):
        cu=bpy.data.curves.new('s','CURVE');cu.dimensions='2D';cu.fill_mode='BOTH'
        cu.extrude=depth*k;cu.bevel_depth=bevel*k;cu.bevel_resolution=res;cu.offset=-bevel*k
        for r in [p.exterior,*p.interiors]:
            c=list(r.coords)[:-1];sp=cu.splines.new('POLY');sp.points.add(len(c)-1);sp.use_cyclic_u=True
            for q,(x,y) in zip(sp.points,c):q.co=(x*k,-y*k if flip else y*k,0,1)
        o=bpy.data.objects.new('s',cu);bpy.context.collection.objects.link(o);o.location.z=z*k
        cu.materials.append(mat)
    return o
def nodes(name):
    m=bpy.data.materials.new(name);m.use_nodes=True;return m,m.node_tree.nodes,m.node_tree.links
def render(name,w,h):
    """render, crop to what is drawn, bring to the final size in premultiplied colour"""
    with tempfile.TemporaryDirectory() as t:
        p=os.path.join(t,'r.png');bpy.context.scene.render.filepath=p;bpy.ops.render.render(write_still=True)
        im=Image.open(p).convert('RGBA');im.load()
    a=np.array(im).astype(np.float32);a[a[...,3]<3]=0
    y,x=np.where(a[...,3]>0);a=a[y.min():y.max()+1,x.min():x.max()+1];a[...,:3]*=a[...,3:]/255
    H,W=a.shape[:2];w,h=(w,round(H*w/W)) if w else (round(W*h/H),h);w+=w%2;h+=h%2
    b=np.stack([np.array(Image.fromarray(a[...,i]).resize((w,h),Image.LANCZOS)) for i in range(4)],-1).clip(0,255)
    b[...,:3]=(b[...,:3]*255/np.maximum(b[...,3:],1)).clip(0,255);b[b[...,3]<1]=0
    save(name,Image.fromarray(b.round().astype(np.uint8),'RGBA'))


# ---------------------------------------------------------------- SHATTERED / RUNES
# Runes were cut across the grain, so carvers sloped every bar. These letters do the same.
RUNE={
'S':'M 94 0 L 86 27 L 42 27 L 35 33 L 94 54 L 94 80 L 74 100 L 0 100 L 8 73 L 54 73 L 61 67 L 2 46 L 2 20 L 22 0 Z',
'H':'M 0 0 L 29 0 L 29 32 L 63 42 L 63 0 L 92 0 L 92 100 L 63 100 L 63 70 L 29 60 L 29 100 L 0 100 Z',
'A':('M 0 100 L 32 0 L 66 0 L 98 100 L 67 100 L 63 86 L 35 78 L 29 100 Z','M 45 34 L 53 34 L 59 60 L 39 54 Z'),
'TT':'M -4 0 L 142 0 L 150 36 L 134 27 L 116 27 L 116 100 L 87 100 L 87 27 L 53 27 L 53 100 L 24 100 L 24 27 L 6 27 L -12 36 Z',
'E':'M 0 0 L 84 0 L 77 27 L 29 27 L 29 36 L 70 48 L 64 70 L 29 60 L 29 73 L 80 73 L 88 100 L 0 100 Z',
'R':('M 0 0 L 70 0 L 90 20 L 90 46 L 68 62 L 98 100 L 63 100 L 41 70 L 29 67 L 29 100 L 0 100 Z','M 29 26 L 55 26 L 61 32 L 61 37 L 50 46 L 29 40 Z'),
'D':('M 0 0 L 64 0 L 92 30 L 92 70 L 64 100 L 0 100 Z','M 29 27 L 50 27 L 63 41 L 63 59 L 50 73 L 29 73 Z'),
'U':'M 0 0 L 29 0 L 29 63 L 39 73 L 56 73 L 66 63 L 66 0 L 95 0 L 95 74 L 70 100 L 25 100 L 0 75 Z',
'N':'M 0 0 L 31 0 L 66 52 L 66 0 L 95 0 L 95 100 L 66 100 L 29 48 L 29 100 L 0 100 Z'}
def gl(k): 
    v=RUNE[k];return shape(v) if isinstance(v,str) else shape(v[0],[v[1]])
def line(ks,h,gap,sx=1.0):
    gs=[AF.scale(gl(k),h/100*sx,h/100,origin=(0,0)) for k in ks];return kern(gs,gap)
def layout():
    a=line(['S','H','A','TT','E','R','E','D'],78,5,1.0);wa=a[-1].bounds[2]
    b=line(['R','U','N','E','S'],96,7,1.12);wb=b[-1].bounds[2]
    b=[AF.translate(g,(wa-wb)/2,78+22) for g in b]
    return a+b
CRACK=[(142,50),(170,42),(190,53),(214,38),(240,60),(262,47),(284,56)]
def solid(g,m):
    """chamfered letter as one closed mesh"""
    o=slab(g,6,7.5,m);bpy.context.view_layer.update()
    me=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()));bpy.data.objects.remove(o)
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free()
    q=bpy.data.objects.new('l',me);bpy.context.collection.objects.link(q);return q
def fault(g,m,dx,dy,rot):
    """one crack runs through the letter; the part under it has slipped"""
    low=Polygon(CRACK+[(284,130),(142,130)])
    for op in('DIFFERENCE','INTERSECT'):
        q=solid(g,m);k=slab(low,40,0,m);bpy.context.view_layer.update()
        me=bpy.data.meshes.new_from_object(k.evaluated_get(bpy.context.evaluated_depsgraph_get()));bpy.data.objects.remove(k)
        bm=bmesh.new();bm.from_mesh(me);bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free()
        k=bpy.data.objects.new('k',me);bpy.context.collection.objects.link(k);k.hide_render=True
        mo=q.modifiers.new('b','BOOLEAN');mo.operation=op;mo.object=k;mo.solver='EXACT'
        if op=='INTERSECT':
            c=clean(g.intersection(low)).centroid;
            p=Vector((c.x*.01,-c.y*.01,0))
            bpy.context.view_layer.update()
            me=bpy.data.meshes.new_from_object(q.evaluated_get(bpy.context.evaluated_depsgraph_get()));q.modifiers.clear();q.data=me
            me.transform(Matrix.Translation(p+Vector((dx*.01,-dy*.01,0)))@Matrix.Rotation(math.radians(rot),4,'Z')@Matrix.Translation(-p))
def bronze():
    m,n,l=nodes('bronze');b=n['Principled BSDF'];b.inputs['Metallic'].default_value=1
    tc=n.new('ShaderNodeTexCoord')
    def noise(s,d=6,r=.6):
        x=n.new('ShaderNodeTexNoise');x.inputs['Scale'].default_value=s;x.inputs['Detail'].default_value=d;x.inputs['Roughness'].default_value=r;l.new(tc.outputs['Object'],x.inputs['Vector']);return x.outputs[0]
    def ramp(f,stops):
        r=n.new('ShaderNodeValToRGB');e=r.color_ramp.elements
        while len(e)<len(stops):e.new(.5)
        for q,(p,c) in zip(e,stops):q.position=p;q.color=(*c,1)
        l.new(f,r.inputs[0]);return r.outputs[0]
    big=noise(1.1,5);fine=noise(14,8,.7);pit=noise(38,3,.5)
    base=ramp(big,[(.32,(.30,.155,.07)),(.5,(.50,.29,.13)),(.68,(.62,.40,.20))])
    # rubbed edges: where a rounded normal differs from the true one
    bv=n.new('ShaderNodeBevel');bv.inputs['Radius'].default_value=.022;bv.samples=8
    ge=n.new('ShaderNodeNewGeometry');dt=n.new('ShaderNodeVectorMath');dt.operation='DOT_PRODUCT'
    l.new(bv.outputs[0],dt.inputs[0]);l.new(ge.outputs['Normal'],dt.inputs[1])
    mr=n.new('ShaderNodeMapRange');mr.inputs['From Min'].default_value=.995;mr.inputs['From Max'].default_value=.90
    l.new(dt.outputs['Value'],mr.inputs[0])
    mu=n.new('ShaderNodeMath');mu.operation='MULTIPLY';l.new(mr.outputs[0],mu.inputs[0]);l.new(ramp(noise(6),[(.38,(0,0,0)),(.6,(1,1,1))]),mu.inputs[1])
    # dirt held in the hollows
    ao=n.new('ShaderNodeAmbientOcclusion');ao.inputs['Distance'].default_value=.25;ao.samples=8
    def mix(f,a,c):
        x=n.new('ShaderNodeMix');x.data_type='RGBA'
        l.new(f,x.inputs['Factor'])
        for sock,v in((x.inputs[6],a),(x.inputs[7],c)):
            if isinstance(v,tuple):sock.default_value=(*v,1)
            else:l.new(v,sock)
        return x.outputs[2]
    dirty=mix(ramp(ao.outputs['Color'],[(.35,(1,1,1)),(.85,(0,0,0))]),base,(.045,.035,.028))
    col=mix(mu.outputs[0],dirty,(.86,.62,.36))
    l.new(col,b.inputs['Base Color'])
    l.new(ramp(fine,[(.3,(.20,)*3),(.7,(.40,)*3)]),b.inputs['Roughness'])
    bp=n.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.11;bp.inputs['Distance'].default_value=.02
    ad=n.new('ShaderNodeMath');ad.operation='ADD';l.new(fine,ad.inputs[0]);l.new(ramp(pit,[(.28,(0,0,0)),(.38,(.6,)*3)]),ad.inputs[1])
    l.new(ad.outputs[0],bp.inputs['Height']);l.new(bv.outputs[0],bp.inputs['Normal']);l.new(bp.outputs[0],b.inputs['Normal'])
    return m
def subtitle(W=1344,samples=128):
    gs=layout();b=unary_union(gs).bounds;w,h=b[2]-b[0],b[3]-b[1]+2
    pad=12;k=.01
    s=reset(W,W*(h+2*pad)/(w+2*pad),samples)
    m=bronze()
    cx,cy=(b[0]+b[2])/2*k,-(b[1]+b[3])/2*k
    for i,g in enumerate(gs):
        if i==2: fault(g,m,-3,5,-2.5)
        elif i==3: fault(g,m,2.5,6,6)
        else: slab(g,6,7.5,m)
    # long lens straight on, so the lettering stays square but reflections still travel
    D=13;c=cam((cx,cy,D),(cx,cy,0));c.data.sensor_width=36;c.data.lens=36*D/((w+2*pad)*k)
    n,l=s.world.node_tree.nodes,s.world.node_tree.links;bg=n['Background']
    tc=n.new('ShaderNodeTexCoord');sx=n.new('ShaderNodeSeparateXYZ');l.new(tc.outputs['Generated'],sx.inputs[0])
    mr=n.new('ShaderNodeMapRange');mr.inputs['From Min'].default_value=-1;l.new(sx.outputs['Y'],mr.inputs[0])
    r=n.new('ShaderNodeValToRGB');e=r.color_ramp.elements;st=[(0,(.10,.07,.10)),(.36,(.03,.025,.035)),(.44,(.22,.18,.16)),(.53,(.56,.50,.43)),(.60,(1.0,.94,.84)),(.72,(.30,.27,.25)),(1,(.8,.78,.74))]
    while len(e)<len(st):e.new(.5)
    for q,(p,cc) in zip(e,st):q.position=p;q.color=(*cc,1)
    l.new(mr.outputs[0],r.inputs[0]);l.new(r.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=1.0
    area((cx-4,cy+6,3.5),(cx,cy,0),6,520,(1,.93,.82),1.2)
    area((cx+3,cy-6,2.2),(cx,cy,0),9,190,(.80,.78,1),.7)
    q=area((cx-3.4,cy+.5,13.6),(cx-3.4,cy+.5,0),2.6,150,(1,.95,.86),16);q.rotation_euler.z=math.radians(-24)
    q=area((cx+6.4,cy+.5,13.6),(cx+6.4,cy+.5,0),1.2,60,(1,.95,.86),16);q.rotation_euler.z=math.radians(-24)
    render('subtitle',1320,None)

def sheet(path):
    """every asset at stage size on black, logo and creature also on near-white"""
    d=json.load(open(os.path.join(OUT,'index.json')))
    def pic(n):
        im=Image.open(os.path.join(OUT,d[n]['file'])).convert('RGBa');return im.resize((round(d[n]['w']),round(d[n]['h'])),Image.LANCZOS).convert('RGBA')
    S=Image.new('RGB',(1940,1660),'black');S.paste((246,246,248),(970,0,1940,540))
    def put(n,x,y):im=pic(n);S.paste(im,(round(x-im.width/2),round(y-im.height/2)),im)
    put('logo',485,130);put('subtitle',485,370)
    put('silhouette',1455,320);put('logo',1455,120)
    # the creature is dark on purpose: shown on black over a mid grey plate, and small on white
    S.paste((92,92,98),(970,560,1450,1010));put('silhouette',1210,785)
    put('loader',760,720)
    for i in range(8):put(f'logo_cut_{i+1}',310+(i%3)*640,1130+(i//3)*215)
    put('loader',1600,1560);S.save(path)


ALL={'logo':logo,'silhouette':silhouette,'loader':loader,'subtitle':subtitle}
if __name__=='__main__':
    a=sys.argv[1:]
    if a[:1]==['--sheet']:sheet(a[1]);sys.exit()
    for n in a or ALL:
        if n not in ALL:sys.exit(f'unknown: {n} (have {", ".join(ALL)})')
    for n in a or ALL:ALL[n]()
