import bpy,math,sys
from mathutils import Vector
OUT='/home/claude/world/ic_'
def lin(h):
    c=[int(h[i:i+2],16)/255 for i in(1,3,5)];return[x/12.92 if x<=.04045 else((x+.055)/1.055)**2.4 for x in c]
def new():
    bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene
    w=bpy.data.worlds.new('w');S.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(*lin('#dfeaf5'),1);w.node_tree.nodes['Background'].inputs[1].default_value=.75
    for loc,e,c,sz in(((-3,-4,5),420,'#fff0d8',2.5),((4,-2,2),120,'#bcd8ff',3),((0,4,4),200,'#ffd9b0',3)):
        L=bpy.data.lights.new('a','AREA');L.energy=e;L.color=lin(c);L.size=sz;o=bpy.data.objects.new('a',L);o.location=loc;o.rotation_euler=(-Vector(loc)).to_track_quat('-Z','Y').to_euler();S.collection.objects.link(o)
    c=bpy.data.cameras.new('c');c.type='ORTHO';c.ortho_scale=2.75;o=bpy.data.objects.new('c',c);o.location=(2.2,-6,2.6);o.rotation_euler=(-Vector(o.location)).to_track_quat('-Z','Y').to_euler();S.collection.objects.link(o);S.camera=o
    S.render.engine='CYCLES';S.cycles.samples=48;S.cycles.use_denoising=True;S.render.resolution_x=S.render.resolution_y=216;S.render.film_transparent=True;S.view_settings.view_transform='AgX';S.view_settings.look='AgX - Medium High Contrast';S.view_settings.exposure=.35;S.render.image_settings.color_mode='RGBA';return S
def mat(h,r=.45,e=0,m=0):
    k=bpy.data.materials.new('m');k.use_nodes=True;b=k.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*lin(h),1);b.inputs['Roughness'].default_value=r;b.inputs['Metallic'].default_value=m
    if e:b.inputs['Emission Color'].default_value=(*lin(h),1);b.inputs['Emission Strength'].default_value=e
    return k
def fin(m,bev=.05,sm=True):
    o=bpy.context.object
    if bev:x=o.modifiers.new('b','BEVEL');x.width=bev;x.segments=4;x.limit_method='ANGLE'
    o.data.materials.append(m)
    if sm:bpy.ops.object.shade_auto_smooth(angle=.7) if hasattr(bpy.ops.object,'shade_auto_smooth') else bpy.ops.object.shade_smooth()
    return o
def cyl(r,d,loc,rot=(0,0,0),m=None,bev=.05,v=48):bpy.ops.mesh.primitive_cylinder_add(radius=r,depth=d,location=loc,rotation=rot,vertices=v);return fin(m,bev)
def box(s,loc,rot=(0,0,0),m=None,bev=.07):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc,rotation=rot);o=bpy.context.object;o.scale=s;bpy.ops.object.transform_apply(location=False,rotation=False);return fin(m,bev)
def sph(r,loc,m,s=(1,1,1)):bpy.ops.mesh.primitive_uv_sphere_add(radius=r,location=loc,segments=40,ring_count=24);o=bpy.context.object;o.scale=s;o.data.materials.append(m);bpy.ops.object.shade_smooth();return o
def lathe(pr,loc,m,n=56):
    v=[(r*math.cos(2*math.pi*i/n),r*math.sin(2*math.pi*i/n),z) for r,z in pr for i in range(n)];f=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(len(pr)-1) for i in range(n)]
    me=bpy.data.meshes.new('l');me.from_pydata(v,[],f);me.shade_smooth();me.materials.append(m);o=bpy.data.objects.new('l',me);o.location=loc;bpy.context.collection.objects.link(o);return o
H=math.pi/2
def run():
    r=mat('#e2532f');w=mat('#fbf7ef',.5);k=mat('#2b2f36');cyl(.86,.34,(0,0,-.08),(H,0,0),r,.1);cyl(.70,.05,(0,-.18,-.08),(H,0,0),w,.02);cyl(.15,.26,(0,0,.92),(0,0,0),k,.04);cyl(.10,.2,(.68,0,.66),(0,.78,0),k,.03)
    for a in range(12):box((.035,.03,.10 if a%3 else .16),(.56*math.sin(a*math.pi/6),-.215,-.08+.56*math.cos(a*math.pi/6)),(0,a*math.pi/6,0),k,.005)
    box((.06,.03,.52),(.15,-.225,.10),(0,.72,0),r,.01);cyl(.07,.06,(0,-.225,-.08),(H,0,0),k,.01)
def gym():
    k=mat('#343a45',.4);r=mat('#e2532f');g=mat('#c9ced6',.25,0,.8);R=(0,H,.0)
    cyl(.085,2.0,(0,0,0),R,g,.02)
    for s in(-1,1):cyl(.66,.24,(s*.58,0,0),R,k,.07);cyl(.48,.2,(s*.82,0,0),R,r,.06);cyl(.14,.1,(s*1.0,0,0),R,g,.03)
def steps():
    a=mat('#3f8f6a');b=mat('#58b088')
    for x,z,m,t in((-.42,-.34,a,.16),(.42,.30,b,-.10)):
        for p,s in(((x,0,z+.24),(.33,.20,.46)),((x-.03*t*9,0,z-.42),(.25,.20,.27))):o=sph(1,p,m,s);o.rotation_euler=(0,t,0)
