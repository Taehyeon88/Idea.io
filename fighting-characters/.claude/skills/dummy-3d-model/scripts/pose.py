"""FK pose helpers and the seven stock poses. directions are world space: +X her left, -Y forward, +Z up"""
import bpy,math
from mathutils import Matrix,Vector,Quaternion
rig=lambda:bpy.data.objects['Rig']
def reset():
    for p in rig().pose.bones: p.rotation_mode='QUATERNION'; p.matrix_basis=Matrix()
    bpy.context.view_layer.update()
def rot(b,axis,deg):
    """rotate a bone about a world axis through its head"""
    r=rig(); p=r.pose.bones[b]; M=p.matrix.copy(); h=M.translation.copy()
    p.matrix=Matrix.Translation(h)@Matrix.Rotation(math.radians(deg),4,Vector(axis))@Matrix.Translation(-h)@M; bpy.context.view_layer.update()
def aim(b,target_dir,roll=0):
    """point a bone along a world direction by the shortest arc"""
    p=rig().pose.bones[b]; d=(p.tail-p.head).normalized(); t=Vector(target_dir).normalized(); q=d.rotation_difference(t)
    M=p.matrix.copy(); h=M.translation.copy(); p.matrix=Matrix.Translation(h)@q.to_matrix().to_4x4()@Matrix.Translation(-h)@M; bpy.context.view_layer.update()
    if roll: rot(b,t,roll)
def move(b,v):
    p=rig().pose.bones[b]; M=p.matrix.copy(); M.translation+=Vector(v)*SC; p.matrix=M; bpy.context.view_layer.update()
def curl(s,a=(70,95,60),th=(25,30,45),only=('index','middle','ring','pinky')):
    r=rig()
    for f in only:
        for i in(1,2,3):
            p=r.pose.bones[f'{f}_{i}{s}']; p.rotation_mode='QUATERNION'; p.rotation_quaternion=Quaternion((1,0,0),math.radians(a[i-1])*CS)
    bpy.context.view_layer.update()
CS=1
SC=1.; ANK=.088      # set by ikrig: leg length relative to the reference, ankle height at rest
def leg(s,foot,bend=(0,-1,0),flat=True):
    """two-bone IK to a target ankle position (world)"""
    r=rig(); P=r.pose.bones; h=P['thigh'+s].head.copy(); L1=P['thigh'+s].length; L2=P['shin'+s].length; t=Vector((foot[0]*SC,foot[1]*SC,ANK+(foot[2]-.088)*SC)); d=t-h; D=min(d.length,(L1+L2)*.999); u=d.normalized()
    a=math.acos(max(-1,min(1,(L1*L1+D*D-L2*L2)/(2*L1*D)))); b=Vector(bend); n=(b-u*b.dot(u)).normalized(); k=h+(u*math.cos(a)+n*math.sin(a))*L1
    F=P['foot'+s].matrix.copy(); aim('thigh'+s,k-h); aim('shin'+s,t-P['shin'+s].head); 
    if flat:
        M=F.copy(); M.translation=P['foot'+s].head; P['foot'+s].matrix=M; bpy.context.view_layer.update()
def arm_ik(s,hand,bend):
    r=rig(); P=r.pose.bones; h=P['upper_arm'+s].head.copy(); L1=P['upper_arm'+s].length; L2=P['forearm'+s].length; t=Vector(hand); d=t-h; D=min(d.length,(L1+L2)*.998); u=d.normalized()
    a=math.acos(max(-1,min(1,(L1*L1+D*D-L2*L2)/(2*L1*D)))); b=Vector(bend); n=(b-u*b.dot(u)).normalized(); k=h+(u*math.cos(a)+n*math.sin(a))*L1
    aim('upper_arm'+s,k-h); aim('forearm'+s,t-P['forearm'+s].head)
def thumb(s):
    r=rig(); P=r.pose.bones; sg=1 if s=='.L' else -1
    # fold over the curled index/middle fingers
    k=P['index_2'+s].length/HL      # hand size relative to the reference
    pn=P['hand'+s].matrix.col[2].to_3d()*THN; 
    aim('thumb_1'+s,(P['index_1'+s].head*.10+P['index_2'+s].head*.90)+pn*.030*k-P['thumb_1'+s].head)
    aim('thumb_2'+s,P['index_2'+s].tail*.45+P['index_2'+s].head*.55+pn*.024*k-P['thumb_2'+s].head)
    aim('thumb_3'+s,P['middle_2'+s].head*.6+P['middle_2'+s].tail*.4+pn*.019*k-P['thumb_3'+s].head)
