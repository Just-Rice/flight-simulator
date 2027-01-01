"""Phase 3: prop fighter (player, enemy and ace schemes), twin-boom interceptor, four-engine bomber."""
import math
import numpy as np
from kit import Craft, vec
from paint import *
from planes_light import nav
ORANGE, SKY = (214, 92, 24), (150, 164, 172)

def fighter():
    c = Craft('fighter', 'Prop fighter')
    c.fuselage([[-3.02, .33, -.36, .30, 2], [-2.9, .37, -.41, .33, 2.1], [-2.3, .41, -.50, .38, 2.3], [-1.4, .43, -.56, .42, 2.4], [-.6, .44, -.58, .45, 2.4], [.2, .44, -.58, .47, 2.4], [1.2, .42, -.52, .56, 2.3], [2.2, .36, -.38, .52, 2.2], [3.4, .24, -.14, .42, 2.1], [4.6, .13, .06, .34, 2.1], [5.35, .05, .17, .29, 2], [5.6, .02, .21, .26, 2]], (-1.05, 1.7), 60)
    c.canopy([[-.52, .05, .42, .44, 2], [-.42, .22, .42, .58, 2.1], [-.05, .31, .43, .86, 2.1], [.35, .33, .44, .96, 2.1], [.85, .31, .46, .94, 2.1], [1.5, .22, .50, .80, 2], [2.1, .10, .50, .60, 2], [2.35, .03, .47, .52, 2]])
    w = [[0, -1.05, 2.55, -.44, .15, .018], [.9, -1.02, 2.35, -.40, .15, .018], [1.3, -.92, 2.15, -.36, .145, .018], [5.35, -.42, 1.12, .10, .11, .015]]
    c.wings('wing', w, ail=(3.25, 5.0, .76), flap=(.62, 3.18, .76), tip=.26)
    c.tailplane([[0, 4.22, 1.30, .36, .09, 0], [1.95, 4.55, .76, .36, .08, 0]], elev=(.12, 1.78, .60), tip=.18, gain=-.42); c.fin([[.30, 3.2, 2.3, 0, .05, 0], [.52, 3.85, 1.72, 0, .09, 0], [1.72, 4.68, .84, 0, .09, 0]], rud=(.30, 1.5, .60), tip=.20)
    c.body('belly', [[-.25, .22, -.66, -.44, 2.6], [-.15, .28, -.80, -.42, 2.8], [.5, .30, -.86, -.40, 2.6], [1.3, .26, -.78, -.36, 2.5], [2.1, .12, -.50, -.28, 2.2], [2.35, .04, -.38, -.28, 2]], 28, .15)
    c.prop('prop', (0, -.03, -3.20), 1.58, 4, .27, (.33, .66))
    for sd, s in ((-1, 'L'), (1, 'R')):
        for i in range(6): z = -2.45+i*.22; c.bar('nose', (sd*.36, .12, z), (sd*.50, .10, z+.12), .045, .038, 8, .7)
        for i, x in enumerate((1.95, 2.17)): c.bar('wing'+s, (sd*x, -.30, -.60), (sd*x, -.30, -1.28-.05*i), .030, .026); c.bar('wing'+s, (sd*x, -.30, -.7), (sd*x, -.30, -1.0), .048)
        c.leg('gear'+s, (sd*1.78, -.34, -.62), (sd*1.72, -1.72, -.86), .36, .19, r=.06, retract=((0, 0, 1), -sd*1.60), door=[(sd*1.86, -.53, -.90), (sd*.85, -.60, -.90), (sd*.85, -.60, -.46), (sd*1.86, -.53, -.46)])
    c.bar('gearT', (0, .05, 4.35), (0, -.22, 4.62), .035, .025); c.wheel('gearT', (0, -.28, 4.66), .14, .08, 16); c.ground('gearT', (0, -.28, 4.66), .14, steer=True); c.bar('tail', (0, .50, 2.35), (0, 1.05, 2.5), .016, .007, 6); nav(c, 5.37, .11, -.05, (0, 1.75, 5.2))
    c.meta.update(eye=[0, .70, .42], hide=['cabin', 'canopy', 'tail', 'belly', 'gear*', 'stab*', 'elev*', 'fin', 'rud'], points=[[0, 0, -3.5], [0, .3, 5.6], [-5.35, .1, 0], [5.35, .1, 0], [0, 1.7, 5.1], [0, -.8, .5]], guns=[[s*x, -.30, -1.33] for s in (-1, 1) for x in (1.95, 2.17)],
        specs=dict(mass=3050, maxMass=3600, S=18.6, span=10.7, power=1060000, stall=82, cruise=270, vne=430, climb=3400, ceiling=38000, flaps=[0, 15, 35], gLimit=[-4, 8], retract=True, tailwheel=True))
    return c
