"""Phase 7: glider, floatplane, turboprop, jet trainer, airliner."""
import math
import numpy as np
from kit import Craft, vec, unit
from paint import *
from planes_light import nav
ORANGE = (214, 92, 24)

def glider():
    c = Craft('glider', 'Glider')
    c.fuselage([[-2.75, .02, -.20, -.14, 2], [-2.65, .11, -.29, -.05, 2], [-2.3, .22, -.40, .07, 2.1], [-1.7, .29, -.47, .20, 2.2], [-.9, .31, -.48, .34, 2.2], [-.2, .30, -.45, .38, 2.2], [.5, .25, -.36, .33, 2.1], [1.2, .17, -.20, .24, 2], [2.2, .11, -.06, .17, 2], [3.8, .08, .0, .15, 2], [4.4, .05, .04, .15, 2], [4.6, .02, .07, .12, 2]], (-.55, .9), 48)
    c.canopy([[-2.42, .04, .0, .03, 2], [-2.2, .17, .03, .18, 2], [-1.7, .25, .10, .40, 2], [-1.1, .28, .17, .53, 2], [-.6, .25, .24, .52, 2], [-.2, .14, .30, .43, 2], [.0, .04, .33, .37, 2]], sink=.08)
    w = [[0, -.42, .98, .24, .15, .03], [2.6, -.40, .92, .30, .15, .03], [6.3, -.30, .66, .46, .14, .03], [8.15, -.16, .36, .60, .13, .03]]; c.wings('wing', w, ail=(4.7, 7.9, .78), flap=(.45, 4.62, .80), tip=.12, sub=.7)
    for sd, s in ((-1, 'L'), (1, 'R')):
        rows = [];   # winglets
        from kit import foil
        for t in np.linspace(0, 1, 5): p = foil(0, 1, .11, 0, 8); ch = .34-.16*t; rows.append(np.stack([sd*(8.10+.10*t)+p[:, 1]*ch, np.full(len(p), .60+.48*t), -.14+.20*t+p[:, 0]*ch], 1))
        c.loft(rows, 'wing'+s); c.box('brake'+s, (sd*2.9, .335, .03), (1.3, .13, .016)); c.moves('brake'+s, slide=[0, .17, 0], control='brake')
    c.tailplane([[0, 4.12, .58, 1.36, .10, 0], [1.25, 4.24, .36, 1.36, .10, 0]], elev=(.05, 1.15, .68), tip=.10, gain=-.36); c.fin([[.05, 3.45, 1.15, 0, .10, 0], [1.34, 3.98, .68, 0, .10, 0]], rud=(.12, 1.26, .64), tip=.05)
    c.wheel('gear', (0, -.47, -.05), .20, .11, 20); c.box('gear', (0, -.34, -.05), (.05, .28, .05)); c.ground('gear', (0, -.47, -.05), .20, True); c.moves('gear', slide=[0, .26, 0], control='gear'); c.wheel('tail', (0, -.0, 4.15), .09, .05, 14); c.ground('tail', (0, 0, 4.15), .09); c.bar('nose', (0, -.17, -2.7), (0, -.17, -2.95), .008, n=6); [c.bar('cabin' if z > -1 else 'nose', (0, y+.05, z), (0, y, z-.03), .022, .016) for y, z in ((-.43, -2.1), (-.51, -.62))]; nav(c, 8.1, .62, -.1)
    c.meta.update(eye=[0, .36, -1.05], hide=['cabin', 'canopy', 'tail', 'gear', 'stab*', 'elev*', 'fin', 'rud'], points=[[0, -.1, -2.7], [0, .1, 4.6], [-8.15, .6, 0], [8.15, .6, 0], [0, 1.4, 4.4]], hooks=dict(nose=[0, -.43, -2.1], belly=[0, -.51, -.62]), specs=dict(mass=340, maxMass=450, S=11.2, span=16.4, power=0, stall=36, cruise=60, vne=145, glide=41, sink=118, flaps=[0, 5, 12], retract=True, launch=['truck', 'winch', 'tow']))
    return c
def glider_paint(b, M, out, v):
    p = Paint(b, (246, 247, 249)); f = p.fus; X, Y, Z = p.ax, p.y, p.z; R = (206, 30, 38); p.put(R, p.is_('nose')*p.aa(-2.28-Z+Y*.25)); p.put(R, p.is_('rud')); p.put(WHITE, p.is_('rud')*p.aa(.035-np.abs(Y-.95))); p.put(R, p.is_('wing?', 'ail?')*p.aa(X-7.25)); p.put(WHITE, p.is_('wing?', 'ail?')*p.aa(.05-np.abs(X-7.4))); p.put((70, 78, 88), f*p.aa(.012-np.abs(Y-.06+.03*Z)))
    p.sides('SOAR', 1.0, 1.95, -.03, .13, (70, 78, 88)); p.decal('S7', -5.6, -4.3, -.05, .30, (70, 78, 88), p.is_('wing?') & (p.ny < -.5), p.x, Z); p.frames((-.1, .85, 3.4), f); p.ln(X-2.6, p.is_('wing?')); p.ln(X-4.66, p.is_('wing?')); m = np.maximum(np.abs(X-2.9)-.67, np.abs(Z-.03)-.02); p.ln(m, p.is_('wing?')*(p.ny > .5), .006)
    k = p.is_('canopy'); p.glass(p.poly([(-2.36, .02), (-1.7, .135), (-.6, .28), (-.12, .36), (-.3, .9), (-2.7, .9)]), k, .018, (230, 232, 235)); p.put((238, 240, 242), k*p.aa(.012-np.abs(Z+1.95)), PAINT); p.put((196, 200, 204), p.is_('brake?'), METAL); p.put(BLACK, f*(p.ny < -.5)*p.aa(.065-X)*p.aa(.24-np.abs(Z+.05)), MATTE); p.wheels([(('gear',), (0, -.47, -.05), .20, .11), (('tail',), (0, 0, 4.15), .09, .05)]); p.lamps(M); p.finish(out, 1024, grime=.04)

