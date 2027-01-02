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
        [1.5, .42, -.46, .84, 3.4], [2.1, .34, -.33, .62, 3.0], [3.1, .21, -.13, .42, 2.8], [4.1, .09, .05, .31, 2.5], [4.42, .03, .13, .27, 2.2]], (-1.0, 1.1), pit=(-.94, 99))
    w = [[0, -.74, 1.60, 1.10, .135, .024], [5.45, -.74, 1.60, 1.20, .135, .024]]
    c.wings('wing', w, ail=(3.05, 5.05, .74), flap=(.56, 2.98, .72), tip=.22, root=.47)
    for sd, s in ((-1, 'L'), (1, 'R')):
        c.strut('strut'+s, (sd*.33, -.50, -.15), (sd*2.95, 1.10, -.42), .16); c.strut('strut'+s, (sd*.33, -.50, .18), (sd*2.95, 1.155, .36), .13); c.strut('strut'+s, (sd*1.75, .36, -.29), (sd*1.72, 1.08, -.30), .07)
        # triangular gear legs and fat tyres
        ax = vec(sd*1.02, -1.30, -.62); g = 'gear'+s
        c.strut(g, (sd*.31, -.46, -.95), ax, .11, .3); c.strut(g, (sd*.33, -.50, -.12), ax+vec(0, .03, .02), .10, .3); c.bar(g, (sd*.05, -.86, -.62), ax+vec(-sd*.06, .03, 0), .024); c.bar(g, (sd*.06, -.55, -.62), (sd*.05, -.86, -.62), .03)
        c.bar(g, ax-vec(sd*.06, 0, 0), ax+vec(sd*.24, 0, 0), .035); c.wheel(g, ax+vec(sd*.10, 0, 0), .42, .30, 26); c.ground(g, ax+vec(sd*.10, 0, 0), .42, True)
    c.bar('gearT', (0, .12, 3.98), (0, -.36, 4.42), .028, .02); c.strut('gearT', (0, .09, 3.72), (0, -.33, 4.40), .07); c.wheel('gearT', (0, -.44, 4.44), .13, .08, 16); c.ground('gearT', (0, -.44, 4.44), .13, steer=True)
    c.tailplane([[.0, 3.35, 1.12, .24, .08, 0], [1.25, 3.55, .95, .24, .08, 0], [1.62, 3.78, .66, .24, .08, 0]], elev=(.28, 1.5, .56), tip=.16, stub=True)
    c.fin([[.12, 2.95, 1.55, 0, .07, 0], [.55, 3.45, 1.20, 0, .08, 0], [1.05, 3.72, .98, 0, .08, 0], [1.50, 4.02, .60, 0, .08, 0]], rud=(.16, 1.34, .55), tip=.20, stub=True)
    for sd in (-1, 1): c.bar('stab'+('L' if sd < 0 else 'R'), (0, .95, 4.1), (sd*1.05, .25, 4.0), .010, n=6); c.bar('stab'+('L' if sd < 0 else 'R'), (0, .09, 3.9), (sd*1.05, .23, 3.95), .012, n=6)
    c.prop('prop', (0, -.07, -2.72), 1.06, 2, .19, (.16, .30)); c.bar('nose', (.20, -.46, -2.0), (.24, -.72, -1.86), .038); c.bar('nose', (-.20, -.46, -2.0), (-.24, -.72, -1.86), .038)
    c.bar('cabin', (0, 1.06, .6), (0, 1.5, .85), .012, .005, 6); c.bar('wingL', (-2.6, 1.13, -.42), (-2.6, 1.0, -.60), .010, n=6); c.bar('wingL', (-2.6, 1.0, -.57), (-2.6, 1.0, -1.05), .012, n=6)
    for sd in (-1, 1): c.blob('wing'+'LR'[sd > 0], (sd*1.6, 1.12, -.70), (.13, .06, .09), 12, 6)
    nav(c, 5.52, 1.20, -.25, (0, 1.52, 4.35))
    c.meta.update(eye=[-.2, .70, .18], hide=['noseC', 'cabinC', 'tail', 'gear*', 'stab*', 'elev*', 'fin', 'rud'], points=[[0, 0, -2.6], [0, .2, 4.4], [-5.45, 1.2, 0], [5.45, 1.2, 0], [0, 1.5, 4.3], [0, -.6, 0]],
        specs=dict(mass=900, maxMass=1050, S=16.9, span=10.9, power=134000, stall=34, cruise=100, vne=133, climb=1300, ceiling=17000, flaps=[0, 20, 40, 50], tailwheel=True))
    return c
