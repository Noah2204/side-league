import bpy,sys,json,math,numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view as W2C
MODE,SC,SPP,OUT=sys.argv[1],float(sys.argv[2]),int(sys.argv[3]),sys.argv[4]
RX,RY=1080,1500
rng=np.random.default_rng(11)
def lin(h):
    c=[int(h[i:i+2],16)/255 for i in(1,3,5)];return[x/12.92 if x<=.04045 else((x+.055)/1.055)**2.4 for x in c]
# ---------- terrain
N=760;X0,X1,Y0,Y1=-7,7,-6.5,8.5
xs=np.linspace(X0,X1,N);ys=np.linspace(Y0,Y1,N);X,Y=np.meshgrid(xs,ys)
def vnoise(x,y,seed):
    r=np.random.default_rng(seed).random((257,257));xi=np.floor(x).astype(int);yi=np.floor(y).astype(int);fx=x-xi;fy=y-yi;fx=fx*fx*(3-2*fx);fy=fy*fy*(3-2*fy);g=lambda a,b:r[(yi+b)%256,(xi+a)%256]
    return(g(0,0)*(1-fx)+g(1,0)*fx)*(1-fy)+(g(0,1)*(1-fx)+g(1,1)*fx)*fy
def fbm(x,y,s,o=5,ridge=False):
    t=0;a=.5;n=0
    for i in range(o):
        v=vnoise(x*2**i+i*17.3,y*2**i+i*9.1,s+i);v=1-abs(2*v-1) if ridge else v;t=t+a*v;n+=a;a*=.5
    return t/n
def smooth(x,y):
    r=np.hypot(x*1.0,y*.92);m=3.75*np.exp(-(r/1.62)**1.22)
    hill=.55*np.exp(-((x+2.6)**2/2.2+(y+.6)**2/2.5))+.45*np.exp(-((x-2.7)**2/1.8+(y+.2)**2/2.2))
    return m+hill-.10*np.clip(-y-2.6,0,9)
def back(x,y):
    a=2.5*np.exp(-((x+3.9)**2/2.6+(y-4.6)**2/2.0))+2.1*np.exp(-((x-3.6)**2/2.2+(y-5.0)**2/2.0))+1.6*np.exp(-((x-6.2)**2/2+(y-3.6)**2/2));return a
base=smooth(X,Y);rid=fbm(X*1.15+40,Y*1.15+40,3,6,True);det=fbm(X*3.2+9,Y*3.2+9,21,5)
amp=np.clip(base/3.2,0,1)
H=base+(rid-.55)*(.18+1.15*amp**.8*(1-.45*amp))+(det-.5)*(.10+.16*amp)
B=back(X,Y);H=H+B+(rid-.5)*1.1*np.clip(B/2,0,1)
def samp(A,x,y):
    u=(np.asarray(x)-X0)/(X1-X0)*(N-1);v=(np.asarray(y)-Y0)/(Y1-Y0)*(N-1);i=np.clip(u.astype(int),0,N-2);j=np.clip(v.astype(int),0,N-2);a=u-i;b=v-j
    return(A[j,i]*(1-a)+A[j,i+1]*a)*(1-b)+(A[j+1,i]*(1-a)+A[j+1,i+1]*a)*b
# ---------- trail: climbs the front in switchbacks
lv=[.10,.42,.80,1.22,1.68,2.16,2.66,3.2];P=[];sg=1
def fronty(x,h):
    a,b=-6.,0.
    for _ in range(40):
        m=(a+b)/2
        if smooth(np.float64(x),np.float64(m))<h:a=m
        else:b=m
    return(a+b)/2
def halfw(h):return 1.62*(1-h/3.6)**.85+.05
for i in range(len(lv)-1):
    h0,h1=lv[i],lv[i+1]
    for t in np.linspace(0,1,70,endpoint=False):
        h=h0+(h1-h0)*t;w=halfw(h);x=sg*w*(2*(t*t*(3-2*t)*.35+t*.65)-1);P.append((x,fronty(x,h)))
    sg*=-1
