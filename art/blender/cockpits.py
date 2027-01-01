"""Cockpit interiors. The pilot's eye is the origin, looking along -z, so one interior can serve several planes.
meta.panel lists the corners of the live instrument screen: bottom left, bottom right, top right, top left."""
import math
import numpy as np
from kit import Craft, vec
from paint import *
DARK, TRIM, LEATHER, GREEN = (44, 46, 50), (70, 72, 76), (88, 62, 42), (74, 88, 74)

def path(c, part, pts, r, n=6):
    for a, b in zip(pts[:-1], pts[1:]): c.bar(part, a, b, r, n=n)
def bow(w, top, sill, z0, z1, n=9): return [(w*math.sin(a), sill+(top-sill)*max(math.cos(a), 0)**.8, z0+(z1-z0)*max(math.cos(a), 0)) for a in np.linspace(-math.pi/2, math.pi/2, n)]
def screen(c, x0, x1, y0, y1, z, lean=.03): c.meta['panel'] = [[x0, y0, z+lean], [x1, y0, z+lean], [x1, y1, z], [x0, y1, z]]; c.meta['panelAspect'] = round((x1-x0)/(y1-y0), 3)
def stick(c, x, y, z, h=.34, two=False): c.bar('stick', (x, y, z), (x, y+h*.7, z), .014, .012); c.bar('stick', (x, y+h*.66, z), (x, y+h, z-.02), .020, .024, 10); c.blob('stick', (x, y+h+.008, z-.022), (.026, .018, .026), 10, 6); c.moves('stick', pivot=[x, y, z], control='stick', gain=[.30, .24])
def yoke(c, n, x, y, z):
    c.bar(n, (x, y, z-.26), (x, y, z), .017); c.box(n, (x, y, z), (.09, .05, .03))
    for s in (-1, 1): path(c, n, [(x+s*.04, y, z), (x+s*.13, y+.01, z), (x+s*.155, y+.05, z+.01), (x+s*.15, y+.13, z+.01)], .014, 8)
    c.moves(n, pivot=[x, y, z], control='yoke', gain=[1.2, .09])
def pedals(c, x, y, z):
    for s, n in ((-1, 'L'), (1, 'R')): c.box('pedal'+n, (x+s*.11, y, z), (.10, .13, .02)); c.bar('pedal'+n, (x+s*.11, y-.06, z), (x+s*.11, y-.16, z-.04), .010); c.moves('pedal'+n, slide=[0, 0, s*.06], control='yaw')
def levers(c, x, y, z, names, dx=.045, h=.13, r=.016):
    for i, n in enumerate(names):
        q = x+i*dx; c.bar(n, (q, y, z), (q, y+h, z), .006); c.blob(n, (q, y+h, z), (r, r, r*1.1), 10, 6); c.moves(n, hinge=[[x-.05, y-.03, z], [x+.05, y-.03, z]], control='throttle' if n.startswith('thr') else n, gain=-.75)
def seat(c, n, x, y, z, w=.46): c.box(n, (x, y, z-.20), (w, .10, .48)); c.box(n, (x, y+.36, z+.10), (w, .68, .09)); c.box(n, (x, y+.80, z+.11), (w*.55, .16, .07))