def fighter_paint(b, M, out, v):
    p = Paint(b, (128, 142, 154)); f = p.fus; X, Y, Z = p.ax, p.y, p.z; w = p.is_('wing?', 'ail?', 'flap?'); tl = p.is_('stab?', 'elev?'); ff = p.is_('fin', 'rud'); allb = f+w+tl+ff+p.is_('belly', 'canopy')
    if v == 'enemy': nose, K, cols = ORANGE, 'diamond', (ORANGE, BLACK); p.camo([(118, 110, 76), (74, 82, 62)], 1.7); p.put((160, 168, 168), allb*(1-ff)*p.aa(-p.ny*.3-.12, .05))
    elif v == 'ace': nose, K, cols = (186, 24, 26), 'diamond', ((232, 186, 48), BLACK); p.put((34, 35, 39), allb); p.put((186, 24, 26), f*p.aa(.045-np.abs(Y-np.interp(Z, [-3, 1, 5.6], [-.05, .05, .25])))); p.put((186, 24, 26), ff*p.aa(Y-1.05-(Z-4.6)*.4)); p.put((232, 186, 48), ff*p.aa(.03-np.abs(Y-1.0-(Z-4.6)*.4))); p.put((186, 24, 26), (w+tl)*p.aa(X-np.where(w > 0, 4.6, 1.5)))
    else: nose, K, cols = (24, 74, 158), 'chevron', ((24, 74, 158), WHITE); p.put((82, 98, 112), allb*(1-ff)*p.aa(p.ny*.3-.10, .05)); p.put((196, 206, 212), allb*(1-ff)*p.aa(-p.ny*.3-.12, .05)); p.put((24, 74, 158), ff*p.aa(Y-1.12-(Z-4.6)*.4)); p.put(WHITE, ff*p.aa(.04-np.abs(Y-1.05-(Z-4.6)*.4))); p.put((232, 186, 38), w*p.aa(.05-np.abs(X-4.75)))
    p.put(nose, p.is_('nose')*p.aa(-2.55-Z-.0)); p.put(cols[1], p.is_('nose')*p.aa(.03-np.abs(Z+2.52))); p.put(cols[0], f*p.aa(.16-np.abs(Z-3.15))); p.put(cols[1], f*p.aa(.02-np.abs(np.abs(Z-3.15)-.18)))
    for sx in (-1, 1): p.badge(K, cols, p.x, Z, sx*3.55, .02, .48, w*(np.abs(p.ny) > .3)); p.badge(K, cols, Z, Y, 2.55, .10, .28, f*(sx*p.x > 0)*(X > .1))
    if v != 'ace': p.sides({'': '21', 'enemy': '47'}.get(v, ''), 1.35, 2.05, -.12, .26, WHITE if not v else (232, 220, 190), f.astype(bool) & (Z > 1.2))
    p.put((38, 42, 44), p.is_('nose')*p.aa(.20-X)*(p.ny > .4)*(Z > -2.5), MATTE); p.frames((-2.5, -1.9, -1.1, -.4, 1.0, 1.9, 2.8, 3.6, 4.3), f); p.ln(Y+.16, p.is_('nose')); p.riv(Y+.13, Z, f); p.ribs(np.arange(.9, 5.1, .42), p.is_('wing?')); p.ln(Z+.35-X*.06, p.is_('wing?')); p.ln(Z-.25-X*.04, p.is_('wing?')); p.corrug(Y, np.arange(.4, 1.6, .17), p.is_('rud')); p.corrug(X, np.arange(.3, 1.8, .2), p.is_('elev?'))
    for s in (-1, 1): p.ln(np.maximum(np.abs(X-2.15)-.36, np.abs(Z-.05)-.20), p.is_('wing?')*(p.ny > .5), .005)
    ex = p.is_('nose')*(X > .445)*(np.abs(Y-.11) < .09)*(Z > -2.55)*(Z < -1.1); p.put((70, 58, 50), ex, METAL); soot = f*np.exp(-((Y-.08)/.10)**2)*smf(-1.9, -1.4, Z)*np.exp(-np.clip(Z+1.2, 0, None)/.9)*(X > .25)*(1-np.clip(ex, 0, 1)); p.C *= (1-.55*soot[..., None])
    gs = w*(Z < -.95)*(np.abs(X-2.06) < .2)*(Y < -.2); p.put((60, 62, 66), gs*(np.hypot(0*X, Y+.30) < .05), METAL); bl = p.is_('belly'); p.put(BLACK, bl*(Z < -.20)*(p.nz < -.5), MATTE); p.put(BLACK, bl*(p.ny < -.2)*p.aa(.05-np.abs(Z-1.75)), MATTE)
    well = p.is_('wing?', 'nose', 'cabin')*(p.ny < -.3)*p.aa(.17-np.abs(Z+.68))*p.aa(X-.95)*p.aa(1.80-X); p.put((58, 66, 56), well, MATTE)
    k = p.is_('canopy'); p.glass(p.poly([(-.40, .48), (-.30, .46), (1.55, .52), (1.45, 1.2), (-.6, 1.2)]), k, .03, (52, 56, 60)); 
    for z0 in (-.02, .78): p.put((70, 76, 80) if v != 'ace' else (34, 35, 39), k*p.aa(.022-np.abs(Z-z0-(Y-.6)*.25)), PAINT)
    p.wheels([(('gearL', 'gearR'), (1.72, -1.72, -.86), .36, .19), (('gearT',), (0, -.28, 4.66), .14, .08)]); p.put((150, 154, 158), p.is_('gearL', 'gearR')*(Y > -1.40)*(p.M > 240)*(np.abs(p.nz) < .99)*(X > 1.60)*.6); p.props(M, hub=nose); p.lamps(M); p.finish(out, 2048 if not v else 1024)

