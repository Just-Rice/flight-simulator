"""Cockpit interiors. The pilot's eye is the origin, looking along -z. Each fits the planes listed in USE: walls follow their cabins.
meta.panel lists the corners of the live instrument screen: bottom left, bottom right, top right, top left.
Every kind of surface is its own part (glare, dash, wall, floor, roof, post, rail, seat...), so paint goes by part, not by height."""
import math
import numpy as np
from kit import Craft, vec, unit, superring
from paint import *

def slab(c, part, x, y, z): c.box(part, ((x[0]+x[1])/2, (y[0]+y[1])/2, (z[0]+z[1])/2), (x[1]-x[0], y[1]-y[0], z[1]-z[0]))
def tube(c, part, pts, r, n=8):
    """one smooth pipe through all the points, so corners have no notches"""
    P = np.array(pts, float); D = [unit(q-p) for p, q in zip(P[:-1], P[1:])]; u = np.cross(D[0], [0, 0, 1]); u = unit(u) if np.linalg.norm(u) > .1 else vec(1, 0, 0); a = np.arange(n)/n*2*np.pi; rows = []
    for i, p in enumerate(P):
        d = unit(D[max(i-1, 0)]+D[min(i, len(D)-1)]); u = unit(u-d*(u@d)); w = np.cross(d, u); k = 1/max(.5, d@D[min(i, len(D)-1)]); rows.append(p+r*k*(np.cos(a)[:, None]*u+np.sin(a)[:, None]*w))
    c.loft(rows, part)
def soft(c, part, at, size, e=5., lean=0., n=20):
    """a padded box with round edges; lean tips its top back by that much per metre"""
    w, h, d = np.array(size)/2; rows = []
    for t, k in ((-1, .86), (-.93, .96), (-.7, 1), (.7, 1), (.93, .96), (1, .86)): r = superring(n, w*k, -d*k, d*k, e); rows.append(np.column_stack([at[0]+r[:, 0], np.full(n, at[1]+t*h), at[2]+r[:, 1]+lean*t*h]))
    c.loft(rows, part)
def knob(c, part, p, r, col, flat=1.): c.blob(part, p, (r, r, r*flat), 12, 6); c.knobs.append((part, tuple(p), r*1.25, col))
def bow(w, top, sill, z0, z1, n=15): return [(w*math.sin(a), sill+(top-sill)*max(math.cos(a), 0)**.8, z0+(z1-z0)*max(math.cos(a), 0)) for a in np.linspace(-math.pi/2, math.pi/2, n)]
def screen(c, x, y, z):
    """the live instruments, in a raised frame"""
    c.meta['panel'] = [[x[0], y[0], z+.004], [x[1], y[0], z+.004], [x[1], y[1], z+.004], [x[0], y[1], z+.004]]; c.meta['panelAspect'] = round((x[1]-x[0])/(y[1]-y[0]), 3); b = .014
    for X, Y in (((x[0]-b, x[1]+b), (y[0]-b, y[0])), ((x[0]-b, x[1]+b), (y[1], y[1]+b)), ((x[0]-b, x[0]), (y[0], y[1])), ((x[1], x[1]+b), (y[0], y[1]))): slab(c, 'bezel', X, Y, (z-.004, z+.012))
def stick(c, x, y, z, h=.34, r=.0): tube(c, 'stick', [(x, y-.02, z), (x, y+h*.55, z+.01), (x+r, y+h*.72, z)], .013); c.bar('stick', (x+r, y+h*.68, z), (x+r, y+h, z-.02), .020, .024, 12); c.blob('stick', (x+r, y+h+.006, z-.022), (.026, .018, .026), 12, 6); soft(c, 'boot', (x, y+.02, z), (.11, .06, .11), 2.4); c.moves('stick', pivot=[x, y, z], control='stick', gain=[.30, .24])
def yoke(c, n, x, y, z, dash):
    c.bar(n, (x, y, dash-.14), (x, y, z), .017, n=12); c.box(n, (x, y, z), (.10, .06, .035)); c.bar('dash', (x, y, dash-.01), (x, y, dash+.018), .032, .028, 14)
    for s in (-1, 1): tube(c, n, [(x+s*.03, y, z), (x+s*.12, y+.004, z), (x+s*.150, y+.025, z+.004), (x+s*.158, y+.06, z+.01), (x+s*.150, y+.135, z+.014)], .0145, 10)
    c.moves(n, pivot=[x, y, z], control='yoke', gain=[1.2, .09])
