"""per frame: elbow angle, elbow swivel, wrist bend (flex +, ext -), wrist side (radial +, ulnar -), forearm twist, shoulder. args: first last side"""
import bpy,sys,math
from mathutils import Vector,Matrix
a=sys.argv[sys.argv.index('--')+1:]; sc=bpy.context.scene; r=bpy.data.objects['Rig']; f0,f1,sd=int(a[0]),int(a[1]),a[2]; D=math.degrees; P=r.pose.bones; M=r.matrix_world
sg=1 if sd=='.L' else -1; prev=None
def W(b,e='head'): return M@getattr(P[b+sd],e)
print('  f  elbow  swivel wr_flex wr_side  twist | shoulder xyz | elbow xyz | wrist xyz | v_w v_e cm | fist dir | palm')
for f in range(f0,f1+1):
    sc.frame_set(f); bpy.context.view_layer.update(); s,e,w=W('upper_arm'),W('forearm'),W('hand'); u=(e-s).normalized(); v=(w-e).normalized()
    R=(M@P['hand'+sd].matrix).to_3x3(); rest=P['hand'+sd].bone.matrix_local.to_3x3(); H=(M@P['ik_hand'+sd].matrix).to_3x3() if 'ik_hand'+sd in P else R
    k=H.col[1].normalized(); p=H.col[2].normalized(); t=(k.cross(p)).normalized()*sg      # knuckles, palm, towards thumb or away
    el=180-D(u.angle(v)); hinge=u.cross(v).normalized() if u.angle(v)>.05 else Vector((0,0,0))
    ax=(w-s).normalized(); o=(e-s)-ax*(e-s).dot(ax); dn=Vector((0,0,-1)); dn=(dn-ax*dn.dot(ax)).normalized(); out=dn.cross(ax); sw=D(math.atan2(o.dot(Vector((1,0,0))-ax*ax.x)*sg,o.dot(dn))) if o.length>.005 else 0
    flex=D(math.asin(max(-1,min(1,v.dot(-p))))) ; side=D(math.asin(max(-1,min(1,v.dot(t)))))
    # twist: palm against the hinge, seen along the forearm
    ph=(p-v*p.dot(v)).normalized(); hg=(hinge-v*hinge.dot(v)); tw=D(math.atan2(v.dot(hg.cross(ph)),hg.dot(ph))) if hg.length>.01 else 0
    sp=(0,0) if prev is None else ((w-prev[0]).length*100,(e-prev[1]).length*100); prev=(w.copy(),e.copy()); z=lambda q:' '.join(f'{c*100:6.1f}' for c in q)
    print(f'{f:3d} {el:6.1f} {sw:7.1f} {flex:7.1f} {side:7.1f} {tw:7.1f} | {z(s)} | {z(e)} | {z(w)} | {sp[0]:4.1f} {sp[1]:4.1f} | {k.x:5.2f} {k.y:5.2f} {k.z:5.2f} | {p.x:5.2f} {p.y:5.2f} {p.z:5.2f}')
