"""Burj Khalifa build: one scene, two looks. LOOK=clay (Blender window) or LOOK=real (finished window). 1 unit = 10 m, simplified shape."""
import os
from kit import *
LOOK=os.environ.get('LOOK','real');CLAY=LOOK=='clay'
s=reset(6 if CLAY else 16);s.cycles.use_light_tree=False;s.cycles.max_bounces=3 if CLAY else 5;s.cycles.transmission_bounces=4
DUR=[2.7,5.6,3.7,4.4,4.4,4.5,3.7,3.4,3.8,4.1,5.2];ST=[0]
for d in DUR:ST.append(ST[-1]+d)
TOTAL=round(ST[-1]*FPS);FULL=(0,10)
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
            d=q.n('CameraData').outputs['View Distance'];f=q.math('SUBTRACT',1,q.math('EXPONENT',q.math('MULTIPLY',d,HZ.outputs[0] if 0 else -.0018)))
            e=q.n('Emission');HAZE.append(e);x=q.n('MixShader');q.l(f,x.inputs[0]);q.l(sh,x.inputs[1]);q.l(e.outputs[0],x.inputs[2]);sh=x.outputs[0]
        q.l(sh,o.inputs[0]);return q.m
HAZE=[];NIGHT=[]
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
SAND=plain('sand',(.62,.42,.24),.95,col2=(.40,.26,.14),scale=1.6,bump=(5,.5));LAND=plain('land',(.44,.36,.26),.9,col2=(.30,.27,.20),scale=.4)
CONC=plain('conc',(.56,.54,.51),.8,col2=(.42,.41,.39),scale=3,bump=(14,.15));WET=plain('wet',(.42,.41,.39),.35,col2=(.33,.32,.31),scale=2.5,bump=(6,.5))
LEAF=plain('leaf',(.09,.17,.05),.8,col2=(.05,.10,.03),scale=3);HELM=plain('helm',(1,.62,.03),.4);VEST=plain('vest',(.95,.25,.03),.6);CAR=plain('car',(.8,.8,.82),.25,.3);LAMP=plain('lamp',(1,.75,.42),.5,emit=6);BAND=plain('band',(.70,.72,.74),.32,.7);FRAME=plain('frame',(.60,.57,.52),.85,col2=(.47,.45,.42),scale=2);DARK=plain('dark',(.11,.10,.09),.9);PAVE=plain('pave',(.52,.48,.42),.85,col2=(.42,.39,.34),scale=2)
STEEL=plain('steel',(.86,.87,.9),.35,.35);REBAR=plain('rebar',(.45,.20,.09),.6,.6);ORANGE=plain('orange',(.95,.33,.03),.45);WATER=plain('water',(.02,.13,.17),.05,.2,bump=(4,.12))
ICE=plain('ice',(.86,.96,1),.06,trans=.9,haze=False,emit=.05);WIND=plain('wind',(.35,.85,1),.5,haze=False,emit=3);PULSE=plain('pulse',(1,.45,.1),.5,haze=False,emit=9);BOK=plain('bok',(1,.62,.28),.5,haze=False,emit=14)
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
SK=dict(day=(38,.13,3.6,(1,.90,.76),-50,0,(.62,.72,.82),0),gold=(13,.17,4.4,(1,.66,.36),-62,.15,(.84,.70,.60),.62),dusk=(3,.5,1.5,(1,.48,.26),-66,1.3,(.42,.22,.22),1),night=(3,.5,.45,(.5,.65,1),40,2.4,(.05,.05,.09),1))
def mood(a,b=None,x=0):
    A=SK[a];B=SK[b or a];mx=lambda p,q:p+(q-p)*x;el=mx(A[0],B[0]);az=mx(A[4],B[4])
    SUN.rotation_euler=(math.radians(90-max(el,7)),0,math.radians(az))
    if CLAY:sun.energy=1.6;SUN.rotation_euler=(.8,0,-.7);return
    SKY.sun_elevation=math.radians(el);SKY.sun_rotation=math.radians(180-az);MX.inputs[0].default_value=mx(A[7],B[7]);SM.inputs[3].default_value=mx(A[1],B[1])
    RA=MOOD[a][0];RB_=MOOD[b or a][0]
    for e,p,c,d in zip(RAMP.elements,(0,.12,.42,1),RA,RB_):e.position=p;e.color=(*mix(c,d,x),1)
    sun.energy=mx(A[2],B[2]);sun.color=mix(A[3],B[3],x)
    for n in NIGHT:n.node.outputs[0].default_value=mx(A[5],B[5])
    for e in HAZE:e.inputs[0].default_value=(*mix(A[6],B[6],x),1)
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
        V+=[(*p,b+dz) for p in P];U+=[(.02,.02)]*n;F.append(range(k,k+n));k+=n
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
if not CLAY:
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
B=[];TR=[];nr=0
def road_ok(x,y,m):return abs((x+59)%13-6.5)<6.5-m and abs((y+59)%13-6.5)<6.5-m
while nr<560:
    a=R.uniform(0,math.tau);d_=10.5+R.power(1.25)*112;x,y=d_*math.cos(a),d_*math.sin(a);w_,l_=R.uniform(1.3,2.7,2)
    if not road_ok(x,y,.75+max(w_,l_)/2) or (x-9)**2/120+(y+13)**2/62<1 or any(abs(x-q_[0])<(w_+q_[3])/2+.25 and abs(y-q_[1])<(l_+q_[4])/2+.25 for q_ in B):
        nr+=.02;continue
    nr+=1;front=y<4 and -1.0<math.atan2(x,-y)<.45 and d_<75;h=R.uniform(.3,1.1) if front else (R.uniform(.8,3.2) if R.random()<.68 else R.uniform(5,19))
    B.append((x,y,0,w_,l_,h,0));k_=min(w_,l_)
    if h>4:B.append((x,y,0,w_+.5,l_+.5,.7,0));B.append((x,y,h,w_*.72,l_*.72,h*.12+.3,0));B.append((x,y,h*1.12+.3,.06,.06,1.2,0))
    else:B.append((x+w_*.2,y,h,k_*.35,k_*.3,.16,0));B.append((x-w_*.22,y+l_*.2,h,k_*.2,k_*.2,.1,0))