def hull(c, part, x, y, st, step=.3):
    """seaplane float: flat deck, straight sides, V bottom. st rows: z, half width, keel, chine, deck"""
    zs, f = c.stations(st, step); rows = []
    for z in zs:
        w, k, h, d = (float(q(z)) for q in f); m = (h+d)/2; rows.append(np.array([[x+a*w, y+b, z] for a, b in ((0, k), (.5, (k+h)/2), (1, h), (1.0, m), (.92, d-.03), (.7, d), (0, d+.015), (-.7, d), (-.92, d-.03), (-1.0, m), (-1, h), (-.5, (k+h)/2))]))
    c.loft(rows, part)
def floatplane():
    c = Craft('floatplane', 'Floatplane')
    c.fuselage([[-3.75, .50, -.60, .42, 2], [-3.68, .60, -.70, .52, 2], [-3.2, .66, -.78, .58, 2], [-2.5, .68, -.82, .62, 2.2], [-2.3, .69, -.84, .70, 2.5], [-1.6, .72, -.88, 1.22, 3.2], [-1.0, .74, -.88, 1.36, 3.8], [1.6, .74, -.84, 1.36, 3.9], [2.5, .64, -.60, 1.16, 3.4], [4.0, .40, -.12, .84, 2.9], [5.4, .18, .22, .66, 2.5], [5.75, .05, .36, .56, 2.2]], (-2.2, 2.2), 60)
    w = [[0, -1.15, 2.05, 1.40, .145, .025], [7.2, -1.05, 1.85, 1.62, .135, .025]]; c.wings('wing', w, ail=(4.6, 6.75, .74), flap=(.80, 4.5, .72), tip=.34)
    for sd, s in ((-1, 'L'), (1, 'R')):
        c.strut('strut'+s, (sd*.72, -.70, -.35), (sd*4.0, 1.44, -.40), .24); x = sd*1.42; n = 'float'+s
        hull(c, n, x, -2.05, [[-4.55, .06, .22, .30, .40], [-4.35, .24, .0, .22, .44], [-3.6, .40, -.26, .05, .46], [-2.2, .46, -.38, -.08, .46], [-.2, .46, -.40, -.10, .46], [.28, .46, -.40, -.10, .46], [.30, .45, -.24, -.02, .46], [2.2, .32, -.02, .12, .44], [3.4, .13, .18, .24, .42], [3.55, .05, .25, .29, .40]])
        for z in (-2.3, .5): c.strut(n, (sd*.60, -.72, z+.1), (x, -1.58, z), .20, .25)
        c.strut(n, (sd*.60, -.72, -2.1), (x, -1.58, .3), .09, .25); c.plate('wrud'+s, [(x, -1.62, 3.50), (x, -2.35, 3.62), (x, -2.35, 3.92), (x, -1.62, 3.80)], .03); c.moves('wrud'+s, hinge=[[x, -2.35, 3.52], [x, -1.62, 3.52]], control='yaw', gain=.5); c.bar(n, (x-.15, -1.58, -3.9), (x+.15, -1.58, -3.9), .03)
    for z in (-2.25, .55): c.strut('floatL', (-1.42, -1.72, z), (0, -1.72, z), .12, .2); c.strut('floatR', (0, -1.72, z), (1.42, -1.72, z), .12, .2)
    for i in range(9): a = i/9*2*math.pi+.35; d = vec(math.cos(a), math.sin(a), 0); c.bar('nose', vec(0, -.09, -3.60)+d*.22, vec(0, -.09, -3.60)+d*.50, .10, .085, 10)
    c.lathe('nose', (0, -.09, -3.72), [(-.22, .02), (-.18, .16), (.02, .24), (.06, .26)], 24); c.prop('prop', (0, -.09, -4.05), 1.38, 3, .24, (.17, .30)); c.bar('nose', (.45, -.68, -2.6), (.60, -.86, -2.1), .075)
    c.tailplane([[0, 4.55, 1.35, .62, .10, 0], [2.55, 4.72, 1.02, .62, .10, 0]], elev=(.16, 2.35, .58), tip=.22); c.fin([[.62, 3.2, 2.6, 0, .05, 0], [.95, 4.1, 1.85, 0, .09, 0], [2.45, 4.95, 1.12, 0, .09, 0]], rud=(.68, 2.2, .60), tip=.24); nav(c, 7.25, 1.63, -.3, (0, 2.5, 5.5)); c.bar('cabin', (0, 1.36, .6), (0, 1.85, .8), .018, .007, 6)
    wl = [dict(part='float'+s, p=[sd*1.42, -2.05, z], r=.40, buoy=v, brake=False, steer=False) for sd, s in ((-1, 'L'), (1, 'R')) for z, v in ((-3.0, .9), (-.6, 1.1), (2.0, .6))]; c.meta['floats'] = wl
    c.meta.update(eye=[-.34, .98, -1.25], hide=['cabin', 'tail', 'stab*', 'elev*', 'fin', 'rud'], points=[[0, 0, -4], [0, .5, 5.7], [-7.2, 1.6, 0], [7.2, 1.6, 0], [0, 2.5, 5.5]], specs=dict(mass=2350, maxMass=3300, S=28.5, span=14.4, power=450000, stall=50, cruise=110, vne=155, climb=850, ceiling=15000, flaps=[0, 15, 30, 45], water=True))
    return c
