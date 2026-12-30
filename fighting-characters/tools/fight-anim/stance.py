"""Torami Rei's confirmed fighting stance (keypose-idle-v21). every clip starts from and returns to it"""
from rigkit import euler

BOW = 15        # how far the head is lowered
RANGE = -1.444  # where the opponent stands


def idle(c, f, dz=0.):
    """straight back, lowered shoulders, rear fist upright at the chest, lead fist out below the chin"""
    c.hips(f, (-.01, -.02, .848 + dz), -34, 2); c.torso(f, -8, 2)
    hands(c, f, dz)
    c.turn('clavicle.R', f, euler()); c.turn('clavicle.L', f, euler())


def hands(c, f, dz=0., out=0.):
    c.hand('.R', f, (-.235, -.135 - out, 1.215 + dz), (.10, -.62, .78), (1, .1, .1)); c.pole('arm.R', f, (-.44, .30, .40))
    c.hand('.L', f, (.05, -.435 - out, 1.255 + dz), (-.16, -.46, .87), (-1, -.1, 0)); c.pole('arm.L', f, (.30, -.22, .30))


def feet(c, f):
    c.foot('.L', f, (.12, -.46), -8); c.pole('leg.L', f, (.08, -1.1, .55))
    c.foot('.R', f, (-.13, .29), -38, 16); c.pole('leg.R', f, (-.50, -.45, .45))
