"""put flat drawn shapes (display pixels of the drawing) onto the posed model, and bring them back to the rest shape"""
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
def ev(o,arm=True):
    """evaluated triangles without outline. arm: posed or at rest"""
    keep=[(m,m.show_viewport) for m in o.modifiers]
    for m in o.modifiers:
        if m.name in('Outline','Covered'): m.show_viewport=False
        if m.type=='ARMATURE': m.show_viewport=arm
    bpy.context.view_layer.update(); e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me=e.to_mesh(); me.calc_loop_triangles(); v=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',v); t=np.empty(len(me.loop_triangles)*3,int); me.loop_triangles.foreach_get('vertices',t); gn=[g.name for g in o.vertex_groups]; W=[{gn[g.group]:g.weight for g in q.groups if g.weight>.003} for q in me.vertices]; e.to_mesh_clear()
    for m,s in keep: m.show_viewport=s
    bpy.context.view_layer.update(); return v.reshape(-1,3),t.reshape(-1,3),W
def nrm(v,t): n=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]); return n/(np.linalg.norm(n,axis=1)[:,None]+1e-12)
def bary(p,a,b,c):
    v0,v1,v2=b-a,c-a,p-a; d00,d01,d11,d20,d21=v0@v0,v0@v1,v1@v1,v2@v0,v2@v1; q=d00*d11-d01*d01+1e-18; v=(d11*d20-d01*d21)/q; w=(d00*d21-d01*d20)/q; return np.array([1-v-w,v,w])
class Skin:
    """one or more objects as a drawing surface. cam: camera axes (right, up, towards the viewer) as columns,
    frame: metres per drawing pixel and the pixel of the world origin"""
    def __init__(s,names,cam,frame,posed=True):
        s.cam=np.asarray(cam); s.px,s.x0,s.y0=frame; P,T,R,s.W=[],[],[],[]; k=0
        for n in names: o=bpy.data.objects[n]; v,t,w=ev(o,posed); P.append(v); T.append(t+k); R.append(ev(o,False)[0]); s.W+=w; k+=len(v)
        s.v,s.t,s.r=np.concatenate(P),np.concatenate(T),np.concatenate(R); s.tree=BVHTree.FromPolygons([tuple(x) for x in s.v],[tuple(x) for x in s.t]); s.nr=nrm(s.r,s.t); s.n=nrm(s.v,s.t); s.rest=None
    def ray(s,q):
        r,u,d=s.cam[:,0],s.cam[:,1],s.cam[:,2]; o=r*((q[0]-s.x0)*s.px)+u*((s.y0-q[1])*s.px)+d*4; return Vector(o),Vector(-d)
    def drape(s,V,F,off,jump=.035,reach=.006):
        """flat triangles in drawing pixels -> rest points, faces, weights"""
        hit=[]; d=s.cam[:,2]
        for q in V:
            h=s.tree.ray_cast(*s.ray(q))
            if h[0] is None:      # just outside the edge: take the nearest rim point
                o,e=s.ray(q); best=None
                for f in np.linspace(3.5,4.6,23): g=s.tree.find_nearest(o+e*f); best=g if best is None or g[3]<best[3] else best
                h=best if best[3]<reach else (None,)
            hit.append(None if h[0] is None else (np.array(h[0]),h[2]))
        ok=[f for f in F if all(hit[i] for i in f) and np.ptp([hit[i][0]@d for i in f])<jump]; used=sorted({i for f in ok for i in f}); re={i:k for k,i in enumerate(used)}; A,W=[],[]
        for i in used:
            p,f=hit[i]; t=s.t[f]; b=bary(p,*s.v[t]).clip(0,1); b/=b.sum(); sg=np.sign(s.n[f]@d) or 1; A.append(b@s.r[t]+s.nr[f]*off*sg); w={}
            for j,x in zip(t,b):
                for g,y in s.W[j].items(): w[g]=w.get(g,0)+x*y
            W.append(w)
        return A,[[re[i] for i in f] for f in ok],W
    def mirror(s,A,F,W,off):
        """the same drawing on the other side of the body"""
        s.rest=s.rest or BVHTree.FromPolygons([tuple(x) for x in s.r],[tuple(x) for x in s.t]); out=[]; O=[]
        for a,w in zip(A,W):
            h=s.rest.find_nearest(Vector((-a[0],a[1],a[2]))); n=np.array(h[1]); q=np.array(h[0]); e=np.array([-a[0],a[1],a[2]])-q; out.append(q+n*off*(1 if e@n>-.02 else -1)); O.append({(k[:-1]+{'L':'R','R':'L'}[k[-1]] if k[-2:] in('.L','.R') else k):x for k,x in w.items()})
        m_=[np.array([-a[0],a[1],a[2]]) for a in A]; ln=lambda P,i,j:np.linalg.norm(P[i]-P[j]); ok=[f for f in F if all(np.linalg.norm(m_[i]-out[i])<.022 for i in f) and all(ln(out,f[i],f[i-1])<2.2*ln(m_,f[i],f[i-1])+.002 for i in range(3))]
        us=sorted({i for f in ok for i in f}); re={i:k for k,i in enumerate(us)}; o=[out[i] for i in us]; return o,[[re[i] for i in f[::-1]] for f in ok],[O[i] for i in us]