def bush_paint(b, M, out, v):
    p = Paint(b, (244, 190, 36)); f = p.fus; X, Y, Z = p.ax, p.y, p.z
    yc = .02+.10*smf(-1, 4, Z); zig = np.interp(Z, [-2.5, .55, .95, 1.25, 4.3], [-.10, .02, -.12, .14, .22]); p.put(BLACK, f*p.aa(.075-np.abs(Y-zig)*(1)+.02*smf(-1, -2.5, Z))); p.put(WHITE, f*p.aa(.014-np.abs(Y-zig-.115)))
    p.put((52, 54, 58), f*p.aa(.27-X)*p.aa(Y-.12)*(p.ny > .3)*p.aa(-1.03-Z), MATTE)
    fr = p.is_('nose')*(Z < -2.50)
    for sx in (-1, 1): p.put(BLACK, fr*p.aa((1-np.hypot((p.x-sx*.19)/.085, (Y+.0)/.085))*.08), MATTE)
    p.put(BLACK, fr*p.aa((1-np.hypot(X/.10, (Y+.19)/.05))*.05), MATTE); wg = p.is_('wing*', 'ail*'); 
    p.put(BLACK, wg*p.aa(.05-np.abs(X-4.55))); p.put(BLACK, wg*p.aa(.02-np.abs(X-4.42))); ff = p.is_('fin', 'rud'); p.put(BLACK, ff*p.aa(.05-np.abs(Y-.95-(Z-4)*.2))); p.put(WHITE, ff*p.aa(.012-np.abs(Y-1.03-(Z-4)*.2)))
    p.put(BLACK, p.is_('stab*', 'elev*')*p.aa(.03-np.abs(X-1.2)))
    p.sides('BUSH 07', 1.42, 2.42, .335, .505, BLACK); p.decal('07', -4.1, -2.9, -.45, .35, BLACK, p.is_('wing*') & (p.ny > .5), p.x, -p.z)
    p.frames((-1.75, -.98, -.2, .55, 1.15, 1.7, 2.3, 2.9, 3.5), f); p.ln(Y+.02, p.is_('nose')*(Z > -2.3)); p.ribs(np.arange(.6, 5.3, .38), p.is_('wing*')); p.corrug(X, np.arange(.6, 5, .2), p.is_('ail*', 'flap*')); p.corrug(Y, np.arange(.3, 1.4, .16), p.is_('rud'))
    door = p.poly([(-.62, -.44), (.42, -.44), (.42, .96), (-.28, .96), (-.62, .46)]); p.ln(door, p.is_('cabin')*(X > .3), .0055)
    cab = f*(Z > -1.1)*(Z < 1.7)
    for q, r in (([(-.99, .46), (-.74, .42), (-.24, .92), (-.24, 1.3), (-1.3, 1.3)], 0), ([(-.56, .34), (-.50, .30), (.34, .30), (.37, .34), (.37, .88), (.33, .92), (-.16, .92)], .025), ([(.52, .34), (.94, .38), (.94, .86), (.52, .90)], .03), ([(1.08, .72), (1.55, .60), (1.55, 1.3), (1.08, 1.3)], 0)): p.glass(p.poly(q, r), cab)
    p.glass(p.poly([(-.18, -.34), (-.18, .34), (.50, .34), (.50, -.34)], 0, p.z, p.x), p.is_('cabin')*(p.ny > .7)*(Y > .9), .02)
    p.put((226, 234, 238), p.is_('wing?')*p.aa((1.05-np.sqrt(((X-1.6)/.13)**2+((Y-1.12)/.06)**2+((Z+.70)/.09)**2))*.07), GLASS); [p.pipe((sx*.20, -.46, -2.0), (sx*.24, -.72, -1.86), .038, 'nose') for sx in (-1, 1)]
    p.gear((60, 62, 66), (112, 114, 118)); p.put((200, 202, 205), p.is_('strut*'), PAINT)
    p.props(M, hub=(200, 30, 26)); p.lamps(M); p.finish(out)

