"""A record-breaking tower: one scene, two looks. LOOK=clay (grey Blender look) or LOOK=real (finished look). 1 unit = 10 m, simplified shape."""
import os
from kit import *
LOOK=os.environ.get('LOOK','real');CLAY=LOOK=='clay'
s=reset(6 if CLAY else 16);s.cycles.use_light_tree=False;s.cycles.max_bounces=3 if CLAY else 5;s.cycles.transmission_bounces=4
DUR=[66/24,138/24,106/24,122/24,131/24,150/24,113/24,117/24,148/24,72/24,75/24,122/24,149/24]  # seconds of each shot
ST=[0]
for d in DUR:ST.append(ST[-1]+d)
TOTAL=round(ST[-1]*FPS);FULL=(0,12)
R=np.random.default_rng(7);random.seed(7)
# ---------- node helpers
class N:
    def __init__(q,name):
        q.m=bpy.data.materials.new(name);q.m.use_nodes=True;q.t=q.m.node_tree;q.t.nodes.clear()
    def n(q,ty,**k):
        x=q.t.nodes.new('ShaderNode'+ty)
        for a,b in k.items():setattr(x,a,b)
        return x
    def l(q,a,b):q.t.links.new(a,b)
    def val(q,v):x=q.n('Value');x.outputs[0].default_value=v;return x.outputs[0]
    def math(q,op,a,b=0.,c=0.):
        x=q.n('Math',operation=op)
        for i,v in enumerate((a,b,c)):
            if hasattr(v,'links'):q.l(v,x.inputs[i])
            else:x.inputs[i].default_value=v
        return x.outputs[0]
    def mixc(q,f,a,b):
        x=q.n('Mix',data_type='RGBA')
        for i,v in((0,f),(6,a),(7,b)):
            if hasattr(v,'links'):q.l(v,x.inputs[i])
            else:x.inputs[i].default_value=v if i==0 else (*v,1)
        return x.outputs[2]
    def bsdf(q,**k):
        b=q.n('BsdfPrincipled')
        for a,v in k.items():
            i=b.inputs[a.replace('_',' ')]
            if hasattr(v,'links'):q.l(v,i)
            else:i.default_value=(*v,1) if isinstance(v,tuple) else v
        return b.outputs[0]
    def out(q,sh,haze=True):
        o=q.n('OutputMaterial')
        if haze:
            d=q.n('CameraData').outputs['View Distance'];f=q.math('SUBTRACT',1,q.math('EXPONENT',q.math('MULTIPLY',d,HZ.outputs[0] if 0 else -.0007)))
            e=q.n('Emission');HAZE.append(e);x=q.n('MixShader');q.l(f,x.inputs[0]);q.l(sh,x.inputs[1]);q.l(e.outputs[0],x.inputs[2]);sh=x.outputs[0]
        q.l(sh,o.inputs[0]);return q.m
HAZE=[];NIGHT=[];LAB=[];HZN={'day':[1.065,1.199,1.253],'gold':[1.024,0.784,0.617],'dusk':[0.869,0.354,0.208],'night':[0.05,0.053,0.101]}  # sky colour at the horizon
def uv(q):x=q.n('SeparateXYZ');q.l(q.n('UVMap').outputs[0],x.inputs[0]);return x.outputs[0],x.outputs[1]
def lit(q,u,v,cu,cv,thr):  # random lit windows, strength set per shot
    c=q.n('CombineXYZ');q.l(q.math('FLOOR',q.math('DIVIDE',u,cu)),c.inputs[0]);q.l(q.math('FLOOR',q.math('DIVIDE',v,cv)),c.inputs[1])
    w=q.n('TexWhiteNoise',noise_dimensions='2D');q.l(c.outputs[0],w.inputs[0]);nv=q.val(0);NIGHT.append(nv)
    return q.math('MULTIPLY',q.math('GREATER_THAN',w.outputs[0],thr),q.math('MULTIPLY',nv,w.outputs[0]))
def frac(q,a,p):return q.math('FRACT',q.math('DIVIDE',a,p))
# finished facade: blue glass, steel fins and floor bands
q=N('glass');u,v=uv(q);cc=q.n('CombineXYZ');q.l(q.math('FLOOR',q.math('DIVIDE',u,.3)),cc.inputs[0]);q.l(q.math('FLOOR',q.math('DIVIDE',v,.4)),cc.inputs[1]);wn=q.n('TexWhiteNoise',noise_dimensions='2D');q.l(cc.outputs[0],wn.inputs[0])
gl=lit(q,u,v,.3,.4,.80);b_=q.bsdf(Base_Color=q.mixc(wn.outputs[0],(.20,.33,.45),(.42,.56,.68)),Metallic=.9,Roughness=q.math('ADD',.03,q.math('MULTIPLY',wn.outputs[0],.09)),Emission_Color=(1,.50,.16),Emission_Strength=gl)
bp=q.n('Bump');bp.inputs['Strength'].default_value=.05;bp.inputs['Distance'].default_value=.02;nz=q.n('TexNoise');nz.inputs['Scale'].default_value=1.7;q.l(q.n('TexCoord').outputs['Object'],nz.inputs['Vector']);q.l(nz.outputs[0],bp.inputs['Height']);q.l(bp.outputs[0],q.t.nodes['Principled BSDF'].inputs['Normal'])
GLASS=q.out(b_)
# raw concrete frame: slab edges, open dark floors, columns
q=N('raw');u,v=uv(q);slab=q.math('LESS_THAN',frac(q,v,.4),.3);col=q.math('LESS_THAN',frac(q,u,.75),.2);st=q.math('MAXIMUM',slab,col)
gl=lit(q,u,v,.75,.4,.86);RAW=q.out(q.bsdf(Base_Color=q.mixc(st,(.05,.045,.04),(.50,.47,.43)),Roughness=.9,Emission_Color=(1,.8,.5),Emission_Strength=q.math('MULTIPLY',gl,q.math('SUBTRACT',1,st))))
q=N('city');u,v=uv(q);w=q.math('MULTIPLY',q.math('LESS_THAN',frac(q,v,.36),.6),q.math('LESS_THAN',frac(q,u,.34),.6));gl=lit(q,u,v,.34,.36,.66)
ci=q.n('TexWhiteNoise',noise_dimensions='1D');q.l(q.math('FLOOR',q.math('DIVIDE',u,3.4)),ci.inputs['W']);rp=q.n('ValToRGB');q.l(ci.outputs[0],rp.inputs[0]);cr=rp.color_ramp;cr.interpolation='CONSTANT'
for p_,c_ in((0,(.60,.50,.38)),(1,(.30,.33,.36)),(.2,(.72,.68,.60)),(.4,(.38,.29,.22)),(.55,(.66,.66,.66)),(.75,(.20,.27,.33))):
    e_=cr.elements[int(p_)] if p_ in(0,1) else cr.elements.new(p_);e_.color=(*c_,1)
CITY=q.out(q.bsdf(Base_Color=q.mixc(w,rp.outputs[0],(.10,.15,.19)),Roughness=q.math('SUBTRACT',.7,q.math('MULTIPLY',w,.6)),Metallic=q.math('MULTIPLY',w,.6),Emission_Color=(1,.52,.20),Emission_Strength=q.math('MULTIPLY',gl,w)))
def plain(name,col,rough=.6,metal=0,bump=None,haze=True,col2=None,scale=1,trans=0,emit=0):
    q=N(name);c=col;k={}
    if col2:
        nz=q.n('TexNoise');nz.inputs['Scale'].default_value=scale;nz.inputs['Detail'].default_value=5;q.l(q.n('TexCoord').outputs['Object'],nz.inputs['Vector']);c=q.mixc(q.math('SMOOTH_MIN',nz.outputs[0],1.,.1),col,col2)
    b=q.bsdf(Base_Color=c,Roughness=rough,Metallic=metal,Transmission_Weight=trans,Emission_Color=col,Emission_Strength=emit)
    if bump:
        nz=q.n('TexNoise');nz.inputs['Scale'].default_value=bump[0];nz.inputs['Detail'].default_value=4;q.l(q.n('TexCoord').outputs['Object'],nz.inputs['Vector']);bp=q.n('Bump');bp.inputs['Strength'].default_value=bump[1];bp.inputs['Distance'].default_value=.08;q.l(nz.outputs[0],bp.inputs['Height']);q.l(bp.outputs[0],q.t.nodes['Principled BSDF'].inputs['Normal'])
    return q.out(b,haze)