def pedals(c, x, y, z, gap=.11):
    """right rudder pushes the right pedal away"""
    for s, n in ((-1, 'L'), (1, 'R')): c.box('pedal'+n, (x+s*gap, y, z), (.10, .13, .018)); c.bar('pedal'+n, (x+s*gap, y-.01, z-.005), (x+s*gap, y-.02, z-.20), .011); c.moves('pedal'+n, slide=[0, 0, -s*.06], control='yaw')
WHITE2, RED2, BLUE2, BLACK2, GREY2, YELLOW2 = (232, 232, 230), (190, 34, 30), (40, 84, 170), (34, 35, 38), (120, 124, 130), (236, 196, 30)
LEVERS = dict(thr=('throttle', WHITE2, -1), prop=('propctl', BLUE2, -1), mix=('mixture', RED2, -1), flap=('flap', GREY2, 1), spoiler=('spoiler', GREY2, 1), bay=('bay', YELLOW2, 1))
def levers(c, top, x, z, names, dx=.045, h=.13, r=.016):
    """levers in slots on a stand whose top is at height `top`. Power levers start back and go forward; flaps and spoilers start forward and come back."""
    for i, n in enumerate(names):
        ctl, col, s = LEVERS[n.rstrip('1234')]; q = x+i*dx; H = np.array([q, top-.03, z]); t = H+[0, h*math.cos(.38), -s*h*math.sin(.38)]; c.bar(n, H, t, .0065); knob(c, n, t, r, col, 1.1); c.moves(n, hinge=[[q-.05, top-.03, z], [q+.05, top-.03, z]], control=ctl, gain=s*.75); c.slots.append((q, z, .07))
def plungers(c, x, y, dash, names=('throttle', 'propctl', 'mixture'), dx=.065):
    for i, n in enumerate(names): q = x+(i-(len(names)-1)/2)*dx; c.bar('dash', (q, y, dash-.01), (q, y, dash+.012), .020, .018, 14); c.bar(n, (q, y, dash-.08), (q, y, dash+.085), .006); knob(c, n, (q, y, dash+.092), .019, {'throttle': BLACK2, 'propctl': BLUE2, 'mixture': RED2}[n], .8); c.moves(n, slide=[0, 0, -.06], control=n)
def tab(c, n, x, y, dash, control, go, col=WHITE2):
    """a small handle in an upright slot: flaps or gear"""
    c.box('dash', (x, y+go/2, dash+.004), (.045, abs(go)+.06, .012)); c.slotsy.append((x, y+go/2, abs(go)/2+.014, dash)); c.bar(n, (x, y, dash-.01), (x, y, dash+.045), .006); knob(c, n, (x, y, dash+.050), .018, col, .7); c.moves(n, slide=[0, go, 0], control=control)
def seat(c, x, y, z, w=.46):
    soft(c, 'seat', (x, y, z-.20), (w, .11, .50), 6); soft(c, 'seat', (x, y+.35, z+.13), (w, .70, .10), 6, .12); soft(c, 'seat', (x, y+.80, z+.19), (w*.55, .17, .08), 4, .06); [c.bar('seatframe', (x+s*.06, y+.62, z+.165), (x+s*.06, y+.78, z+.185), .008) for s in (-1, 1)]; soft(c, 'seatframe', (x, y-.10, z-.14), (w*.8, .14, .42), 6)
    for s in (-1, 1): tube(c, 'belt', [(x+s*.07, y+.69, z+.122), (x+s*.075, y+.50, z+.099), (x+s*.06, y+.20, z+.063), (x+s*.03, y+.070, z+.030), (x+s*.015, y+.054, z-.05)], .011, 6)
def craft(id, name): c = Craft(id, name); c.knobs, c.slots, c.slotsy, c.grids = [], [], [], []; return c
def grid(c, part, x, z, y=None, step=.036):
    """a tidy block of switches. x, z: its edges on a level top; give y=(low, high) and a single z for an upright one"""
    c.grids.append((part, x, z, y, step)); Z = z if y is None else (z-.05, z+.05); c.focus.append((lambda a, b, d: x[0]-.02 < a < x[1]+.02 and Z[0]-.05 < d < Z[1]+.05 and b < (-.5 if part != 'overhead' else 9) and (part != 'overhead' or b > .3), 1.8))

