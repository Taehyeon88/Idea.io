"""Blender: assemble body, rig, eyes, face lines, belt and hair -> model.blend"""
import bpy,bmesh,numpy as np,os,math,sys,json
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from common import *
bpy.ops.wm.read_factory_settings(use_empty=True)
d=np.load('s1.npz',allow_pickle=True); s=np.load('s2.npz'); names=[str(n) for n in d['names']]; V=s['v']; W=s['W']; spec=json.load(open('spec.json')); K=spec['colors']; O=spec['outfit']
# canonical head space: same numbers as the reference character, whatever the head size
k_=float(s['head_k']); Pn,Pr=s['head_pivot'],s['headc_pivot']
HC=lambda p:(np.asarray(p)-Pn)/k_+Pr
HW=lambda p:(np.asarray(p)-Pr)*k_+Pn
dead=set(s['dead'].tolist()); sc=bpy.context.scene
col=bpy.data.collections.new(spec['name']); sc.collection.children.link(col)
def srgb(h): 
    c=[int(h[i:i+2],16)/255 for i in(1,3,5)]; return tuple(x/12.92 if x<=.04045 else((x+.055)/1.055)**2.4 for x in c)+(1,)
def mat(n,h,rough=.6):
    m=bpy.data.materials.new(n); m.diffuse_color=srgb(h); m.use_nodes=True; b=m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value=srgb(h); b.inputs['Roughness'].default_value=rough; m.roughness=rough; return m
M=dict(white=mat('Eye_White','#F6F4F2',.3),iris=mat('Iris',K['iris'],.3),iris_d=mat('Iris_Dark',K['iris_dark'],.3),black=mat('Lines',K['lines'],.5),hair=mat('Hair',K['hair'],.45),belt=mat('Belt',K['belt']))
# ---------- body ----------
faces=[[int(k) for k in f if k>=0] for f in d['faces']]
uv=np.load('uv.npz')['uv']  # per loop, original face order
keep=[i for i,f in enumerate(faces) if not dead&set(f)]
ls=np.cumsum([0]+[len(f) for f in faces]); luv=np.concatenate([uv[ls[i]:ls[i+1]] for i in keep])
def mkobj(n,verts,fs,mats,smooth=True):
    me=bpy.data.meshes.new(n); me.from_pydata([tuple(map(float,v)) for v in verts],[],fs); me.polygons.foreach_set('use_smooth',[smooth]*len(fs))
    for m in mats: me.materials.append(m)
    o=bpy.data.objects.new(n,me); col.objects.link(o); return o
def mkhead(n,verts,fs,mats): return mkobj(n,HW(np.array(verts)),fs,mats)      # verts given in canonical head space
bm_=mkobj('Body',V,[faces[i] for i in keep],[])
body=bm_; l=body.data.uv_layers.new(name='UVMap'); l.data.foreach_set('uv',luv.ravel())
# garment thickness: push covered areas outwards along the normal
import garment
no=np.array([v.normal for v in body.data.vertices]); th=garment.thickness(s['vc'],dict(head=s['headc'],E=s['E']),W,names,O); V=V+no*th[:,None]
body.data.vertices.foreach_set('co',V.ravel()); 
for i,n in enumerate(names):
    g=body.vertex_groups.new(name=n)
    for k in np.where(W[:,i]>.004)[0]: g.add([int(k)],float(W[k,i]),'REPLACE')