P=np.array(P)
for _ in range(14):P[1:-1]=(P[:-2]+2*P[1:-1]+P[2:])/4
P=np.vstack([P,[[P[-1,0]*.5,P[-1,1]*.5],[0,-.05]]])
seg=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))];tt=np.linspace(0,seg[-1],900);P=np.c_[np.interp(tt,seg,P[:,0]),np.interp(tt,seg,P[:,1])]
hz=samp(H,P[:,0],P[:,1]);k=np.ones(61)/61;hz=np.convolve(np.pad(hz,30,'edge'),k,'valid');hz=np.maximum.accumulate(hz)
D=np.full(H.shape,9.);TH=np.zeros(H.shape)
for q in range(0,900,2):
    x,y=P[q];i0=max(int((x-.4-X0)/(X1-X0)*(N-1)),0);i1=int((x+.4-X0)/(X1-X0)*(N-1))+2;j0=max(int((y-.4-Y0)/(Y1-Y0)*(N-1)),0);j1=int((y+.4-Y0)/(Y1-Y0)*(N-1))+2
    d=np.hypot(X[j0:j1,i0:i1]-x,Y[j0:j1,i0:i1]-y);m=d<D[j0:j1,i0:i1];D[j0:j1,i0:i1][m]=d[m];TH[j0:j1,i0:i1][m]=hz[q]
wT=np.clip(1-(D-.055)/.13,0,1);wT=wT*wT*(3-2*wT);H=H*(1-wT)+TH*wT
gy,gx=np.gradient(H,ys,xs);sl=np.hypot(gx,gy)
# ---------- colours
pal=dict(grass='#93994f',grass2='#5d8050',rock='#8d837c',rock2='#5d5a63',snow='#f6f8fc',path='#e6c493')
c=lambda k:np.array(lin(pal[k]))
n1=fbm(X*2.1,Y*2.1,51,4)[...,None];n2=fbm(X*6,Y*6,61,3)[...,None]
C=c('grass')*(n1)+c('grass2')*(1-n1);R=c('rock')*n2+c('rock2')*(1-n2)
s1=lambda a,b,v:np.clip((v-a)/(b-a),0,1)[...,None]
C=C*(1-s1(.95,1.45,sl+.42*H))+R*s1(.95,1.45,sl+.42*H)
sn=s1(1.75,2.25,H+(n1[...,0]-.5)*1.3-.22*np.clip(sl-1.6,0,3));C=C*(1-sn)+c('snow')*sn
pw=np.clip(1-(D-.046)/.03,0,1)[...,None];C=C*(1-pw)+c('path')*(1-.12*n2)*pw
# ---------- blender
bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene;col=S.collection
def mesh(name,v,f,mat=None,smoothf=True):
    m=bpy.data.meshes.new(name);m.from_pydata(v,[],f);m.update()
    if smoothf:m.shade_smooth()
    if mat:m.materials.append(mat)
    return m
def obj(m,name='o',loc=(0,0,0),sc=1,rz=0):
    o=bpy.data.objects.new(name,m);o.location=loc;o.scale=(sc,)*3 if np.isscalar(sc) else sc;o.rotation_euler=(0,0,rz);col.objects.link(o);return o
T=dict(
 day=dict(top='#2a74b8',mid='#7db9dd',low='#d8ecf2',sun='#ffeccb',se=5.0,sa=(40,-48),amb=.75,fog='#a9cde2',lamp=0,sky=1.25),
 morning=dict(top='#5d8fc4',mid='#b9c3d6',low='#fbdcc4',sun='#ffc791',se=4.0,sa=(20,-62),amb=.62,fog='#e8c3b4',lamp=0,sky=1.15),
 dusk=dict(top='#2f5290',mid='#7f78a0',low='#e8a487',sun='#ff9a5c',se=3.6,sa=(13,58),amb=.42,fog='#94708f',lamp=2.5,sky=.85),
 night=dict(top='#0a1a33',mid='#1d3c5e',low='#36597a',sun='#9fc4ff',se=1.15,sa=(42,40),amb=.30,fog='#27465f',lamp=6,sky=.55))[MODE]