THN=1; HL=1.
def fist(s):
    P=rig().pose.bones; pn=P['hand'+s].matrix.col[2].to_3d().normalized(); m=(P['middle_1'+s].tail-P['middle_1'+s].head).normalized(); A={}
    for f in('index','ring','pinky'):
        d=(P[f+'_1'+s].tail-P[f+'_1'+s].head); d=(d-pn*d.dot(pn)).normalized(); mm=(m-pn*m.dot(pn)).normalized(); A[f]=math.degrees(math.atan2(d.cross(mm).dot(pn),d.dot(mm)))
    curl(s,(80,98,62))
    for f in A: rot(f+'_1'+s,pn,A[f]*.95)
    thumb(s)

def shoulder(s,deg):
    """raise the clavicle with the arm"""
    rot('clavicle'+s,(0,-1,0) if s=='.L' else (0,1,0),deg)
def stance():
    """front design pose: feet wide, arms down, fists"""
    reset(); 
    for s,g in(('.L',1),('.R',-1)):
        leg(s,(g*.245,.045,.088)); rot('foot'+s,(0,0,1),g*14)
        shoulder(s,-3); aim('upper_arm'+s,(g*.24,.10,-1)); aim('forearm'+s,(g*.10,-.26,-1)); aim('hand'+s,(-g*.03,-.22,-1)); fist(s)
def ready():
    """confirmed idle: narrow stance, body turned, chin slightly down"""
    reset(); move('hips',(0,0,-.012)); rot('hips',(0,0,1),24)
    leg('.L',(.13,-.10,.088),(.3,-1,0)); leg('.R',(-.13,.12,.088),(-.5,-1,0)); rot('foot.L',(0,0,1),4); rot('foot.R',(0,0,1),-42)
    rot('spine',(1,0,0),-2); rot('neck',(0,0,1),-10); rot('head',(0,0,1),-12); rot('head',(1,0,0),5)
    for s,g in(('.L',1),('.R',-1)):
        aim('upper_arm'+s,(g*.22,.18 if g<0 else .07,-1)); aim('forearm'+s,(g*.08,-.22,-1)); aim('hand'+s,(0,-.2,-1)); fist(s)
def punch():
    """reverse punch, front stance"""
    reset(); move('hips',(0,-.05,-.17)); rot('hips',(0,0,1),18)
    leg('.L',(.13,-.42,.088),(.1,-1,0)); leg('.R',(-.16,.46,.105),(-.2,-1,-.2)); rot('foot.R',(0,0,1),-35)
    rot('spine',(0,0,1),12); rot('chest',(0,0,1),14); rot('upper_chest',(0,0,1),12); rot('neck',(0,0,1),-24); rot('head',(0,0,1),-26)
    rot('clavicle.R',(0,0,1),14); aim('upper_arm.R',(.10,-1,.02)); aim('forearm.R',(.10,-1,.02)); aim('hand.R',(.1,-1,0)); 
    fist('.R')
    aim('upper_arm.L',(.25,1,-.75)); aim('forearm.L',(-.15,-1,.10)); aim('hand.L',(-.1,-1,.05)); fist('.L')
def guard():
    """deep squat with both forearms up: stress test for hip, knee, elbow"""
    reset(); move('hips',(0,.10,-.36)); rot('hips',(1,0,0),18)
    leg('.L',(.24,.03,.088),(.75,-1,0)); leg('.R',(-.24,.03,.088),(-.75,-1,0)); rot('foot.L',(0,0,1),28); rot('foot.R',(0,0,1),-28)
    for s,g in(('.L',1),('.R',-1)):
        rot('clavicle'+s,(0,0,1),-8*g); aim('upper_arm'+s,(g*.35,-1,-.35)); aim('forearm'+s,(-g*.25,-.35,1)); aim('hand'+s,(-g*.2,-.2,1)); fist(s)
    rot('neck',(1,0,0),-8); rot('head',(1,0,0),-8)
def reach():
    """arms overhead"""
    reset()
    for s,g in(('.L',1),('.R',-1)): shoulder(s,-28); aim('upper_arm'+s,(g*.35,-.05,1)); aim('forearm'+s,(g*.1,-.05,1)); aim('hand'+s,(g*.05,0,1))

def stand():
    """turnaround pose: upright, arms down"""
    reset()
    for s,g in(('.L',1),('.R',-1)): shoulder(s,-3); aim('upper_arm'+s,(g*.24,.12,-1)); aim('forearm'+s,(g*.09,-.20,-1)); aim('hand'+s,(0,-.16,-1)); fist(s)