# ------------------------------------------------------------------ aerobatic biplane
def aero():
    c = Craft('aero', 'Aerobatic biplane')
    c.fuselage([[-2.34, .30, -.33, .27, 2.1], [-2.28, .40, -.43, .37, 2.1], [-2.05, .47, -.50, .43, 2.1], [-1.5, .50, -.54, .45, 2.2], [-.8, .47, -.56, .46, 2.4], [0, .44, -.55, .46, 2.5], [.8, .41, -.49, .46, 2.5], [1.5, .33, -.38, .42, 2.4], [2.4, .20, -.18, .32, 2.3], [3.05, .09, -.02, .25, 2.2], [3.28, .03, .06, .20, 2.2]], (-.95, 1.27), step=.10, pit=(0., 1.16, 'open'))
    c.canopy([[-.15, .05, .44, .46, 2], [.02, .22, .44, .62, 2], [.35, .29, .44, .82, 2], [.75, .29, .44, .86, 2], [1.2, .24, .43, .76, 2], [1.75, .12, .40, .52, 2], [2.1, .03, .28, .33, 2]])
    lo = [[0, -.42, .98, -.40, .14, 0], [2.72, -.42, .98, -.30, .14, 0]]; up = [[0, -.92, 1.00, 1.02, .14, 0], [2.95, -.66, .96, 1.04, .14, 0]]
    c.wings('wing', lo, ail=(.95, 2.5, .72), suffix='', tip=.16, root=.36); c.wings('wing2', up, ail=(1.05, 2.72, .72), suffix='2', tip=.16)
    for sd, s in ((-1, 'L'), (1, 'R')):
        c.strut('strut'+s, (sd*2.02, -.32, .05), (sd*2.10, 1.03, -.30), .30, .14); c.strut('strut'+s, (sd*.27, .33, -.78), (sd*.62, 1.02, -.62), .09); c.strut('strut'+s, (sd*.27, .33, -.22), (sd*.62, 1.03, -.20), .09); c.bar('strut'+s, (sd*.33, -.34, -.1), (sd*2.02, 1.02, -.34), .009, n=5); c.bar('strut'+s, (sd*.62, 1.02, -.3), (sd*1.98, -.32, .02), .009, n=5)
        g = 'gear'+s; c.strut(g, (sd*.26, -.42, -.95), (sd*.86, -1.05, -.98), .16, .16); c.wheel(g, (sd*.90, -1.07, -.98), .20, .12, 20); c.blob('pant'+s, (sd*.90, -1.0, -.90), (.105, .175, .42), 20, 14, 2.3, lambda z: 1-.34*max(z, 0)**1.6); c.ground(g, (sd*.90, -1.07, -.98), .20, True)
    c.strut('gearT', (0, .06, 2.82), (0, -.24, 3.22), .07, .2); c.wheel('gearT', (0, -.27, 3.25), .08, .05, 14); c.ground('gearT', (0, -.27, 3.25), .08, steer=True)
    c.tailplane([[0, 2.45, .98, .20, .09, 0], [1.25, 2.72, .68, .20, .09, 0]], elev=(.27, 1.12, .50), tip=.14, gain=-.45, stub=True); c.fin([[.14, 2.25, 1.10, 0, .08, 0], [.45, 2.50, 1.02, 0, .09, 0], [1.22, 2.92, .62, 0, .09, 0]], rud=(.14, 1.06, .46), tip=.16, stub=True)
    for sd, s in ((-1, 'L'), (1, 'R')): c.bar('stab'+s, (0, .85, 2.9), (sd*.85, .21, 2.9), .007, n=5); c.bar('stab'+s, (0, -.02, 2.8), (sd*.85, .19, 2.9), .007, n=5)
    c.prop('prop', (0, -.03, -2.46), .98, 3, .17, (.24, .42)); c.bar('nose', (.14, -.50, -1.5), (.16, -.62, -1.2), .04); c.bar('nose', (-.14, -.50, -1.5), (-.16, -.62, -1.2), .04); nav(c, 2.98, 1.04, -.45, (0, 1.25, 3.15))
    for sx in (-.19, .19): c.bar('arm_guns', (sx, .415, -.66), (sx, .445, -1.20), .034, .034, 10); c.bar('arm_guns', (sx, .445, -1.15), (sx, .445, -1.92), .019, .016, 10)     # the scout's two guns lie on the cowl and are timed to miss the blades
    c.meta.update(optional=['arm_guns'], armed=['scout'])
    c.meta.update(eye=[0, .68, .72], hide=['noseC', 'cabinC', 'canopy', 'wingC', 'gear*', 'pant*'], points=[[0, 0, -2.3], [0, .2, 3.3], [-2.95, 1, 0], [2.95, 1, 0], [-2.7, -.3, 0], [2.7, -.3, 0], [0, 1.2, 3.1]], guns=[[-.19, .445, -1.94], [.19, .445, -1.94]],
        specs=dict(mass=620, maxMass=740, S=11.0, span=5.9, power=194000, stall=52, cruise=150, vne=185, climb=2800, ceiling=20000, flaps=[0], gLimit=[-6, 7], tailwheel=True))
    return c