def floatplane_paint(b, M, out, v):
    p = Paint(b, (243, 244, 240)); f = p.fus; X, Y, Z = p.ax, p.y, p.z; G, Yl = (14, 92, 86), (246, 178, 38); w = p.is_('wing?', 'ail?'); yc = np.interp(Z, [-3.8, -1, 2, 5.7], [-.10, -.05, .05, .42]); p.put(G, f*p.aa(yc-Y)); p.put(Yl, f*p.aa(.05-np.abs(Y-yc-.07))); p.put(G, w*p.aa(X-6.2)); p.put(Yl, w*p.aa(.05-np.abs(X-6.08))); ff = p.is_('fin', 'rud'); k = Y-1.45-(Z-5)*.35; p.put(G, ff*p.aa(k)); p.put(Yl, ff*p.aa(.05-np.abs(k+.09)))
    fl = p.is_('float?'); p.put(G, fl*(Y < -1.45)*p.aa(-2.02-Y)); p.put((70, 74, 78), fl*(p.ny > .8)*(Y < -1.55)*(np.abs(X-1.42) < .26)*(Z < 2)*(Z > -3.6), MATTE); p.put(Yl, fl*p.aa(-4.15-Z)); p.sides('ISLAND AIR', 1.3, 3.1, .22, .46, G); p.sides('FP-4', 3.3, 4.2, .66, .84, G)
    fr = p.is_('nose')*(Z < -3.66)*(np.hypot(X, Y+.09) < .47); p.put((34, 35, 37), fr*(p.nz < .9)*(np.hypot(X, Y+.09) > .25), MATTE); p.put((120, 122, 124), p.is_('nose')*(Z < -3.72)*(np.hypot(X, Y+.09) < .27), METAL); p.put((50, 52, 56), p.is_('nose')*p.aa(.40-X)*(p.ny > .5)*(Z > -3.4), MATTE)
    p.frames((-3.1, -2.35, -1.3, -.2, .9, 1.9, 2.8, 3.7, 4.6), f); p.frames(np.arange(-3.6, 3, .8), fl); p.ribs(np.arange(.9, 7, .5), p.is_('wing?')); p.corrug(X, np.arange(.8, 6.8, .22), p.is_('ail?', 'flap?')); p.corrug(Y, np.arange(.8, 2.2, .2), p.is_('rud')); p.ln(p.poly([(.25, -.66), (1.35, -.66), (1.35, 1.14), (.25, 1.14)]), p.is_('cabin')*(X > .4), .007)
    cab = f*(Z > -2.5)*(Z < 2.4)
    p.glass(np.minimum(p.poly([(-2.28, .76), (-2.05, .68), (-1.52, 1.16), (-1.6, 1.7), (-2.6, 1.7)]), X-.025), cab, .035); p.glass(p.poly([(-1.92, .46), (-1.78, .40), (-.95, .40), (-.95, 1.05), (-1.42, 1.05)], .03), cab*(X > .4), .03)
    for z0 in (-.72, -.02, .68, 1.42): p.glass(p.poly([(z0, .46), (z0+.42, .46), (z0+.42, .98), (z0, .98)], .05), cab*(X > .4), .03)
    p.put((60, 62, 66), p.is_('nose')*(Y < -.70)*(X > .40)*(Z > -2.65)*(Z < -2.0)*(p.ny < .5)*(np.hypot(X-.52, 0*Y) < .15), METAL); p.props(M, hub=(200, 203, 206)); p.lamps(M); p.finish(out)