def interceptor():
    c = Craft('interceptor', 'Interceptor')
    c.fuselage([[-4.25, .03, -.18, -.10, 2], [-4.1, .14, -.30, .02, 2], [-3.5, .30, -.44, .18, 2.1], [-2.6, .43, -.56, .34, 2.3], [-1.6, .50, -.62, .46, 2.4], [-.4, .53, -.64, .56, 2.4], [.8, .54, -.60, .60, 2.3], [1.7, .46, -.50, .50, 2.2], [2.2, .34, -.37, .36, 2.1], [2.42, .27, -.30, .28, 2]], (-1.9, 1.0), 56)
    c.canopy([[-2.45, .05, .34, .38, 2], [-2.3, .22, .36, .54, 2.1], [-1.9, .32, .40, .86, 2.1], [-1.45, .34, .44, .98, 2.1], [-.9, .31, .50, .94, 2], [-.2, .20, .54, .78, 2], [.35, .06, .56, .62, 2]])
    w = [[0, -.95, 2.35, .0, .13, .010], [1.9, -.55, 1.95, .03, .125, .010], [5.3, .62, 1.0, .20, .10, .010]]; c.wings('wing', w, ail=(3.3, 4.95, .74), flap=(.60, 1.60, .76), tip=.24)
    boom = [[-.95, .04, -.06, .06, 2], [-.75, .15, -.17, .17, 2], [-.2, .24, -.28, .25, 2.2], [.8, .25, -.28, .25, 2.2], [2.2, .19, -.20, .20, 2.1], [4.2, .13, -.13, .14, 2], [5.3, .07, -.07, .08, 2], [5.5, .02, -.02, .02, 2]]
    for sd, s in ((-1, 'L'), (1, 'R')):
        x = sd*1.78; c.body('boom'+s, boom, 24, .22, x, .02); c.surface('fin'+s, [[-.32, 4.55, .85, 0, .09, 0], [.05, 4.25, 1.25, 0, .09, 0], [1.42, 4.95, .74, 0, .09, 0]], 1, 'y', x, surfs=[dict(name='rud'+s, a=.10, b=1.22, f=.62, control='yaw', gain=.42)], tip=.16)
        c.body('intake'+s, [[-1.35, .13, -.17, .17, 3], [-1.25, .17, -.20, .20, 3], [-.4, .18, -.21, .21, 3], [.7, .12, -.14, .14, 2.5], [1.2, .03, -.05, .05, 2]], 24, .15, sd*.68, -.04)
        c.leg('gear'+s, (x, -.16, .35), (x, -1.58, .55), .34, .19, r=.058, retract=((1, 0, 0), -1.56), door=[(x-.16, -.265, .42), (x+.16, -.265, .42), (x+.13, -.20, 1.75), (x-.13, -.20, 1.75)])
    c.surface('stab', [[-1.72, 4.55, .88, 1.05, .08, 0], [1.72, 4.55, .88, 1.05, .08, 0]], 1, 'x', surfs=[dict(name='elev', a=-1.55, b=1.55, f=.62, control='pitch', gain=-.40)], tip=0)
    c.leg('gearN', (0, -.40, -2.9), (0, -1.60, -3.05), .28, .16, r=.048, retract=((1, 0, 0), -1.60), door=[(-.12, -.52, -2.75), (.12, -.52, -2.75), (.12, -.62, -1.75), (-.12, -.62, -1.75)], brake=False, steer=True); c.prop('prop', (0, -.01, 2.60), 1.34, 4, .26, (.28, .62), pusher=True)
    for x, y in ((-.17, -.16), (.17, -.16), (-.10, .0), (.10, .0)): c.bar('nose', (x, y, -3.45), (x, y, -4.22+abs(y)*.5), .028, .024)
    c.bar('wingR', (4.3, .17, .35), (4.3, .17, -.35), .014, .008, 6); nav(c, 5.33, .2, .85, (0, .74, .6))
    c.meta.update(eye=[0, .74, -1.45], hide=['cabin', 'canopy', 'tail', 'gear*', 'intake*', 'boom*', 'stab', 'elev', 'fin*', 'rud*'], points=[[0, 0, -4.2], [0, 0, 2.6], [-5.3, .2, 1], [5.3, .2, 1], [-1.78, 1.4, 5.3], [1.78, 1.4, 5.3]], guns=[[-.17, -.16, -4.25], [.17, -.16, -4.25], [-.1, 0, -4.3], [.1, 0, -4.3]],
        specs=dict(mass=3600, maxMass=4200, S=18.5, span=10.6, power=1340000, stall=95, cruise=320, vne=470, climb=4300, ceiling=41000, flaps=[0, 15, 35], gLimit=[-3, 7], retract=True))
    return c