def cabin(c, x0, x1, dash=-.88, low=-.84, roof=.30, sill=-.34, lean=.05, floor=-1.18, front=-1.16, back=.95, wind=(-1.20, -.27), door=.10, solid=None, r=.030, mid=.012):
    """an enclosed cabin: floor, walls with open windows, roof, windscreen posts, panel, front and back walls, all overlapping at the corners"""
    glare = sill+.005; m = (x0+x1)/2; w = .04
    slab(c, 'floor', (x0-w, x1+w), (floor-w, floor), (front-w, back+w)); slab(c, 'front', (x0-w, x1+w), (floor-w, glare-.01), (front-w, front)); slab(c, 'glare', (x0-.01, x1+.01), (glare-.03, glare), (wind[0]-.02, dash+.030)); c.bar('glare', (x0, glare-.022, dash+.030), (x1, glare-.022, dash+.030), .026, n=14)
    slab(c, 'dash', (x0-.01, x1+.01), (low, glare-.02), (dash-.03, dash)); slab(c, 'roof', (x0+lean-.03, x1-lean+.03), (roof, roof+.03), (wind[1]-.01, back+w)); c.bar('post', (x0+lean, roof-.005, wind[1]), (x1-lean, roof-.005, wind[1]), r+.002, n=12)
    c.plate('back', [(x0-w, floor-w, back+w/2), (x1+w, floor-w, back+w/2), (x1+w, sill, back+w/2), (x1-lean+.03, roof+.03, back+w/2), (x0+lean-.03, roof+.03, back+w/2), (x0-w, sill, back+w/2)], w)
    for s, x in ((-1, x0), (1, x1)):
        t = x-s*lean; slab(c, 'wall', sorted((x, x+s*w)), (floor-w, sill), (front-w, back+w)); c.bar('rail', (x+s*.005, sill-.005, wind[0]+.02), (x+s*.005, sill-.005, back+.01), r+.004, n=12); c.bar('post', (x, sill-.02, wind[0]), (t, roof+.005, wind[1]), r+.002, r, 12); c.bar('rail', (t, roof, wind[1]), (t, roof, back+.01), r, n=12)
        c.bar('post', (x+s*.005, sill-.004, door), (t, roof+.004, door), r-.002, r-.005, 12); soft(c, 'rest', (x-s*.018, -.55, (door-.15)), (.075, .05, .46), 4)
        if solid is not None: a = (x+s*w/2, t+s*w/2); c.plate('wall', [(a[0], sill-.02, solid), (a[0], sill-.02, back+.02), (a[1], roof+.01, back+.02), (a[1], roof+.01, solid)], w)
    if mid: c.bar('post', (m, glare-.01, wind[0]+.01), (m, roof, wind[1]), mid, n=10)
    return m
def light():
    c = craft('light', 'Two-seat cabin'); m = cabin(c, -.40, .80); d = -.88
    soft(c, 'mirror', (m, .215, -.33), (.17, .05, .02)); c.bar('mirror', (m, .23, -.33), (m, .30, -.30), .005); soft(c, 'compass', (m, -.285, -1.0), (.07, .08, .07), 3); plungers(c, m, -.79, d); tab(c, 'flaplever', m+.13, -.775, d, 'flap', -.045)
    for i, x in enumerate((0, 2*m)): yoke(c, 'yoke'+'LR'[i], x, -.775, -.58, d); pedals(c, x, -1.03, -.95, .09); seat(c, x, -.86, .16, .44)
    screen(c, (-.36, .76), (-.735, -.375), d); grid(c, 'dash', (-.34, -.14), d, (-.815, -.77)); return c
def bush():
    c = craft('bush', 'Bush cabin'); m = cabin(c, -.275, .675, roof=.285, lean=.035, floor=-1.05); d = -.88; x = .0
    soft(c, 'compass', (m, -.285, -1.0), (.07, .08, .07), 3); plungers(c, m+.02, -.79, d, dx=.055); tab(c, 'flaplever', m+.16, -.775, d, 'flap', -.045)
    for i, x in enumerate((-.01, 2*m+.01)): yoke(c, 'yoke'+'LR'[i], x, -.775, -.58, d); pedals(c, x, -1.03, -.95, .08); seat(c, x, -.86, .16, .38)
    screen(c, (-.235, .635), (-.735, -.375), d); return c
def twin():
    c = craft('twin', 'Twin-engine cabin'); m = cabin(c, -.335, .875, roof=.33, lean=.05, solid=None); d = -.88
    soft(c, 'compass', (m, -.285, -1.0), (.07, .08, .07), 3); soft(c, 'stand', (m, -.84, -.80), (.27, .15, .20), 8); levers(c, -.77, m-.10, -.80, ['thr1', 'thr2', 'prop1', 'prop2', 'mix1', 'mix2'], .040, .10, .0135)
    tab(c, 'gearlever', m-.205, -.825, d, 'gear', .055); tab(c, 'flaplever', m+.205, -.775, d, 'flap', -.045)
    for i, x in enumerate((0, 2*m)): yoke(c, 'yoke'+'LR'[i], x, -.79, -.58, d); pedals(c, x, -1.03, -.95, .09); seat(c, x, -.86, .16, .44)
    screen(c, (-.295, .835), (-.735, -.375), d); return c