def turboprop():
    c = Craft('turboprop', 'Regional turboprop')
    c.fuselage([[-11.6, .10, -.62, -.38, 2], [-11.4, .42, -.95, -.02, 2], [-10.8, .80, -1.25, .42, 2.05], [-10.0, 1.08, -1.40, .88, 2.1], [-9.3, 1.24, -1.46, 1.28, 2.1], [-8.5, 1.33, -1.48, 1.40, 2.05], [-7.5, 1.35, -1.48, 1.42, 2], [4.5, 1.35, -1.48, 1.42, 2], [7, 1.18, -.95, 1.42, 2], [9.5, .78, -.15, 1.38, 2], [11.8, .36, .55, 1.28, 2], [12.9, .12, .88, 1.16, 2]], (-7.0, 3.6), 64, .45, .25)
    w = [[0, -1.35, 2.65, 1.55, .17, .025], [4.4, -1.35, 2.65, 1.55, .17, .025], [13.5, -.75, 1.45, 1.75, .13, .02]]; c.wings('wing', w, ail=(9.4, 12.9, .76), flap=(1.3, 9.2, .74), tip=.5, sub=.8); c.body('fairing', [[-2.6, .30, 1.2, 1.42, 2], [-1.8, 1.0, 1.0, 1.72, 2.2], [0, 1.15, .9, 1.80, 2.3], [1.6, 1.0, 1.0, 1.66, 2.2], [3.1, .25, 1.2, 1.42, 2]], 32, .35)
    for i, sd in enumerate((-1, 1)):
        x = sd*4.05; e = 'eng'+'LR'[i]; c.body(e, [[-3.95, .32, -.36, .30, 2], [-3.8, .46, -.62, .40, 2.2], [-3.0, .54, -.72, .46, 2.4], [-1.4, .56, -.70, .48, 2.5], [.6, .48, -.56, .40, 2.3], [2.4, .26, -.26, .24, 2.1], [3.0, .05, -.02, .08, 2]], 36, .3, x, 1.22); c.prop(f'prop{i}', (x, 1.20, -4.15), 1.96, 6, .27, (.30, .75)); c.bar(e, (x+sd*.34, 1.15, -.2), (x+sd*.60, 1.08, .35), .15, .14)
        g = 'gear'+'LR'[i]; c.body('sponson'+'LR'[i], [[-1.9, .05, -.1, .1, 2], [-1.2, .36, -.34, .34, 2.4], [0, .46, -.42, .44, 2.6], [1.2, .36, -.34, .34, 2.4], [2.1, .05, -.1, .1, 2]], 28, .25, sd*1.30, -1.02); c.leg(g, (sd*1.55, -1.1, .25), (sd*1.95, -2.35, .25), .48, .25, 2, r=.09, retract=((0, 0, 1), sd*-1.25), door=[(sd*1.45, -1.46, -.25), (sd*.55, -1.50, -.25), (sd*.55, -1.50, .75), (sd*1.45, -1.46, .75)])
    c.leg('gearN', (0, -1.15, -9.1), (0, -2.45, -9.25), .36, .18, 2, r=.07, retract=((1, 0, 0), 1.55), door=[(-.22, -1.45, -9.2), (.22, -1.45, -9.2), (.22, -1.28, -10.5), (-.22, -1.28, -10.5)], brake=False, steer=True)
    c.fin([[1.1, 8.9, 4.0, 0, .05, 0], [1.9, 9.9, 3.1, 0, .11, 0], [5.3, 11.3, 2.1, 0, .11, 0]], rud=(1.6, 5.0, .66), tip=.12, sub=.7); c.tailplane([[0, 11.35, 1.75, 5.32, .11, 0], [3.9, 11.9, 1.05, 5.36, .10, 0]], elev=(.25, 3.6, .64), tip=.25, sub=.7); c.blob('fin', (0, 5.33, 12.1), (.20, .17, 1.15), 16, 10)
    nav(c, 13.55, 1.76, -.2, (0, 1.9, .5)); c.bar('cabin', (0, 1.4, -6), (0, 1.75, -5.8), .03, .015, 6); c.meta.update(eye=[-.52, .92, -9.45], hide=['cabin', 'tail', 'gear*', 'stab*', 'elev*', 'fin', 'rud', 'sponson*'], points=[[0, -.5, -11.6], [0, 1, 12.9], [-13.5, 1.7, 0], [13.5, 1.7, 0], [0, 5.4, 13], [-4.05, 1.2, -4.2], [4.05, 1.2, -4.2]], specs=dict(mass=13500, maxMass=22000, S=60, span=27, power=2*1950000, stall=86, cruise=275, vne=310, climb=1750, ceiling=25000, flaps=[0, 15, 25, 35], retract=True, reverse=True, autopilot=True))
    return c
def turboprop_paint(b, M, out, v):
    p = Paint(b, (245, 246, 247)); f = p.fus; X, Y, Z = p.ax, p.y, p.z; N, O, P = (20, 62, 92), (242, 122, 44), (226, 66, 74); al = f+p.is_('sponson?'); p.put(N, al*p.aa(-.62-Y+.10*smf(2, 12, Z)*6)); p.put(O, al*p.aa(.05-np.abs(Y+.54-.10*smf(2, 12, Z)*6))); t = p.is_('fin', 'rud')+f*(Z > 7.5); k = (Y-.9)*.55+(Z-10.2)*.8; p.put(N, t*p.aa(k-.2)); p.put(P, t*p.aa(.30-np.abs(k+.10))); p.put(O, t*p.aa(.22-np.abs(k+.62)))
    ff = p.is_('fin', 'rud'); r = np.hypot(Z-12.2, Y-3.5); p.put((250, 196, 62), ff*p.aa(.62-r)); p.put(N, ff*p.aa(.05-np.abs(np.abs(Y-3.18)-.13))*p.aa(.66-r)); p.sides('ISLAND CONNECT', -6.6, -1.6, .62, 1.12, N, f.astype(bool)); e = p.is_('eng?'); p.put(N, e*p.aa(-3.2-Z)); p.put(O, e*p.aa(.05-np.abs(Z+3.12))); p.put(BLACK, e*(Z < -3.72)*(Y < .88)*(np.abs(X-4.05) < .28)*(p.nz < -.3), MATTE); p.put((116, 108, 102), e*(np.hypot(0*X, Y-1.12) < .17)*(np.abs(X-4.05) > .48)*(Z > -.3)*(Z < .45), METAL)
    p.put((62, 64, 68), p.is_('wing?', 'stab?')*p.aa(np.where(p.is_('wing?'), np.interp(X, [4.4, 13.5], [-1.35, -.75]), np.interp(X, [0, 3.9], [11.35, 11.9]))+.13-Z), MATTE); p.frames(np.arange(-10.2, 12, .95), f); p.ln(Y+.25, f); p.ln(Y-1.18, f); p.ribs(np.arange(1.6, 13, .8), p.is_('wing?')); p.frames((-2.9, -1.6, -.3), e); p.corrug(Y, np.arange(1.8, 5, .4), p.is_('rud'))
    for z0 in np.arange(-6.5, 6.3, .78): p.glass(.19-np.maximum(np.hypot(Z-z0, np.maximum(np.abs(Y-.36)-.10, 0)), 0*Z), f*(X > .8), .035, (214, 217, 220))
    for z0, z1 in ((-7.95, -7.15), (6.15, 6.9)): p.ln(p.poly([(z0, -.75), (z1, -.75), (z1, .95), (z0, .95)], .06), f*(X > .5), .02)
    p.windscreen(f*(Z < -8.4), -8.9, (33, 66, 94), ((0, .62), (33, .56), (94, .50)), ((0, 1.16), (33, 1.14), (66, 1.08), (94, .92)), .04, .04, (64, 68, 72), .06)
    for s in ('L', 'R'): p.put(BLACK, p.is_('sponson'+s)*(p.ny < -.5)*p.aa(.45-np.abs(Z-.25))*(X < 1.72), MATTE)
    p.put(BLACK, p.is_('nose')*(p.ny < -.4)*p.aa(.18-X)*p.aa(.60-np.abs(Z+9.85)), MATTE); p.wheels([(('gearL', 'gearR'), (1.95, -2.35, .25), .48, .62), (('gearN',), (0, -2.45, -9.25), .36, .46)]); p.props(M, tip=(236, 236, 236), hub=(210, 212, 215)); p.lamps(M); p.finish(out, grime=.05)