def interceptor_paint(b, M, out, v):
    p = Paint(b, (74, 84, 98)); f = p.fus; X, Y, Z = p.ax, p.y, p.z; w = p.is_('wing?', 'ail?', 'flap?'); bm = p.is_('boom?'); fn = p.is_('finL', 'finR', 'rudL', 'rudR'); st = p.is_('stab', 'elev'); every = f+w+bm+st+p.is_('intake?', 'canopy')
    p.camo([(92, 100, 110), (56, 64, 78)], 1.9); p.put((168, 176, 180), every*p.aa(-p.ny*.3-.10, .05)); p.put(ORANGE, p.is_('nose')*p.aa(-3.75-Z)); p.put(ORANGE, bm*p.aa(.14-np.abs(Z-3.4))); p.put(ORANGE, fn*p.aa(Y-.95-(Z-4.9)*.3)); p.put(BLACK, fn*p.aa(.03-np.abs(Y-.90-(Z-4.9)*.3))); p.put(ORANGE, w*p.aa(X-4.7-(Z-1)*.2)); p.put(BLACK, w*p.aa(.03-np.abs(X-4.62-(Z-1)*.2)))
    for sx in (-1, 1): p.badge('diamond', (ORANGE, BLACK), p.x, Z, sx*3.45, .78, .46, w*(np.abs(p.ny) > .3)); p.badge('diamond', (ORANGE, BLACK), Z, Y, 4.98, .42, .26, fn*(sx*p.nx > 0))
    p.sides('93', -2.55, -1.85, -.20, .16, (226, 222, 208), f.astype(bool)); p.frames((-3.4, -2.55, -1.75, -.9, .0, .9, 1.7), f); p.ln(Y+.14, f); p.frames((-.4, .6, 1.6, 2.6, 3.9), bm); p.ribs(np.arange(.7, 5.1, .44), p.is_('wing?')); p.corrug(Y, np.arange(.2, 1.2, .16), p.is_('rud?')); p.corrug(p.x, np.arange(-1.5, 1.6, .22), p.is_('elev'))
    p.put((34, 38, 42), p.is_('nose')*p.aa(.2-X)*(p.ny > .4)*(Z < -2.3)*(Z > -3.7), MATTE); p.put(BLACK, p.is_('intake?')*(Z < -1.28), MATTE); p.put((58, 60, 64), p.is_('nose')*(p.M > 200)*(Z < -3.95)*(X > .07)*(np.abs(p.nz) < .25)*(np.hypot(X-.17, Y+.16) < .035), METAL); p.put((30, 32, 34), f*(Z > 2.30), MATTE)
    k = p.is_('canopy'); p.glass(p.poly([(-2.34, .42), (-2.2, .42), (-1.4, .50), (-.42, .60), (-.5, 1.2), (-2.6, 1.2)]), k, .03, (46, 50, 56)); [p.put((60, 66, 74), k*p.aa(.022-np.abs(Z-z-(Y-.6)*.3)), PAINT) for z in (-1.95, -1.05)]
    p.wheels([(('gearL', 'gearR'), (1.78, -1.58, .55), .34, .19), (('gearN',), (0, -1.60, -3.05), .28, .16)]); p.put(BLACK, bm*(p.ny < -.4)*p.aa(.11-np.abs(X-1.78))*p.aa(.55-np.abs(Z-1.02)), MATTE); p.put(BLACK, p.is_('nose')*(p.ny < -.4)*p.aa(.09-X)*p.aa(.42-np.abs(Z+2.25)), MATTE); p.props(M, hub=ORANGE); p.lamps(M); p.finish(out)