def heli():
    """the pilot sits on the right, with a stick, a collective lever at the left hand, and glass down to the feet"""
    c = craft('heli', 'Helicopter cabin'); x0, x1, d, f = -.97, .37, -.80, -1.12; m = (x0+x1)/2; back, roof, sill = .55, .42, -.42
    nose = lambda a, w, y, z: (m+(x1-m)*w*math.sin(a), y, -.55+(z+.55)*max(math.cos(a), 0)**.7)
    front = [q for q in (nose(a, .95, f-.02, -1.12) for a in np.linspace(-math.pi/2, math.pi/2, 181)) if q[2] > -.78]; L, R = [q for q in front if q[0] < m], [q for q in front if q[0] > m]; c.plate('floor', [(x0-.02, f-.02, back+.03), (x0-.02, f-.02, -.55), *L[::4], *R[::4], (x1+.02, f-.02, -.55), (x1+.02, f-.02, back+.03)], .04)       # its front corners are cut back to the curved frame
    c.plate('back', [(x0-.03, f-.04, back+.02), (x1+.03, f-.04, back+.02), (x1+.03, sill, back+.02), (x1-.04, roof+.02, back+.02), (x0+.04, roof+.02, back+.02), (x0-.03, sill, back+.02)], .04); slab(c, 'roof', (x0+.05, x1-.05), (roof, roof+.03), (-.38, back+.03))
    tube(c, 'rail', [nose(a, 1, sill, -1.30) for a in np.linspace(-math.pi/2, math.pi/2, 17)], .018); tube(c, 'post', [nose(a, .95, f+.02, -1.12) for a in np.linspace(-math.pi/2, math.pi/2, 17)], .022); tube(c, 'post', [(m, f, -1.12), (m, -.75, -1.27), (m, sill, -1.30), (m, -.05, -1.10), (m, .24, -.72), (m, roof, -.34)], .018)
    c.bar('post', (x0+.06, roof-.004, -.37), (x1-.06, roof-.004, -.37), .030, n=12)
    for s, x in ((-1, x0), (1, x1)):
        slab(c, 'wall', sorted((x, x+s*.035)), (f-.04, sill), (-.56, back+.03)); c.bar('rail', (x, sill, -.57), (x, sill, back+.01), .030, n=12); c.bar('rail', (x-s*.06, roof, -.38), (x-s*.06, roof, back+.01), .028, n=12); c.bar('post', (x-s*.005, f, -.55), (x-s*.005, sill, -.55), .024, n=12); c.bar('post', (x, sill-.01, -.55), (x-s*.06, roof, -.37), .026, n=12); c.bar('post', (x, sill-.01, back-.03), (x-s*.06, roof, back-.03), .026, n=12)
    soft(c, 'dash', (m+.06, -.60, d-.06), (.74, .46, .12), 9); soft(c, 'glare', (m+.06, -.365, d-.05), (.78, .03, .20), 8); soft(c, 'stand', (m+.06, -.95, d-.02), (.22, .36, .26), 8); screen(c, (m-.27, m+.39), (-.735, -.41), d)
    slab(c, 'stand', (m-.02, m+.14), (f, -.80), (-.72, .10)); grid(c, 'stand', (m, m+.12), (-.60, .04))
    stick(c, 0, f+.02, -.36, .52, .0); pedals(c, 0, -1.02, -.86, .10); c.bar('collective', (-.27, -.86, .16), (-.27, -.80, -.22), .012, n=10); c.bar('collective', (-.27, -.80, -.20), (-.27, -.782, -.32), .019, n=12); c.box('collective', (-.27, -.775, -.345), (.05, .05, .05)); c.moves('collective', hinge=[[-.32, -.86, .16], [-.22, -.86, .16]], control='collective', gain=.42); soft(c, 'seatframe', (-.27, -.98, .17), (.07, .28, .10), 5)
    for x in (0, 2*m): seat(c, x, -.84, .16, .46)
    c.bar('rotorbrake', (m, roof+.01, -.10), (m, .34, -.24), .009); knob(c, 'rotorbrake', (m, .335, -.25), .016, RED2); soft(c, 'overhead', (m, .405, .04), (.30, .05, .36), 8); return c
