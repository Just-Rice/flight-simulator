"""Hangar planes of phase 2: bush plane, aerobatic biplane, light twin (also the gunship)."""
import math
import numpy as np
from kit import Craft, foil, vec
from paint import *

def nav(c, x, y, z, tail=None):
    c.meta['lights'] += [dict(kind='nav', p=[-x, y, z], c=[1, .05, .03]), dict(kind='nav', p=[x, y, z], c=[.05, 1, .2]), dict(kind='strobe', p=[-x, y, z+.1], c=[1, 1, 1]), dict(kind='strobe', p=[x, y, z+.1], c=[1, 1, 1])]
    if tail: c.meta['lights'].append(dict(kind='beacon', p=list(tail), c=[1, .08, .04]))

# ------------------------------------------------------------------ bush plane
def bush():
    c = Craft('bush', 'Bush plane')
    c.fuselage([[-2.62, .17, -.22, .08, 2.2], [-2.54, .30, -.36, .19, 2.3], [-2.3, .40, -.47, .27, 2.6], [-1.7, .44, -.54, .34, 2.9], [-1.05, .47, -.57, .41, 3.1], [-.80, .48, -.58, .52, 3.2], [-.30, .50, -.60, 1.04, 3.8], [.2, .50, -.60, 1.08, 4.0], [.95, .49, -.57, 1.06, 3.9],
        [1.5, .42, -.46, .84, 3.4], [2.1, .34, -.33, .62, 3.0], [3.1, .21, -.13, .42, 2.8], [4.1, .09, .05, .31, 2.5], [4.42, .03, .13, .27, 2.2]], (-1.0, 1.1))
    w = [[0, -.74, 1.60, 1.10, .135, .024], [5.45, -.74, 1.60, 1.20, .135, .024]]
    c.wings('wing', w, ail=(3.05, 5.05, .74), flap=(.56, 2.98, .72), tip=.22)
    for sd, s in ((-1, 'L'), (1, 'R')):
        c.strut('strut'+s, (sd*.47, -.50, -.15), (sd*2.95, 1.10, -.42), .16); c.strut('strut'+s, (sd*.47, -.50, .18), (sd*2.95, 1.10, .38), .13); c.strut('strut'+s, (sd*1.75, .33, -.28), (sd*1.72, 1.06, -.30), .07)
        # triangular gear legs and fat tyres
        ax = vec(sd*1.02, -1.30, -.62); g = 'gear'+s
        c.strut(g, (sd*.43, -.50, -.95), ax, .11, .3); c.strut(g, (sd*.43, -.52, -.12), ax+vec(0, .03, .02), .10, .3); c.bar(g, (sd*.05, -.86, -.62), ax+vec(-sd*.06, .03, 0), .024); c.bar(g, (sd*.06, -.55, -.62), (sd*.05, -.86, -.62), .03)
        c.bar(g, ax-vec(sd*.06, 0, 0), ax+vec(sd*.24, 0, 0), .035); c.wheel(g, ax+vec(sd*.10, 0, 0), .42, .30, 26); c.ground(g, ax+vec(sd*.10, 0, 0), .42, True)
    c.bar('gearT', (0, .0, 4.05), (0, -.36, 4.42), .028, .02); c.strut('gearT', (0, .02, 3.75), (0, -.33, 4.40), .07); c.wheel('gearT', (0, -.44, 4.44), .13, .08, 16); c.ground('gearT', (0, -.44, 4.44), .13, steer=True)
    c.tailplane([[.0, 3.35, 1.12, .24, .08, 0], [1.25, 3.55, .95, .24, .08, 0], [1.62, 3.78, .66, .24, .08, 0]], elev=(.10, 1.5, .56), tip=.16)
    c.fin([[.12, 2.95, 1.55, 0, .07, 0], [.55, 3.45, 1.20, 0, .08, 0], [1.05, 3.72, .98, 0, .08, 0], [1.50, 4.02, .60, 0, .08, 0]], rud=(.16, 1.34, .55), tip=.20)
    for sd in (-1, 1): c.bar('stab'+('L' if sd < 0 else 'R'), (sd*.06, .95, 4.1), (sd*1.05, .25, 4.05), .010, n=6); c.bar('stab'+('L' if sd < 0 else 'R'), (sd*.12, .03, 3.9), (sd*1.05, .23, 4.0), .012, n=6)
    c.prop('prop', (0, -.07, -2.72), 1.06, 2, .19, (.16, .30)); c.bar('nose', (.20, -.46, -2.0), (.24, -.72, -1.86), .038); c.bar('nose', (-.20, -.46, -2.0), (-.24, -.72, -1.86), .038)
    c.bar('cabin', (0, 1.06, .6), (0, 1.5, .85), .012, .005, 6); c.bar('wingL', (-2.6, 1.05, -.6), (-2.6, .98, -1.05), .012, n=6)
    for sd in (-1, 1): c.blob('wing'+'LR'[sd > 0], (sd*1.6, 1.12, -.70), (.13, .06, .09), 12, 6)
    nav(c, 5.52, 1.20, -.25, (0, 1.52, 4.35))
    c.meta.update(eye=[-.2, .70, .18], hide=['cabin', 'tail', 'gear*', 'stab*', 'elev*', 'fin', 'rud'], points=[[0, 0, -2.6], [0, .2, 4.4], [-5.45, 1.2, 0], [5.45, 1.2, 0], [0, 1.5, 4.3], [0, -.6, 0]],
        specs=dict(mass=900, maxMass=1050, S=16.9, span=10.9, power=134000, stall=34, cruise=100, vne=133, climb=1300, ceiling=17000, flaps=[0, 20, 40, 50], tailwheel=True))
    return c