SAND=plain('sand',(.62,.42,.24),.95,col2=(.40,.26,.14),scale=1.6,bump=(5,.5));LAND=plain('land',(.50,.30,.155),.92,col2=(.37,.21,.105),scale=.16,bump=(1.1,.35))
CONC=plain('conc',(.56,.54,.51),.8,col2=(.42,.41,.39),scale=3,bump=(14,.15));WET=plain('wet',(.42,.41,.39),.35,col2=(.33,.32,.31),scale=2.5,bump=(6,.5))
LEAF=plain('leaf',(.09,.17,.05),.8,col2=(.05,.10,.03),scale=3);HELM=plain('helm',(1,.62,.03),.4);VEST=plain('vest',(.95,.25,.03),.6);CAR=plain('car',(.8,.8,.82),.25,.3);LAMP=plain('lamp',(1,.75,.42),.5,emit=6);BAND=plain('band',(.70,.72,.74),.32,.7);FRAME=plain('frame',(.60,.57,.52),.85,col2=(.47,.45,.42),scale=2);DARK=plain('dark',(.11,.10,.09),.9);PAVE=plain('pave',(.52,.48,.42),.85,col2=(.42,.39,.34),scale=2)
STEEL=plain('steel',(.86,.87,.9),.35,.35);REBAR=plain('rebar',(.45,.20,.09),.6,.6);ORANGE=plain('orange',(.95,.33,.03),.45);WATER=plain('water',(.015,.10,.14),.04,.3,bump=(2.2,.06))
ICE=plain('ice',(.86,.96,1),.06,trans=.9,haze=False,emit=.05);WINDR=plain('windr',(1,.16,.06),.5,haze=False,emit=1.7);HOLE=plain('hole',(.10,.055,.03),1);WIND=plain('wind',(.10,.62,1),.5,haze=False,emit=1.9);PULSE=plain('pulse',(1,.45,.1),.5,haze=False,emit=9);BOK=plain('bok',(1,.62,.28),.5,haze=False,emit=14)
# clay look for the Blender window: grey solid, thin mesh lines, active part in orange, floor grid
q=N('clay');oi=q.n('ObjectInfo').outputs['Object Index'];wr=q.n('Wireframe',use_pixel_size=True);wr.inputs[0].default_value=.9
act=q.math('COMPARE',oi,1,.1);grd=q.math('COMPARE',oi,2,.1);u,v=uv(q);tw=q.math('COMPARE',oi,3,.1);twa=q.math('COMPARE',oi,4,.1);isT=q.math('MAXIMUM',tw,twa)
tl=q.math('MAXIMUM',q.math('LESS_THAN',frac(q,v,.8),.13),q.math('LESS_THAN',frac(q,u,.75),.10))
g=q.n('SeparateXYZ');q.l(q.n('NewGeometry').outputs['Position'],g.inputs[0]);gx,gy=g.outputs[0],g.outputs[1]
ln=lambda a,p,w:q.math('LESS_THAN',q.math('ABSOLUTE',q.math('SUBTRACT',frac(q,q.math('ADD',a,p/2),p),.5)),w)
gr=q.math('MAXIMUM',ln(gx,2,.012),ln(gy,2,.012))
line=q.math('ADD',q.math('MULTIPLY',isT,tl),q.math('MULTIPLY',q.math('SUBTRACT',1,q.math('MAXIMUM',isT,grd)),wr.outputs[0]))
a2=q.math('MAXIMUM',act,twa);base=q.mixc(a2,(.42,.42,.43),(.60,.50,.42));c=q.mixc(line,base,(.10,.10,.11));c=q.mixc(q.math('MULTIPLY',line,a2),c,(1,.33,.02))
d=q.n('BsdfDiffuse');q.l(c,d.inputs[0]);e=q.n('Emission');q.l(q.mixc(q.math('MULTIPLY',line,a2),(0,0,0),(1,.33,.02)),e.inputs[0]);ad=q.n('AddShader');q.l(d.outputs[0],ad.inputs[0]);q.l(e.outputs[0],ad.inputs[1])
ge=q.n('Emission');gc=q.mixc(gr,(.047,.047,.05),(.10,.10,.105));gc=q.mixc(q.math('LESS_THAN',q.math('ABSOLUTE',gy),.035),gc,(.55,.06,.08));gc=q.mixc(q.math('LESS_THAN',q.math('ABSOLUTE',gx),.035),gc,(.16,.42,.04));q.l(gc,ge.inputs[0])
f=q.math('SUBTRACT',1,q.math('EXPONENT',q.math('MULTIPLY',q.n('CameraData').outputs['View Distance'],-.012)));fe=q.n('Emission');fe.inputs[0].default_value=(.047,.047,.05,1);x=q.n('MixShader');q.l(f,x.inputs[0]);q.l(ge.outputs[0],x.inputs[1]);q.l(fe.outputs[0],x.inputs[2])
y=q.n('MixShader');q.l(grd,y.inputs[0]);q.l(ad.outputs[0],y.inputs[1]);q.l(x.outputs[0],y.inputs[2]);CL=q.out(y.outputs[0],False)
if CLAY:s.view_layers[0].material_override=CL;s.view_settings.view_transform='Standard';s.view_settings.look='None'
# ---------- world
w=s.world;w.use_nodes=True;t=w.node_tree;t.nodes.clear();o=t.nodes.new('ShaderNodeOutputWorld');bg=t.nodes.new('ShaderNodeBackground');t.links.new(bg.outputs[0],o.inputs[0])
RAMP=None
if CLAY:
    lp=t.nodes.new('ShaderNodeLightPath');m=t.nodes.new('ShaderNodeMix');m.data_type='RGBA';t.links.new(lp.outputs[0],m.inputs[0]);m.inputs[6].default_value=(.5,.5,.52,1);m.inputs[7].default_value=(.047,.047,.05,1);t.links.new(m.outputs[2],bg.inputs[0])
else:
    tc=t.nodes.new('ShaderNodeTexCoord');sp=t.nodes.new('ShaderNodeSeparateXYZ');r=t.nodes.new('ShaderNodeValToRGB');t.links.new(tc.outputs['Generated'],sp.inputs[0]);t.links.new(sp.outputs[2],r.inputs[0]);t.links.new(r.outputs[0],bg.inputs[0]);RAMP=r.color_ramp;SKY=t.nodes.new('ShaderNodeTexSky');SKY.sky_type='MULTIPLE_SCATTERING';SKY.sun_disc=False;SKY.aerosol_density=1.6;MX=t.nodes.new('ShaderNodeMix');MX.data_type='RGBA';SM=t.nodes.new('ShaderNodeVectorMath');SM.operation='SCALE';t.links.new(SKY.outputs[0],SM.inputs[0]);t.links.new(SM.outputs[0],MX.inputs[6]);t.links.new(r.outputs[0],MX.inputs[7]);t.links.new(MX.outputs[2],bg.inputs[0]);RAMP.elements.new(.18);RAMP.elements.new(.5)
sun=bpy.data.lights.new('s','SUN');sun.angle=.02;SUN=bpy.data.objects.new('s',sun);bpy.context.collection.objects.link(SUN)
MOOD=dict(day=([(1,.86,.66),(.62,.74,.86),(.22,.42,.72),(.08,.22,.5)],1,3.6,(1,.87,.68),(50,0,-50),0,(.80,.72,.60)),
 gold=([(1,.55,.25),(.90,.52,.38),(.34,.40,.60),(.08,.16,.40)],1,4.6,(1,.66,.38),(68,0,-62),.0,(.62,.42,.36)),
 night=([(.05,.05,.09),(.05,.06,.13),(.012,.02,.055),(.004,.007,.025)],1,.5,(.5,.65,1),(48,0,40),3.2,(.06,.055,.09)),
 dusk=([(1,.40,.17),(.52,.22,.30),(.09,.11,.28),(.02,.035,.12)],1,1.6,(1,.55,.34),(78,0,-60),1.5,(.34,.17,.20)))
#          sky elevation, sky strength, sun power, sun colour, sun azimuth, window light, haze colour, night
SK=dict(day=(38,.10,3.5,(1,.90,.76),-50,0,(.62,.72,.82),0),gold=(13,.17,4.4,(1,.66,.36),-62,.15,(.84,.70,.60),.62),dusk=(3,.5,1.5,(1,.48,.26),-66,1.3,(.42,.22,.22),1),night=(3,.5,1.1,(.5,.65,1),40,2.4,(.05,.05,.09),1))
def mood(a,b=None,x=0):
    A=SK[a];B=SK[b or a];mx=lambda p,q:p+(q-p)*x;el=mx(A[0],B[0]);az=mx(A[4],B[4])
    SUN.rotation_euler=(math.radians(90-max(el,7)),0,math.radians(az))
    if CLAY:sun.energy=1.6;SUN.rotation_euler=(.8,0,-.7);return
    SKY.sun_elevation=math.radians(el);SKY.sun_rotation=math.radians(180-az);MX.inputs[0].default_value=mx(A[7],B[7]);SM.inputs[3].default_value=mx(A[1],B[1])
    RA=MOOD[a][0];RB_=MOOD[b or a][0]
    for e,p,c,d in zip(RAMP.elements,(0,.12,.42,1),RA,RB_):e.position=p;e.color=(*mix(c,d,x),1)
    sun.energy=mx(A[2],B[2]);sun.color=mix(A[3],B[3],x)
    for n in NIGHT:n.node.outputs[0].default_value=mx(A[5],B[5])
    for e in HAZE:e.inputs[0].default_value=(*mix(HZN.get(a,A[6]),HZN.get(b or a,B[6]),x),1)