def tub(c, w, dash=-.70, top=-.275, glare=-.235, behind=-.19, floor=-1.07, front=-1.14, back=.42):
    """an open single-seat cockpit sunk in the fuselage (see pit in kit.fuselage): walls, side shelves, firewall and a wall behind the head"""
    slab(c, 'floor', (-w-.03, w+.03), (floor-.03, floor), (front-.03, back+.05)); slab(c, 'front', (-w-.03, w+.03), (floor-.03, top-.012), (front-.03, front)); slab(c, 'dash', (-w-.01, w+.01), (-.775, glare-.03), (dash-.03, dash)); R = lambda k: [(x, glare+(top-glare)*abs(x/w)**2.2-k, 0) for x in np.linspace(-w, w, 15)]; c.loft([np.array(R(0)+R(.03)[::-1])+[0, 0, z] for z in (front-.03, dash+.03)], 'glare'); tube(c, 'glare', [(x, y-.018, dash+.03) for x, y, _ in R(0)], .021, 10)
    a = np.linspace(-1, 1, 15); c.plate('back', [(-w-.03, floor-.03, back+.02), (w+.03, floor-.03, back+.02)]+[(x*(w+.03), behind+(top-.02-behind)*abs(x)**2.4, back+.02) for x in a[::-1]], .05)
    for s in (-1, 1): slab(c, 'wall', sorted((s*w, s*(w+.03))), (floor-.03, top), (front-.03, back+.05)); c.bar('rail', (s*w, top, front-.01), (s*w, top, back+.03), .026, n=12); c.plate('shelf', [(s*(w-.0625), y, z) for y, z in ((-.55, .22), (-.55, -.47), (-.78, dash-.01), (floor-.01, dash-.01), (floor-.01, .22))], .145)       # slopes down at the front, so it never hides the dials
    return w
def hoop(c, w, top, sill, z0, z1, r, posts=None):
    """windscreen hoop; posts=(x, foot) adds two front posts that end on it"""
    tube(c, 'post', bow(w, top, sill, z0, z1, 21), r, 10)
    if posts: a = math.asin(posts[0]/w); q = (posts[0], sill+(top-sill)*math.cos(a)**.8, z0+(z1-z0)*math.cos(a)); [c.bar('post', (s*posts[1][0], posts[1][1], posts[1][2]), (s*q[0], q[1], q[2]), r*.75, n=10) for s in (-1, 1)]
def plain(id, name, w=.36):
    c = craft(id, name); tub(c, w, glare=-.215 if id == 'sport' else -.235, behind=-.195 if id == 'sport' else -.185); hoop(c, w-.02, .17 if id == 'sport' else .22, -.275, -.68, -.34, .018, (.12, (.13, -.245, -1.00)))
    stick(c, 0, -1.05, -.30, .44); c.box('stand', (-w+.055, -.515, -.28), (.10, .09, .18)); levers(c, -.475, -w+.022, -.28, ['thr', 'prop', 'mix'], .032, .11, .0145); pedals(c, 0, -.97, -.92); seat(c, 0, -.86, .17, .44); screen(c, (-w+.05, w-.05), (-.70, -.325), -.70); return c
def fighter():
    c = plain('fighter', 'Fighter cockpit'); soft(c, 'sight', (0, -.215, -.745), (.13, .07, .17), 6); c.bar('sight', (0, -.185, -.72), (0, -.160, -.72), .030, .034, 16); c.plate('sightglass', [(-.055, -.160, -.755), (.055, -.160, -.755), (.055, -.035, -.70), (-.055, -.035, -.70)], .005); [c.bar('sight', (s*.060, -.19, -.765), (s*.060, -.03, -.698), .005) for s in (-1, 1)]
    c.meta['clear'] = ['sightglass']; c.meta['sight'] = [0, -.10, -.728]; tab(c, 'gearlever', -.195, -.765, -.70, 'gear', .035); tab(c, 'flaplever', .195, -.735, -.70, 'flap', -.035); grid(c, 'shelf', (.245, .345), (-.44, .16)); grid(c, 'shelf', (-.345, -.245), (-.10, .16)); return c
def sport():
    c = plain('sport', 'Aerobatic cockpit', .34); soft(c, 'compass', (0, -.190, -.79), (.065, .07, .065), 3); return c