def bush_paint(b, M, out, v):
    p = Paint(b, (244, 190, 36)); f = p.fus; X, Y, Z = p.ax, p.y, p.z
    yc = .02+.10*smf(-1, 4, Z); zig = np.interp(Z, [-2.5, .55, .95, 1.25, 4.3], [-.10, .02, -.12, .14, .22]); p.put(BLACK, f*p.aa(.075-np.abs(Y-zig)*(1)+.02*smf(-1, -2.5, Z))); p.put(WHITE, f*p.aa(.014-np.abs(Y-zig-.115)))
    p.put((52, 54, 58), p.is_('nose')*p.aa(.27-X)*p.aa(Y-.12)*(p.ny > .5), MATTE)
    fr = p.is_('nose')*(Z < -2.50)
    for sx in (-1, 1): p.put(BLACK, fr*p.aa((1-np.hypot((p.x-sx*.19)/.085, (Y+.0)/.085))*.08), MATTE)
    p.put(BLACK, fr*p.aa((1-np.hypot(X/.10, (Y+.19)/.05))*.05), MATTE); wg = p.is_('wing*', 'ail*'); 
    p.put(BLACK, wg*p.aa(.05-np.abs(X-4.55))); p.put(BLACK, wg*p.aa(.02-np.abs(X-4.42))); ff = p.is_('fin', 'rud'); p.put(BLACK, ff*p.aa(.05-np.abs(Y-.95-(Z-4)*.2))); p.put(WHITE, ff*p.aa(.012-np.abs(Y-1.03-(Z-4)*.2)))
    p.put(BLACK, p.is_('stab*', 'elev*')*p.aa(.03-np.abs(X-1.2)))
    p.sides('BUSH 07', 1.55, 2.9, .22, .45, BLACK); p.decal('07', -4.1, -2.9, -.45, .35, BLACK, p.is_('wing*') & (p.ny > .5), p.x, -p.z)
    p.frames((-1.75, -.98, -.2, .55, 1.15, 1.7, 2.3, 2.9, 3.5), f); p.ln(Y+.02, p.is_('nose')*(Z > -2.3)); p.ribs(np.arange(.6, 5.3, .38), p.is_('wing*')); p.corrug(X, np.arange(.6, 5, .2), p.is_('ail*', 'flap*')); p.corrug(Y, np.arange(.3, 1.4, .16), p.is_('rud'))
    door = p.poly([(-.62, -.44), (.42, -.44), (.42, .96), (-.28, .96), (-.62, .46)]); p.ln(door, p.is_('cabin')*(X > .3), .0055)
    cab = f*(Z > -1.1)*(Z < 1.7)
    for q, r in (([(-.99, .46), (-.74, .42), (-.24, .92), (-.24, 1.3), (-1.3, 1.3)], 0), ([(-.56, .34), (-.50, .30), (.34, .30), (.37, .34), (.37, .88), (.33, .92), (-.16, .92)], .025), ([(.52, .34), (.94, .38), (.94, .86), (.52, .90)], .03), ([(1.08, .72), (1.55, .60), (1.55, 1.3), (1.08, 1.3)], 0)): p.glass(p.poly(q, r), cab)
    p.glass(p.poly([(-.18, -.34), (-.18, .34), (.50, .34), (.50, -.34)], 0, p.z, p.x), p.is_('cabin')*(p.ny > .7)*(Y > .9), .02)
    p.glass(1-np.hypot((X-1.6)/.10, (Y-1.12)/.05), p.is_('wing?')*(Z < -.72)*(np.abs(X-1.6) < .14), 0)
    p.put((60, 62, 66), p.is_('gear?')*(Y > -1.25), PAINT); p.wheels([(('gearL', 'gearR'), (1.12, -1.30, -.62), .42, .30), (('gearT',), (0, -.44, 4.44), .13, .08)], (70, 72, 76)); p.put((200, 202, 205), p.is_('strut*'), PAINT)
    p.props(M, hub=(200, 30, 26)); p.lamps(M); p.finish(out)