def jettrainer():
    c = Craft('jettrainer', 'Jet trainer')
    c.fuselage([[-6.1, .02, -.20, -.16, 2], [-5.9, .09, -.28, -.07, 2], [-5.2, .24, -.44, .12, 2], [-4.2, .36, -.58, .30, 2.1], [-3.0, .42, -.66, .46, 2.3], [-1.5, .44, -.70, .62, 2.3], [0, .46, -.72, .74, 2.3], [1.5, .48, -.68, .68, 2.2], [3.2, .47, -.56, .52, 2.1], [4.6, .40, -.40, .42, 2], [5.4, .34, -.33, .35, 2], [5.55, .32, -.31, .33, 2]], (-2.4, 1.8), 60)
    c.canopy([[-4.15, .04, .27, .31, 2], [-3.95, .19, .29, .48, 2], [-3.4, .31, .36, .84, 2], [-2.8, .34, .42, 1.04, 2], [-1.9, .34, .50, 1.12, 2], [-1.1, .31, .58, 1.10, 2], [-.3, .20, .66, .94, 2], [.3, .05, .70, .78, 2]])
    w = [[0, -1.6, 3.5, -.32, .10, .008], [.6, -1.30, 3.05, -.33, .10, .008], [4.75, 1.05, 1.15, -.18, .09, .008]]; c.wings('wing', w, ail=(2.9, 4.5, .74), flap=(.85, 2.82, .74), tip=.22)
    for sd, s in ((-1, 'L'), (1, 'R')):
        x = sd*.60; n = 24; q = lambda w_, h, e: superq(n, w_, h, e); rows = [np.column_stack([a+np.array([x, .02]), np.full(n, z)]) for a, z in ((q(.17, .27, 3), -1.35), (q(.20, .30, 3), -1.95), (q(.225, .325, 3), -2.02), (q(.26, .36, 3), -1.9), (q(.29, .40, 2.8), -1.1), (q(.28, .40, 2.6), .4), (q(.20, .30, 2.4), 2.2), (q(.05, .08, 2), 3.8))]; c.loft(rows, 'intake'+s)
        c.leg('gear'+s, (sd*1.35, -.38, .55), (sd*1.42, -1.38, .65), .30, .17, r=.05, retract=((0, 0, 1), -sd*1.45), door=[(sd*1.50, -.46, .36), (sd*.55, -.54, .36), (sd*.55, -.54, .84), (sd*1.50, -.46, .84)])
        c.plate('abrk'+s, [(sd*.415, -.18, 2.7), (sd*.455, .22, 2.7), (sd*.43, .20, 3.7), (sd*.385, -.15, 3.7)], .03); c.moves('abrk'+s, hinge=[[sd*.43, -.18, 2.7], [sd*.46, .22, 2.7]], control='brake', gain=sd*.9)
    c.lathe('tail', (0, .01, 5.0), [(.52, .30), (.75, .27), (.76, .245), (.1, .24)], 28); c.fan('fan', (0, .01, 5.12), .24, 24)
    c.tailplane([[0, 4.1, 1.55, .12, .07, 0], [2.05, 5.15, .72, .05, .06, 0]], elev=(.44, 1.88, .55), tip=.14, gain=-.34); c.fin([[.38, 2.5, 3.0, 0, .05, 0], [.70, 3.3, 2.25, 0, .08, 0], [2.25, 4.85, .98, 0, .07, 0]], rud=(.62, 1.95, .68), tip=.16)
    c.leg('gearN', (0, -.52, -3.95), (0, -1.45, -4.10), .24, .14, r=.042, retract=((1, 0, 0), 1.55), door=[(-.11, -.585, -4.1), (.11, -.585, -4.1), (.11, -.50, -5.0), (-.11, -.50, -5.0)], brake=False, steer=True); c.bar('nose', (0, -.18, -6.05), (0, -.18, -6.65), .016, .010, 6); nav(c, 4.78, -.17, 1.5, (0, .85, .9))
    for sd in (-1, 1): c.strut('arm_rail', (sd*2.6, -.30, 1.0), (sd*2.6, -.52, 1.0), .7, .1); c.box('arm_rail', (sd*2.6, -.55, 1.0), (.07, .09, 1.7))
    c.body('arm_gun', [[-1.6, .05, -.95, -.80, 2], [-1.2, .14, -1.0, -.68, 2.2], [0, .18, -1.02, -.66, 2.3], [1.2, .10, -.92, -.66, 2.1], [1.5, .03, -.82, -.70, 2]], 20, .3); c.bar('arm_gun', (0, -.90, -1.4), (0, -.90, -1.95), .03); c.meta['optional'] = ['arm_rail', 'arm_gun']
    c.meta.update(eye=[0, .84, -2.85], hide=['cabin', 'canopy', 'tail', 'intake*', 'gear*', 'stab*', 'elev*', 'fin', 'rud', 'abrk*', 'fan'], points=[[0, 0, -6.1], [0, 0, 5.8], [-4.75, -.2, 1.5], [4.75, -.2, 1.5], [0, 2.3, 5.5]], guns=[[0, -.9, -2]], hardpoints=[[-2.6, -.68, 1.0], [2.6, -.68, 1.0]], exhaust=[[0, .01, 5.75]],
        specs=dict(mass=4100, maxMass=5700, S=16.7, span=9.5, thrust=26000, stall=100, cruise=430, vne=545, mach=.88, climb=9000, ceiling=42000, flaps=[0, 20, 45], gLimit=[-4, 8], retract=True))
    return c