def aero_paint(b, M, out, v):
    enemy = v == 'scout'; A, B, D = ((84, 92, 70), (214, 92, 24), (34, 36, 34)) if enemy else ((196, 22, 30), (242, 243, 244), (22, 44, 104))
    p = Paint(b, A); f = p.fus; X, Y, Z = p.ax, p.y, p.z; w2, w1 = p.is_('wing2*', 'ail2*'), p.is_('wingL', 'wingR', 'wingC', 'ailL', 'ailR')
    if enemy:
        p.camo([(104, 108, 78), (62, 70, 58)], .9); p.put(B, f*p.aa(.20-np.abs(Z-1.95))); p.put(B, p.is_('nose')*p.aa(-2.0-Z)); p.put(B, (w1+w2)*p.aa(X-2.35)); p.put((150, 156, 150), (w1+w2)*(p.ny < -.3)*(X < 2.35))
        up = w2*(p.ny > .3); [p.badge('diamond', (B, D), p.x, Z, sx*1.55, -.25, .38, up) for sx in (-1, 1)]; [p.badge('diamond', (B, D), Z, Y, 1.35, .02, .26, f*(sx*p.x > 0)) for sx in (-1, 1)]; p.badge('diamond', (B, D), Z, Y, 3.0, .72, .22, p.is_('fin', 'rud'))
    else:
        a = np.arctan2(p.x, -(Z-.75)); ray = np.cos(a*9) > 0; top = w2*(p.ny > .2); d = np.hypot(p.x, Z-.75); p.put(B, top*p.aa(np.cos(a*9)*d*.11)*p.aa(d-.55))
        k = ((np.floor((p.x+20)/.28)+np.floor((Z+20)/.28)) % 2 > .5); p.put(B, (w1+w2)*(p.ny < -.2)*k); p.put(D, (w1+w2)*(p.ny < -.2)*(~k))
        yc = np.interp(Z, [-2.3, -.5, 3.2], [-.16, -.02, .20]); hw = np.interp(Z, [-2.3, -.5, 3.2], [.20, .14, .03]); p.put(B, f*p.aa(hw-np.abs(Y-yc))); p.put(D, f*p.aa(hw*.38-np.abs(Y-yc))); ff = p.is_('fin', 'rud')
        for i in range(4): p.put(B, ff*p.aa(.055-np.abs(Y-.42-i*.24-(Z-2.8)*.35)))
        p.put(B, p.is_('stab*', 'elev*')*p.aa(X-.85)); p.put(D, p.is_('stab*', 'elev*')*p.aa(.03-np.abs(X-.85))); p.sides('ACE 3', 1.14, 1.90, -.215, -.045, B)
    p.put(BLACK, p.is_('nose')*(Z < -2.26)*p.aa(np.hypot(X, Y+.03)-.24)*p.aa(.34-np.hypot(X, Y+.03))*p.aa(X-.08), MATTE); p.put((40, 42, 46), f*p.aa(.22-X)*(p.ny > .3)*(Y > .2)*p.aa(Z+1.95)*p.aa(-.18-Z), MATTE); [p.pipe((sx*.14, -.50, -1.5), (sx*.16, -.62, -1.2), .04, 'nose') for sx in (-1, 1)]; p.put((48, 50, 53), p.is_('arm_guns'), METAL)
    p.frames((-1.95, -1.0, .1, 1.05, 1.7, 2.3), f); p.ribs(np.arange(.4, 2.8, .26), w1+w2); p.corrug(Y, np.arange(.2, 1.2, .13), p.is_('rud'))
    k = p.is_('canopy'); p.put(A, k); p.glass(p.poly([(-.06, .49), (.08, .47), (1.5, .47), (1.62, .50), (1.4, 1.2), (-.2, 1.2)]), k, .02); p.put(A, k*p.aa(.018-np.abs(Z-.22)), PAINT)
    p.gear(A); p.put(A, p.is_('pant?')); p.put((205, 207, 210), p.is_('strut*')*(X < 1.9)); p.put(A, p.is_('strut*')*(X > 1.9)); p.props(M, hub=B if not enemy else D); p.lamps(M); p.finish(out, 2048 if not v else 1024)