# ------------------------------------------------------------------ aerobatic biplane
def aero():
    c = Craft('aero', 'Aerobatic biplane')
    c.fuselage([[-2.34, .30, -.33, .27, 2.1], [-2.28, .40, -.43, .37, 2.1], [-2.05, .47, -.50, .43, 2.1], [-1.5, .50, -.54, .45, 2.2], [-.8, .47, -.56, .46, 2.4], [0, .44, -.55, .46, 2.5], [.8, .41, -.49, .46, 2.5], [1.5, .33, -.38, .42, 2.4], [2.4, .20, -.18, .32, 2.3], [3.05, .09, -.02, .25, 2.2], [3.28, .03, .06, .20, 2.2]], (-.95, 1.0), step=.10)
    c.canopy([[-.15, .05, .44, .46, 2], [.02, .22, .44, .62, 2], [.35, .29, .44, .82, 2], [.75, .29, .44, .86, 2], [1.2, .24, .43, .76, 2], [1.75, .12, .40, .54, 2], [2.0, .04, .36, .40, 2]])
    lo = [[0, -.42, .98, -.40, .14, 0], [2.72, -.42, .98, -.30, .14, 0]]; up = [[0, -.92, 1.00, 1.02, .14, 0], [2.95, -.66, .96, 1.04, .14, 0]]
    c.wings('wing', lo, ail=(.95, 2.5, .72), suffix='', tip=.16); c.wings('wing2', up, ail=(1.05, 2.72, .72), suffix='2', tip=.16)
    for sd, s in ((-1, 'L'), (1, 'R')):
        c.strut('strut'+s, (sd*2.02, -.30, .05), (sd*2.10, 1.0, -.30), .30, .14); c.strut('strut'+s, (sd*.36, .40, -.78), (sd*.62, .98, -.62), .09); c.strut('strut'+s, (sd*.36, .42, -.22), (sd*.62, .98, -.16), .09); c.bar('strut'+s, (sd*.40, -.36, -.1), (sd*2.02, .98, -.34), .009, n=5); c.bar('strut'+s, (sd*.62, .98, -.3), (sd*1.98, -.28, .02), .009, n=5)
        g = 'gear'+s; c.strut(g, (sd*.34, -.48, -.95), (sd*.86, -1.05, -.98), .16, .16); c.wheel(g, (sd*.90, -1.07, -.98), .20, .12, 20); c.blob(g, (sd*.90, -1.0, -.90), (.105, .16, .42), 16, 12, 2.3, lambda z: 1-.34*max(z, 0)**1.6); c.ground(g, (sd*.90, -1.07, -.98), .20, True)
    c.strut('gearT', (0, .0, 2.85), (0, -.24, 3.22), .07, .2); c.wheel('gearT', (0, -.27, 3.25), .08, .05, 14); c.ground('gearT', (0, -.27, 3.25), .08, steer=True)
    c.tailplane([[0, 2.45, .98, .20, .09, 0], [1.25, 2.72, .68, .20, .09, 0]], elev=(.08, 1.12, .50), tip=.14, gain=-.45); c.fin([[.14, 2.25, 1.10, 0, .08, 0], [.45, 2.50, 1.02, 0, .09, 0], [1.22, 2.92, .62, 0, .09, 0]], rud=(.10, 1.06, .46), tip=.16)
    for sd, s in ((-1, 'L'), (1, 'R')): c.bar('stab'+s, (0, .85, 2.9), (sd*.85, .21, 2.9), .007, n=5); c.bar('stab'+s, (0, -.02, 2.8), (sd*.85, .19, 2.9), .007, n=5)
    c.prop('prop', (0, -.03, -2.46), .98, 3, .17, (.24, .42)); c.bar('nose', (.14, -.50, -1.5), (.16, -.62, -1.2), .04); c.bar('nose', (-.14, -.50, -1.5), (-.16, -.62, -1.2), .04); nav(c, 2.98, 1.04, -.45, (0, 1.25, 3.15))
    c.meta.update(eye=[0, .68, .72], hide=['cabin', 'canopy', 'tail', 'gear*', 'stab*', 'elev*', 'fin', 'rud'], points=[[0, 0, -2.3], [0, .2, 3.3], [-2.95, 1, 0], [2.95, 1, 0], [-2.7, -.3, 0], [2.7, -.3, 0], [0, 1.2, 3.1]], guns=[[-.28, .46, -1.2], [.28, .46, -1.2]],
        specs=dict(mass=620, maxMass=740, S=11.0, span=5.9, power=194000, stall=52, cruise=150, vne=185, climb=2800, ceiling=20000, flaps=[0], gLimit=[-6, 7], tailwheel=True))
    return c