# ---------- tower shape
def capsule(ang,Rt,wd,n=12):
    r=wd/2;p=[(0,-r),(Rt-r,-r)]+[(Rt-r+r*math.cos(a),r*math.sin(a)) for a in np.linspace(-math.pi/2,math.pi/2,n)[1:-1]]+[(Rt-r,r),(0,r)]
    c,z=math.cos(ang),math.sin(ang);return np.array([(x*c-y*z,x*z+y*c) for x,y in p])
circ=lambda r,n=24:np.array([(r*math.cos(a),r*math.sin(a)) for a in np.linspace(0,math.tau,n,endpoint=False)])
ANG=[math.radians(a) for a in(-90,30,150)];MOD=[];WL=[5.6-.47*j for j in range(9)]
hk=lambda k:9+50.5*(k/26)**.92
for wg in range(3):
    for j in range(9):
        wd=1.55-.05*j;h=hk(j*3+wg);MOD.append((capsule(ANG[wg],WL[j],wd),h));MOD.append((capsule(ANG[wg],WL[j]-.75,wd+.62),h-2.4 if j else h-3))
MOD+=[(circ(1.35,6),62),(circ(1.12),65.5),(circ(.86),69),(circ(.62),72.5)]
SPIRE=[(circ(.40,16),76),(circ(.24,12),79.5),(circ(.10,8),82.8)]
def solid(name,mods,z0,z1,m,idx=0,dz=0):
    V=[];F=[];U=[];k=0
    for P,h in mods:
        a,b=z0,min(z1,h)
        if b-a<.01:continue
        n=len(P);Q=np.roll(P,-1,0);L=np.r_[0,np.cumsum(np.linalg.norm(Q-P,axis=1))]
        for i in range(n):
            p,r=P[i],Q[i];V+=[(*p,a+dz),(*r,a+dz),(*r,b+dz),(*p,b+dz)];U+=[(L[i],a),(L[i+1],a),(L[i+1],b),(L[i],b)];F.append(range(k,k+4));k+=4
        V+=[(*p,b+dz+(len(F)%97)*.0006) for p in P];U+=[(.4,.4)]*n;F.append(range(k,k+n));k+=n
    ob=bpy.data.objects.get(name)
    if not ob:ob=bpy.data.objects.new(name,bpy.data.meshes.new(name));bpy.context.collection.objects.link(ob);ob.data.materials.append(m)
    me=ob.data;me.clear_geometry()
    if V:
        me.from_pydata(V,[],[list(f) for f in F]);ul=me.uv_layers.new(name='UVMap');li=np.zeros(len(me.loops),'i');me.loops.foreach_get('vertex_index',li);ul.data.foreach_set('uv',np.asarray(U,'f')[li].ravel())
    ob.pass_index=idx;ob.hide_render=not V;return ob
def flat(name,V,F,m,U=None):
    ob=mesh(name,V,F,m);me=ob.data
    if len(V):me.polygons.foreach_set('use_smooth',np.zeros(len(me.polygons),bool))
    ob.hide_render=not len(V);return ob
EPS=iter(range(10**9))
def quads(P,a,b):
    b+=(next(EPS)%67)*.0004  # prism with cap for a convex outline
    n=len(P);c=P.mean(0);V=np.vstack([np.c_[P,np.full(n,a)],np.c_[P,np.full(n,b)],[[*c,b]],[[*c,a]]]);i=np.arange(n);j=(i+1)%n
    return V,np.vstack([np.c_[i,j,n+j,n+i],np.c_[n+i,n+j,0*i+2*n,0*i+2*n],np.c_[j,i,0*i+2*n+1,0*i+2*n+1]])
def inset(P,d):
    a=np.roll(P,1,0);b=np.roll(P,-1,0);t=b-a;t/=np.linalg.norm(t,axis=1,keepdims=True)+1e-9;return P-np.c_[t[:,1],-t[:,0]]*d
def along(P,step):
    Q=np.roll(P,-1,0);o=[]
    for p,q_ in zip(P,Q):
        L=np.linalg.norm(q_-p);n=max(1,round(L/step))
        for k in range(n):o.append((*(p+(q_-p)*(k+.5)/n),math.atan2(*(q_-p)[::-1])))
    return np.array(o)
def inside(P,x,y):
    Q=np.roll(P,-1,0);return bool((((Q[:,0]-P[:,0])*(y-P[:,1])-(Q[:,1]-P[:,1])*(x-P[:,0]))>-1e-6).all())
def outer(C,h,P):return np.array([c for c in C if not any(Q is not P and h2>=h-1e-6 and inside(inset(Q,.02),c[0],c[1]) for Q,h2 in MOD)]).reshape(-1,3)
FL=[]  # one entry per floor: slabs, columns, walls
COLS=[(outer(along(inset(P,.12),.62),h,P),h) for P,h in MOD];INN=[(inset(P,.38),h) for P,h in MOD]
bx=np.array([(-.5,-.5,0),(.5,-.5,0),(.5,.5,0),(-.5,.5,0),(-.5,-.5,1),(.5,-.5,1),(.5,.5,1),(-.5,.5,1)],float);bf=np.array([(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7),(3,2,1,0)])
def prism(rows,w,d):  # x,y,rot,z0,z1
    r_=np.asarray(rows,float);c,z=np.cos(r_[:,2]),np.sin(r_[:,2]);x=bx[:,0]*w;y=bx[:,1]*d
    V=np.stack([r_[:,:1]+x*c[:,None]-y*z[:,None],r_[:,1:2]+x*z[:,None]+y*c[:,None],r_[:,3:4]+bx[:,2]*(r_[:,4:5]-r_[:,3:4])],-1).reshape(-1,3);return V,(bf[None]+8*np.arange(len(r_))[:,None,None]).reshape(-1,4)
def cat(L):
    V=[];F=[];k=0
    for v,f in L:V.append(v);F.append(f+k);k+=len(v)
    return (np.vstack(V),np.vstack(F)) if V else (np.zeros((0,3)),np.zeros((0,4),int))
NF=181;SL=[];CO=[];BA=[]
if 1:
    for i in range(NF):
        z=i*.4;SL.append(cat([quads(P,z+.0,z+.11) for P,h in MOD if h>z]));c=[np.c_[C,np.full(len(C),z+.1),np.full(len(C),z+.4)] for C,h in COLS if h>z+.3];CO.append(prism(np.vstack(c),.11,.11));BA.append(cat([quads(inset(P,-.018),z,z+.075) for P,h in MOD if h>z+.05]))
    BA=[cat([*(BA[i:i+1])]) for i in range(NF)]
    FINS=[(np.c_[along(inset(P,-.03),.3)],h) for P,h in MOD]
KEY={}
def raw(z0,z1,m=None):
    a,b=int(math.ceil(z0/.4-1e-6)),min(NF,int(z1/.4)+1)
    if KEY.get('raw')!=(a,b):
        flat('T_slab',*cat(SL[a:b]),FRAME);flat('T_col',*cat(CO[a:max(a,b-1)]),FRAME);KEY['raw']=(a,b)
    solid('T_inn',INN,z0,max(z0,(b-1)*.4-.05),DARK)
    for n in('T_slab','T_col'):bpy.data.objects[n].hide_render=b<=a
def skin(z1):
    b=min(NF,int(z1/.4+.999))
    if KEY.get('skin')!=round(z1,2):
        solid('T_glass',MOD,0,z1,GLASS,3);flat('T_band',*cat(BA[:b]),BAND);flat('T_fin',*prism(np.vstack([np.c_[C,0*C[:,:1],0*C[:,:1]+min(z1,h+.12)] for C,h in FINS]),.035,.07),BAND);KEY['skin']=round(z1,2)
    for n in('T_glass','T_band','T_fin'):bpy.data.objects[n].hide_render=z1<.1
def tower(glass=99,top=99,active=False):
    if not CLAY:
        g=min(glass,top);skin(min(g,72.5))
        if top>g:raw(g,min(top,72))
        return
    g=min(glass,top);solid('T_glass',MOD,0,g,GLASS,3);solid('T_raw',MOD,g,top,RAW,4 if active else 3)