bm=bmesh.new(); bm.from_mesh(body.data); bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS'); bm.to_mesh(body.data); bm.free()
img=bpy.data.images.load(os.path.abspath('body_color.png')) if os.path.exists('body_color.png') else None
mb=mat('Body',K['skin'],.65); body.data.materials.append(mb)
if img:
    img.pack(); t=mb.node_tree.nodes.new('ShaderNodeTexImage'); t.image=img; mb.node_tree.links.new(t.outputs[0],mb.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
    mb.node_tree.nodes.active=t
# ---------- rig ----------
arm=bpy.data.objects.new('Rig',bpy.data.armatures.new('Rig')); col.objects.link(arm); arm.show_in_front=True
bpy.context.view_layer.objects.active=arm; bpy.ops.object.mode_set(mode='EDIT'); eb=arm.data.edit_bones
r=eb.new('root'); r.head=(0,0,0); r.tail=(0,.15,0); r.use_deform=False
H,T,par,conn=s['head'],s['tail'],d['parent'],d['conn']
for i,n in enumerate(names):
    e=eb.new(n); e.head=H[i]; e.tail=T[i]; e.parent=eb[str(par[i])] if par[i] else r; e.use_connect=False
kids={}
for i,n in enumerate(names):
    nx={'hips':'spine','spine':'chest','chest':'upper_chest','upper_chest':'neck','neck':'head','clavicle':'upper_arm','upper_arm':'forearm','forearm':'hand','thigh':'shin','shin':'foot','foot':'toes'}
    k=n[:-2] if n[-2]=='.' else n; sf=n[len(k):]
    q=nx.get(k) or ({'1':k[:-1]+'2','2':k[:-1]+'3'}.get(k[-1]) if '_' in k and k[-1] in '12' else None)
    if q: eb[n].tail=eb[q+(sf if q+sf in eb else '')].head; eb[q+(sf if q+sf in eb else '')].use_connect = q not in('clavicle','thigh')
pn=Vector(d['pn'])
for e in eb:
    k=e.name[:-2]; sg=-1 if e.name.endswith('.R') else 1
    if e.name.split('_')[0] in('index','middle','ring','pinky') or k=='hand': e.align_roll(Vector((pn.x*sg,pn.y,pn.z)))
    elif k in('thigh','shin','upper_arm','forearm'): e.align_roll(Vector((0,-1,0)))
    elif k in('foot','toes'): e.align_roll(Vector((0,0,1)))
eCw=s['eyeC']; arm['hand_ratio']=float(s['hand_ratio'])
for sg,x in((1,'.L'),(-1,'.R')):
    e=eb.new('eye'+x); e.head=eCw*[sg,1,1]; e.tail=eCw*[sg,1,1]+np.array([0,-.05,0]); e.parent=eb['head']
bpy.ops.object.mode_set(mode='OBJECT'); arm.data.display_type='OCTAHEDRAL'
def skin(o,sub=1):
    o.parent=arm; m=o.modifiers.new('Rig','ARMATURE'); m.object=arm; m.use_deform_preserve_volume=True
    if sub: q=o.modifiers.new('Subdivision','SUBSURF'); q.levels=q.render_levels=sub
def rigid(o,b): o.vertex_groups.new(name=b).add(range(len(o.data.vertices)),1,'REPLACE')
def near(o,filt=None):
    # copy weights from the nearest body vertex
    import mathutils
    idx=np.arange(len(V)) if filt is None else np.where(filt)[0]; kd=mathutils.kdtree.KDTree(len(idx))
    for i in idx: kd.insert(V[i],int(i))
    kd.balance()
    for v in o.data.vertices:
        w=np.zeros(len(names)); 
        for co,i,ds in kd.find_n(v.co,6): w+=W[i]/(ds+.004)
        w/=w.sum()
        for k in np.where(w>.01)[0]: (o.vertex_groups.get(names[k]) or o.vertex_groups.new(name=names[k])).add([v.index],float(w[k]),'REPLACE')
skin(body,1)
bvh=BVHTree.FromPolygons([tuple(v) for v in V],[faces[i] for i in keep])
bpy.context.view_layer.update(); ev=body.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); fb=BVHTree.FromPolygons([tuple(HC(v.co)) for v in ev.vertices],[tuple(q.vertices) for q in ev.polygons])
VH=HC(V); hbvh=BVHTree.FromPolygons([tuple(v) for v in VH],[faces[i] for i in keep]); eC=HC(eCw); eR=float(s['eyeR'])/k_
def onskin(vf,lift,th):
    vs,fs=vf; out=[np.array(v) for v in vs]
    for i in range(0,len(out),4):
        for a,b_ in((0,3),(1,2)):
            p=out[i+a]; h=fb.ray_cast(Vector((p[0],-.4,p[2])),Vector((0,1,0))); y=min(p[1],h[0].y if h[0] and h[0].y<p[1]+.03 else 9)-lift
            out[i+a]=np.array([p[0],y,p[2]]); out[i+b_]=np.array([p[0],y+th,p[2]])
    return out,fs