def aero_paint(b, M, out, v):
    enemy = v == 'scout'; A, B, D = ((84, 92, 70), (214, 92, 24), (34, 36, 34)) if enemy else ((196, 22, 30), (242, 243, 244), (22, 44, 104))
    p = Paint(b, A); f = p.fus; X, Y, Z = p.ax, p.y, p.z; w2, w1 = p.is_('wing2*', 'ail2*'), p.is_('wingL', 'wingR', 'ailL', 'ailR')
    if enemy:
        p.camo([(104, 108, 78), (62, 70, 58)], .9); p.put(B, f*p.aa(.20-np.abs(Z-1.95))); p.put(B, p.is_('nose')*p.aa(-2.0-Z)); p.put(B, (w1+w2)*p.aa(X-2.35)); p.put((150, 156, 150), (w1+w2)*(p.ny < -.3)*(X < 2.35))
        up = w2*(p.ny > .3); [p.badge('diamond', (B, D), p.x, Z, sx*1.55, -.25, .38, up) for sx in (-1, 1)]; [p.badge('diamond', (B, D), Z, Y, 1.35, .02, .26, f*(sx*p.x > 0)) for sx in (-1, 1)]; p.badge('diamond', (B, D), Z, Y, 3.0, .72, .22, p.is_('fin', 'rud'))
    else:
        a = np.arctan2(p.x, -(Z-.75)); ray = np.cos(a*9) > 0; top = w2*(p.ny > .2); d = np.hypot(p.x, Z-.75); p.put(B, top*p.aa(np.cos(a*9)*d*.11)*p.aa(d-.55))
        k = ((np.floor((p.x+20)/.28)+np.floor((Z+20)/.28)) % 2 > .5); p.put(B, (w1+w2)*(p.ny < -.2)*k*(X > .3)); p.put(D, (w1+w2)*(p.ny < -.2)*(~k)*(X > .3))
        yc = np.interp(Z, [-2.3, -.5, 3.2], [-.16, -.02, .20]); hw = np.interp(Z, [-2.3, -.5, 3.2], [.20, .14, .03]); p.put(B, f*p.aa(hw-np.abs(Y-yc))); p.put(D, f*p.aa(hw*.38-np.abs(Y-yc))); ff = p.is_('fin', 'rud')
        for i in range(4): p.put(B, ff*p.aa(.055-np.abs(Y-.42-i*.24-(Z-2.8)*.35)))
        p.put(B, p.is_('stab*', 'elev*')*p.aa(X-.85)); p.put(D, p.is_('stab*', 'elev*')*p.aa(.03-np.abs(X-.85))); p.sides('ACE 3', 1.25, 2.1, -.13, .06, B)
    p.put(BLACK, p.is_('nose')*(Z < -2.26)*p.aa(np.hypot(X, Y+.03)-.24)*p.aa(.34-np.hypot(X, Y+.03))*(X > .08), MATTE); p.put((40, 42, 46), p.is_('nose')*p.aa(.22-X)*(p.ny > .5)*(Z > -1.9), MATTE)
    p.frames((-1.95, -1.0, .1, 1.05, 1.7, 2.3), f); p.ribs(np.arange(.4, 2.8, .26), w1+w2); p.corrug(Y, np.arange(.2, 1.2, .13), p.is_('rud'))
    k = p.is_('canopy'); p.put(A, k); p.glass(p.poly([(-.06, .49), (.08, .47), (1.5, .47), (1.62, .50), (1.4, 1.2), (-.2, 1.2)]), k, .02); p.put(A, k*p.aa(.018-np.abs(Z-.22)), PAINT)
    p.wheels([(('gearL', 'gearR'), (.90, -1.07, -.98), .20, .12), (('gearT',), (0, -.27, 3.25), .08, .05)]); p.put(A, p.is_('gearL', 'gearR')*(Y > -1.06), PAINT); p.put((205, 207, 210), p.is_('strut*')*(X < 1.9)); p.put(A, p.is_('strut*')*(X > 1.9)); p.props(M, hub=B if not enemy else D); p.lamps(M); p.finish(out, 2048 if not v else 1024)