# ------------------------------------------------------------------ light twin and gunship
def twin():
    c = Craft('twin', 'Light twin')
    c.fuselage([[-3.55, .03, -.16, -.10, 2], [-3.45, .15, -.27, .02, 2.1], [-3.1, .31, -.41, .18, 2.3], [-2.5, .46, -.53, .34, 2.6], [-1.8, .57, -.61, .47, 2.8], [-1.5, .60, -.63, .58, 2.9], [-.75, .64, -.65, .98, 3.0], [-.2, .655, -.65, 1.05, 3.0], [1.2, .65, -.63, 1.04, 3.0], [2.0, .56, -.50, .92, 2.7], [2.9, .41, -.28, .74, 2.5], [4.0, .25, -.02, .57, 2.3], [5.0, .11, .18, .46, 2.1], [5.45, .03, .28, .40, 2]], (-1.7, 1.5), 60, pit=(-1.88, 99))
    w = [[0, -1.02, 2.35, -.42, .15, .022], [1.15, -.92, 2.05, -.34, .15, .022], [5.75, -.42, 1.10, .10, .12, .022]]
    c.wings('wing', w, ail=(3.75, 5.45, .74), flap=[(.72, 1.52, .74), (2.44, 3.68, .74)], tip=.24, root=.62)
    for i, sd in enumerate((-1, 1)):
        e, x = 'eng'+'LR'[i], sd*1.98
        c.body(e, [[-2.52, .20, -.22, .16, 2.1], [-2.44, .31, -.33, .24, 2.3], [-2.1, .40, -.42, .30, 2.6], [-1.3, .44, -.46, .32, 2.8], [-.4, .42, -.48, .29, 2.7], [.5, .36, -.48, .22, 2.6], [1.1, .27, -.42, .17, 2.5], [1.65, .13, -.24, .08, 2.2], [2.0, .03, -.10, .0, 2]], 36, .14, x, -.10)
        c.prop('prop'+str(i), (x, -.12, -2.64), 1.0, 3, .19, (.19, .40), turn=-sd); c.bar(e, (x+sd*.25, -.50, -1.2), (x+sd*.27, -.66, -.95), .045)
        c.leg('gear'+'LR'[i], (x, -.40, -.10), (x, -1.38, .02), .27, .17, r=.05, retract=((1, 0, 0), -1.62)); c.doors('door'+'LR'[i], (x-.17, x+.17), (-.24, 1.13), ('eng?',))
    c.leg('gearN', (0, -.36, -2.45), (0, -1.43, -2.58), .22, .14, r=.042, retract=((1, 0, 0), -1.74), brake=False, steer=True); c.doors('doorN', (-.14, .14), (-2.62, -1.14), ('nose', 'cabin'))
    c.tailplane([[0, 4.10, 1.30, .42, .10, 0], [2.15, 4.55, .78, .42, .09, 0]], elev=(.14, 2.0, .60), tip=.18, stub=True); c.fin([[.40, 2.75, 2.55, 0, .05, 0], [.66, 3.50, 1.84, 0, .09, 0], [2.25, 4.72, .92, 0, .09, 0]], rud=(.66, 2.05, .62), tip=.18)
    c.bar('cabinC', (0, .96, -.52), (0, 1.34, -.28), .014, .006, 6); c.strut('tail', (0, -.25, 2.2), (0, -.48, 2.45), .18, .12); nav(c, 5.80, .11, -.12, (0, 2.28, 5.2))
    # gunship fit: nose guns, roof turret, wing rockets. The game leaves these parts out of the civil version
    for sx in (-.16, .16): c.bar('arm_nose', (sx, -.20, -3.15), (sx, -.20, -4.05), .032, .026); c.bar('arm_nose', (sx, -.20, -3.2), (sx, -.20, -3.55), .055)
    c.blob('arm_nose', (0, -.34, -3.02), (.28, .22, .38), 20, 12); tc = (0, 1.02, 1.05); c.spin('arm_turret', tc, [(-.20, .47), (.07, .47), (.09, .455), (.10, .40)], 32)       # the ring reaches down into the rounded roof
    c.blob('arm_turret', (tc[0], tc[1]+.08, tc[2]), (.38, .40, .38), 20, 12)
    for sx in (-.10, .10): c.bar('arm_gun', (sx, tc[1]+.24, tc[2]+.20), (sx, tc[1]+.24, tc[2]+1.15), .026, .022)
    c.moves('arm_turret', turret=[*tc], yaw=[-3.14, 3.14]); c.moves('arm_gun', turret=[tc[0], tc[1]+.24, tc[2]+.1], yaw=[-3.14, 3.14], pitch=[-.1, 1.3])
    for sd in (-1, 1):
        x = sd*3.3; c.strut('arm_pod'+'LR'[sd > 0], (x, -.18, -.35), (x, -.40, -.35), .40, .16); c.lathe('arm_pod'+'LR'[sd > 0], (x, -.56, -.25), [(-.80, .165), (-.78, .185), (-.5, .19), (.5, .19), (.78, .12), (.80, .05)], 24)
    c.meta.update(optional=['arm_nose', 'arm_turret', 'arm_gun', 'arm_podL', 'arm_podR'], armed=['gunship'])
    c.meta.update(eye=[-.27, .66, -.35], hide=['noseC', 'cabinC', 'wingC', 'tail', 'gear*', 'door*', 'stab*', 'elev*', 'fin', 'rud', 'arm_turret', 'arm_gun'], points=[[0, 0, -3.5], [0, .3, 5.4], [-5.75, .1, 0], [5.75, .1, 0], [0, 2.2, 5.2], [-1.98, 0, -2.6], [1.98, 0, -2.6]], guns=[[-.16, -.2, -4.05], [.16, -.2, -4.05]],
        specs=dict(mass=2150, maxMass=2500, S=18.5, span=11.5, power=2*224000, stall=66, cruise=190, vne=226, climb=1750, ceiling=25000, flaps=[0, 15, 35], retract=True))
    return c