# ---------- eyes ----------
def eye(sg,x):
    A=[0,4,8.5,9.6,14,20.5,22.3,27,34,45,60,80,100]; N=40; vs=[eC*[sg,1,1]+np.array([0,-eR,0])]; fs=[];mi=[]
    # slightly flattened iris plane reads better from the side
    for a in A[1:]:
        for j in range(N):
            t=2*math.pi*j/N; q=math.radians(a); vs.append(eC*[sg,1,1]+eR*np.array([math.sin(q)*math.cos(t),-math.cos(q),math.sin(q)*math.sin(t)]))
    mid=lambda a,z:3 if a<8.5 else 2 if a<9.6 or a>=20.5 and a<22.3 else (1 if a<20.5 else 0)
    for j in range(N): fs.append([0,1+j,1+(j+1)%N]); mi.append(3)
    for k in range(1,len(A)-1):
        for j in range(N):
            a=1+(k-1)*N; b=a+N; fs.append([a+j,b+j,b+(j+1)%N,a+(j+1)%N]); m=mid(A[k],0)
            if m==1 and 2<=j<N//2-2 and A[k]>=14: m=2      # shade under the upper lid
            mi.append(m)
    # highlight
    o=len(vs); c=np.array([sg*0-.22,-1,.17]); c/=np.linalg.norm(c); u=np.cross(c,[0,0,1]);u/=np.linalg.norm(u);w=np.cross(u,c)
    hl=[eC*[sg,1,1]+(eR+.0006)*c]+[eC*[sg,1,1]+(eR+.0004)*c+.0021*(u*math.cos(t)+w*math.sin(t)*1.2) for t in np.linspace(0,2*math.pi,13)[:-1]]
    vs+=hl
    for j in range(12): fs.append([o,o+1+j,o+1+(j+1)%12]); mi.append(0)
    q=math.radians(.75*spec['face']['eye_yaw'])*sg; c0=eC*[sg,1,1]; Rz=np.array([[math.cos(q),-math.sin(q),0],[math.sin(q),math.cos(q),0],[0,0,1]]); vs=[c0+Rz@(np.array(v)-c0) for v in vs]      # iris follows the lids outwards
    ob=mkhead('Eye'+x,vs,fs,[M['white'],M['iris'],M['iris_d'],M['black']]); ob.data.polygons.foreach_set('material_index',mi)
    ob.data.validate(); bm=bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(ob.data); bm.free()
    rigid(ob,'eye'+x); skin(ob,0)
for sg,x in((1,'.L'),(-1,'.R')): eye(sg,x)
# ---------- lashes and brows ----------
def ribbon(P,wid,nrm,thick=.0009):
    # P centre pts, wid half widths (vec), nrm offset dirs -> flat closed strip
    n=len(P); vs=[];fs=[]
    for p,w,k in zip(P,wid,nrm): vs+= [p+w+k*thick,p-w+k*thick,p-w-k*thick,p+w-k*thick]
    for i in range(n-1):
        for a in range(4): b=(a+1)%4; fs.append([i*4+a,i*4+b,i*4+4+b,i*4+4+a])
    fs+=[[0,1,2,3],[n*4-4+k for k in(3,2,1,0)]]; return vs,fs
rim=s['rim']; ii=int(np.argmin(np.array([VH[i][0] for i in rim])))
def resamp(P,n):
    P=np.array(P); t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; t/=t[-1]; u=np.linspace(0,1,n); return np.stack([np.interp(u,t,P[:,k]) for k in range(3)],1)
allv=[];allf=[]
def add(vf,sg):
    o=len(allv); vs,fs=vf; allv.extend([np.array(v)*[sg,1,1] for v in vs]); allf.extend([[k+o for k in (f if sg>0 else f[::-1])] for f in fs])