def turret(c, name, at, r, up=1, guns=2, gl=1.5, back=True, sink=.25):
    """round gun turret: a dome that turns and barrels that turn and tilt"""
    at = vec(*at); rows = []; n = 24; q = np.arange(n)/n*2*np.pi
    for a in np.linspace(-.25, 1.53, 9): rows.append(np.stack([at[0]+np.cos(q)*math.cos(a)*r, np.full(n, at[1]+up*(math.sin(a)*r*.85-sink*.0)), at[2]+np.sin(q)*math.cos(a)*r], 1))
    c.loft(rows, name); g = name+'G'; d = 1 if back else -1
    for i in range(guns): x = (i-(guns-1)/2)*.28; c.bar(g, at+vec(x, up*r*.35, d*r*.6), at+vec(x, up*r*.35, d*(r+gl)), .038, .032); c.bar(g, at+vec(x, up*r*.35, d*r*.7), at+vec(x, up*r*.35, d*(r+gl*.45)), .06)
    c.moves(name, turret=list(map(float, at)), yaw=[-3.14, 3.14]); c.moves(g, turret=[float(at[0]), float(at[1]+up*r*.35), float(at[2])], yaw=[-3.14, 3.14], pitch=[-.1, 1.3] if up > 0 else [-1.3, .1])