class Sheet:
    """collects draped shapes into one object. view: 'side', 'front', 'face_side', 'face_front', 'profile' (only straight from the side) or None for always"""
    def __init__(s,name): s.name=name; s.A,s.F,s.M,s.W,s.mats=[],[],[],[],[]
    def add(s,g,mat):
        A,F,W=g; k=len(s.A); s.A+=A; s.W+=W; s.F+=[[i+k for i in f] for f in F]
        if mat not in s.mats: s.mats.append(mat)
        s.M+=[s.mats.index(mat)]*len(F)
    def build(s,coll,view=None):
        me=bpy.data.meshes.new(s.name); me.from_pydata([tuple(p) for p in s.A],[],s.F); me.polygons.foreach_set('material_index',s.M); me.polygons.foreach_set('use_smooth',[True]*len(s.F))
        for m in s.mats: me.materials.append(bpy.data.materials[m])
        o=bpy.data.objects.new(s.name,me); bpy.data.collections[coll].objects.link(o); rig=bpy.data.objects['Rig']; o.parent=rig; gs={}
        for i,w in enumerate(s.W):
            w=dict(sorted(((g,x) for g,x in w.items() if g in rig.data.bones),key=lambda x:-x[1])[:4]); z=sum(w.values()) or 1
            for g,x in w.items(): gs.setdefault(g,o.vertex_groups.get(g) or o.vertex_groups.new(name=g)).add([i],x/z,'REPLACE')
        m=o.modifiers.new('Rig','ARMATURE'); m.object=rig; m.use_deform_preserve_volume=True
        if view: o['view']=view
        return o
FRONT=('Rest_APose','Stance_Front','Idle_Ready','Stand_Arms_Down')      # standing poses use the front set. same list as front_clips in unity's look.json
def look(az):
    """pick parts for the current action and a camera at az degrees (0 in front of the character's -Y, 90 at her left). same rule as ToonCharacter.PickView"""
    import math
    rig=bpy.data.objects['Rig']; act=rig.animation_data and rig.animation_data.action; front=not act or act.name.split('_',1)[-1] in FRONT; b=rig.pose.bones['head']; f=(rig.matrix_world@b.matrix@b.bone.matrix_local.inverted()).to_3x3()@Vector((0,-1,0))
    a=(math.degrees(math.atan2(f.x,-f.y))-az+180)%360-180; side=48<a<150; on=dict(side=not front,front=front,face_side=side,face_front=not side,profile=side and not front and abs(a-87)<20)
    for o in bpy.data.objects:
        if o.get('view'): o.hide_viewport=o.hide_render=not on[o['view']]
def show(view):
    """view 'side' or 'front': hide the parts drawn for the other one"""
    for o in bpy.data.objects:
        v=o.get('view')
        if v: o.hide_viewport=o.hide_render=not (v.endswith(view) or v=='profile' and view=='side')