def jet():
    c = craft('jet', 'Jet cockpit'); w = tub(c, .365, -.72, -.27, -.255, -.25); hoop(c, .345, .27, -.27, -.80, -.48, .016); hoop(c, .355, .33, -.27, .36, .34, .018)
    c.box('sight', (0, -.235, -.80), (.20, .09, .20)); c.plate('sightglass', [(-.075, -.17, -.82), (.075, -.17, -.82), (.075, .00, -.71), (-.075, .00, -.71)], .005); [c.bar('sight', (s*.080, -.20, -.84), (s*.080, .005, -.707), .006) for s in (-1, 1)]; c.meta['clear'] = ['sightglass']; c.meta['sight'] = [0, -.085, -.765]; [c.box('glare', (s*.19, -.25, -.75), (.05, .05, .03)) for s in (-1, 1)]
    stick(c, 0, -1.05, -.28, .44); c.box('stand', (-w+.055, -.545, -.24), (.09, .03, .30)); soft(c, 'throttle', (-w+.055, -.455, -.16), (.05, .075, .10), 4); c.box('throttle', (-w+.055, -.51, -.16), (.014, .08, .05)); c.moves('throttle', slide=[0, 0, -.16], control='throttle'); c.slots.append((-w+.055, -.24, .12)); c.knobs.append(('throttle', (-w+.055, -.455, -.16), .07, BLACK2))
    tab(c, 'gearlever', -.195, -.775, -.72, 'gear', .04); tab(c, 'flaplever', .195, -.74, -.72, 'flap', -.035); pedals(c, 0, -.97, -.94); seat(c, 0, -.86, .17, .44); tube(c, 'handle', [(-.06, -.80, -.09), (-.045, -.73, -.10), (.045, -.73, -.10), (.06, -.80, -.09)], .010); screen(c, (-.315, .315), (-.715, -.325), -.72); grid(c, 'shelf', (.25, .35), (-.44, .16)); grid(c, 'shelf', (-.35, -.25), (.0, .16)); return c
def glider():
    c = craft('glider', 'Glider cockpit'); w = .285; st = [(-1.36, .10, -.325, -.74), (-1.10, .185, -.335, -.84), (-.70, .255, -.305, -.90), (-.25, w, -.285, -.90), (.45, w, -.275, -.90)]       # z, half width, rail, floor
    for s in (-1, 1): c.loft([np.array([[s*x, lo-.02, z], [s*(x+.02), lo-.02, z], [s*(x+.02), hi, z], [s*x, hi, z]]) for z, x, hi, lo in st], 'wall'); tube(c, 'rail', [(s*(x+.008), hi, z) for z, x, hi, lo in st], .017, 10)
    c.loft([np.array([[-x-.02, lo-.02, z], [x+.02, lo-.02, z], [x+.02, lo, z], [-x-.02, lo, z]]) for z, x, hi, lo in st], 'floor'); c.plate('front', [(-.13, -.78, -1.365), (.13, -.78, -1.365), (.13, -.335, -1.365), (.07, -.30, -1.365), (-.07, -.30, -1.365), (-.13, -.335, -1.365)], .03); tube(c, 'glare', [(-.12, -.335, -1.35), (-.07, -.305, -1.355), (0, -.290, -1.36), (.07, -.305, -1.355), (.12, -.335, -1.35)], .016, 10); a = np.linspace(-1, 1, 15); c.plate('back', [(-w-.02, -.92, .45), (w+.02, -.92, .45)]+[(x*(w+.02), .03-.315*abs(x)**2.4, .45) for x in a[::-1]], .04)
    hoop(c, w, .165, -.275, .20, .17, .013); c.body('pod', [[-.90, .10, -.60, -.33, 2.6], [-.84, .185, -.62, -.29, 3], [-.70, .198, -.625, -.285, 3.4], [-.685, .194, -.62, -.29, 3.4]], 32, .1); soft(c, 'pod', (0, -.76, -.80), (.13, .34, .13), 5); screen(c, (-.170, .170), (-.595, -.315), -.685); stick(c, 0, -.89, -.34, .33)
    c.box('bracket', (-w+.014, -.56, -.44), (.03, .05, .34)); c.bar('brakelever', (-w+.035, -.545, -.60), (-w+.035, -.545, -.29), .009); knob(c, 'brakelever', (-w+.04, -.545, -.28), .021, (40, 96, 190), 1.4); c.moves('brakelever', slide=[0, 0, .16], control='brake'); c.bar('bracket', (-.12, -.665, -.735), (-.12, -.665, -.71), .016, n=12); c.bar('release', (-.12, -.665, -.76), (-.12, -.665, -.69), .005); knob(c, 'release', (-.12, -.665, -.678), .021, YELLOW2); c.bar('bracket', (-.13, -.665, -.74), (-.04, -.665, -.77), .012); c.moves('release', slide=[0, 0, .05], control='release')
    c.bar('yaw', (0, -.30, -1.36), (0, -.15, -1.28), .0022, n=5); pedals(c, 0, -.74, -1.14, .075); seat(c, 0, -.82, .19, .42); return c