def spire(up=1.):
    # telescopes out of the tower top; up 0..1
    solid('Spire',SPIRE,72.4,99,STEEL,1 if up<1 else 0,dz=-(1-up)*10.4)
def boxes(name,B,m,idx=0):  # many boxes in one mesh: x,y,z0,w,d,h,rot
    B=np.asarray(B,float);n=len(B)
    if not n:
        ob=bpy.data.objects.get(name)
        if ob:ob.hide_render=True
        return
    cs=np.array([(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]);c,z=np.cos(B[:,6]),np.sin(B[:,6]);V=[];U=[]
    P=[(B[:,0]+a*B[:,3]*c-b*B[:,4]*z,B[:,1]+a*B[:,3]*z+b*B[:,4]*c) for a,b in cs];lo=B[:,2];hi=lo+B[:,5]
    for i in range(4):
        j=(i+1)%4;L=B[:,3] if i%2==0 else B[:,4]
        for (x,y),h,uu,vv in((P[i],lo,0*L,0*L),(P[j],lo,L,0*L),(P[j],hi,L,B[:,5]),(P[i],hi,0*L,B[:,5])):V.append(np.stack([x,y,h],1));U.append(np.stack([uu+np.arange(n)*3.4,vv],1))
    for x,y in P:V.append(np.stack([x,y,hi],1));U.append(np.full((n,2),.35))
    for x,y in P[::-1]:V.append(np.stack([x,y,lo],1));U.append(np.full((n,2),.35))
    V=np.stack(V,1).reshape(-1,3);U=np.stack(U,1).reshape(-1,2);ob=mesh(name,V,np.arange(len(V)).reshape(-1,4),m);me=ob.data
    me.polygons.foreach_set('use_smooth',np.zeros(len(me.polygons),bool));ul=me.uv_layers.new(name='UVMap') if not me.uv_layers else me.uv_layers[0];ul.data.foreach_set('uv',U.astype('f').ravel());ob.pass_index=idx;ob.hide_render=False;return ob
# ---------- surroundings
LK=(4,-31,24,20.5)  # lake centre and half sizes
def lake_in(x,y,m=0):return ((x-LK[0])/(LK[2]+m))**2+((y-LK[1])/(LK[3]+m))**2<1
TR=[];PM=[];ROADS=[(-25,.9),(33,.9)]
while len(TR)<1100:   # gardens round the tower and the lake shore
    a=R.uniform(0,math.tau);d_=9.4+R.exponential(5.5);x,y=d_*math.cos(a),d_*math.sin(a)
    if lake_in(x,y,.5) or d_>34 or any(abs(x-q_[0])<1.0 for q_ in ROADS):continue
    (PM if R.random()<.28 else TR).append((x,y,R.uniform(.12,.30)))
for a in np.linspace(0,math.tau,130):
    PM.append((LK[0]+(LK[2]+.9)*math.cos(a),LK[1]+(LK[3]+.9)*math.sin(a),.26))
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1);o_=bpy.context.object;iv=np.array([v.co for v in o_.data.vertices]);it=np.array([list(p.vertices)+[p.vertices[2]] for p in o_.data.polygons]);bpy.data.objects.remove(o_);iv*=1+R.normal(0,.10,(len(iv),1))
trees=mesh('trees',np.concatenate([iv*(q_[2],q_[2],q_[2]*.9)+(q_[0],q_[1],q_[2]*.8) for q_ in TR]),np.concatenate([it+len(iv)*i for i in range(len(TR))]),LEAF)
pv_=[];pf_=[];kk=0     # palms: a trunk and drooping leaves
for x,y,q_ in PM:
    h=q_*3.6;rt=R.uniform(0,6)
    for a in np.linspace(0,math.tau,9,endpoint=False)+rt:
        c_,s_=math.cos(a),math.sin(a);pts=[(0,0),(.24,.09),(.46,.02),(.62,-.16)]
        for (u0,z0),(u1,z1) in zip(pts,pts[1:]):
            w0,w1=.055*(1-u0),.055*(1-u1);pv_+=[(x+c_*u0-s_*w0,y+s_*u0+c_*w0,h+z0),(x+c_*u0+s_*w0,y+s_*u0-c_*w0,h+z0),(x+c_*u1+s_*w1,y+s_*u1-c_*w1,h+z1),(x+c_*u1-s_*w1,y+s_*u1+c_*w1,h+z1)];pf_.append((kk,kk+1,kk+2,kk+3));kk+=4
palms=mesh('palms',pv_,pf_,LEAF);trunks=boxes('trunks',[(x,y,0,.05,.05,q_*3.6,0) for x,y,q_ in PM],plain('bark',(.22,.14,.08),.9))
# dunes: calm near the tower, higher far away
gx_=np.sign(np.linspace(-1,1,320))*np.abs(np.linspace(-1,1,320))**2.2*620;DX,DY=np.meshgrid(gx_,gx_);DD=np.hypot(DX,DY);am=np.clip((DD-42)/90,0,1);am=am*am*(3-2*am)
rdg=lambda v:1-np.abs(np.sin(v));DZ=am*(3.2*rdg(DX*.031+1.7*np.sin(DY*.017))+1.6*rdg(DY*.047+DX*.028+np.sin(DX*.03)*1.3)+.35*np.sin(DX*.21+DY*.13))
DZ[np.hypot((DX-LK[0])/(LK[2]+4),(DY-LK[1])/(LK[3]+4))<1]=0
dunes=mesh('dunes',np.stack([DX,DY,DZ-.004],-1).reshape(-1,3),[(i*320+j,i*320+j+1,(i+1)*320+j+1,(i+1)*320+j) for i in range(319) for j in range(319)],LAND)
def sheet(name,size,loc,m,idx=0):
    bpy.ops.mesh.primitive_plane_add(size=size,location=loc);ob=fin(bpy.context.object,m,False,name);ob.pass_index=idx;return ob
land=sheet('land',9000,(0,0,-.03),LAND,2);bpy.ops.mesh.primitive_circle_add(vertices=64,radius=1,fill_type='NGON',location=(LK[0],LK[1],.022));lake=fin(bpy.context.object,WATER,False,'lake');lake.scale=(LK[2],LK[3],1)
pod=[cyl(6.3,.35,(0,0,.17),CONC,0,72,name='pod1'),cyl(5.7,.5,(0,0,.4),CONC,0,72,name='pod2')]
roads=boxes('roads',[(x_,0,.012,w_*1.5,600,.01,0) for x_,w_ in ROADS],plain('road',(.05,.05,.055),.7))
plaza=cyl(9.2,.03,(0,0,.03),PAVE,0,96,name='plaza')
CARS=[(ROADS[R.integers(0,2)][0],R.uniform(-60,60),R.choice([-1,1])) for _ in range(46)]
lamps=boxes('lamps',[(x_+s_*.85,y_,.34,.06,.06,.06,0) for x_,w_ in ROADS for s_ in(-1,1) for y_ in np.arange(-70,90,3.0)]+[(8.9*math.cos(a),8.9*math.sin(a),.22,.07,.07,.07,0) for a in np.linspace(0,math.tau,48,endpoint=False)]+[(LK[0]+(LK[2]+.35)*math.cos(a),LK[1]+(LK[3]+.35)*math.sin(a),.12,.06,.06,.06,0) for a in np.linspace(0,math.tau,190,endpoint=False)],LAMP)
def traffic(t):boxes('cars',[(c_+d*.32,(p+d*t*1.6+60)%120-60,.03,.18,.42,.13,0) for c_,p,d in CARS],CAR);return bpy.data.objects['cars']
OUT=[palms,trunks,dunes,land,lake,roads,plaza,trees,lamps,traffic(0)]+pod
# ---------- foundation set (earth cut open in front)
def inY(x,y,g=0):
    for a in ANG:
        u=x*math.cos(a)+y*math.sin(a);v=-x*math.sin(a)+y*math.cos(a)
        if -1<u<5.0+g and abs(v)<1.25+g:return True
    return math.hypot(x,y)<2+g
sp=.445;PL=[(x*sp+(y%2)*sp/2,y*sp*.87) for x in range(-14,15) for y in range(-14,15) if inY(x*sp+(y%2)*sp/2,y*sp*.87,-.1)]
random.shuffle(PL);PL=sorted(PL[:192],key=lambda p:p[1]+random.uniform(0,3)) # nearest first
print('PILES',len(PL))
earth=[box((900,440,7.2),(0,226.7,-3.6),SAND,0,name='e1'),box((900,60,.5),(0,-3,-7.3),SAND,0,name='e2'),box((900,440,.28),(0,226.65,-1.6),plain('s2',(.30,.18,.10),.95),0,name='e3'),box((900,440,.4),(0,226.62,-4.4),plain('s3',(.74,.60,.42),.95),0,name='e4')]
def poly(name,P,z0,z1,m,idx=0):
    n=len(P);ob=solid(name,[(np.asarray(P),99)],z0,z1,m,idx);return ob