def bomber():
    c = Craft('bomber', 'Bomber')
    c.fuselage([[-9.3, .10, -.30, .10, 2], [-9.1, .55, -.72, .48, 2], [-8.5, .88, -1.05, .84, 2.05], [-7.4, 1.05, -1.25, 1.10, 2.1], [-6.4, 1.10, -1.30, 1.32, 2.2], [-5.6, 1.12, -1.32, 1.70, 2.3], [-4.6, 1.14, -1.33, 1.76, 2.3], [-2, 1.15, -1.34, 1.50, 2.2], [1.5, 1.14, -1.28, 1.44, 2.2], [4.5, .98, -.92, 1.34, 2.1], [8, .68, -.28, 1.16, 2.1], [10.6, .46, .14, 1.02, 2], [11.4, .36, .24, .94, 2], [11.7, .18, .40, .78, 2]], (-4.6, 3.2), 64, .34, .25)
    w = [[0, -2.9, 5.3, -.30, .17, .025], [4.2, -2.5, 4.4, .0, .165, .025], [14.9, -.5, 1.9, .95, .12, .02]]; c.wings('wing', w, ail=(9.6, 14.2, .76), flap=(1.4, 9.4, .76), tip=.55, sub=.9)
    for i, (x, zf, h) in enumerate(((-8.2, -3.35, .33), (-4.3, -4.25, .0), (4.3, -4.25, .0), (8.2, -3.35, .33))):
        c.body(f'eng{i}', [[zf, .48, -.50, .48, 2], [zf+.12, .62, -.64, .62, 2], [zf+.9, .68, -.70, .68, 2], [zf+1.5, .66, -.68, .64, 2.1], [zf+2.6, .55, -.62, .48, 2.2], [zf+4.2, .40, -.55, .25, 2.2], [zf+5.8, .12, -.22, .05, 2], [zf+6.1, .03, -.1, -.02, 2]], 32, .3, x, h); c.prop(f'prop{i}', (x, h-.01, zf-.12), 1.78, 3, .30, (.26, .55), turn=1); c.bar(f'eng{i}', (x+.45, h-.48, zf+1.6), (x+.52, h-.62, zf+2.3), .09)
    c.tailplane([[0, 8.9, 2.45, .95, .11, 0], [4.25, 9.35, 1.65, .95, .10, 0]], elev=(.45, 3.9, .62), tip=.2, sub=.7)
    for sd, s in ((-1, 'L'), (1, 'R')): c.surface('fin'+s, [[-.35, 9.35, 1.5, 0, .09, 0], [.35, 8.85, 2.35, 0, .10, 0], [1.6, 8.95, 2.20, 0, .10, 0], [2.95, 9.6, 1.35, 0, .09, 0]], 1, 'y', sd*4.05, surfs=[dict(name='rud'+s, a=-.05, b=2.55, f=.62, control='yaw', gain=.40)], tip=.35)
    for sd, s in ((-1, 'L'), (1, 'R')): x = sd*4.3; c.leg('gear'+s, (x, -.45, -1.6), (x, -2.62, -1.35), .72, .36, r=.12, retract=((1, 0, 0), -1.50), door=[(x-.36, -.66, -1.5), (x+.36, -.66, -1.5), (x+.28, -.50, 1.1), (x-.28, -.50, 1.1)])
    c.leg('gearN', (0, -1.0, -6.3), (0, -2.85, -6.55), .48, .24, 2, r=.09, retract=((1, 0, 0), -1.58), door=[(-.28, -1.26, -6.1), (.28, -1.26, -6.1), (.28, -1.31, -4.3), (-.28, -1.31, -4.3)], brake=False, steer=True)
    for sd, s in ((-1, 'L'), (1, 'R')): c.plate('bay'+s, [(0, -1.335, -2.6), (sd*.62, -1.20, -2.6), (sd*.62, -1.17, 1.4), (0, -1.29, 1.4)], .04); c.moves('bay'+s, hinge=[[sd*.62, -1.19, -2.6], [sd*.62, -1.17, 1.4]], control='bay', gain=sd*1.45)
    turret(c, 'turT', (0, 1.42, .6), .62); turret(c, 'turB', (0, -1.14, 3.1), .55, -1); c.blob('turR', (0, .60, 11.5), (.42, .42, .55), 20, 12); c.moves('turR', turret=[0, .6, 11.5], yaw=[-.1, .1])
    for x in (-.14, .14): c.bar('turRG', (x, .60, 11.8), (x, .60, 13.1), .038, .032); c.bar('turRG', (x, .60, 11.8), (x, .60, 12.3), .06)
    c.moves('turRG', turret=[0, .6, 11.5], yaw=[-.9, .9], pitch=[-.7, .9]); c.bar('nose', (0, -.45, -9.0), (0, -.52, -10.1), .038, .032); c.bar('cabin', (0, 1.66, -3.6), (0, 2.3, -3.4), .03, .012, 6); nav(c, 14.95, .96, .1, (0, 1.9, -3.2))
    c.meta.update(eye=[-.45, 1.28, -5.55], hide=['cabin', 'tail', 'tur*', 'gear*', 'stab*', 'elev*', 'fin*', 'rud*', 'bay*'], points=[[0, 0, -9.3], [0, .6, 12], [-14.9, 1, 0], [14.9, 1, 0], [-4.05, 2.9, 10.3], [4.05, 2.9, 10.3], [-8.2, .3, -3.4], [8.2, .3, -3.4], [0, -1.7, 3.1]], drops=[[0, -1.3, -1.6], [0, -1.3, -.6], [0, -1.3, .4]],
        specs=dict(mass=17000, maxMass=24000, S=102, span=29.8, power=4*895000, stall=88, cruise=190, vne=305, climb=1100, ceiling=27000, flaps=[0, 20, 40], retract=True))
    return c