def superq(n, w, h, e): a = np.arange(n)/n*2*np.pi+np.pi/n; c, s = np.cos(a), np.sin(a); return np.stack([np.sign(c)*np.abs(c)**(2/e)*w, np.sign(s)*np.abs(s)**(2/e)*h], 1)
def jettrainer_paint(b, M, out, v):
    en = v == 'enemy'; p = Paint(b, (70, 78, 90) if en else (240, 241, 243)); f = p.fus; X, Y, Z = p.ax, p.y, p.z; w = p.is_('wing?', 'ail?', 'flap?'); tl = p.is_('stab?', 'elev?'); ff = p.is_('fin', 'rud'); it = p.is_('intake?'); al = f+it+p.is_('abrk?'); R, N = (ORANGE, (26, 28, 32)) if en else ((208, 26, 36), (22, 38, 84))
    if en: p.camo([(90, 98, 108), (52, 60, 72)], 2.1); p.put((158, 166, 172), (al+w+tl)*p.aa(-p.ny*.3-.12, .05)); p.put(R, ff*p.aa(Y-1.6-(Z-5)*.3)); p.put(R, w*p.aa(X-4.25)); [p.badge('diamond', (R, N), p.x, Z, sx*3.1, 1.15, .46, w*(np.abs(p.ny) > .3)) for sx in (-1, 1)]; [p.badge('diamond', (R, N), Z, Y, 2.1, .1, .28, al*(sx*p.x > 0)) for sx in (-1, 1)]
    else:
        yc = np.interp(Z, [-6, -2, 2, 5.6], [-.16, -.12, .02, .12]); hw = np.interp(Z, [-6, -2, 5.6], [.05, .17, .26]); p.put(R, al*p.aa(hw-np.abs(Y-yc))); p.put(N, al*p.aa(.025-np.abs(Y-yc+hw+.055))); p.put(R, w*p.aa((X-2.4)*.8-(Z-.3)*.55)); p.put(N, w*p.aa(.04-np.abs((X-2.4)*.8-(Z-.3)*.55+.10))); p.put(R, tl*p.aa(X-1.2)); k = Y-1.05-(Z-4.5)*.45; p.put(R, ff*p.aa(k)); p.put(N, ff*p.aa(.05-np.abs(k+.10))); p.sides('JT-7', -5.0, -4.3, -.27, -.07, WHITE, f.astype(bool))
    p.put((36, 38, 42), p.is_('nose')*p.aa(.20-X)*(p.ny > .4)*(Z < -3.9)*(Z > -5.7), MATTE); p.put(BLACK, it*(Z < -1.3)*(np.maximum(np.abs(X-.60)/.205, np.abs(Y-.02)/.305) < 1)*(np.abs(p.nz) < .99), MATTE); p.put((92, 88, 86), p.is_('tail')*(Z > 5.48), METAL); p.put((30, 30, 32), p.is_('tail')*(np.hypot(X, Y-.01) < .252)*(Z > 5.05), MATTE); p.frames((-5.3, -4.3, -2.4, -1.2, .2, 1.4, 2.5, 3.9, 4.7), f); p.ln(Y+.36, f); p.ribs(np.arange(.9, 4.6, .46), p.is_('wing?')); p.ln(Z-.6-X*.4, p.is_('wing?')); p.corrug(Y, np.arange(.7, 1.9, .2), p.is_('rud'))
    k = p.is_('canopy'); p.glass(p.poly([(-3.98, .33), (-3.2, .40), (-1.5, .57), (-.45, .68), (-.5, 1.4), (-4.4, 1.4)]), k, .03, (50, 54, 60)); [p.put((56, 60, 66), k*p.aa(.024-np.abs(Z-z-(Y-.7)*.2)), PAINT) for z in (-3.35, -1.95)]; p.put((58, 60, 62), p.is_('arm_*'), MATTE)
    p.put(BLACK, p.is_('nose')*(p.ny < -.5)*p.aa(.08-X)*p.aa(.38-np.abs(Z+4.5)), MATTE); p.put((90, 96, 92), p.is_('wing?', 'cabin', 'nose')*(p.ny < -.4)*p.aa(.20-np.abs(Z-.60))*p.aa(X-.6)*p.aa(1.44-X), MATTE); p.wheels([(('gearL', 'gearR'), (1.42, -1.38, .65), .30, .17), (('gearN',), (0, -1.45, -4.10), .24, .14)]); p.props(M); p.lamps(M); p.finish(out, 2048 if not v else 1024)