def light():
    c = Craft('light', 'Two-seat cabin'); x0, x1 = -.40, .88; m = (x0+x1)/2
    c.box('frame', (m, -.335, -1.02), (1.30, .03, .40)); c.box('frame', (m, -.36, -.835), (1.30, .05, .03)); c.box('frame', (m, -.57, -.88), (1.30, .44, .03)); c.box('frame', (m, -1.18, -.35), (1.30, .03, 1.5)); c.box('frame', (m, .30, .28), (1.24, .03, 1.1)); c.box('frame', (m, -.95, -1.1), (1.3, .5, .03))
    for s, x in ((-1, x0), (1, x1)):
        c.bar('frame', (x, -.34, -1.20), (x+s*-.05, .29, -.26), .030, .026); c.bar('frame', (x, -.34, -1.15), (x, -.34, .85), .034); c.bar('frame', (x-s*.05, .29, -.28), (x-s*.05, .29, .85), .032); c.bar('frame', (x, -.34, .10), (x-s*.05, .29, .10), .026); c.box('frame', (x+s*.015, -.76, -.15), (.03, .86, 1.9)); c.box('frame', (x-s*.03, -.50, -.25), (.05, .04, .36))
    c.bar('frame', (x0+.05, .29, -.27), (x1-.05, .29, -.27), .032); c.bar('frame', (m, -.33, -1.19), (m, .29, -.27), .012); c.box('frame', (m, .20, -.36), (.16, .05, .02)); c.box('frame', (m, -.285, -1.0), (.06, .07, .06)); c.box('frame', (m, -.94, -.80), (.20, .28, .12))
    for i, n in enumerate(('throttle', 'propctl', 'mixture')): c.bar(n, (m-.06+i*.06, -.87, -.74), (m-.06+i*.06, -.87, -.64), .006); c.blob(n, (m-.06+i*.06, -.87, -.635), (.019, .019, .015), 12, 6); c.moves(n, slide=[0, 0, -.06], control=n)
    c.box('flaplever', (m+.16, -.84, -.79), (.03, .02, .05)); c.moves('flaplever', slide=[0, -.06, 0], control='flap'); yoke(c, 'yokeL', 0, -.60, -.56); yoke(c, 'yokeR', .50, -.60, -.56); pedals(c, 0, -1.0, -.95); seat(c, 'seat', 0, -.82, .12); seat(c, 'seat', .50, -.82, .12); screen(c, x0+.02, x1-.02, -.785, -.365, -.860, .0); return c
def fighter():
    c = Craft('fighter', 'Fighter cockpit'); tub(c, .36); path(c, 'frame', bow(.33, .22, -.28, -.66, -.34), .020); path(c, 'frame', bow(.36, .33, -.28, .05, .05), .018)
    for s in (-1, 1): c.bar('frame', (s*.13, -.27, -.98), (s*.12, .20, -.42), .013); c.bar('frame', (s*.35, -.28, -.75), (s*.35, -.28, .7), .024)
    c.box('sight', (0, -.235, -.74), (.13, .05, .16)); c.bar('sight', (0, -.22, -.70), (0, -.17, -.70), .030, .034, 14); c.box('sightglass', (0, -.095, -.72), (.11, .12, .005)); [c.bar('sight', (s*.06, -.21, -.72), (s*.06, -.03, -.72), .005) for s in (-1, 1)]
    c.meta['clear'] = ['sightglass']; c.meta['sight'] = [0, -.095, -.72]; stick(c, 0, -.94, -.30); levers(c, -.305, -.50, -.28, ['throttle', 'propctl', 'mixture'], .03); pedals(c, 0, -.98, -.88); seat(c, 'seat', 0, -.86, .16, .44); screen(c, -.32, .32, -.70, -.315, -.70, .03); return c
def tub(c, w, zp=-.70, top=-.275):
    c.box('frame', (0, top-.012, zp-.16), (w*1.85, .025, .36)); c.box('frame', (0, top-.03, zp+.005), (w*1.85, .035, .03)); c.box('frame', (0, -.53, zp-.035), (w*1.95, .47, .025)); c.box('frame', (0, -1.07, -.25), (w*2, .03, 1.5)); c.box('frame', (0, -.5, .44), (w*2, 1.1, .04))
    for s in (-1, 1): c.box('frame', (s*(w+.012), -.68, -.15), (.025, .80, 1.45)); c.box('frame', (s*(w-.07), -.56, -.12), (.14, .10, .80)); [c.box('frame', (s*(w-.07), -.50, z), (.09, .025, .10)) for z in (-.02, .14)]
def jet():
    c = Craft('jet', 'Jet cockpit'); tub(c, .39, -.72, -.26); path(c, 'frame', bow(.37, .30, -.26, -.80, -.50), .017); path(c, 'frame', bow(.39, .42, -.26, .30, .30), .022)
    for s in (-1, 1): c.bar('frame', (s*.38, -.26, -.85), (s*.38, -.26, .7), .022); c.bar('sight', (s*.075, -.23, -.80), (s*.07, .00, -.72), .006)
    c.box('sight', (0, -.225, -.79), (.20, .07, .22)); c.plate('sightglass', [(-.07, -.17, -.82), (.07, -.17, -.82), (.07, .00, -.71), (-.07, .00, -.71)], .005); c.meta['clear'] = ['sightglass']; c.meta['sight'] = [0, -.085, -.765]; c.box('frame', (-.19, -.215, -.74), (.05, .03, .03)); c.box('frame', (.19, -.215, -.74), (.05, .03, .03))
    stick(c, 0, -.94, -.28, .36); c.box('throttle', (-.325, -.46, -.24), (.05, .09, .11)); c.moves('throttle', slide=[0, 0, -.16], control='throttle'); c.box('gearlever', (-.335, -.45, -.64), (.014, .014, .07)); c.blob('gearlever', (-.335, -.45, -.60), (.02, .02, .012), 12, 6); c.moves('gearlever', hinge=[[-.4, -.45, -.68], [-.3, -.45, -.68]], control='gear', gain=.6)
    pedals(c, 0, -.98, -.90); seat(c, 'seat', 0, -.86, .18, .46); path(c, 'seat', [(-.06, -.80, -.06), (-.03, -.74, -.07), (.03, -.74, -.07), (.06, -.80, -.06)], .010); screen(c, -.345, .345, -.71, -.30, -.72, .03); return c