B=[(*b[:6],b[6]) for b in B]
city=boxes('city',B,CITY)
while len(TR)<900:
    a=R.uniform(0,math.tau);d_=7+R.power(1.1)*60;x,y=d_*math.cos(a),d_*math.sin(a)
    if R.random()<.6:x=round((x+59)/13)*13-59+R.choice([-.85,.85])
    if (x-9)**2/98+(y+13)**2/44<1 or any(abs(x-q_[0])<q_[3]/2+.12 and abs(y-q_[1])<q_[4]/2+.12 for q_ in B) or abs((y+59+6.5)%13-6.5)<.7:continue
    TR.append((x,y,R.uniform(.14,.30)))
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1);o_=bpy.context.object;iv=np.array([v.co for v in o_.data.vertices]);it=np.array([list(p.vertices)+[p.vertices[2]] for p in o_.data.polygons]);bpy.data.objects.remove(o_);iv*=1+R.normal(0,.10,(len(iv),1))
trees=mesh('trees',np.concatenate([iv*(q_[2],q_[2],q_[2]*1.15)+(q_[0],q_[1],q_[2]*1.3) for q_ in TR]),np.concatenate([it+len(iv)*i for i in range(len(TR))]),LEAF)
def sheet(name,size,loc,m,idx=0):
    bpy.ops.mesh.primitive_plane_add(size=size,location=loc);ob=fin(bpy.context.object,m,False,name);ob.pass_index=idx;return ob