def bomber_paint(b, M, out, v):
    p = Paint(b, (98, 102, 80)); f = p.fus; X, Y, Z = p.ax, p.y, p.z; w = p.is_('wing?', 'ail?', 'flap?'); e = p.is_('eng?'); st = p.is_('stab?', 'elev?'); fn = p.is_('finL', 'finR', 'rudL', 'rudR'); p.camo([(122, 114, 80), (70, 78, 62)], 4.2); p.put((56, 62, 68), (f+w+e+st+p.is_('bay?'))*p.aa(-p.ny*.6-.18, .12))
    p.put(ORANGE, f*p.aa(.38-np.abs(Z-7.1))); p.put(BLACK, f*p.aa(.05-np.abs(np.abs(Z-7.1)-.45))); p.put(ORANGE, fn*p.aa(Y-2.15)); p.put(BLACK, fn*p.aa(.06-np.abs(Y-2.08))); p.put(ORANGE, w*p.aa(X-13.6)); zf = np.where(X > 6.2, -3.35, -4.25); p.put(ORANGE, e*p.aa(zf+.34-Z))
    for sx in (-1, 1): p.badge('diamond', (ORANGE, BLACK), p.x, Z, sx*11.2, .55, 1.05, w*(np.abs(p.ny) > .3)); p.badge('diamond', (ORANGE, BLACK), Z, Y, 4.9, .36, .74, f*(sx*p.x > 0)); p.badge('diamond', (ORANGE, BLACK), Z, Y, 9.75, 1.1, .6, fn*(sx*p.nx > 0))
    p.sides('B-612', -4.0, -1.5, .15, .75, (226, 214, 180), f.astype(bool)); p.put(BLACK, e*(np.hypot(X-np.where(X > 6.2, 8.2, 4.3), Y-np.where(X > 6.2, .33, 0)) < .47)*(Z < zf+.10)*(p.nz < -.5), MATTE); p.put((84, 62, 50), e*(p.ny < .2)*(Y < np.where(X > 6.2, -.22, -.55))*(Z > zf+1.5)*(Z < zf+2.4)*(X % 4.1 > .25), METAL)
    soot = e*np.exp(-np.clip(Z-zf-2.2, 0, None)/1.6)*(Z > zf+2.1)*(p.ny < 0); p.C *= (1-.5*soot[..., None]); p.frames(np.arange(-8.2, 11, 1.05), f); p.ln(Y-.1, f); p.ln(Y-.95, f); p.ln(Y+.75, f); p.ribs(np.arange(1.4, 14.4, .85), p.is_('wing?')); p.ln(Z+1.2-X*.14, p.is_('wing?')); p.ln(Z-.9-X*.02, p.is_('wing?')); p.frames((-3.0, -2.2), e); p.corrug(X, np.arange(10, 14, .4), p.is_('ail?')); p.corrug(Y, np.arange(.2, 2.5, .3), p.is_('rud?'))
    fc = (74, 78, 66); nose = p.is_('nose'); a = np.arctan2(Y+.12, p.x); d = np.minimum(-7.95-Z, .035+0*Z); g = np.minimum.reduce([-7.95-Z, .30*np.abs(np.sin(a*4))*np.hypot(X, Y+.12)-.035, np.abs(Z+8.62)-.03]); p.put(fc, nose*p.aa(-7.9-Z)); p.glass(g, nose*(Z < -7.9), 0)
    g = np.minimum(p.poly([(-6.42, 1.02), (-5.72, 1.02), (-5.72, 1.9), (-6.5, 1.9)]), np.abs(X-.02)-.03); g = np.minimum(g, np.abs(X-.56)-.03); p.glass(g, f*(Y > .95), .05, fc); p.glass(p.poly([(-5.60, 1.02), (-4.95, 1.02), (-4.95, 1.46), (-5.60, 1.52)], .03), f*(X > .3), .05, fc)
    for z0 in (-2.9, -1.0, .9): p.glass(.19-np.hypot(Z-z0-.3, Y-.95), f*(X > .5), .04, fc)
    for t, at in (('turT', (0, 1.42, .6)), ('turB', (0, -1.14, 3.1))): m = p.is_(t); q = np.arctan2(p.x-at[0], Z-at[2]); p.put(fc, m); p.glass(np.minimum(np.abs(np.sin(q*3))*.5*np.hypot(p.x, Z-at[2])-.035, np.abs(Y-at[1])-.08), m, 0)
    m = p.is_('turR'); p.put(fc, m); p.glass(np.minimum(np.abs(np.sin(np.arctan2(p.x, Y-.6)*3))*.35-.05, Z-11.55), m, 0); p.put((50, 52, 55), p.is_('turTG', 'turBG', 'turRG')+nose*(Z < -9.32), METAL)
    for sd in (4.3,): p.put(BLACK, e*(p.ny < -.3)*p.aa(.26-np.abs(X-sd))*p.aa(1.15-np.abs(Z+.2)), MATTE)
    p.put(BLACK, f*(p.ny < -.5)*p.aa(.22-X)*p.aa(.8-np.abs(Z+5.25)), MATTE); p.wheels([(('gearL', 'gearR'), (4.3, -2.62, -1.35), .72, .36), (('gearN',), (.16, -2.85, -6.55), .48, .26)]); p.props(M, hub=ORANGE); p.lamps(M); p.finish(out)

PLANES = dict(fighter=(fighter, fighter_paint, ['', 'enemy', 'ace']), interceptor=(interceptor, interceptor_paint, ['']), bomber=(bomber, bomber_paint, ['']))