def yout(g=1.):
    pts=[]
    for a in ANG:
        c=capsule(a,5.3*g,2.7*min(1,g*1.4),10)[1:-1];pts+=list(c)
    return np.array(pts)
RB=[]
for i in np.arange(-6,6,.24):
    for ax in(0,1):
        run_=[v for v in np.arange(-6,6,.12) if inY(*((v,i) if ax==0 else (i,v)),.05)]
        if not run_:continue
        g=[[run_[0]]]
        for v in run_[1:]:
            if v-g[-1][-1]>.13:g.append([v])
            else:g[-1].append(v)
        for k in g:
            L=k[-1]-k[0]+.1;c=(k[0]+k[-1])/2;RB+= [((c,i,z,L,.035,.035,0) if ax==0 else (i,c,z,.035,L,.035,0)) for z in(.06,.30)]
# crane
def crane(name,x,y,h,m):
    b=[];n=int(h/.5)
    for i in range(n):
        z=i*.5
        for a,c in((-1,-1),(1,-1),(1,1),(-1,1)):b.append((x+a*.16,y+c*.16,z,.05,.05,.5,0))
        b+=[(x,y-.16,z,.32,.04,.04,0),(x,y+.16,z,.32,.04,.04,0),(x-.16,y,z,.04,.32,.04,0),(x+.16,y,z,.04,.32,.04,0)]
    b+=[(x+2,y,h,7,.12,.22,0),(x-1.4,y,h-.5,.7,.4,.6,0),(x,y,h,.3,.3,.9,0)];return b
CR=boxes('crane',crane('c',0,0,8,ORANGE),ORANGE)
# ice set
bowl=[]
def lathe(name,prof,m,n=48,a0=0,a1=math.tau):
    A=np.linspace(a0,a1,n+1);V=[(r*math.cos(a),r*math.sin(a),z) for a in A for r,z in prof];k=len(prof);F=[(i*k+j,(i+1)*k+j,(i+1)*k+j+1,i*k+j+1) for i in range(n) for j in range(k-1)];return mesh(name,V,F,m)
vat=lathe('vat',[(1.9,0),(2.5,.25),(2.95,1.9),(3.1,1.95),(3.1,1.75),(2.65,0),(2.3,-.3),(0,-.3)],ORANGE)
shaft=[cyl(.22,5,(0,0,2.6),STEEL,.02,32,name='sh')]+[box((2.2,.12,.5),(1.15*math.cos(a),1.15*math.sin(a),1.15),STEEL,.03,2,(.5,0,a),name=f'bl{i}') for i,a in enumerate((0,2.09,4.19))]
pv=bpy.data.objects.new('pv',None);bpy.context.collection.objects.link(pv)
for o_ in shaft:o_.parent=pv
IN=90;IP=np.stack([R.uniform(-2,2,IN),R.uniform(-2,1.6,IN)],1);IT=R.uniform(-1.3,3.0,IN);IR=R.uniform(-4,4,(IN,3));IS=R.uniform(.24,.42,IN);ICES=[];nr_=np.hypot(IP[:,0],IP[:,1])+1e-6;IP*=(np.maximum(nr_,.85)/nr_)[:,None]
bpy.ops.mesh.primitive_cube_add(size=1);ic=bpy.context.object;bv=ic.modifiers.new('b','BEVEL');bv.width=.1;bv.segments=3;bpy.ops.object.modifier_apply(modifier='b');fin(ic,ICE);im=ic.data;bpy.data.objects.remove(ic)
for i in range(IN):ob=bpy.data.objects.new(f'i{i}',im);bpy.context.collection.objects.link(ob);ob.pass_index=1;ICES.append(ob)
rim=area((0,4.5,4.5),(0,0,1),(6,2),700,(.45,.7,1));key=area((-4,-5,6),(0,0,1),(3,3),420,(1,.8,.6))
wetN=70;gx_,gy_=np.meshgrid(np.linspace(-1,1,wetN),np.linspace(-1,1,wetN));d_=np.maximum(abs(gx_),abs(gy_));r_=np.hypot(gx_,gy_)+1e-6;wx=gx_*d_/r_*2.85;wy=gy_*d_/r_*2.85
WF=[(i*wetN+j,i*wetN+j+1,(i+1)*wetN+j+1,(i+1)*wetN+j) for i in range(wetN-1) for j in range(wetN-1)]
def wet(tm):
    r=np.hypot(wx,wy);a=np.arctan2(wy,wx)
    z=1.0+.10*np.sin(3*a-tm*5+r*2.2)*np.clip(r/1.2,0,1)+.05*np.sin(7*a+r*5-tm*7)*np.clip(r-.4,0,1)-.22*np.exp(-r*r*2)
    mesh('wet',np.stack([wx,wy,z],-1).reshape(-1,3),WF,WET)
bok=[cyl(.09,.09,(x_,7+abs(x_)*.4+R.uniform(0,3),z_),BOK,0,12,name='bk') for x_,z_ in zip(R.uniform(-11,11,60),R.uniform(-1,6.5,60))];site=box((900,900,.2),(0,0,-.5),plain('site',(.10,.09,.09),.35,bump=(2,.3)),0,name='site')
ICESET=([] if CLAY else bok)+[site,vat,pv]+shaft+ICES+[rim,key]
# glass panels around one wing tip and its flank, floors 25..32 m
def panels(z0,z1,wg=0,j=3):
    out=[];P=capsule(ANG[wg],WL[j]+.05,1.6-.05*j,26)
    for i in range(len(P)-1):
        p,q_=P[i],P[i+1];L=np.linalg.norm(q_-p);n=max(1,int(round(L/.2)));tdir=(q_-p)/L;nr=np.array([tdir[1],-tdir[0]])
        for k in range(n):
            c=p+tdir*L*(k+.5)/n
            for z in np.arange(z0,z1,.4):out.append((*c,z,L/n*.93,*nr))
    return np.array(out)
PA=panels(23,34);PR=R.uniform(0,1,len(PA));PAN=plain('pan',(.22,.36,.50),.05,.9)
if CLAY:
    for o_ in bok:o_.hide_render=True
def crew(name,pts,k=1.):
    boxes(name,[r_ for x_,y_,z_,a_ in pts for r_ in((x_,y_,z_,.05*k,.035*k,.08*k,a_),(x_,y_,z_+.08*k,.065*k,.045*k,.07*k,a_))],VEST,0);b_=boxes(name+'h',[(x_,y_,z_+.15*k,.045*k,.045*k,.04*k,a_) for x_,y_,z_,a_ in pts],HELM,0);return [bpy.data.objects[name],b_]
rq=[(R.uniform(-9,9),R.uniform(6.9,9.5),.0,R.uniform(0,3)) for _ in range(26)];CREW=crew('crew',rq,2.4)
rg=[]
for x_ in(-8.2,-1.5,3.4,8.8):rg+=[(x_,8.6,0,1.1,1.5,.25,0),(x_,8.8,.25,.8,.9,.6,0),(x_,7.7,.2,.16,.16,4.2,0),(x_,7.5,3.9,.3,.5,.2,0),(x_,8.2,.6,.08,1.0,.08,0)]
RIG=boxes('rig',rg,ORANGE)
def show(objs,on):
    for o_ in objs:o_.hide_render=not on
def ropes(name,curves,rad,m,idx=1):
    V=[];F=[];k=0
    for C in curves:
        C=np.asarray(C);n=len(C);up=np.array([0,0,1.])
        for i in range(n):
            d=C[min(i+1,n-1)]-C[max(i-1,0)];d=d/(np.linalg.norm(d)+1e-9);a=np.cross(d,up if abs(d[2])<.95 else (1,0,0));a/=np.linalg.norm(a);b=np.cross(d,a);r=rad*math.sin(math.pi*min(1,max(.04,(i+.5)/n)))**.5
            V+=[C[i]+a*r*math.cos(t)+b*r*math.sin(t) for t in np.linspace(0,math.tau,6,endpoint=False)]
        F+=[(k+i*6+j,k+i*6+(j+1)%6,k+(i+1)*6+(j+1)%6,k+(i+1)*6+j) for i in range(n-1) for j in range(6)];k+=n*6
    ob=mesh(name,V,F,m);ob.pass_index=idx;ob.hide_render=not V;return ob