land=sheet('land',9000,(0,0,0),LAND,2);bpy.ops.mesh.primitive_circle_add(vertices=64,radius=1,fill_type='NGON',location=(9,-13,.02));lake=fin(bpy.context.object,WATER,False,'lake');lake.scale=(9.5,6.3,1)
pod=[cyl(6.3,.35,(0,0,.17),CONC,0,72,name='pod1'),cyl(5.7,.5,(0,0,.4),CONC,0,72,name='pod2')]
roads=boxes('roads',[(0,i*13-59-65,.012,300,1.1,.01,0) for i in range(20)]+[(i*13-59-65,0,.012,1.1,300,.01,0) for i in range(20)],plain('road',(.05,.05,.055),.7))
plaza=cyl(9.2,.03,(0,0,.03),PAVE,0,96,name='plaza')
CARS=[(R.integers(0,2),R.integers(4,15)*13-124.,R.uniform(-60,60),R.choice([-1,1])) for _ in range(330)]
lamps=boxes('lamps',[(gx0+s_*.62,y_,.32,.05,.05,.05,0) for gx0 in [i*13-124 for i in range(5,15)] for s_ in(-1,1) for y_ in np.arange(-60,60,2.6)],LAMP)
def traffic(t):boxes('cars',[(c_+d*.25,(p+d*t*1.6+60)%120-60,.03,.18,.42,.13,0) if ax else ((p+d*t*1.6+60)%120-60,c_-d*.25,.03,.42,.18,.13,0) for ax,c_,p,d in CARS],CAR);return bpy.data.objects['cars']
OUT=[city,land,lake,roads,plaza,trees,lamps,traffic(0)]+pod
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
IN=90;IP=np.stack([R.uniform(-2,2,IN),R.uniform(-2,1.6,IN)],1);IT=R.uniform(-1.3,3.0,IN);IR=R.uniform(-4,4,(IN,3));IS=R.uniform(.24,.42,IN);ICES=[]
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
cam=camera();DYN=['wind','pulse','pipe','pan','rebar','raft','piles','form','wet','cap','jack','T_glass','T_raw','Spire','T_slab','T_col','T_inn','T_band','T_fin','cranes','deck','crew2','crew2h','core','rigs']
def frame(f):
    t=f/FPS;k=min(len(DUR)-1,int(np.searchsorted(ST,t+1e-6,side='right')-1));x=min(1,(t-ST[k])/DUR[k]);full=k in FULL
    s.render.resolution_x,s.render.resolution_y=(576,1024) if full else ((576,460) if CLAY else (576,512))
    for n in DYN:
        o_=bpy.data.objects.get(n)
        if o_:o_.hide_render=True
    traffic(t);show(OUT,k not in(1,2,5));show(earth+CREW+[RIG],k in(1,2));show(ICESET,k==5);CR.hide_render=k not in(1,2);CR.scale=(1,1,1);lake.hide_render|=CLAY
    if CLAY and k in(1,2):show(earth,True)
    e=ease(x);cam.data.sensor_height=24
    if k==0:                       # hook: whole tower, low camera rising
        mood('dusk');tower();spire();a=-.5+.22*x;aim(cam,(34*math.sin(a),-34*math.cos(a),1.6+5*x),(0,0,31.5+4*x),10.6+.5*x)
    elif k==1:
        mood('day');piles_at(x*1.18)
        CR.location=(-5,7.2,0);CR.rotation_euler=(0,0,-.5+.7*x);a=-.42+.3*x;aim(cam,(16*math.sin(a),-16*math.cos(a),5.4-3*x),(0,1.0,-1.1-.6*x),25+2*x)
    elif k==2:
        mood('day');me=piles_at(9);me.hide_render=False;me.pass_index=0
        rb=boxes('rebar',[r for r in RB if (r[0]+r[1])/12+.5<ease(x*2.6)*1.15],REBAR,1)
        g=ease((x-.22)/.62)
        if g>.03:poly('raft',yout(max(.12,g)),-.02,.40*min(1,.5+g*.6),WET if g<1 else CONC,1)
        CR.location=(-5,7.2,0);CR.rotation_euler=(0,0,.2+.25*x);a=.5-.35*x;aim(cam,(13*math.sin(a),-13*math.cos(a),7.4-1.4*x),(0,.4,-.3),27)
        # hose
        hx=3.2*math.sin(x*9)*g;hy=2.2*math.cos(x*7)*g;ropes('pipe',[[(hx,hy,.45),(hx,hy,1.8),(hx-.6,hy+1.2,3.2),(-4.5,7,5.2)]],.13,ORANGE,0)
    elif k==3:                     # three wings rise around the core
        mood('day');z=1+44*ease(x*1.06);tower(0,z,True);topcranes(z,t);a=1.0-.75*e;h=17+33*e;d=17+20*e;aim(cam,(d*math.sin(a),-d*math.cos(a),h),(0,0,2+30*e),23)
    elif k==4:                     # spiral steps break up the wind
        mood('gold');tower(0,72,False);wind(x*DUR[4]);a=-.35+.4*x;d=50;aim(cam,(d*math.sin(a),-d*math.cos(a),44-6*x),(0,0,33),21+1.5*x)
    elif k==5:
        mood('night');tm=x*DUR[5];wet(tm);bpy.data.objects['wet'].hide_render=False;pv.rotation_euler=(0,0,tm*2.2)
        for i,ob in enumerate(ICES):
            u=tm-IT[i]*1.2;z=6-3.2*u-2.2*u*u;fl=1.03
            if z<fl:
                q_=u-(-3.2+math.sqrt(10.24+8.8*(6-fl)))/4.4;an=q_*1.9;z=fl+.05*math.sin(q_*6+i)-.13*q_;c_,s_=math.cos(an),math.sin(an);px,py=IP[i];ob.location=(px*c_-py*s_,px*s_+py*c_,z);sc=max(.05,1-.2*q_)
            else:ob.location=(*IP[i],z);sc=1
            ob.scale=(IS[i]*sc,)*3;ob.rotation_euler=IR[i]*min(u,1.6);ob.hide_render=bool(u<0)
        a=-.35+.5*x;aim(cam,(6.6*math.sin(a),-6.6*math.cos(a),4.7-.5*x),(0,0,1.25),27,2.8,(0,-1,1.1))
    elif k==6:                     # night pumping to 606 m
        mood('night');tower(0,60.6,False);topcranes(60.6,t);px,py=1.9,-3.4
        L=[[(px,py-2,.6),(px,py-.2,.6),(px,py,1.2)]+[(px*(1-z/60*.72),py*(1-z/60*.72)-.45,z) for z in np.linspace(2,60.6,60)]];ropes('pipe',L,.13,STEEL,0);h=60.6*ease(x*1.1);P=np.array(L[0]);H=np.interp(np.linspace(max(1.3,h-12),max(1.6,h),24),P[2:,2],np.arange(2,len(P)))
        ropes('pulse',[[P[int(i)]*(1-i%1)+P[min(len(P)-1,int(i)+1)]*(i%1) for i in H]],.24,PULSE)
        aim(cam,(13-3*e,-17+2*e,3+50*e),(0,0,10+46*e),19)
    elif k==7:                     # a new floor every three days
        mood('day');n=x*6.0;z=40+.4*(int(n)+ease((n%1)*2.2));tower(24,z,True);topcranes(z,t);a=-.95+.5*x;aim(cam,(9.5*math.sin(a),-9.5*math.cos(a),45.6+1.6*x),(0,-.6,40.2+1.5*x),25)
    elif k==8:
        mood('gold');tower(23,99)
        p=PA;zz=(p[:,2]-23)/11;tt=np.clip((x*1.5-zz*.75-PR*.22)/.24,0,1);tt=tt*tt*(3-2*tt);on=tt>.001;D=(1-tt)*3.2
        X=p[:,0]+p[:,4]*D;Y=p[:,1]+p[:,5]*D;Z=p[:,2]+(1-tt)*(PR-.3)*2.2;RT=np.arctan2(p[:,5],p[:,4])+math.pi/2+(1-tt)*(PR-.5)*5
        boxes('pan',np.stack([X,Y,Z,p[:,3],0*X+.03,0*X+.355,RT],1)[on],PAN,1)
        a=-.75+.35*x;aim(cam,(10.5*math.sin(a),-3.2-9*math.cos(a),25.5+2.5*x),(0,-2.7,28.6+.6*x),25)
    elif k==9:
        mood('gold');tower();spire(ease(x*1.12));a=-.8+.55*x;aim(cam,(10.5*math.sin(a),-10.5*math.cos(a),67+4*x),(0,0,73.6+2.6*e),19)
    else:
        mood('gold','dusk',ease(x*1.3));tower();spire();y=ease(min(1,x*1.25));a=-.55+.55*y;d=22+38*y;aim(cam,(d*math.sin(a),-d*math.cos(a),72-60*y),(0,0,74-29.5*y),19-4.7*y)
if __name__=='__main__':run(frame,TOTAL,'frames/'+LOOK)