def glider():
    c = Craft('glider', 'Glider cockpit'); w = .32
    for s in (-1, 1): path(c, 'frame', [(s*.06, -.36, -1.35), (s*.20, -.33, -1.05), (s*.30, -.30, -.60), (s*.33, -.28, 0), (s*.33, -.27, .6)], .020); c.box('frame', (s*.335, -.62, -.25), (.025, .66, 1.5)); c.plate('frame', [(s*.32, -.90, -.95), (s*.32, -.31, -.95), (s*.10, -.37, -1.38), (s*.10, -.80, -1.38)], .02)
    path(c, 'frame', bow(.33, .30, -.27, .16, .16), .014); c.box('frame', (0, -.95, -.5), (.64, .03, 1.9)); c.box('frame', (0, -.64, -1.385), (.24, .62, .03)); c.box('frame', (0, -.355, -1.33), (.20, .02, .14)); c.body('pod', [[-.90, .10, -.60, -.33, 2.6], [-.84, .19, -.62, -.29, 3], [-.70, .205, -.625, -.285, 3.4], [-.685, .20, -.62, -.29, 3.4]], 28, .1); c.box('pod', (0, -.76, -.80), (.13, .34, .14)); stick(c, 0, -.94, -.34, .36)
    c.bar('brakelever', (-.27, -.52, -.55), (-.27, -.52, -.28), .010); c.blob('brakelever', (-.27, -.52, -.27), (.022, .022, .03), 12, 6); c.moves('brakelever', slide=[0, 0, .16], control='brake'); c.blob('release', (-.13, -.66, -.74), (.022, .022, .022), 12, 6); c.moves('release', slide=[0, 0, .05], control='release'); c.bar('frame', (0, -.36, -1.36), (0, -.25, -1.34), .0025, n=4); pedals(c, 0, -.82, -1.18); seat(c, 'seat', 0, -.84, .18, .48); screen(c, -.175, .175, -.60, -.31, -.680, .0); return c
def heavy():
    c = Craft('heavy', 'Two-crew flight deck'); x0, x1 = -.50, 1.54; m = (x0+x1)/2
    c.box('frame', (m, -.30, -1.03), (2.04, .05, .40)); c.box('frame', (m, -.325, -.84), (1.94, .09, .05)); c.box('frame', (m, -.60, -.88), (2.04, .52, .03)); c.box('frame', (m, -1.20, -.2), (2.04, .03, 2)); c.box('frame', (m, .50, .28), (1.9, .05, 1.1)); c.box('frame', (m, -.95, -1.2), (2.04, .6, .03)); c.box('overhead', (m, .44, .05), (.62, .07, .66)); c.box('frame', (m, .47, -.40), (1.9, .09, .28))
    for s, x in ((-1, x0), (1, x1)):
        c.bar('frame', (x, -.30, -1.0), (x-s*.06, .46, -.48), .050, .045); c.bar('frame', (x+s*.05, -.32, -1.0), (x+s*.05, -.32, .8), .05); c.bar('frame', (x+s*.02, -.32, -.02), (x-s*.03, .48, .02), .045); c.box('frame', (x+s*.06, -.78, -.1), (.04, .88, 1.9)); c.box('frame', (x+s*-.02, -.60, .05), (.16, .08, .60)); c.bar('frame', (x-s*.52, -.29, -1.20), (x-s*.53, .46, -.53), .032)
    c.bar('frame', (m, -.29, -1.22), (m, .46, -.53), .036); c.box('pedestal', (m, -1.0, -.52), (.34, .42, .66)); levers(c, m-.07, -.79, -.60, ['thr1', 'thr2'], .05, .15, .020); levers(c, m+.11, -.79, -.60, ['flap'], .03, .12); levers(c, m-.135, -.79, -.60, ['spoiler'], .03, .12); c.blob('gearlever', (m, -.62, -.845), (.024, .024, .018), 12, 6); c.moves('gearlever', slide=[0, -.08, 0], control='gear')
    yoke(c, 'yokeL', 0, -.60, -.50); yoke(c, 'yokeR', 2*m, -.60, -.50); pedals(c, 0, -1.02, -1.0); seat(c, 'seat', 0, -.84, .16, .52); seat(c, 'seat', 2*m, -.84, .16, .52); screen(c, x0+.06, x1-.06, -.80, -.375, -.860, 0.); return c