def airliner():
    c = Craft('airliner', 'Airliner')
    c.fuselage([[-18.6, .10, -.80, -.52, 2], [-18.35, .48, -1.22, -.10, 2], [-17.6, .98, -1.66, .52, 2], [-16.6, 1.42, -1.90, 1.12, 2], [-15.8, 1.68, -1.97, 1.66, 2.02], [-14.8, 1.88, -1.98, 1.90, 2], [-13.5, 1.97, -1.98, 1.98, 2], [7.5, 1.97, -1.98, 1.98, 2], [11, 1.68, -1.25, 1.96, 2], [15, 1.05, -.05, 1.84, 2], [18.5, .46, .88, 1.66, 2], [19.9, .16, 1.22, 1.52, 2], [20.1, .05, 1.30, 1.44, 2]], (-10.5, 7.0), 72, .6, .35)
    w = [[0, -5.6, 8.2, -1.35, .14, .018], [1.9, -4.6, 7.1, -1.20, .135, .018], [6.0, -2.1, 4.5, -.85, .12, .018], [16.6, 4.3, 1.55, .15, .105, .015]]; c.wings('wing', w, ail=(12.3, 15.9, .76), flap=(2.3, 12.0, .76), tip=0, sub=1.0)
    from kit import foil
    c.body('fairing', [[-6.8, .4, -1.9, -1.5, 2], [-5, 1.9, -2.25, -1.0, 2.4], [-1, 2.15, -2.42, -.9, 2.6], [2.6, 2.0, -2.36, -.95, 2.5], [5.2, .5, -1.85, -1.4, 2]], 36, .5)
    for i, sd in enumerate((-1, 1)):
        s = 'LR'[i]; rows = []
        for t in np.linspace(0, 1, 8): a = t*1.25; p = foil(0, 1, .10, 0, 9); ch = 1.55-1.0*t; r = np.array([16.6+.75*math.sin(a)+.25*t, .15+.75*(1-math.cos(a))+1.55*t**1.5]); nrm = np.array([-math.sin(a*1.1), math.cos(a*1.1)]); rows.append(np.stack([sd*(r[0]+p[:, 1]*ch*nrm[0]), r[1]+p[:, 1]*ch*nrm[1], 4.3+1.55*t+p[:, 0]*ch], 1))
        c.loft(rows, 'wing'+s); x, y = sd*5.75, -2.05; c.lathe('eng'+s, (x, y, -5.1), [(.75, .88), (.25, .87), (.02, .93), (0, .98), (.08, 1.06), (.7, 1.16), (1.9, 1.17), (3.0, 1.02), (3.5, .90), (3.48, .84), (2.9, .80)], 40, cap0=False, cap1=False); c.lathe('eng'+s, (x, y, -5.1), [(2.4, .72), (3.4, .64), (4.3, .46), (4.32, .40), (4.1, .38), (4.9, .05)], 30); c.fan('fan'+str(i), (x, y, -4.42), .875, 40)
        c.plate('eng'+s, [(x, -1.05, -4.2), (x, -.95, -1.6), (x, -.95, 1.2), (x, -1.75, .1), (x, -1.45, -1.3)], .28); c.leg('gear'+s, (sd*3.6, -1.15, 1.1), (sd*3.8, -3.55, 1.0), .56, .36, 2, r=.13, retract=((0, 0, 1), -sd*1.42), door=[(sd*3.9, -1.48, .55), (sd*1.9, -1.72, .55), (sd*1.9, -1.72, 1.65), (sd*3.9, -1.48, 1.65)], gap=.86)
        for k, (a, b_) in enumerate(((3.0, 5.4), (6.3, 8.6), (8.8, 11.4))):
            h = lambda xx: float(np.interp(xx, [1.9, 6, 16.6], [-1.20, -.85, .15])); ze = lambda xx: float(np.interp(xx, [1.9, 6, 16.6], [-4.6, -2.1, 4.3])); cx = lambda xx: float(np.interp(xx, [1.9, 6, 16.6], [7.1, 4.5, 1.55])); P = [(sd*xx, h(xx)+.0575*cx(xx)*q, ze(xx)+f_*cx(xx)) for xx, f_, q in ((a, .58, 1.02), (b_, .58, 1.02), (b_, .735, .72), (a, .735, .72))]; c.plate('spoil'+s+str(k), P, .03); hp = [list(P[0]), list(P[1])]; hp = hp if sd > 0 else hp[::-1]; c.moves('spoil'+s+str(k), hinge=[[round(float(q), 4) for q in r_] for r_ in hp], control='spoiler', gain=-.75)
        for xx in (4.3, 7.6, 10.6): zz = float(np.interp(xx, [1.9, 6, 16.6], [2.5, 2.4, 5.85])); yy = float(np.interp(xx, [1.9, 6, 16.6], [-1.20, -.85, .15])); c.blob('wing'+s, (sd*xx, yy-.20, zz-.35), (.13, .17, 1.15), 12, 8)
    c.leg('gearN', (0, -1.6, -14.2), (0, -3.72, -14.35), .38, .20, 2, r=.09, retract=((1, 0, 0), 1.52), door=[(-.30, -1.965, -14.4), (.30, -1.965, -14.4), (.30, -1.90, -16.3), (-.30, -1.90, -16.3)], brake=False, steer=True)
    c.fin([[1.55, 11.2, 8.0, 0, .04, 0], [2.3, 13.4, 5.7, 0, .10, 0], [7.9, 17.6, 2.35, 0, .09, 0]], rud=(2.4, 7.4, .70), tip=.3, sub=.9); c.tailplane([[0, 15.0, 3.9, 1.42, .10, 0], [6.5, 18.6, 1.35, 1.95, .09, 0]], elev=(.85, 6.1, .70), tip=.3, sub=.9, gain=-.32); nav(c, 17.45, 1.5, 5.6, (0, 2.02, -1)); [l.update(r=.22) for l in c.meta['lights'] if l['kind'] == 'nav']
    for z in (-9, 2): c.plate('cabin', [(0, 1.95, z), (0, 1.95, z+.5), (0, 2.28, z+.5), (0, 2.28, z+.28)], .04)
    c.meta.update(eye=[-.58, 1.02, -15.95], hide=['cabin', 'tail', 'gear*', 'stab*', 'elev*', 'fin', 'rud', 'fairing'], points=[[0, -.7, -18.6], [0, 1.4, 20.1], [-17.4, 1.6, 5], [17.4, 1.6, 5], [0, 8, 19.5], [-5.75, -3.2, -4], [5.75, -3.2, -4]], exhaust=[[-5.75, -2.05, -.8], [5.75, -2.05, -.8]], specs=dict(mass=52000, maxMass=78000, S=124, span=35.6, thrust=2*120000, stall=108, cruise=450, vne=350, mach=.82, climb=2400, ceiling=39000, flaps=[0, 5, 15, 30, 40], retract=True, reverse=True, spoilers=True, autopilot=True))
    return c
