"""add IK controls, rebuild every pose through IK, and key both the controls and the deform bones"""
import bpy,math,pose
from mathutils import Vector,Matrix
LIMBS=[('arm','upper_arm','forearm','hand',Vector((0,1,0))),('leg','thigh','shin','foot',Vector((0,-1,0)))]
POSES=(('00_Rest_APose',pose.reset),('01_Stance_Front',pose.stance),('02_Idle_Ready',pose.ready),('03_Test_Punch',pose.punch),('04_Test_Squat_Guard',pose.guard),('05_Test_Arms_Up',pose.reach),('06_Stand_Arms_Down',pose.stand))
def widget(name,pts,edges,col):
    me=bpy.data.meshes.new(name); me.from_pydata(pts,edges,[]); o=bpy.data.objects.new(name,me); col.objects.link(o); return o
def build(arm,col):
    up=bpy.context.view_layer.update; PB=arm.pose.bones; sc=bpy.context.scene
    pose.SC=arm.data.bones['thigh.L'].head_local.z/.895; pose.ANK=arm.data.bones['foot.L'].head_local.z; pose.HL=arm.data.bones['index_2.L'].length/arm['hand_ratio']
    fk={}
    for n,f in POSES: f(); fk[n]={p.name:p.matrix_basis.copy() for p in PB}
    pose.reset()
    # controls
    bpy.ops.object.select_all(action='DESELECT'); arm.select_set(True); bpy.context.view_layer.objects.active=arm; bpy.ops.object.mode_set(mode='EDIT'); eb=arm.data.edit_bones
    for kind,a,b,c,d in LIMBS:
        for s in('.L','.R'):
            e=eb.new(f'ik_{c}{s}'); src=eb[c+s]; e.head=src.head; e.tail=src.tail; e.roll=src.roll; e.parent=eb['root']; e.use_deform=False
            q=eb.new(f'pole_{kind}{s}'); q.head=eb[b+s].head+d*.45; q.tail=q.head+Vector((0,0,.08)); q.parent=eb['root']; q.use_deform=False
    bpy.ops.object.mode_set(mode='OBJECT')
    wc=bpy.data.collections.new('Rig_Widgets'); sc.collection.children.link(wc); wc.hide_render=True
    n=24; circ=[(math.cos(2*math.pi*i/n)*.5,0,math.sin(2*math.pi*i/n)*.5) for i in range(n)]; ce=[(i,(i+1)%n) for i in range(n)]
    c8=[(x*.5,y*.5+.45,z*.5) for x in(-1,1) for y in(-1,1) for z in(-1,1)]; be=[(i,j) for i in range(8) for j in range(i) if bin(i^j).count('1')==1]
    oct_=[(.5,0,0),(-.5,0,0),(0,.5,0),(0,-.5,0),(0,0,.5),(0,0,-.5)]; oe=[(i,j) for i in range(6) for j in range(i) if i//2!=j//2]
    wb,wo,wr=widget('WGT_Box',c8,be,wc),widget('WGT_Pole',oct_,oe,wc),widget('WGT_Ring',circ,ce,wc); wc.hide_viewport=True
    ctl=arm.data.collections.new('Controls'); dfm=arm.data.collections.new('Deform')
    for b in arm.data.bones: (dfm if b.use_deform else ctl).assign(b)
    ctl.assign(arm.data.bones['hips'])
    def shape(n,w,sc_,pal): p=PB[n]; p.custom_shape=w; p.custom_shape_scale_xyz=sc_; p.use_custom_shape_bone_size=False; p.color.palette=pal
    shape('root',wr,(.9,.9,.9),'THEME09'); PB['root'].custom_shape_rotation_euler=(math.radians(90),0,0); shape('hips',wr,(.52,.52,.52),'THEME09')
    for kind,a,b,c,d in LIMBS:
        for s in('.L','.R'):
            pal='THEME01' if s=='.R' else 'THEME04'; shape(f'ik_{c}{s}',wb,(.13,.16,.13),pal); shape(f'pole_{kind}{s}',wo,(.07,.07,.07),pal)
            k=PB[f'ik_{c}{s}']; k['IK']=1.0; k.id_properties_ui('IK').update(min=0.,max=1.,soft_min=0.,soft_max=1.,description='1 = IK, 0 = FK')
            i=PB[b+s].constraints.new('IK'); i.name='IK'; i.target=arm; i.subtarget=f'ik_{c}{s}'; i.pole_target=arm; i.pole_subtarget=f'pole_{kind}{s}'; i.chain_count=2; i.use_stretch=False; i.iterations=500; PB[b+s].lock_ik_y=True; PB[b+s].lock_ik_z=True
            r=PB[c+s].constraints.new('COPY_ROTATION'); r.name='IK_Rotation'; r.target=arm; r.subtarget=f'ik_{c}{s}'
            for cn in(i,r):
                dr=cn.driver_add('influence').driver; dr.type='AVERAGE'; v=dr.variables.new(); v.name='ik'; v.type='SINGLE_PROP'; v.targets[0].id=arm; v.targets[0].data_path=f'pose.bones["ik_{c}{s}"]["IK"]'
    # pole angle: search the value that leaves the rest pose untouched
    for kind,a,b,c,d in LIMBS:
        for s in('.L','.R'):
            i=PB[b+s].constraints['IK']; R=arm.data.bones[a+s].matrix_local.to_3x3(); J=arm.data.bones[b+s].head_local
            def err(t): i.pole_angle=math.radians(t); up(); M=PB[a+s].matrix.to_3x3(); return sum((M.col[k]-R.col[k]).length for k in range(3))
            best=min(range(-180,180,6),key=err)
            for st in(1,.1,.01): best=min([best+st*k for k in range(-10,11)],key=err)
            print(a+s,'pole',round(best,2),'err',round(err(best),4)); i.pole_angle=math.radians(best)
    def ik(v):
        for kind,a,b,c,d in LIMBS:
            for s in('.L','.R'): PB[f'ik_{c}{s}']['IK']=float(v)
        arm.update_tag(); up()
    # natural hinge direction: elbow brings the hand forward, knee brings the foot back
    pre={}; Q=lambda deg: Matrix.Rotation(math.radians(deg),4,'X')
    ik(0)
    for kind,a,b,c,d in LIMBS:
        for s in('.L','.R'):
            for p in PB: p.matrix_basis=Matrix()
            y=[]
            for t in(-20,20): PB[b+s].matrix_basis=Q(t); up(); y.append(PB[c+s].head.y)
            back=y[0]>y[1]; pre[b+s]=(-20 if (back==(kind=='leg')) else 20); PB[b+s].matrix_basis=Matrix()
    print('hinge',pre)
    order=[]; 
    def walk(b): order.append(b.name); [walk(c) for c in b.children]
    [walk(b) for b in arm.data.bones if not b.parent]
    arm.animation_data_create(); worst=0
    for n,f in POSES:
        ik(0)
        for p in PB: p.matrix_basis=fk[n].get(p.name,Matrix())
        up(); ends={}
        for kind,a,b,c,d in LIMBS:
            for s in('.L','.R'):
                PB[f'ik_{c}{s}'].matrix=PB[c+s].matrix.copy(); h,e,w=PB[a+s].head.copy(),PB[b+s].head.copy(),PB[c+s].head.copy(); u=(w-h).normalized(); o=(e-h)-u*(e-h).dot(u)
                bend=o.normalized() if o.length>.030 else None
                if bend is None:   # straight limb: keep the pole where the limb's own roll points
                    m=PB[a+s].matrix.to_3x3()@arm.data.bones[a+s].matrix_local.to_3x3().inverted(); bend=m@d; bend=(bend-u*bend.dot(u)).normalized()
                q=PB[f'pole_{kind}{s}']; M=q.bone.matrix_local.copy(); M.translation=e+bend*.45; q.matrix=M
                if n.startswith('00'): q.matrix_basis=Matrix()
                ends[a+s]=(e,w)
        for kind,a,b,c,d in LIMBS:
            for s in('.L','.R'): PB[a+s].matrix_basis=Matrix(); PB[b+s].matrix_basis=Matrix() if n.startswith('00') else Q(pre[b+s])
        up(); ik(1); V={p.name:p.matrix.copy() for p in PB}
        for a,(e,w) in ends.items():
            b,c=[(x[2],x[3]) for x in LIMBS if x[1]==a[:-2]][0]; dv=max((PB[b+a[-2:]].head-e).length,(PB[c+a[-2:]].head-w).length); worst=max(worst,dv)
            if dv>.05: print('  off',n,a,round(dv*1000,1),'elbow',round((PB[b+a[-2:]].head-e).length*1000,1),'end',round((PB[c+a[-2:]].head-w).length*1000,1),'ctl',[round(x,3) for x in (PB['ik_'+c+a[-2:]].head-w)])
        ik(0)
        for x in order: PB[x].matrix=V[x]; up()
        act=bpy.data.actions.new(n); act.use_fake_user=True; arm.animation_data.action=act
        ik(1)
        for p in PB:
            p.rotation_mode='QUATERNION'; p.keyframe_insert('location',frame=1); p.keyframe_insert('rotation_quaternion',frame=1)
            if 'IK' in p: p.keyframe_insert('["IK"]',frame=1)
    print('IK vs FK worst joint offset mm',round(worst*1000,2))
    act=bpy.data.actions['00_Rest_APose']; arm.animation_data.action=act; arm.animation_data.action_slot=act.slots[0]; sc.frame_set(1); sc.frame_end=1
    ctl.is_visible=True; dfm.is_visible=True; arm.data.display_type='STICK'