def paint(b, M, out, v):
    i = M['id']; g = {'light': (56, 58, 62), 'fighter': GREEN, 'jet': (74, 80, 88), 'glider': (176, 178, 180), 'heavy': (96, 102, 110)}[i]; p = Paint(b, g); x, y, z = p.x, p.y, p.z; fr = p.is_('frame', 'pod'); p.M[:] = MATTE; top = fr*(p.ny > .6)*(z < -.66)*(y > -.45)*(y < -.2); p.put((26, 27, 29), top, MATTE)
    if i in ('light', 'heavy', 'glider'): p.put((196, 194, 188) if i != 'glider' else (222, 224, 226), fr*(y < -.37)*(np.abs(p.nx) > .9)*(z > -.85), MATTE); p.put((204, 203, 198), fr*(p.ny < -.5)*(y > .2), MATTE); p.put((58, 54, 50), fr*(y < -.92), MATTE)
    if i in ('fighter', 'jet'): p.put((38, 40, 43), fr*(p.ny > .8)*(y > -.56)*(y < -.45), MATTE); k = (np.sin(x*95)*np.sin(z*95) > .62)*fr*(p.ny > .8)*(y > -.56)*(y < -.44); p.put((170, 172, 168), k, MATTE)
    if i == 'heavy':
        o = p.is_('overhead', 'pedestal'); p.put((60, 64, 70), o, MATTE); k = o*(np.abs(p.ny) > .8)*(np.abs(np.sin(x*62)) > .80)*(np.abs(np.sin(z*62)) > .80); p.put((206, 208, 204), k, MATTE); p.put((240, 168, 60), k*(np.sin(x*31+z*53) > .86), MATTE)
    p.put((30, 31, 33), p.is_('stick', 'yoke?', 'sight', 'pedal?'), MATTE); p.put(STEEL, p.is_('pedal?')*(np.abs(np.sin(y*160)) > .8), METAL); p.put((16, 24, 30), p.is_('sightglass'), GLASS); p.put(STEEL, p.is_('throttle', 'propctl', 'mixture', 'thr?', 'flap', 'spoiler'), METAL); p.put(LEATHER if i in ('light', 'fighter') else (64, 70, 82), p.is_('seat'), MATTE); p.C *= (1-.35*(p.is_('seat')*np.clip(1-np.abs((x*9) % 1-.5)*12, 0, 1)))[..., None]
    for n, c in (('throttle', (30, 31, 33)), ('propctl', (40, 84, 170)), ('mixture', (190, 34, 30)), ('thr?', (236, 236, 236)), ('flap', (60, 62, 66)), ('spoiler', (60, 62, 66)), ('release', (236, 196, 30)), ('brakelever', (40, 96, 190)), ('gearlever', (230, 230, 230)), ('flaplever', (230, 230, 230))):
        q = p.is_(n); hi = q*(y > np.quantile(y[q], .45)) if q.any() and n in ('propctl', 'mixture') and i == 'fighter' else q; p.put(c, hi, MATTE)
    p.finish(out, 1024, grime=.06)
CRAFT = {n: (f, paint, ['']) for n, f in dict(light=light, fighter=fighter, jet=jet, glider=glider, heavy=heavy).items()}
USE = dict(trainer='light', bush='light', twin='light', floatplane='light', helicopter='light', aero='fighter', fighter='fighter', interceptor='fighter', jettrainer='jet', glider='glider', bomber='heavy', turboprop='heavy', airliner='heavy')