def fire():
    w=mat('#7b5236',.8);
    for a in(0,1.05,2.1):cyl(.13,1.55,(0,0,-.72),(H,0,a),w,.04)
    for pr,c,e in(([(0,-.62),(.40,-.5),(.56,-.2),(.50,.12),(.30,.5),(.14,.85),(0,1.15)],'#f0682c',1.1),([(0,-.6),(.26,-.5),(.37,-.25),(.30,.05),(.14,.38),(0,.62)],'#ffc04d',2.2)):
        o=lathe(pr,(0,-.0 if e<2 else -.32,0),mat(c,.6,e))
def crown():
    g=mat('#f5b638',.28,0,.35);n=60;v=[];f=[]
    for i in range(n):
        a=2*math.pi*i/n;u=(i/n*5)%1;t=.12+.66*(1-abs(2*u-1))**.9
        for r,z in((.82,-.62),(.90+.10*t,t),(.80+.10*t,t),(.72,-.62)):v.append((r*math.cos(a),r*math.sin(a),z))
    for i in range(n):
        j=(i+1)%n
        for q in range(4):f.append((i*4+q,j*4+q,j*4+(q+1)%4,i*4+(q+1)%4))
    me=bpy.data.meshes.new('c');me.from_pydata(v,[],f);me.materials.append(g);me.shade_smooth();bpy.context.collection.objects.link(bpy.data.objects.new('c',me));r=mat('#e2532f',.2)
    bpy.ops.mesh.primitive_torus_add(major_radius=.80,minor_radius=.12,location=(0,0,-.58),major_segments=60);bpy.context.object.data.materials.append(g);bpy.ops.object.shade_smooth()
    for i in range(5):a=2*math.pi*(i+.5)/5;sph(.12,(.97*math.cos(a),.97*math.sin(a),.80),g)
    for i in range(5):a=2*math.pi*(i+.5)/5;sph(.10,(.88*math.cos(a),.88*math.sin(a),-.2),r)
def sign():
    w=mat('#8a5d3c',.8);y=mat('#f3b73e');r=mat('#e2532f');cyl(.10,2.2,(0,0,-.05),(0,0,0),w,.03)
    def arrow(z,s,m):
        v=[(-.85,.0),(-.85,.42),(.55,.42),(.95,.21),(.55,.0)];V=[(s*x,yy,z+q) for yy in(-.24,-.10) for x,q in v];n=5;F=[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]+[(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)]
        me=bpy.data.meshes.new('a');me.from_pydata(V,[],F);me.materials.append(m);o=bpy.data.objects.new('a',me);bpy.context.collection.objects.link(o);x=o.modifiers.new('b','BEVEL');x.width=.05;x.segments=3
    arrow(.38,1,y);arrow(-.22,-1,r)
def cam():
    b=mat('#f7f3ea',.5);k=mat('#2b2f36');r=mat('#e2532f');box((1.9,.7,1.25),(0,0,-.1),(0,0,0),b,.16);box((.6,.5,.25),(-.1,0,.6),(0,0,0),k,.06);cyl(.50,.35,(0,-.42,-.1),(H,0,0),k,.06);cyl(.34,.06,(0,-.60,-.1),(H,0,0),mat('#3f8fc0',.08),.02);cyl(.13,.16,(.62,0,.58),(0,0,0),r,.03);box((1.92,.72,.16),(0,0,-.45),(0,0,0),r,.03)
def tent():
    r=mat('#e2532f',.7);d=mat('#7a2a1a',.8)
    V=[(-.95,-.75,-.7),(.95,-.75,-.7),(0,-.75,.75),(-.95,.85,-.7),(.95,.85,-.7),(0,.85,.75)]
    me=bpy.data.meshes.new('t');me.from_pydata(V,[],[(0,1,2),(4,3,5),(0,2,5,3),(1,4,5,2),(0,3,4,1)]);me.materials.append(r);o=bpy.data.objects.new('t',me);bpy.context.collection.objects.link(o);x=o.modifiers.new('b','BEVEL');x.width=.05;x.segments=3
    me=bpy.data.meshes.new('d');me.from_pydata([(-.42,-.79,-.68),(.42,-.79,-.68),(0,-.79,.42)],[],[(0,1,2)]);me.materials.append(d);bpy.context.collection.objects.link(bpy.data.objects.new('d',me));cyl(1.35,.12,(0,.05,-.78),(0,0,0),mat('#5f9a58',.9),.04)
def bell():
    g=mat('#eab04a',.3,0,.55);s=mat('#e2532f',.7);lathe([(0,.52),(.34,.52),(.46,.40),(.55,.0),(.70,-.55),(.80,-.72),(.74,-.74),(.62,-.55),(.45,0)],(0,0,0),g);sph(.17,(0,0,-.80),mat('#6b4a35',.5));bpy.ops.mesh.primitive_torus_add(major_radius=.30,minor_radius=.085,location=(0,0,.72),rotation=(H,0,.35));bpy.context.object.data.materials.append(s);bpy.ops.object.shade_smooth()
for n in sys.argv[1:] or['run','gym','steps','fire','crown','sign','cam','tent','bell']:
    S=new();globals()[n]();S.render.filepath=OUT+n+'.png';bpy.ops.render.render(write_still=True)
