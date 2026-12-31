"""Torami Rei's confirmed fighting stance, joint by joint over keypose-idle-v21. every clip starts from and returns to it.
the drawn lines of the model (model/match) assume this pose: run match/run.py again after changing it"""
from rigkit import euler

BOW, NECK, YAW = 15, -8, -6        # how far the head is lowered, the neck stays back while it bows, where it looks
HIPS, TURN = (-.01, .0, .848), -14
RANGE = -1.444  # where the opponent stands
LEAD, REAR = ((.12, -.40), -14), ((-.13, .283), -38, 16)      # ball of the foot, yaw, heel
HEM = {'.L': -15.5, '.R': 13.5}      # lowest ankle angle of each leg in the stance and the punch. the trousers were drawn on her in this range


def idle(c, f, dz=0.):
    """straight back, lowered shoulders, rear fist upright at the chest, lead fist out below the chin"""
    c.hips(f, (HIPS[0], HIPS[1], HIPS[2] + dz), -34, 2); c.torso(f, TURN, 0)
    hands(c, f, dz); shoulders(c, f)


def shoulders(c, f, lift=0., ease=None):
    """the lead shoulder reaches forward and hangs low"""
    c.turn('clavicle.R', f, euler(0, 0, lift), ease); c.turn('clavicle.L', f, euler(-20, 0, 16 - lift), ease)


def hands(c, f, dz=0., out=0.):
    c.hand('.R', f, (-.319, -.133 - out, 1.210 + dz), (.10, -.62, .78), (1, .1, .1)); c.pole('arm.R', f, (-.192, .224, .673))
    c.hand('.L', f, (.005, -.374 - out, 1.200 + dz), (-.16, -.40, .90), (-1, -.1, 0)); c.pole('arm.L', f, (.521, -.275, .768))


def feet(c, f):
    c.foot('.L', f, *LEAD); c.pole('leg.L', f, (.08, -1.1, .55))
    c.foot('.R', f, *REAR); c.pole('leg.R', f, (-.50, -.45, .45))