WS=[(R.uniform(-8,8),R.uniform(6,56),R.uniform(0,1),R.uniform(.7,1.3)) for _ in range(34)]
def wind(tm):
    C=[]
    for y0,z0,ph,sp_ in WS:
        hd=-20+((tm*22*sp_+ph*44)%44);xs=np.linspace(hd-7,hd,22);y=y0+0*xs;w0=max(1.2,WL[min(8,max(0,int((z0-9)/5.6)))]*.8)
        y=np.sign(y0 or 1)*np.hypot(y0,(w0+.5)*np.exp(-(xs/6)**2));wk=np.clip(xs/8,0,1);y=y+wk*.8*np.sin(xs*1.1+ph*20+z0);z=z0+wk*.35*np.cos(xs*1.7+ph*9)
        C.append(np.stack([xs,y,z],1))
    ropes('wind',C,.05,WIND)
def piles_at(tm):
    n=len(PL);C=[]
    for i,(px,py) in enumerate(PL):
        u=ease((tm-i/n*.8)/.2);C.append((np.array([[px+.085*math.cos(a),py+.085*math.sin(a)] for a in np.linspace(0,math.tau,10,endpoint=False)]),u))
    M=[];V=[]
    for P,u in C:
        if u>0:V.append((P,u))
    # each pile sinks from above the ground to 5 units below
    ob=None;Vx=[];Fx=[];kk=0
    for P,u in V:
        zb=-5*u+3.2*(1-u);zt=zb+5
        m_=len(P);Vx+=[(*p,zb) for p in P]+[(*p,zt) for p in P];Fx+=[(kk+i,kk+(i+1)%m_,kk+m_+(i+1)%m_,kk+m_+i) for i in range(m_)];kk+=2*m_
        Vx+=[(P[:,0].mean(),P[:,1].mean(),zt)]*1;Fx+=[(kk-m_+i,kk-m_+(i+1)%m_,kk,kk) for i in range(m_)];kk+=1
    me=mesh('piles',Vx,Fx,CONC);me.pass_index=1;me.hide_render=False
    return me
CP=np.array([(r_*math.cos(a)+u,r_*math.sin(a)+v,0,q) for a in ANG for r_,u,v,q in R.uniform((1.4,-.45,-.45,0),(2.9,.45,.45,3),(9,4))])
CJ=[(ANG[0],2.4,.3),(ANG[1],2.4,2.2),(ANG[2],2.4,4.4)]
def topcranes(z,t):  # tower cranes, orange screens and crew that climb with the building
    b=[]
    for a_,r_,ph in CJ:
        x_,y_=r_*math.cos(a_)*.55,r_*math.sin(a_)*.55;th=ph+.5*math.sin(t*.7+ph);c_,s_=math.cos(th),math.sin(th)
        for i in range(13):
            zz=z+i*.25;b+=[(x_+u*.11,y_+v*.11,zz,.035,.035,.25,0) for u in(-1,1) for v in(-1,1)]+[(x_+u*.11,y_,zz,.02,.22,.02,0) for u in(-1,1)]+[(x_,y_+v*.11,zz,.22,.02,.02,0) for v in(-1,1)]
        for o,q in((-.08,0),(.08,0),(0,.2)):b.append((x_+c_*1.7-s_*o,y_+s_*1.7+c_*o,z+3.1+q,4.6,.03,.03,th))
        for i in range(19):b.append((x_+c_*(-.5+i*.25),y_+s_*(-.5+i*.25),z+3.1,.02,.17,.02,th));b.append((x_+c_*(-.5+i*.25),y_+s_*(-.5+i*.25),z+3.1,.02,.02,.2,th))
        b+=[(x_+c_*.22,y_+s_*.22,z+2.85,.2,.18,.24,th),(x_-c_*.9,y_-s_*.9,z+2.95,.5,.35,.35,th),(x_,y_,z+3.1,.05,.05,.75,0),(x_+c_*3.2,y_+s_*3.2,z+1.1,.02,.02,2.0,0),(x_+c_*3.2,y_+s_*3.2,z+.8,.4,.4,.3,0)]
    boxes('cranes',b,ORANGE,1);w_=[]
    for P,h in MOD:
        if h>z:w_+=[(x_,y_,z-.35,L_,.05,.62,r_) for x_,y_,r_,L_ in ((*q_,.42) for q_ in along(inset(P,-.05),.45)) if not any(Q_ is not P and h2>z and inside(inset(Q_,-.03),x_,y_) for Q_,h2 in MOD)]
    boxes('deck',w_,ORANGE,1)
    if not CLAY:solid('core',[(circ(.95,6),99)],z-.2,z+.75,FRAME);crew('crew2',CP+(0,0,z+.13,0),1.3)
cam=camera();cam.data.clip_end=30000;DYN=['wind','pulse','pipe','pan','rebar','raft','piles','form','wet','cap','jack','T_glass','T_raw','Spire','T_slab','T_col','T_inn','T_band','T_fin','cranes','deck','crew2','crew2h','core','rigs']
# ---------- pieces for single shots
q=N('ghost');fr_=q.n('LayerWeight');fr_.inputs[0].default_value=.35;tr=q.n('BsdfTransparent');em_=q.n('Emission');em_.inputs[0].default_value=(.45,.75,1,1);em_.inputs[1].default_value=.9;mx_=q.n('MixShader');q.l(q.math('ADD',.07,q.math('MULTIPLY',fr_.outputs[1],.55)),mx_.inputs[0]);q.l(tr.outputs[0],mx_.inputs[1]);q.l(em_.outputs[0],mx_.inputs[2]);GHOST=q.out(mx_.outputs[0],False)
FY=6.7;HX=(-2.7,0,2.7)
holes=boxes('holes',[(x_,FY-.01,-5,.78,.03,5.0,0) for x_ in HX],HOLE)
hv=[];hf=[];nh=260
for i in range(nh+1):
    a=i/nh*math.tau*11;z=i/nh*5;hv+=[(.05*math.cos(a),.05*math.sin(a),z),(.34*math.cos(a),.34*math.sin(a),z),(.34*math.cos(a),.34*math.sin(a),z+.05),(.05*math.cos(a),.05*math.sin(a),z+.05)]
for i in range(nh):
    for u in range(4):hf.append((i*4+u,i*4+(u+1)%4,i*4+4+(u+1)%4,i*4+4+u))
auger=mesh('auger',hv,hf,STEEL);kelly=cyl(.09,9,(0,0,4.5),STEEL,0,16,name='kelly');kelly.parent=auger
cb=[(.27*math.cos(a),.27*math.sin(a),0,.035,.035,5,0) for a in np.linspace(0,math.tau,12,endpoint=False)]
for z in np.arange(0,5.01,.3):cb+=[(.27*math.cos(a),.27*math.sin(a),z,.03,.15,.03,a) for a in np.linspace(0,math.tau,12,endpoint=False)]
cage=boxes('cage',cb,REBAR);rigs_=[]
def rigat(x,y):return [(x,y+1.0,0,1.2,1.7,.3,0),(x+.15,y+1.2,.3,.8,1.0,.65,0),(x-.42,y+.5,.3,.10,.10,5.6,0),(x-.18,y+.5,.3,.10,.10,5.6,0)]+[(x-.3,y+.5,z,.3,.05,.05,0) for z in np.arange(.5,5.8,.45)]+[(x-.2,y+.25,5.7,.5,.7,.16,0)]
rig3=boxes('rig3',rigat(HX[0],FY)+rigat(HX[1],FY),ORANGE)
trk=boxes('trk',[(HX[2]+.1,FY+1.9,.12,.95,2.4,.2,0),(HX[2]+.1,FY+3.3,.15,.9,.7,.85,0)]+[(HX[2]+u,FY+v,0,.16,.42,.42,0) for u in(-.38,.58) for v in(1.1,1.9,3.2)],ORANGE);drum=cyl(.55,1.7,(HX[2]+.1,FY+1.8,1.0),STEEL,.2,24,(math.radians(78),0,0),name='drum');chute=box((.22,.9,.06),(HX[2],FY+.45,.62),STEEL,.01,1,(.55,0,0),name='chute')
crewA=crew('crewA',[(HX[0]-1.2,FY+.5,0,.4),(HX[0]+.9,FY+.35,0,2),(HX[1]+.8,FY+.4,0,1),(HX[1]-1.0,FY+.6,0,.2),(HX[2]-1.0,FY+.4,0,1.4),(HX[2]+1.2,FY+.5,0,2.2)],2.6)
S1=[holes,auger,kelly,cage,rig3,trk,drum,chute]+crewA
def pileset(u):  # all piles going down from the ground surface
    n=len(PL);A=np.linspace(0,math.tau,10,endpoint=False);V=[];F=[];kk=0;tips=[]
    for i,(px,py) in enumerate(PL):
        w_=ease((u-i/n*.72)/.28)
        if w_<=0:continue
        zb=-5*w_;V+=[(px+.09*math.cos(a),py+.09*math.sin(a),z) for z in(zb,0) for a in A]+[(px,py,0),(px,py,zb)]
        for i_ in range(10):
            j_=(i_+1)%10;F+=[(kk+i_,kk+j_,kk+10+j_,kk+10+i_),(kk+10+i_,kk+10+j_,kk+20,kk+20),(kk+j_,kk+i_,kk+21,kk+21)]
        kk+=22
        if w_<1:tips.append((px,py,zb-.12,.24,.24,.2,0))
    me=mesh('piles',V,F,CONC);me.pass_index=1;me.hide_render=not V;boxes('tips',tips,PULSE,1);return me