def deck(id, name, x0, x1, engines, handles, roof=.46, low=-.90, gearup=.06, props=False, bay=False):
    c = craft(id, name); d = -.88; m = cabin(c, x0, x1, dash=d, low=low, roof=roof, sill=-.33, lean=.07, floor=-1.20, front=-1.22, back=.95, wind=(-1.24, -.45), door=-.02, solid=.10, r=.042, mid=.030)
    for s, x in ((-1, x0), (1, x1)): q = .30; f = lambda t: (x-s*(q+.03*t), -.33+(roof+.33)*t, -1.23+.78*t); c.bar('post', f(0), f(1), .026, n=12)
    W = max(.30, .05*len(handles)+.10); soft(c, 'stand', (m, -1.0, -.56), (W, .42, .74), 9); levers(c, -.79, m-(len(handles)-1)*.0235, -.60, handles, .047, .145, .0165); c.levers_z = -.60
    grid(c, 'stand', (m-W/2+.03, m+W/2-.03), (-.43, -.24)); slab(c, 'overhead', (m-.30, m+.30), (roof-.05, roof+.01), (-.36, .34)); grid(c, 'overhead', (m-.27, m+.27), (-.33, .31)); tab(c, 'gearlever', m+W/2+.075, -.845, d, 'gear', gearup)
    for i, x in enumerate((0, 2*m)): yoke(c, 'yoke'+'LR'[i], x, -.79, -.52, d); pedals(c, x, -1.05, -1.0); seat(c, x, -.86, .18, .50)
    screen(c, (x0+.07, x1-.07), (-.735, -.375), d); return c
def heavy(): return deck('heavy', 'Airliner flight deck', -.62, 1.78, 2, ['spoiler', 'thr1', 'thr2', 'flap'])
def regional(): return deck('regional', 'Turboprop flight deck', -.50, 1.54, 2, ['thr1', 'thr2', 'prop1', 'prop2', 'flap'])
def bomber(): return deck('bomber', 'Bomber flight deck', -.60, 1.50, 4, ['thr1', 'thr2', 'thr3', 'thr4', 'prop1', 'prop2', 'prop3', 'prop4', 'flap', 'bay'], roof=.40)

DARK, OLIVE = (40, 42, 46), (84, 96, 78)
LOOK = dict(light=dict(dash=(50, 52, 56), wall=(188, 182, 170), post=(206, 204, 198), roof=(214, 212, 206), floor=(66, 60, 54), seat=(112, 78, 52)), bush=dict(dash=(44, 45, 48), wall=(120, 126, 112), post=(232, 186, 46), roof=(206, 200, 184), floor=(74, 66, 54), seat=(72, 78, 70)), twin=dict(dash=(62, 64, 70), wall=(178, 180, 184), post=(198, 200, 204), roof=(216, 216, 214), floor=(54, 58, 68), seat=(58, 66, 86)),
 heli=dict(dash=(46, 48, 52), wall=(150, 154, 160), post=(196, 44, 40), roof=(204, 206, 208), floor=(56, 58, 62), seat=(50, 54, 62)), sport=dict(dash=(48, 50, 54), wall=(206, 208, 210), post=(60, 62, 66), roof=(200,)*3, floor=(70, 72, 76), seat=(150, 40, 36)), fighter=dict(dash=(44, 46, 48), wall=OLIVE, post=(96, 106, 90), roof=OLIVE, floor=(62, 70, 58), seat=(96, 68, 46)), jet=dict(dash=(50, 54, 60), wall=(104, 112, 122), post=(70, 74, 80), roof=(104, 112, 122), floor=(58, 62, 68), seat=(70, 80, 66)),
 glider=dict(dash=(44, 46, 50), wall=(214, 214, 210), post=(228, 230, 232), roof=(220,)*3, floor=(140, 142, 144), seat=(72, 84, 104)), heavy=dict(dash=(108, 114, 122), wall=(128, 134, 142), post=(148, 152, 158), roof=(176, 178, 180), floor=(52, 56, 64), seat=(58, 72, 98)), regional=dict(dash=(92, 96, 100), wall=(150, 148, 142), post=(168, 168, 166), roof=(196, 196, 192), floor=(64, 60, 58), seat=(70, 62, 58)), bomber=dict(dash=(42, 44, 44), wall=OLIVE, post=(92, 102, 84), roof=(80, 90, 74), floor=(58, 64, 54), seat=(92, 66, 46)))