def outn(p): c=p-eC; return c/np.linalg.norm(c)
up=resamp([VH[i] for i in rim[:ii+1]],17)      # outer -> inner
wing=up[0]+np.array([.0060,.0035,.0042]); up=np.vstack([wing,(wing+up[0])/2+[0,0,-.0004],up])
P=[];w=[];k=[]
for i,p in enumerate(up):
    t=i/(len(up)-1); h=.0021*(1-t)**.6+.0008; h*=min(1,.15+i/2.5); q=outn(p); P.append(p+q*.0030+np.array([0,0,h*.55])); w.append(np.array([0,.0004,h])); k.append(q)
P,w,k=P[:-3],w[:-3],k[:-3]; w[-1]=w[-1]*.3; w[-2]=w[-2]*.7
lash=onskin(ribbon(P,w,k),.0009,.0016)
lo=resamp([VH[i] for i in list(rim[ii:])+[rim[0]]],17); P=[];w=[];k=[]
def lidedge(x):
    # lowest height where the eyeball is still visible from the front
    for z in np.arange(eC[2]+.002,eC[2]-.016,-.00025):
        q=eR**2-(x-eC[0])**2-(z-eC[2])**2; ye=eC[1]-math.sqrt(max(q,0)); h=fb.ray_cast(Vector((x,-.4,z)),Vector((0,1,0)))
        if h[0] and h[0].y<ye: return z
    return z
xs=np.linspace(lo[1][0]+.0055,lo[-1][0]-.0045,17); zs=np.array([lidedge(x) for x in xs]); 
for _ in range(2): zs[1:-1]=(zs[:-2]+2*zs[1:-1]+zs[2:])/4
for i,(x,z) in enumerate(zip(xs,zs)):
    t=i/16; h=(.0002+.0006*t**1.5)*min(1,.3+(1-t)*6); p=np.array([x,eC[1]-eR,z-h*.6]); q=np.array([0,-1.,0]); p[1]=-.07; P.append(p); w.append(np.array([0,0,h])); k.append(q)
lash2=onskin(ribbon(P,w,k,.0005),.0004,.0008)
# upper lid crease
cr=resamp([VH[i] for i in rim[1:ii]],13); P=[];w=[];k=[]
for i,p in enumerate(cr):
    t=i/12; hit=hbvh.ray_cast(Vector((p[0],-.4,p[2]+.0072-.002*t)),Vector((0,1,0))); q=np.array(hit[1]); P.append(np.array(hit[0])); w.append(np.array([0,0,.0004*math.sin(math.pi*(t*.9+.05))+.00008])); k.append(q)
crease=onskin(ribbon(P,w,k,.0004),.0003,.0007)
bx=np.array([.0165,.030,.046,.060,.0705]); bz=eC[2]+np.array(spec['face']['brow_height']); bh=np.array([.0018,.0024,.0021,.0013,.0003])
u=np.linspace(0,1,21); t0=np.linspace(0,1,5)
def cub(y): c=np.polyfit(t0,y,3); return np.polyval(c,u)
P=[];w=[];k=[]
for x,z,h in zip(cub(bx),cub(bz),np.interp(u,t0,bh)):
    hit=hbvh.ray_cast(Vector((x,-.4,z)),Vector((0,1,0))); P.append(np.array(hit[0])); w.append(np.array([-.0006,0,h])); k.append(np.array(hit[1]))
brow=onskin(ribbon(P,w,k,.0012),.0010,.0018)
for sg in(1,-1):
    for q in(lash,lash2,crease,brow): add(q,sg)