def nodes(m):m.use_nodes=True;return m.node_tree.nodes,m.node_tree.links
def fogged(name,base,rough=.95,attr=False,emit=None):
    m=bpy.data.materials.new(name);n,l=nodes(m);n.clear();o=n.new('ShaderNodeOutputMaterial')
    if emit:
        e=n.new('ShaderNodeEmission');e.inputs[0].default_value=(*emit[0],1);e.inputs[1].default_value=emit[1];l.new(e.outputs[0],o.inputs[0]);return m
    b=n.new('ShaderNodeBsdfPrincipled');b.inputs['Roughness'].default_value=rough;b.inputs['Specular IOR Level'].default_value=.15
    if attr:
        a=n.new('ShaderNodeVertexColor');a.layer_name='Col';l.new(a.outputs[0],b.inputs['Base Color'])
    else:b.inputs['Base Color'].default_value=(*base,1)
    f=n.new('ShaderNodeEmission');f.inputs[0].default_value=(*lin(T['fog']),1);f.inputs[1].default_value=T['amb']*1.05
    cd=n.new('ShaderNodeCameraData');mr=n.new('ShaderNodeMapRange');mr.inputs[1].default_value=13.2;mr.inputs[2].default_value=25;mr.inputs[4].default_value=.86;l.new(cd.outputs['View Distance'],mr.inputs[0]);mx=n.new('ShaderNodeMixShader');l.new(mr.outputs[0],mx.inputs[0]);l.new(b.outputs[0],mx.inputs[1]);l.new(f.outputs[0],mx.inputs[2]);l.new(mx.outputs[0],o.inputs[0]);return m
gm=fogged('ground',None,attr=True);me=bpy.data.meshes.new('ter');V=np.c_[X.ravel(),Y.ravel(),H.ravel()].astype(np.float32);I=np.arange(N*N).reshape(N,N);F=np.stack([I[:-1,:-1],I[:-1,1:],I[1:,1:],I[1:,:-1]],-1).reshape(-1,4).astype(np.int32)
me.vertices.add(len(V));me.vertices.foreach_set('co',V.ravel());me.loops.add(F.size);me.loops.foreach_set('vertex_index',F.ravel());me.polygons.add(len(F));me.polygons.foreach_set('loop_start',np.arange(0,F.size,4,dtype=np.int32));me.polygons.foreach_set('loop_total',np.full(len(F),4,np.int32));me.update();me.validate()
a=me.color_attributes.new('Col','FLOAT_COLOR','POINT');a.data.foreach_set('color',np.c_[C.reshape(-1,3),np.ones(N*N)].astype(np.float32).ravel());me.shade_smooth();me.materials.append(gm);obj(me,'terrain')
# pines
def cone(r,z0,z1,n=9,j=0):
    v=[(r*math.cos(2*math.pi*i/n+j)*(1+.09*(-1)**i),r*math.sin(2*math.pi*i/n+j)*(1+.09*(-1)**i),z0) for i in range(n)]+[(0,0,z1),(0,0,z0+.06*(z1-z0))];return v,[(i,(i+1)%n,n) for i in range(n)]+[((i+1)%n,i,n+1) for i in range(n)]
trees=[]
for ti,g in enumerate(['#3f6b45','#345e44','#4f7a48','#2e5542']):
    v=[];f=[]
    for r,z0,z1 in((.40,.18,.72),(.31,.45,.98),(.21,.74,1.25)):
        a_,b_=cone(r,z0,z1,10,ti+z0);k0=len(v);v+=a_;f+=[tuple(i+k0 for i in q) for q in b_]
    trees.append(mesh('pine%d'%ti,v,f,fogged('pine%d'%ti,lin(g)),False))
