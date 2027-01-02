"""서 있는 옆모습(design-left-v8)의 카메라와 자세. 게임 카메라와 같은 원근(거리 6.6m, 5도 내려다봄)이다
화면 좌표는 원화의 픽셀(832x1216)과 같다"""
import bpy, math
import numpy as np
from mathutils import Vector
W, H = 832, 1216; K = .00151; DIST = 6.6; EL = math.radians(5); CENTER = np.array([0, .018, .870])      # 그림 한가운데가 가리키는 점
D = np.array([math.cos(EL), 0, math.sin(EL)]); RIGHT = np.array([0, 1., 0]); UP = np.cross(D, RIGHT); EYE = CENTER + D * DIST


def project(P):
    q = np.asarray(P, float) - EYE; z = -(q @ D); return np.stack([W / 2 + q @ RIGHT / z * DIST / K, H / 2 - q @ UP / z * DIST / K], -1)


def ray(p):
    """픽셀에서 나가는 방향"""
    v = -D * DIST + RIGHT * (p[0] - W / 2) * K + UP * (H / 2 - p[1]) * K; return Vector(EYE), Vector(v / np.linalg.norm(v))


def shift(P, d):
    """화면에서 d픽셀 옮기는 데 필요한 이동. 깊이는 그대로 둔다"""
    P = np.asarray(P, float); z = -((P - EYE) @ D) / DIST * K; return (RIGHT * d[:, :1] - UP * d[:, 1:]) * z[:, None]


def camera(scale=2):
    sc = bpy.context.scene; c = bpy.data.objects.get('StandCam')
    if not c: c = bpy.data.objects.new('StandCam', bpy.data.cameras.new('StandCam')); sc.collection.objects.link(c)
    c.data.type = 'PERSP'; c.data.sensor_fit = 'VERTICAL'; c.data.angle = 2 * math.atan(H * K / 2 / DIST); c.location = EYE; c.rotation_euler = Vector(-D).to_track_quat('-Z', 'Y').to_euler(); sc.camera = c; sc.render.resolution_x, sc.render.resolution_y = W * scale, H * scale; sc.render.resolution_percentage = 100


def at(p, x):
    """픽셀 p를 지나는 시선이 깊이 x와 만나는 점"""
    out = []
    for q, d in zip(np.atleast_2d(np.asarray(p, float)), np.broadcast_to(x, len(np.atleast_2d(p)))): v = np.array(ray(q)[1]); out.append(EYE + v * (d - EYE[0]) / v[0])
    return np.array(out)


def pose(yaw=26):
    """얼굴은 정측면, 몸통과 발은 보는 사람 쪽으로 yaw도 돌아선 자세. 굽만큼 발뒤꿈치를 든다"""
    import pose as p
    p.reset(); p.rot('hips', (0, 0, 1), yaw); P = p.rig().pose.bones
    a = math.radians(yaw); f = Vector((math.sin(a), -math.cos(a), 0)); s = Vector((math.cos(a), math.sin(a), 0))
    for x, g, t, c in (('.L', 1, 8, (.125, .045)), ('.R', -1, -8, (-.235, -.080))):
        p.leg(x, (*c, .104), f); p.rot('foot' + x, (0, 0, 1), t); d = (P['toes' + x].head - P['foot' + x].head) * Vector((1, 1, 0)); n = Vector((0, 0, 1)).cross(d.normalized()); p.rot('foot' + x, n, 7); p.rot('toes' + x, n, -7)
    p.rot('clavicle.L', (0, 0, 1), -16); to = lambda b, q, x: p.aim(b, Vector(at(q, x)[0]) - P[b].head)
    to('upper_arm.L', (446, 452), .235); to('forearm.L', (421, 606), .265); to('hand.L', (412, 700), .275); p.rot('hand.L', (0, 0, 1), 25); p.fist('.L')
    p.shoulder('.R', -3); p.aim('upper_arm.R', -s * .20 - f * .12 + Vector((0, 0, -1))); p.aim('forearm.R', -s * .02 + f * .14 + Vector((0, 0, -1))); p.aim('hand.R', f * .16 + Vector((0, 0, -1))); p.fist('.R')
    p.rot('neck', (0, 0, 1), -yaw * .45); p.rot('head', (0, 0, 1), -yaw * .55)