fl=mkhead('Face_Lines',allv,allf,[M['black']]); rigid(fl,'head'); skin(fl,0)
# ---------- belt ----------
if O['belt']:
    def ring(z,off,N=64):
        out=[]
        for j in range(N):
            a=2*math.pi*j/N; dr=Vector((math.sin(a),-math.cos(a),0)); c=Vector((0,-.02,z)); hit=bvh.ray_cast(c+dr*.0,dr)
            out.append(np.array(hit[0]) if hit[0] else None)
        R=np.array(out); 
        for _ in range(3): R=(np.roll(R,1,0)+2*R+np.roll(R,-1,0))/4
        dirs=np.array([[math.sin(2*math.pi*j/N),-math.cos(2*math.pi*j/N),0] for j in range(N)]); return R+dirs*off
    N=64; zw=lambda z:float(np.interp(z,s['zc'],s['zn'])); wz=O['waist_z']; Z=[(zw(wz+dz),o) for dz,o in((-.019,.002),(-.021,.008),(-.007,.0095),(.010,.0095),(.025,.008),(.023,.002))]; Rg=[ring(z,o) for z,o in Z]; vs=np.vstack(Rg); fs=[]
    for k in range(len(Z)-1):
        for j in range(N): a=k*N;b=a+N; fs.append([a+j,a+(j+1)%N,b+(j+1)%N,b+j])
    belt=mkobj('Belt',vs,fs,[M['belt']])
    fr=Rg[3][0]; kv=[];kf=[]
    def box(c,ax,ay,az,taper=1):
        o=len(kv); c=np.array(c);ax,ay,az=map(np.array,(ax,ay,az))
        for sz,tp in((1,1),(-1,taper)):
            for sx,sy in((-1,-1),(1,-1),(1,1),(-1,1)): kv.append(c+ax*sx*tp+ay*sy+az*sz)
        kf.extend([[o+k for k in f] for f in([0,1,2,3],[7,6,5,4],[0,4,5,1],[1,5,6,2],[2,6,7,3],[3,7,4,0])])
    box(fr+[0,-.008,-.007],[.021,0,0],[0,.013,0],[0,0,.025],.8)
    front=-.115*float(s['depth_k'])
    def tail(sg,L=.20):
        pts=[]; o=len(kv); n=8
        for i in range(n):
            t=i/(n-1); x=sg*(.008+.040*t**.9); z=fr[2]-.022-L*t; hit=bvh.ray_cast(Vector((x,-.5,z)),Vector((0,1,0))); y=(hit[0].y if hit[0] and hit[0].y<.0 else front); pts.append([x,y,z])
        ys=np.minimum.accumulate(np.array(pts)[:,1][::1]*1.0); 
        for i,p in enumerate(pts):
            y=min(p[1],front)-.012; w=.017+.004*i/(n-1)
            for dx,dy in((-w,-.004),(w,-.004),(w,.004),(-w,.004)): kv.append(np.array([p[0]+dx,y+dy,p[2]+dx*sg*.15]))
        for i in range(n-1):
            for a in range(4): b=(a+1)%4; kf.append([o+i*4+b,o+i*4+a,o+i*4+4+a,o+i*4+4+b])
        kf.append([o,o+1,o+2,o+3]); kf.append([o+n*4-4+k for k in(3,2,1,0)])
    tail(1);tail(-1)
    knot=mkobj('Belt_Knot',kv,kf,[M['belt']]); bm=bmesh.new(); bm.from_mesh(knot.data); bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    bm.to_mesh(knot.data); bm.free(); bv=knot.modifiers.new('Bevel','BEVEL'); bv.width=.003; bv.segments=2
    tors=(s['torso']>.95); near(belt,tors); rigid(knot,'spine'); 
    g=knot.vertex_groups; g.remove(g[0]); gs,gh=g.new(name='spine'),g.new(name='hips')
    for v in knot.data.vertices: t=min(1,max(0,(zw(wz+.005)-v.co.z)/.06)); gh.add([v.index],t,'REPLACE'); gs.add([v.index],1-t,'REPLACE')
    skin(belt,1); skin(knot,0)
import hair
if spec['hair']['enabled']: hair.build(dict(mkobj=mkhead,rigid=rigid,skin=skin,bvh=hbvh,M=M,opt=spec['hair']))
bpy.context.view_layer.update()
for o in col.objects:
    if o.type=='MESH':
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o
        if len(o.vertex_groups)>1: bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL',limit=4); bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL',lock_active=False)
sc.unit_settings.system='METRIC'; sc.unit_settings.length_unit='CENTIMETERS'
import ikrig; ikrig.build(arm,col)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('model.blend'))