# ------------------------------------------------------------------ light twin and gunship
def twin():
    c = Craft('twin', 'Light twin')
    c.fuselage([[-3.55, .03, -.16, -.10, 2], [-3.45, .15, -.27, .02, 2.1], [-3.1, .31, -.41, .18, 2.3], [-2.5, .46, -.53, .34, 2.6], [-1.8, .57, -.61, .47, 2.8], [-1.5, .60, -.63, .58, 2.9], [-.75, .64, -.65, .98, 3.0], [-.2, .655, -.65, 1.05, 3.0], [1.2, .65, -.63, 1.04, 3.0], [2.0, .56, -.50, .92, 2.7], [2.9, .41, -.28, .74, 2.5], [4.0, .25, -.02, .57, 2.3], [5.0, .11, .18, .46, 2.1], [5.45, .03, .28, .40, 2]], (-1.7, 1.5), 60)
    w = [[0, -1.02, 2.35, -.42, .15, .022], [1.15, -.92, 2.05, -.34, .15, .022], [5.75, -.42, 1.10, .10, .12, .022]]
    c.wings('wing', w, ail=(3.75, 5.45, .74), flap=(.72, 3.68, .74), tip=.24)
    for i, sd in enumerate((-1, 1)):
        e, x = 'eng'+'LR'[i], sd*1.98
        c.body(e, [[-2.52, .20, -.22, .16, 2.1], [-2.44, .31, -.33, .24, 2.3], [-2.1, .40, -.42, .30, 2.6], [-1.3, .44, -.46, .32, 2.8], [-.4, .42, -.45, .29, 2.7], [.5, .33, -.36, .20, 2.5], [1.35, .15, -.16, .06, 2.2], [1.6, .03, -.06, .0, 2]], 36, .14, x, -.10)
        c.prop('prop'+str(i), (x, -.12, -2.64), 1.0, 3, .19, (.19, .40), turn=-sd); c.bar(e, (x+sd*.25, -.50, -1.2), (x+sd*.27, -.66, -.95), .045)
        c.leg('gear'+'LR'[i], (x, -.40, -.10), (x, -1.34, .02), .33, .20, r=.055, retract=((1, 0, 0), -1.52), door=[(x-.19, -.575, -.02), (x+.19, -.575, -.02), (x+.16, -.50, 1.05), (x-.16, -.50, 1.05)])
    c.leg('gearN', (0, -.38, -2.45), (0, -1.38, -2.60), .27, .16, r=.045, retract=((1, 0, 0), -1.62), door=[(-.13, -.56, -2.30), (.13, -.56, -2.30), (.13, -.63, -1.40), (-.13, -.63, -1.40)], brake=False, steer=True)
    c.tailplane([[0, 4.10, 1.30, .42, .10, 0], [2.15, 4.55, .78, .42, .09, 0]], elev=(.14, 2.0, .60), tip=.18); c.fin([[.42, 2.75, 2.55, 0, .05, 0], [.72, 3.55, 1.80, 0, .09, 0], [2.25, 4.72, .92, 0, .09, 0]], rud=(.50, 2.05, .62), tip=.18)
    c.bar('cabin', (0, 1.04, .4), (0, 1.36, .62), .014, .006, 6); c.strut('tail', (0, -.25, 2.2), (0, -.48, 2.45), .18, .12); nav(c, 5.80, .11, -.12, (0, 2.28, 5.2))
    # gunship fit: nose guns, roof turret, wing rockets. The game leaves these parts out of the civil version
    for sx in (-.16, .16): c.bar('arm_nose', (sx, -.20, -3.15), (sx, -.20, -4.05), .032, .026); c.bar('arm_nose', (sx, -.20, -3.2), (sx, -.20, -3.55), .055)
    c.blob('arm_nose', (0, -.34, -2.75), (.30, .24, .62), 20, 12); tc = (0, 1.02, 1.05); c.lathe('arm_turret', (0, 0, 0), [(0, .02), (.001, .46), (.09, .46), (.10, .40)], 24); n = len(c.V)-24*4
    for i in range(n, len(c.V)): X, Y, Z = c.V[i]; c.V[i] = (X+tc[0], Z+tc[1], Y+tc[2])
    c.blob('arm_turret', (tc[0], tc[1]+.08, tc[2]), (.38, .40, .38), 20, 12)
    for sx in (-.10, .10): c.bar('arm_gun', (sx, tc[1]+.24, tc[2]+.20), (sx, tc[1]+.24, tc[2]+1.15), .026, .022)
    c.moves('arm_turret', turret=[*tc], yaw=[-3.14, 3.14]); c.moves('arm_gun', turret=[tc[0], tc[1]+.24, tc[2]+.1], yaw=[-3.14, 3.14], pitch=[-.1, 1.3])
    for sd in (-1, 1):
        x = sd*3.3; c.strut('arm_pods', (x, -.18, -.35), (x, -.40, -.35), .40, .16); c.lathe('arm_pods', (x, -.56, -.25), [(-.80, .10), (-.76, .17), (-.5, .19), (.5, .19), (.78, .12), (.80, .05)], 18)
    c.meta['optional'] = ['arm_nose', 'arm_turret', 'arm_gun', 'arm_pods']
    c.meta.update(eye=[-.27, .66, -.35], hide=['cabin', 'tail', 'gear*', 'stab*', 'elev*', 'fin', 'rud', 'arm_turret', 'arm_gun'], points=[[0, 0, -3.5], [0, .3, 5.4], [-5.75, .1, 0], [5.75, .1, 0], [0, 2.2, 5.2], [-1.98, 0, -2.6], [1.98, 0, -2.6]], guns=[[-.16, -.2, -4.05], [.16, -.2, -4.05]],
        specs=dict(mass=2150, maxMass=2500, S=18.5, span=11.5, power=2*224000, stall=66, cruise=190, vne=226, climb=1750, ceiling=25000, flaps=[0, 15, 35], retract=True))
    return c