truck=[(3.4,-5.9,.12,1.0,2.6,.24,.5),(3.4+.62,-5.9-1.15,.2,.95,.7,.9,.5)]
SQ=np.array([(-3,-3),(3,-3),(3,3),(-3,3)],float)
def stream(tm,calm):
    C=[];rr=np.random.default_rng(3)
    for z0 in np.arange(9,60,5.2):
        w0=3.2 if not calm else max(1.0,WL[min(8,max(0,int((z0-9)/5.6)))]*.78)
        for y0 in(-1.5,-.5,.5,1.5):
            ph,ph2=rr.uniform(0,44),rr.uniform(0,6.28)
            for q_ in(0,22):
                hd=-22+((tm*17+ph+q_)%44);xs=np.linspace(hd-11,hd,34);sd=np.sign(y0);y=sd*np.hypot(y0,(w0+.5)*np.exp(-np.clip(np.abs(xs)-1,0,99)**2/26));wk=np.clip((xs-2.5)/7,0,1)
                if calm:y=y+wk*.55*np.sin(xs*1.3+ph2);z=z0+wk*.45*np.cos(xs*1.6+ph2)
                else:y=y*(1-.6*wk)+wk*3.1*np.sin(xs*.62-tm*5.2);z=z0+0*xs
                C.append(np.stack([xs,y,z],1))
    ropes('wind2' if calm else 'wind1',C,.085 if calm else .11,WIND if calm else WINDR)
# steel grid for one floor, used in the floor cycle
GR=[]
for i in np.arange(-6,6,.22):
    for ax in(0,1):
        rn=[v for v in np.arange(-6,6,.11) if any(h>43 and inside(inset(P,.06),*((v,i) if ax==0 else (i,v))) for P,h in MOD)]
        if rn:
            g=[[rn[0]]]
            for v in rn[1:]:
                if v-g[-1][-1]>.12:g.append([v])
                else:g[-1].append(v)
            for k_ in g:
                L_=k_[-1]-k_[0]+.05;c_=(k_[0]+k_[-1])/2;GR.append((c_,i,0,L_,.028,.028,0) if ax==0 else (i,c_,0,.028,L_,.028,0))
GR=np.array(GR);GR=GR[np.argsort(GR[:,0]+GR[:,1])]
P8=panels(25.6,29.2);o8=np.argsort(np.round(P8[:,2]/.4)*100+P8[:,0]);P8=P8[o8];fx_=(P8[:,1]<-3.5)&(np.abs(P8[:,0])<1.2);T8=np.where(fx_,0.,0.);T8[fx_]=np.linspace(0,1,fx_.sum());T8[~fx_]=np.interp(P8[~fx_,2],P8[fx_,2],T8[fx_])
PLT=area((6.5,-9.5,5),(1.9,-6,.5),(2,2),230,(1,.82,.6))
STATIC=set(o_.name for o_ in bpy.data.objects)
def lab(t,p,side=1):  # name, 3D position and side of each label, for your own titles
    LAB.append((t,tuple(float(v) for v in p),side))