def twin_paint(b, M, out, v):
    gun = v == 'gunship'; p = Paint(b, (96, 104, 84) if gun else WHITE); f = p.fus; X, Y, Z = p.ax, p.y, p.z; N, T = (20, 42, 92), (22, 150, 168); w = p.is_('wing?', 'ail?', 'flap*'); e = p.is_('engL', 'engR'); ex = np.abs(X-1.98)
    if gun:
        O = (214, 92, 24); p.camo([(122, 116, 82), (70, 80, 66)], 1.5); p.put((150, 158, 160), (f+w+e+p.is_('stab*', 'elev*'))*p.aa(-p.ny*.3-.12, .05)); p.put(O, f*p.aa(.20-np.abs(Z-3.1))); p.put(O, w*p.aa(X-5.1)); p.put(O, e*p.aa(-2.15-Z))
        [p.badge('diamond', (O, BLACK), p.x, Z, sx*4.25, .15, .48, w*(np.abs(p.ny) > .3)) for sx in (-1, 1)]; [p.badge('diamond', (O, BLACK), Z, Y, 2.25, .32, .34, f*(sx*p.x > 0)) for sx in (-1, 1)]; p.badge('diamond', (O, BLACK), Z, Y, 4.95, 1.35, .34, p.is_('fin', 'rud'))
    else:
        yc = np.interp(Z, [-3.5, -1.5, 1.5, 5.4], [-.20, -.06, .05, .40]); d = Y-yc; p.put(N, f*p.aa(-d-.0)*p.aa(d+.26-.14*smf(1, 5, Z))); p.put(T, f*p.aa(.030-np.abs(d-.07))*p.aa(3.6-Z)); p.put(T, f*p.aa(.012-np.abs(d-.14))*p.aa(3.6-Z)); q = Y+.10; p.put(N, e*p.aa(.10-np.abs(q+.03))); p.put(T, e*p.aa(.018-np.abs(q-.115)))
        ff = p.is_('fin', 'rud'); k = Y-1.05-(Z-4.5)*.55; p.put(N, ff*p.aa(k)); p.put(T, ff*p.aa(.05-np.abs(k+.10))); p.put(N, w*p.aa(X-5.15-(Z*.2))); p.put(T, w*p.aa(.035-np.abs(X-5.04-Z*.2))); p.sides('TW-07', 2.35, 3.9, .365, .565, N)
        p.put(STEEL, w*p.aa(.035-np.abs(Z-np.interp(X, [0, 1.15, 5.75], [-1.02, -.92, -.42])))*(X > .6), METAL)
    p.put((44, 46, 50), f*p.aa(.30-X)*(p.ny > .3)*(Y > .1)*p.aa(Z+2.9)*p.aa(-1.72-Z), MATTE); p.put((44, 46, 50), e*p.aa(1.97-X)*p.aa(Y-.06)*p.aa(-.95-Z)*p.aa(Z+2.34), MATTE)
    for s in (-.17, .17): p.put(BLACK, e*(Z < -2.40)*p.aa((1-np.hypot((X-1.98-s)/.075, (Y+.11)/.10))*.07), MATTE)
    p.frames((-3.1, -2.4, -1.7, -.9, .0, .9, 1.7, 2.5, 3.3, 4.1, 4.8), f); p.ln(Y+.12, f*(Z < -1.7)); p.frames((-2.1, -1.2, -.3, .5), e); p.ln(Y-.06, e); p.ribs(np.arange(.9, 5.6, .46), p.is_('wing?')); p.corrug(Y, np.arange(.6, 2.1, .2), p.is_('rud')); door = p.poly([(-.55, -.42), (.20, -.42), (.20, .84), (-.35, .84), (-.55, .5)]); p.ln(door, p.is_('cabin')*(p.x > .3), .006)
    cab = f*(Z > -1.9)*(Z < 2.0); fc = (70, 74, 70) if gun else (196, 199, 204)
    p.glass(np.minimum(p.poly([(-1.62, .56), (-1.38, .48), (-.72, .80), (-.80, 1.4), (-2, 1.4)]), X-.022), cab, .03, fc)
    for a, d in ((-.68, -.02), (.10, .60), (.72, 1.20), (1.32, 1.74)): h = .80-.10*max(0, a-1); p.glass(p.poly([(a+.03, .36), (d-.03, .36), (d-.03, h), (a+.03+(.18 if a < -.5 else 0), h)], .03), cab*(X > .25), .025, fc)
    a = p.is_('arm_*'); p.put((58, 60, 62), a, MATTE); q = np.arctan2(p.x, Z-1.05); rad = np.hypot(p.x, Z-1.05); p.glass(np.minimum(np.minimum(np.abs(np.sin(q*3))/3*rad-.014, Y-1.15), rad-.05), p.is_('arm_turret')*(Y > 1.13), 0); pod = p.is_('arm_pod*'); p.put((170, 60, 24), pod*p.aa(.06-np.abs(Z+.80)), PAINT); p.put((96, 100, 92), pod*p.aa(-1.045-Z), MATTE)
    for dx, dy in [(0, 0)]+[(.105*math.cos(k*math.pi/3), .105*math.sin(k*math.pi/3)) for k in range(6)]: p.put(BLACK, pod*(Z < -1.03)*p.aa(.038-np.hypot(X-3.3-dx, Y+.56-dy)), MATTE)
    [p.pipe((sx*2.23, -.50, -1.2), (sx*2.25, -.66, -.95), .045, 'eng?') for sx in (-1, 1)]
    p.gear((150, 158, 160) if gun else (196, 198, 201))
    p.props(M, hub=(214, 92, 24) if gun else N); p.lamps(M); p.finish(out)

PLANES = dict(bush=(bush, bush_paint, ['']), aero=(aero, aero_paint, ['', 'scout']), twin=(twin, twin_paint, ['', 'gunship']))