def twin_paint(b, M, out, v):
    gun = v == 'gunship'; p = Paint(b, (96, 104, 84) if gun else WHITE); f = p.fus; X, Y, Z = p.ax, p.y, p.z; N, T = (20, 42, 92), (22, 150, 168); w = p.is_('wing?', 'ail?', 'flap?'); e = p.is_('engL', 'engR'); ex = np.abs(X-1.98)
    if gun:
        O = (214, 92, 24); p.camo([(122, 116, 82), (70, 80, 66)], 1.5); p.put((150, 158, 160), (f+w+e+p.is_('stab*', 'elev*'))*p.aa(-p.ny*.3-.12, .05)); p.put(O, f*p.aa(.20-np.abs(Z-3.1))); p.put(O, w*p.aa(X-5.1)); p.put(O, e*p.aa(-2.15-Z))
        [p.badge('diamond', (O, BLACK), p.x, Z, sx*4.25, .15, .48, w*(np.abs(p.ny) > .3)) for sx in (-1, 1)]; [p.badge('diamond', (O, BLACK), Z, Y, 2.25, .32, .34, f*(sx*p.x > 0)) for sx in (-1, 1)]; p.badge('diamond', (O, BLACK), Z, Y, 4.95, 1.35, .34, p.is_('fin', 'rud'))
    else:
        yc = np.interp(Z, [-3.5, -1.5, 1.5, 5.4], [-.20, -.06, .05, .40]); d = Y-yc; p.put(N, f*p.aa(-d-.0)*p.aa(d+.26-.14*smf(1, 5, Z))); p.put(T, f*p.aa(.030-np.abs(d-.07))); p.put(T, f*p.aa(.012-np.abs(d-.14))); q = Y+.10; p.put(N, e*p.aa(.10-np.abs(q+.03))); p.put(T, e*p.aa(.018-np.abs(q-.115)))
        ff = p.is_('fin', 'rud'); k = Y-1.05-(Z-4.5)*.55; p.put(N, ff*p.aa(k)); p.put(T, ff*p.aa(.05-np.abs(k+.10))); p.put(N, w*p.aa(X-5.15-(Z*.2))); p.put(T, w*p.aa(.035-np.abs(X-5.04-Z*.2))); p.sides('TW-07', 2.35, 3.9, .33, .54, N)
        p.put(STEEL, w*p.aa(.035-np.abs(Z-np.interp(X, [0, 1.15, 5.75], [-1.02, -.92, -.42])))*(X > .6), METAL)
    p.put((44, 46, 50), p.is_('nose')*p.aa(.34-X)*(p.ny > .4)*p.aa(Z+2.9), MATTE); p.put((44, 46, 50), e*(p.x*np.sign(p.x) < 1.98)*(p.ny > .35)*(Z < -.9), MATTE)
    for s in (-.17, .17): p.put(BLACK, e*(Z < -2.40)*p.aa((1-np.hypot((X-1.98-s)/.075, (Y+.11)/.10))*.07), MATTE)
    p.frames((-3.1, -2.4, -1.7, -.9, .0, .9, 1.7, 2.5, 3.3, 4.1, 4.8), f); p.ln(Y+.12, f*(Z < -1.7)); p.frames((-2.1, -1.2, -.3, .5), e); p.ln(Y-.06, e); p.ribs(np.arange(.9, 5.6, .46), p.is_('wing?')); p.corrug(Y, np.arange(.6, 2.1, .2), p.is_('rud')); door = p.poly([(-.55, -.42), (.20, -.42), (.20, .84), (-.35, .84), (-.55, .5)]); p.ln(door, p.is_('cabin')*(p.x > .3), .006)
    cab = f*(Z > -1.9)*(Z < 2.0); fc = (70, 74, 70) if gun else (196, 199, 204)
    p.glass(np.minimum(p.poly([(-1.62, .56), (-1.38, .48), (-.72, .80), (-.80, 1.4), (-2, 1.4)]), X-.022), cab, .03, fc)
    for a, d in ((-.68, -.02), (.10, .60), (.72, 1.20), (1.32, 1.74)): h = .80-.10*max(0, a-1); p.glass(p.poly([(a+.03, .36), (d-.03, .36), (d-.03, h), (a+.03+(.18 if a < -.5 else 0), h)], .03), cab*(X > .25), .025, fc)
    a = p.is_('arm_*'); p.put((58, 60, 62), a, MATTE); p.glass(.33-np.abs(0*Y)-np.maximum(0, 1.13-Y), p.is_('arm_turret')*(Y > 1.13), 0); p.put((70, 74, 70), p.is_('arm_turret')*(Y > 1.13)*(np.abs(np.sin(np.arctan2(p.x, Z-1.05)*3)) < .10), PAINT); p.put((170, 60, 24), p.is_('arm_pods')*p.aa(-.92-Z), PAINT)
    for s in ((1.98, .30, .5, .19),): p.put(BLACK, e*(p.ny < -.2)*p.aa(.13-ex)*p.aa(.42-np.abs(Z-.45)), MATTE)
    p.put(BLACK, p.is_('nose')*(p.ny < -.5)*p.aa(.10-X)*p.aa(.40-np.abs(Z+1.95)), MATTE); p.wheels([(('gearL', 'gearR'), (1.98, -1.34, .02), .33, .20), (('gearN',), (0, -1.38, -2.60), .27, .16)]); p.put((196, 198, 201), p.is_('gear?')*(Y > -1.0)*(p.M > 200), PAINT); p.put(p.C[0, 0]*0+np.array((150, 158, 160) if gun else WHITE), p.is_('gear?')*(np.abs(p.nz) > .8)*(Y < -.45)*(X*0+1)*0)
    p.props(M, hub=(214, 92, 24) if gun else N); p.lamps(M); p.finish(out, 2048 if not v else 1024)

PLANES = dict(bush=(bush, bush_paint, ['']), aero=(aero, aero_paint, ['', 'scout']), twin=(twin, twin_paint, ['', 'gunship']))