def frame(f):
    t=f/FPS;k=min(len(DUR)-1,int(np.searchsorted(ST,t+1e-6,side='right')-1));x=min(1,(t-ST[k])/DUR[k]);full=k in FULL;tm=x*DUR[k];LAB.clear()
    s.render.resolution_x,s.render.resolution_y=(576,1024) if full else ((576,460) if CLAY else (576,512))
    for o_ in bpy.data.objects:
        if o_.name not in STATIC or o_.name in('wet','T_glass','T_raw'):o_.hide_render=True
    traffic(t);show(OUT,k not in(1,2,3,6));show(earth,k in(1,2,3));show(CREW+[RIG],k in(2,3));show(ICESET,k==6);show(S1,k==1);PLT.hide_render=True;CR.hide_render=k!=3
    if CLAY:lake.hide_render=dunes.hide_render=palms.hide_render=trunks.hide_render=True
    e=ease(x)
    if k in(0,12):              # whole tower
        tower();spire()
    if k==0:
        mood('dusk');a=-.5+.20*x;cl=Vector((34*math.sin(a),-34*math.cos(a),1.6+5*x));aim(cam,cl,(0,0,31.5+4*x),10.6+.5*x);fw=(Vector((0,0,31.5+4*x))-cl).normalized();rt=fw.cross(Vector((0,0,1))).normalized();up=rt.cross(fw);q_=np.random.default_rng(5)
        for i in range(16):     # ice falls past the camera
            D=q_.uniform(7,13);hx=q_.uniform(-.40,.40)*D*1.25;hx=hx if abs(hx)>.17*D else math.copysign(.22*D,hx);y0=q_.uniform(-.2,2.0);v=q_.uniform(.55,.8);yy=(y0-tm*v)*D*1.15;ob=ICES[i];ob.location=cl+fw*D+rt*hx+up*yy;ob.scale=(q_.uniform(.45,.8),)*3;ob.rotation_euler=q_.uniform(-3,3,3)*(.4+.35*tm);ob.hide_render=False
    elif k==1:                  # how one pile is made
        mood('day');u=ease(x/.36);v=ease((x-.32)/.34);w_=ease((x-.64)/.33)
        auger.location=(HX[0],FY,-5*u);auger.rotation_euler=(0,0,-tm*7);cage.location=(HX[1],FY,.35-5.3*v)
        boxes('mask',[(HX[0],FY-.03,-5,.82,.03,5*(1-u),0)],SAND);auger.hide_render=False
        if w_>.01:o_=solid('fill',[(circ(.36,20)+np.array([HX[2],FY]),99)],-5,-5+5*w_,WET,1)
        if 0<w_<1:ropes('pour',[[(HX[2],FY,z) for z in np.linspace(.5,-5+5*w_,8)]],.12,WET,1)
        for o_,on in((auger,x<.36),(cage,.32<x<.68)):o_.pass_index=int(on)
        lab('1  DRILL',(HX[0],FY-.3,-5.45),0)
        if x>.32:lab('2  STEEL CAGE',(HX[1],FY-.3,-5.45),0)
        if x>.64:lab('3  CONCRETE',(HX[2],FY-.3,-5.45),0)
        aim(cam,(-1.3+2.6*x,-8.2,1.0-.6*x),(-.35+.7*x,FY,-.75),29)
    elif k==2:
        mood('day');pileset(x*1.12);a=-.45+.4*x;aim(cam,(16*math.sin(a),-16*math.cos(a),5.6-3.2*x),(0,1.0,-1.3-.4*x),26+1.5*x)
        if x>.35:lab('192 PILES',(2.2,-1.0,.0),1)
    elif k==3:
        mood('day');me=pileset(9);me.pass_index=0;boxes('rebar',[r_ for r_ in RB if (r_[0]+r_[1])/12+.5<ease(x*3.6)*1.15] if x<.6 else [],REBAR,1);g=ease((x-.18)/.42)
        if g>.03:poly('raft',yout(max(.12,g)),-.02,.40*min(1,.5+g*.6),WET if g<1 else CONC,1)
        CR.location=(-5,7.6,0);CR.rotation_euler=(0,0,.2+.25*x);hx=3.2*math.sin(x*14)*g;hy=2.2*math.cos(x*11)*g
        if x<.62:ropes('pipe',[[(hx,hy,.45),(hx,hy,1.8),(hx-.6,hy+1.2,3.2),(-4.5,7.4,5.2)]],.13,ORANGE,0)
        m_=ease((x-.55)/.40);a=.5-.15*x;A=Vector((13*math.sin(a),-13*math.cos(a),7.0));Bv=Vector((2.6,-9.0,1.25));aim(cam,A.lerp(Bv,m_),Vector((0,.4,-.3)).lerp(Vector((.05,-5.0,.16)),m_),27+3*m_)
        if x>.6:crew('crewB',[(-.55,-4.55,.4,.3),(.2,-4.8,.4,1.2),(.75,-4.3,.4,2),(-.2,-4.0,.4,.2)],1.0)
        if x>.80:lab('PERSON',(.2,-4.8,.62),1);lab('3.7 M THICK',(-.35,-5.32,.2),-1)
    elif k==4:                  # Y plan from above, then the rise
        mood('day');m_=ease((x-.36)/.60);z=2.4+46*m_;tower(0,z,True);solid('core2',[(circ(1.42,6),99)],max(0,z-.2),z+.8,ORANGE,1)
        if m_>.05:topcranes(z,t)
        A=Vector((0,-6,27+2*x));a=.75-.5*m_;Bv=Vector((36*math.sin(a),-36*math.cos(a),50));aim(cam,A.lerp(Bv,m_),(0,-3.0*(1-m_),1+31*m_),23)
        if .05<x<.40:lab('CORE',(0,0,3),0);lab('WING',(0,-4.2,2.4),0);lab('WING',(3.7,2.1,2.4),0);lab('WING',(-3.7,2.1,2.4),0)
    elif k==5:                  # plain block against stepped tower
        mood('gold');half=x<.5;a=-.42+.16*x;d=58;aim(cam,(d*math.sin(a)+3,-d*math.cos(a),66-3*x),(3.5,0,33),22)
        if half:
            o_=solid('plainT',[(SQ,99)],0,62,RAW,3);o_.rotation_euler=(.05*math.sin(tm*5.2),0,0);stream(tm,False);lab('PLAIN TOWER',(0,0,63),0)
            if x>.12:lab('WIND PUSHES IN RHYTHM',(14,0,46),0)
        else:
            tower(0,72,False);stream(tm,True);lab('STEPPED TOWER',(0,0,72.5),0)
            if x>.62:lab('RHYTHM BROKEN',(14,0,46),0)
    elif k==6:
        mood('night');wet(tm);bpy.data.objects['wet'].hide_render=False;pv.rotation_euler=(0,0,tm*2.2)
        for i,ob in enumerate(ICES):
            u=tm-IT[i]*1.2;z=6-3.2*u-2.2*u*u;fl=1.03
            if z<fl:
                q_=u-(-3.2+math.sqrt(10.24+8.8*(6-fl)))/4.4;an=q_*1.9;z=fl+.05*math.sin(q_*6+i)-.13*q_;c_,s_=math.cos(an),math.sin(an);px,py=IP[i];ob.location=(px*c_-py*s_,px*s_+py*c_,z);sc=max(.05,1-.2*q_)
            else:ob.location=(*IP[i],z);sc=1
            ob.scale=(IS[i]*sc,)*3;ob.rotation_euler=IR[i]*min(u,1.6);ob.hide_render=bool(u<0)
        a=-.35+.5*x;aim(cam,(6.6*math.sin(a),-6.6*math.cos(a),4.7-.5*x),(0,0,1.25),27,2.8,(0,-1,1.1))
    elif k==7:                  # pump at the foot, then follow the concrete up
        mood('night');tower(0,60.6,False);topcranes(60.6,t);px,py=1.9,-3.4;show([trees,palms,trunks],False);PLT.hide_render=CLAY or x>.5
        boxes('ptruck',[(px+.1,py-3.6,.14,.62,1.7,.2,0),(px+.1,py-4.75,.16,.6,.5,.62,0),(px+.1,py-3.3,.34,.5,.9,.34,0)]+[(px+.1+u,py+v,.02,.1,.3,.3,0) for u in(-.3,.3) for v in(-3.0,-3.5,-4.7)],ORANGE,1);boxes('worklamps',[(px-1.6,py-3.0,1.4,.12,.12,.12,0),(px+1.9,py-3.2,1.4,.12,.12,.12,0)],BOK)
        L=[[(px,py-2.8,.6),(px,py-.2,.6),(px,py,1.2)]+[(px*(1-z/60*.72),py*(1-z/60*.72)-.45,z) for z in np.linspace(2,60.6,60)]];ropes('pipe',L,.13,STEEL,0);m_=ease((x-.14)/.80);h=1.2+59.4*m_;P=np.array(L[0]);H=np.interp(np.linspace(max(1.21,h-12),max(1.5,h),24),P[2:,2],np.arange(2,len(P)))
        ropes('pulse',[[P[int(i)]*(1-i%1)+P[min(len(P)-1,int(i)+1)]*(i%1) for i in H]],.24,PULSE)
        ez=ease((x-.10)/.85);aim(cam,Vector((px+4.6,py-6.6,2.3)).lerp(Vector((10,-15,55)),ez),Vector((px-.1,py-2.2,1.0)).lerp(Vector((0,0,57)),ez),24-5*ez)
        if x<.2:lab('PUMP TRUCK',(px+.1,py-3.6,.75),1)
        elif x>.24:lab(f'{int(round(h*10))} M' if m_<1 else '606 M',(P[-1] if m_>=1 else P[int(H[-1])]),1)
    elif k==8:                  # one floor in three moves
        mood('day');n3=x*3;n=min(2,int(n3));p=n3-n;i0=104+n;z=i0*.4;tower(z,z,True) if CLAY else raw(26,z+.01)
        if CLAY:tower(0,z+.05,False)
        dz=.4*ease((p-.80)/.18);topcranes(z+dz,t)
        cv,cf=CO[i0];u=ease(p/.28);v_=cv.copy();zb=z+.11;v_[:,2]=zb+(v_[:,2]-cv[:,2].min())*u;flat('ncol',v_,cf,FRAME).pass_index=1
        if p>.28:
            g=GR.copy();g[:,2]=z+.42;boxes('ngrid',g[:max(1,int(len(g)*ease((p-.28)/.26)))],REBAR,1)
        if p>.58:
            sv,sf=SL[i0+1];keep=(sv[sf].mean(1)@np.array([1,1,0])) if 0 else None;w2=sv.copy();c=ease((p-.58)/.20);w2[:,2]=np.where(sv[:,2]>sv[:,2].min()+.05,sv[:,2].min()+.02+(sv[:,2]-sv[:,2].min()-.02)*c,sv[:,2]);flat('nslab',w2,sf,WET).pass_index=1
        a=-.95+.42*x;aim(cam,(7.4*math.sin(a),-7.4*math.cos(a),45.2+1.0*x),(0,-.5,41.6+1.0*x),25)
        LAB.append(('DAY',(n,min(2,int(p*3)),0),9))
    elif k==9:                  # panels one by one, close
        mood('gold');tower(25.6,34);fl=.13;tt=np.clip((x*1.02-T8*.86)/fl,0,1);tt=tt*tt*(3-2*tt);on=x*1.02>T8*.86-.0;p=P8;D=(1-tt)*1.5;rn=np.sin(p[:,2]*7+p[:,0]*13)
        X=p[:,0]+p[:,4]*D;Y=p[:,1]+p[:,5]*D;Z=p[:,2]+.04+(1-tt)*.7;RT=np.arctan2(p[:,5],p[:,4])+math.pi/2+(1-tt)*rn*.8;boxes('pan',np.stack([X,Y,Z,p[:,3],0*X+.03,0*X+.355,RT],1)[on],PAN,1)
        crew('crewC',[(xx,-3.55,zz+.12,.3) for xx,zz in((-.7,26.8),(.2,27.6),(.75,26.0),(-.3,28.4),(.5,28.8))],1.05);a=-.55+.45*x;aim(cam,(4.6*math.sin(a),-3.0-4.4*math.cos(a),27.0+.9*x),(0,-3.3,27.25+.45*x),25)
    elif k==10:                 # glass climbs the whole tower
        mood('day');z=3+69.5*ease(x*1.05);tower(z,99);a=-.9+1.0*x;d=27-4*x;aim(cam,(d*math.sin(a),-d*math.cos(a),z+5),(0,0,max(7,z-2.5)),20)
    elif k==11:                 # x-ray of the top, spire pushed out
        mood('gold');skin(60.0) if not CLAY else solid('T_glass',MOD,0,60,GLASS,3)
        solid('gst',[m_ for m_ in MOD[-4:]],60,72.5,GHOST,3);u=ease((x-.30)/.62);spire(u if u<1 else 1.);zj=62+10.4*u
        boxes('jack',[(.52*math.cos(a),.52*math.sin(a),z_,.13,.13,.5,a) for a in(0,2.09,4.19) for z_ in(zj-.5,)]+[(.52*math.cos(a),.52*math.sin(a),61.8,.06,.06,max(.05,zj-62.3),a) for a in(0,2.09,4.19)],ORANGE,1)
        a=-.75+.5*x;aim(cam,(17*math.sin(a),-17*math.cos(a),66+5*u),(0,0,69+4.2*u),20)
        if x<.32:lab('SPIRE HIDDEN INSIDE',(.3,0,68),1)
        elif x>.40:lab('PUSHED UP',(.3,0,zj+6),1)
    else:
        mood('gold','dusk',ease(x*1.3));y=ease(min(1,x*1.25));a=-.55+.55*y;d=22+44*y;aim(cam,(d*math.sin(a),-d*math.cos(a),72-67*y),(0,0,74-41*y),19-5.5*y)
if __name__=='__main__':run(frame,TOTAL,'frames/'+LOOK)