def airliner_paint(b, M, out, v):
    p = Paint(b, (246, 247, 248)); f = p.fus; X, Y, Z = p.ax, p.y, p.z; N, T, S = (12, 48, 106), (20, 148, 176), (250, 190, 60); t = p.is_('fin', 'rud')+f*(Z > 8); k = Y*.50+(Z-16)*.62; p.put(N, t*p.aa(k-.55)); p.put(T, t*p.aa(.42-np.abs(k+.02))); p.put(S, t*p.aa(.12-np.abs(k+.70))); p.put((188, 193, 199), f*p.aa(-1.12-Y)); p.put(N, f*p.aa(.05-np.abs(Y+1.05)))
    ff = p.is_('fin', 'rud'); r = np.hypot(Z-18.6, Y-5.3); p.put(S, ff*p.aa(1.02-r)); [p.put(N, ff*p.aa(.07-np.abs(Y-y0))*p.aa(1.06-r)) for y0 in (4.95, 4.65, 4.40)]; p.sides('ARCHIPELAGO', -12.6, -4.6, .92, 1.62, N, f.astype(bool)); e = p.is_('eng?'); p.put(N, e*(Z > -4.95)*(Z < -2.0)*(np.hypot(X-5.75, Y+2.05) > .95)); p.put(T, e*p.aa(.07-np.abs(Z+2.15))); p.put(STEEL, e*(Z < -4.97)*(np.hypot(X-5.75, Y+2.05) > .88), METAL); p.put((54, 56, 60), e*(np.hypot(X-5.75, Y+2.05) < .895)*(Z < -3.5)*(Z > -5.02), MATTE); p.put((128, 120, 112), e*(Z > -1.75)*(np.hypot(X-5.75, Y+2.05) < .80), METAL); p.put(WHITE, e*(Y > -1.3)*(Z > -3.4))
    w = p.is_('wing?', 'ail?', 'flap?', 'spoil*'); p.put((196, 200, 205), w*(X < 16.55)); p.put((170, 174, 180), w*(p.ny > .5)*(X < 16.5)*p.aa(Z-np.interp(X, [1.9, 6, 16.6], [-4.0, -1.7, 4.45]))*p.aa(np.interp(X, [1.9, 6, 16.6], [.6, 1.1, 5.4])-Z)); p.put(STEEL, w*(X > 2.1)*(X < 16.5)*p.aa(np.interp(X, [1.9, 6, 16.6], [-4.6, -2.1, 4.3])+.22-Z), METAL); p.put(T, w*p.aa(X-16.75)); p.put(STEEL, p.is_('stab?', 'fin')*p.aa(np.where(p.is_('fin'), np.interp(Y, [2.3, 7.9], [13.4, 17.6]), np.interp(X, [0, 6.5], [15.0, 18.6]))+.13-Z), METAL)
    p.frames(np.arange(-16.5, 19, 1.6), f); p.ln(Y+.55, f); p.ribs(np.arange(2.4, 16, 1.1), p.is_('wing?'))
    dz = [(-14.35, -13.45), (9.3, 10.15)]; 
    for a, b_ in dz: p.ln(p.poly([(a, -.62), (b_, -.62), (b_, 1.18), (a, 1.18)], .1), f*(X > .8), .03)
    for z0 in np.arange(-12.9, 8.9, .53): p.glass(.115-np.hypot(Z-z0, np.maximum(np.abs(Y-.42)-.075, 0)), f*(X > 1.2), .035, (216, 219, 222), (30, 42, 52))
    p.windscreen(f*(Z < -14.6), -15.0, (31, 62, 91), ((0, .80), (31, .74), (91, .68)), ((0, 1.44), (31, 1.42), (62, 1.36), (91, 1.16)))
    p.put(BLACK, p.is_('fairing')*(p.ny < -.5)*p.aa(.62-np.abs(Z-1.1))*(X > .15)*(X < 2.2), MATTE); p.put(BLACK, p.is_('nose')*(p.ny < -.5)*p.aa(.24-X)*p.aa(.85-np.abs(Z+15.35)), MATTE); p.wheels([(('gearL', 'gearR'), (3.8, -3.55, 1.0), .56, 1.30), (('gearN',), (0, -3.72, -14.35), .38, .52)]); p.props(M); p.lamps(M); p.finish(out, grime=.04)

PLANES = dict(glider=(glider, glider_paint, ['']), floatplane=(floatplane, floatplane_paint, ['']), turboprop=(turboprop, turboprop_paint, ['']), jettrainer=(jettrainer, jettrainer_paint, ['', 'enemy']), airliner=(airliner, airliner_paint, ['']))