def paint(b, M, out, v):
    i = M['id']; L = LOOK[i]; p = Paint(b, L['wall']); x, y, z = p.x, p.y, p.z; p.M[:] = MATTE; I = p.is_; inner = lambda q, k: p.C.__imul__((1-k*q)[..., None]) is None
    for part, col in (('wall', L['wall']), ('back', L['wall']), ('front', DARK), ('floor', L['floor']), ('roof', L['roof']), ('rail', tuple(int(k*.86) for k in L['wall'])), ('post', L['post']), ('dash', L['dash']), ('stand', L['dash']), ('shelf', tuple(int(k*.8) for k in L['dash'])), ('overhead', (62, 66, 72)), ('pod', L['dash']), ('glare', (27, 28, 30)), ('bezel', (22, 23, 25)), ('rest', DARK), ('seat', L['seat']), ('seatframe', (58, 60, 64)), ('belt', (150, 146, 132) if i not in ('sport', 'glider') else (40, 62, 130)), ('stick', (30, 31, 33)), ('boot', (26, 27, 29)), ('yoke?', (34, 35, 38)), ('pedal?', (70, 72, 76)), ('sight', (30, 31, 33)), ('compass', (26, 27, 29)), ('mirror', (40, 42, 44)), ('handle', (226, 190, 30)), ('collective', (40, 41, 44)), ('bracket', (90, 94, 98)), ('yaw', (196, 40, 36)), ('rotorbrake', (70, 72, 76))): p.put(col, I(part), MATTE)
    trim = I('wall')*p.aa(.012-np.abs(y+.66), .003); p.put(tuple(int(k*.7) for k in L['wall']), trim); p.put(tuple(int(k*.62) for k in L['wall']), I('wall')*p.aa(-.67-y)*(i in ('light', 'twin', 'heavy', 'regional', 'heli')))
    s = I('seat'); p.C *= (1-.30*s*np.clip(1-np.abs((p.x*9) % 1-.5)*14, 0, 1)*(np.abs(p.nx) < .6))[..., None]; p.C *= (1-.12*I('floor')*((np.sin(x*70)*np.sin(z*70)) > .5))[..., None]; p.put(STEEL, I('pedal?')*(np.abs(p.nz) > .8)*(np.abs(np.sin(y*120)) > .75), METAL); p.put((196, 206, 214), I('mirror')*(p.nz > .8)*(np.abs(p.x-np.median(p.x[I('mirror') > 0]) if I('mirror').any() else 0) < .075), METAL) if I('mirror').any() else None
    p.put((16, 24, 30), I('sightglass'), GLASS); p.put((188, 192, 196), I('thr*', 'prop*', 'mix*', 'flap*', 'spoiler', 'bay', 'gearlever', 'release', 'brakelever'), METAL); near = lambda a: np.sqrt(sum((q-k)**2 for q, k in zip((p.x, y, z), a)))
    for part, at, r, col in b['knobs']: p.put(col, I(part)*p.aa(r-near(at), .002), MATTE)
    for qx, qz, l in b['slots']: p.put((14, 14, 16), I('stand', 'shelf')*(p.ny > .8)*p.aa(.0075-np.abs(p.x-qx))*p.aa(l-np.abs(z-qz)), MATTE)
    for qx, qy, l, qz in b['slotsy']: p.put((14, 14, 16), I('dash')*(p.nz > .8)*p.aa(.0075-np.abs(p.x-qx))*p.aa(l-np.abs(y-qy)), MATTE)
    for part, X, Z, Y, st in b['grids']:       # switches in straight rows that stop short of the edges
        q, lo, hi, face = (y, *Y, p.nz > .8) if Y else (z, *Z, (p.ny > .8) | (p.ny < -.8)); m = I(part)*face; nx, nq = max(1, round((X[1]-X[0])/st)), max(1, round((hi-lo)/st)); a, t = (p.x-X[0])/(X[1]-X[0])*nx, (q-lo)/(hi-lo)*nq; ok = m*(a > 0)*(a < nx)*(t > 0)*(t < nq); ca, ct = (X[1]-X[0])/nx, (hi-lo)/nq; d = np.maximum(np.abs(a % 1-.5)*ca, np.abs(t % 1-.5)*ct); k = np.floor(np.clip(a, 0, nx-1e-6))*7.3+np.floor(np.clip(t, 0, nq-1e-6))*3.1
        p.put((24, 25, 27), ok*p.aa(.0115-d), MATTE); p.put((196, 198, 194), ok*p.aa(.0070-d)*(np.sin(k*5) > -.55), MATTE); p.put((240, 168, 60), ok*p.aa(.0070-d)*(np.sin(k*5) <= -.85), MATTE)
    p.finish(out, 2048, grime=.05)
CRAFT = {f.__name__: (f, paint, ['']) for f in (light, bush, twin, heli, sport, fighter, jet, glider, heavy, regional, bomber)}
USE = dict(trainer='light', bush='bush', twin='twin', floatplane='light', helicopter='heli', aero='sport', fighter='fighter', interceptor='fighter', jettrainer='jet', glider='glider', bomber='bomber', turboprop='regional', airliner='heavy')