trunk=mesh('trunk',*cone(.07,0,.9,6),fogged('trunk',lin('#6b4a35')))
def height(x,y):return float(samp(H,np.array(x),np.array(y)))
cnt=0;tries=0;dn=fbm(X*1.6+5,Y*1.6+5,77,3)
while cnt<1900 and tries<60000:
    tries+=1;x=rng.uniform(-6.6,6.6);y=rng.uniform(-6.2,6.5);h=height(x,y);s=float(samp(sl,np.array(x),np.array(y)));d=float(samp(D,np.array(x),np.array(y)))
    if h>1.75+rng.normal(0,.12) or s>1.75 or d<.17 or float(samp(dn,np.array(x),np.array(y)))<.40+.05*h:continue
    if abs(x)<.9 and y<-4.3:continue
    z=rng.uniform(.17,.31)*(1-.22*h);o=obj(trees[rng.integers(4)],'t',(x,y,h-.01),(z,z,z*rng.uniform(.95,1.3)),rng.uniform(0,6));obj(trunk,'tr',(x,y,h-.02),z*.6);cnt+=1
# rocks
rk=fogged('rk',lin('#807d7b'))
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=1,location=(0,0,-50));ico=bpy.context.object.data;ico.materials.append(rk)
for i in range(420):
    x=rng.uniform(-4,4);y=rng.uniform(-5,1.5);h=height(x,y);d=float(samp(D,np.array(x),np.array(y)))
    if d<.08:continue
    z=rng.uniform(.015,.06);o=obj(ico,'rk',(x,y,h),(z,z*rng.uniform(.6,1),z*rng.uniform(.5,.9)));o.rotation_euler=rng.uniform(0,6,3)
# hut
def box(sx,sy,sz,loc,mat):
    v=[(x*sx/2,y*sy/2,z*sz) for z in(0,1) for y in(-1,1) for x in(-1,1)];return obj(mesh('b',v,[(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)],mat,False),'b',loc)
hx,hy=P[14][0]+.12,P[14][1]-.50;hh=height(hx,hy);wood=fogged('wood',lin('#9a6a45'));roof=fogged('roof',lin('#b5483a'));win=fogged('win',None,emit=(lin('#ffcf7a'),3 if T['lamp'] else .8))
box(.44,.34,.24,(hx,hy,hh-.02),wood);obj(mesh('roof',[(-.27,-.23,.20),(.27,-.23,.20),(.27,.23,.20),(-.27,.23,.20),(-.27,0,.41),(.27,0,.41)],[(0,1,5,4),(2,3,4,5),(0,4,3),(1,2,5),(0,3,2,1)],roof,False),'r',(hx,hy,hh))
for dx in(-.11,.11):box(.075,.01,.085,(hx+dx,hy-.172,hh+.07),win)
# lanterns by the trail
post=fogged('post',lin('#4a3a30'));lamp=fogged('lamp',None,emit=(lin('#ffb65c'),14 if T['lamp'] else 1.2))
bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=8,radius=1,location=(0,0,-50));ball=bpy.context.object.data;ball.materials.append(lamp)
for q in range(26,880,34):
    t=P[min(q+3,899)]-P[max(q-3,0)];t/=np.linalg.norm(t)+1e-9;nn=np.array([-t[1],t[0]]);nn=nn if nn[1]<0 else -nn;x,y=P[q]+nn*.075;h=height(x,y);obj(mesh('p',*cone(.008,0,.12,5),post),'p',(x,y,h-.005))
    obj(ball,'lb',(x,y,h+.118),.016)
    if T['lamp']:
        L=bpy.data.lights.new('l','POINT');L.energy=T['lamp']*.055;L.color=lin('#ff9d45');L.shadow_soft_size=.02;o=bpy.data.objects.new('l',L);o.location=(x,y,h+.15);col.objects.link(o)
# flag
sx,sy=0,-.05;sh=float(H[(Y>-1.2)&(Y<.8)&(abs(X)<.6)].max());ij=np.unravel_index(np.argmax(np.where((abs(X)<.6)&(Y>-1.2)&(Y<.8),H,-9)),H.shape);sx,sy=X[ij],Y[ij]
bpy.ops.mesh.primitive_cylinder_add(radius=.011,depth=.62,location=(sx,sy,sh+.27));bpy.context.object.data.materials.append(fogged('pole',lin('#e8e2d6')))
fv=[];ff=[];n=14
for i in range(n+1):
    u=i/n
    for w in(0,1):fv.append((sx+.40*u,sy+.045*math.sin(u*6.5)*u,sh+.56-.20*w+(-.10*u if w==0 else .10*u)*.55+.012*math.sin(u*7)))
for i in range(n):ff.append((2*i,2*i+2,2*i+3,2*i+1))
obj(mesh('flag',fv,ff,fogged('flag',lin('#e8502f'))),'flag')
# light + sky
w=bpy.data.worlds.new('w');S.world=w;w.use_nodes=True;n,l=w.node_tree.nodes,w.node_tree.links;n.clear();o=n.new('ShaderNodeOutputWorld');bg=n.new('ShaderNodeBackground');tc=n.new('ShaderNodeTexCoord');sp=n.new('ShaderNodeSeparateXYZ');cr=n.new('ShaderNodeValToRGB');l.new(tc.outputs['Generated'],sp.inputs[0]);l.new(sp.outputs[2],cr.inputs[0]);l.new(cr.outputs[0],bg.inputs[0]);l.new(bg.outputs[0],o.inputs[0]);lp=n.new('ShaderNodeLightPath');mm=n.new('ShaderNodeMapRange');mm.inputs[3].default_value=T['amb'];mm.inputs[4].default_value=T['sky'];l.new(lp.outputs['Is Camera Ray'],mm.inputs[0]);l.new(mm.outputs[0],bg.inputs[1])
e=cr.color_ramp.elements;e[0].position=0;e[0].color=(*lin(T['low']),1);e[1].position=.30;e[1].color=(*lin(T['top']),1);m=e.new(.10);m.color=(*lin(T['mid']),1)
sun=bpy.data.lights.new('s','SUN');sun.energy=T['se'];sun.color=lin(T['sun']);sun.angle=.035;so=bpy.data.objects.new('s',sun);el,az=map(math.radians,T['sa']);d=Vector((math.sin(az)*math.cos(el),-math.cos(az)*math.cos(el)*(.55 if MODE!='night' else .8),math.sin(el)));so.rotation_euler=d.to_track_quat('Z','Y').to_euler();col.objects.link(so)
cam=bpy.data.cameras.new('c');cam.lens=52;cam.sensor_fit='VERTICAL';cam.sensor_height=36;co=bpy.data.objects.new('c',cam);co.location=(0,-11.6,4.35);co.rotation_euler=(Vector((0,0,1.72))-co.location).to_track_quat('-Z','Y').to_euler();col.objects.link(co);S.camera=co
S.render.engine='CYCLES';S.cycles.samples=SPP;S.cycles.use_denoising=True;S.cycles.max_bounces=5;S.cycles.device='CPU';S.cycles.use_adaptive_sampling=True;S.cycles.adaptive_threshold=.03
S.render.resolution_x=int(RX*SC);S.render.resolution_y=int(RY*SC);S.render.film_transparent=True;S.render.image_settings.file_format='PNG';S.render.image_settings.color_mode='RGBA';S.view_settings.view_transform='AgX';S.view_settings.look='AgX - Medium High Contrast';S.view_settings.exposure={'day':.55,'morning':.62,'dusk':.85,'night':1.25}[MODE];S.render.filepath=OUT
bpy.context.view_layer.update();J=[]
for q in range(0,900,6):
    x,y=P[q];v=W2C(S,co,Vector((x,y,height(x,y)+.01)));J.append([round(v.x,4),round(1-v.y,4)])
v=W2C(S,co,Vector((sx,sy,sh)));J.append([round(v.x,4),round(1-v.y,4)]);json.dump(J,open('trail.json','w'))
import time;t0=time.time();bpy.ops.render.render(write_still=True);print('RENDER',time.time()-t0)
