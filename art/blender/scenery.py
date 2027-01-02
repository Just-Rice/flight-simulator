"""Props for the combat mode and the bigger map, grouped into sets that share a mesh file and a texture.
Ground items stand on y=0, boats float on y=0, weapons are centred. Long axis along z, front towards -z.
A piece with its own colour gets its own part name (crane.boom, hut.roof), so its paint ends exactly where it does."""
import math
import numpy as np
from kit import Set, foil, rotate, vec
from paint import *
ORANGE, CONC, RUST, HULL, RED, WARM = (214, 92, 24), (168, 166, 160), (132, 66, 40), (64, 74, 84), (206, 48, 40), (255, 214, 128)

# ------------------------------------------------------------------ shapes
def hullboat(c, part, L, W, draft, free, bow=.34, sheer=.35, n=9):
    rows = []
    for t in np.linspace(0, 1, n*2):
        z = -L/2+L*t; w = W/2*min(1, (t/bow)**.62 if t < bow else 1)*(1 if t < .8 else 1-.14*((t-.8)/.2)**2); w = max(w, .02*W); k = draft*min(1, (t/(bow*.8))**.7); d = free*(1+sheer*max(0, 1-t/.45)**2)
        rows.append(np.array([[0, -max(k, .05), z], [w*.55, -k*.72, z], [w*.90, 0, z], [w, d, z], [0, d, z], [-w, d, z], [-w*.90, 0, z], [-w*.55, -k*.72, z]]))
    c.loft(rows, part)
deck = lambda z, L, free, sheer: free*(1+sheer*np.clip(1-(z/L+.5)/.45, 0, None)**2)      # height of a hull's edge
def tilted(c, part, at, s, ang):
    """box turned about the x axis"""
    a, b, d = np.array(s)/2; c.loft([rotate(vec(*at)+np.array([[-a, -b, k], [a, -b, k], [a, b, k], [-a, b, k]]), vec(*at), (1, 0, 0), ang) for k in (-d, d)], part)
def roll(c, part, at, prof, n=20):
    """round thing on an axle that lies across; prof rows: x, radius"""
    q = np.arange(n)/n*2*np.pi; c.loft([np.stack([np.full(n, at[0]+x), at[1]+np.cos(q)*r, at[2]+np.sin(q)*r], 1) for x, r in prof], part)
def ring(c, part, at, R, r, n, k=8):
    """closed ring standing upright"""
    b, i = len(c.V), c.pid(part); q, t = np.arange(n)/n*2*np.pi, np.arange(k)/k*2*np.pi
    for a in q: c.V.extend((at[0]+math.cos(a)*(R+r*math.cos(w)), at[1]+math.sin(a)*(R+r*math.cos(w)), at[2]+r*math.sin(w)) for w in t)
    for a in range(n): c.F.extend((b+a*k+w, b+a*k+(w+1) % k, b+(a+1) % n*k+(w+1) % k, b+(a+1) % n*k+w) for w in range(k)); c.FP.extend([i]*k)
def sail(c, part, luff, leech, belly, n=8, k=7):
    """a sail between two edges, given as points from bottom to top, blown out to the right"""
    A, B = (np.array([[np.interp(t, np.linspace(0, 1, len(e)), np.array(e)[:, i]) for i in range(3)] for t in np.linspace(0, 1, n)]) for e in (luff, leech)); u = np.linspace(0, 1, k); rows = []
    for i, (a, b) in enumerate(zip(A, B)): p = a+(b-a)*u[:, None]; p[:, 0] += belly*np.sin(np.pi*u**.8)*np.sin(np.pi*min(.12+i/(n-1)*.8, 1)); rows.append(np.concatenate([p+[.012, 0, 0], (p-[.012, 0, 0])[::-1]]))
    c.loft(rows, part)
def axle(c, part, wheels, x, y, zs, R, w, n=18, r=.05):
    """pairs of wheels, and the axles between them"""
    for z in zs: c.bar(part, (-x, y, z), (x, y, z), r, n=6); [c.wheel(wheels, (s*x, y, z), R, w, n) for s in (-1, 1)]

# ------------------------------------------------------------------ paint
def bands(p, m, col, u, pitch, w, mid=0., mat=MATTE): p.put(col, m*p.aa(w/2-np.abs(((u-mid)/pitch+.5) % 1-.5)*pitch), mat)      # bands w wide, one of them centred on mid
def lines(p, m, u, pitch, w, k=.22, mid=0.):
    """dark joints. Thinner than the paint can show, they get wider and fainter instead of breaking up."""
    q = np.maximum(w, 1.6*p.tl); p.C *= (1-np.minimum(1, k*np.sqrt(w/q))*m*p.aa(q/2-np.abs(((u-mid)/pitch+.5) % 1-.5)*pitch))[..., None]
along = lambda p, x, z: np.where(np.abs(p.nx) > .7, z, x)
across = lambda p, x, z: np.where(np.abs(p.nx) > .7, -z*np.sign(p.nx), x*np.sign(p.nz))      # to the right, for someone looking at the wall
def panes(p, m, u, v, c, r, gu, gv, **k): p.glass(np.minimum(c/2-gu/2-np.abs((u/c) % 1-.5)*c, r/2-gv/2-np.abs((v/r) % 1-.5)*r), m, **k)
def walls(p, m, x, box, pu, pv, gu, gv, v0, v1, edge=.5, top=None, frame=.07, fc=(150, 154, 158), tint=(60, 78, 92), doors=()):
    """Whole windows on the four walls of a box (centre x, centre z, width, depth), about pu by pv metres with gu and gv of wall between.
    top(u, side) is the height of a sloping roof: windows that would touch it are left out.
    doors: arguments for door(). Windows they would touch are left out too."""
    cx, cz, w, d = box; side = np.abs(p.nx) > .7; u = along(p, x-cx, p.z-cz); W = np.where(side, d, w)-2*edge; n = np.maximum(1, np.round(W/pu)); c = W/n; r = (v1-v0)/max(1, round((v1-v0)/pv)); u = u+W/2
    ok = m*(np.abs(x-cx) < w/2+.1)*(np.abs(p.z-cz) < d/2+.1)*(np.abs(p.ny) < .5)*(p.y > v0)*(p.y < v1)*(u > 0)*(u < W)
    if top: i = np.floor(u/c); ok = ok*(v0+(np.floor((p.y-v0)/r)+1)*r < np.minimum(top(i*c-W/2, side), top((i+1)*c-W/2, side)))
    for face, at, dw, dh, *_ in doors: n = (p.nx if face[0] == 'x' else p.nz)*(1 if face[1] == '+' else -1); mid = (np.floor(u/c)+.5)*c-W/2+(cz if face[0] == 'x' else cx); ok = ok*~((n > .8)*(np.abs(mid-at) < dw/2+.3+(c-gu)/2)*(v0+np.floor((p.y-v0)/r)*r+gv/2 < dh+.3))
    panes(p, ok, u, p.y-v0, c, r, gu, gv, frame=frame, fc=fc, tint=tint); [door(p, m, x, *d) for d in doors]
def door(p, m, x, face, at, w, h, y0=0., leaves=2, col=(58, 64, 70), glass=True):
    """a door painted on the wall that faces face ('z+', 'x-'), centred on at"""
    n = (p.nx if face[0] == 'x' else p.nz)*(1 if face[1] == '+' else -1); u = (p.z if face[0] == 'x' else x)-at; m = m*(n > .8)*(p.y > y0-.02); d = np.minimum(w/2-np.abs(u), y0+h-p.y)
    p.put(col, m*p.aa(d), MATTE); l = w/leaves; q = np.minimum(l/2-.10-np.abs((u/l+leaves/2) % 1-.5)*l, np.minimum(y0+h-.12-p.y, p.y-y0-.25))
    if glass: p.glass(q, m*(np.abs(u) < w/2), 0)
    elif leaves > 1: lines(p, m*(np.abs(u) < w/2-.05)*(d > .05), u, l, .05, .5, l/2*(leaves % 2))
def facet(x, z, n, turn=0.):
    """on a tower with n flat sides: distance from the middle of the side, and half the side's length"""
    s = 2*math.pi/n; q = turn+(np.floor((np.arctan2(z, x)-turn)/s)+.5)*s; return z*np.cos(q)-x*np.sin(q), (x*np.cos(q)+z*np.sin(q))*math.tan(s/2)
def arches(p, m, zs, y, r): [p.put((24, 25, 27), m*(np.abs(p.nx) > .8)*p.aa(r-np.hypot(p.y-y, p.z-z)), MATTE) for z in zs]

# ------------------------------------------------------------------ weapons and small stores
def ordnance():
    c = Set('ordnance', 'Weapons and small stores')
    def dart(n, R, L, fins, nose):
        c.lathe(n, (0, 0, -L/2), [(0, .002)]+[(L*nose*t, R*math.sin(t*math.pi/2)**.8) for t in (.15, .35, .6, .85, 1)]+[(L*.985, R), (L, R*.8)], 18)
        for z, s, ch in fins:
            for k in range(4): a = math.pi/4+k*math.pi/2; u = vec(math.cos(a), math.sin(a), 0); c.plate(n+'.fins', [u*R*.9+vec(0, 0, z), u*(R+s)+vec(0, 0, z+ch*.45), u*(R+s)+vec(0, 0, z+ch), u*R*.9+vec(0, 0, z+ch)], .008)
    with c.item('rocket', .4): dart('rocket', .045, 1.45, [(.50, .11, .20)], .16)
    with c.item('missile', .4): dart('missile', .065, 2.8, [(-1.05, .14, .20), (1.03, .22, .32)], .09)
    with c.item('bomb', .4): dart('bomb', .17, 1.6, [(.46, .12, .32)], .34)
    with c.item('flare', .4): c.lathe('flare', (0, 0, -.12), [(0, .02), (.02, .03), (.22, .03), (.24, .02)], 12)
    with c.item('droptank', .4): c.blob('droptank', (0, 0, 0), (.26, .26, 1.35), 20, 14); c.box('droptank', (0, .30, 0), (.05, .14, .5)); [c.plate('droptank', [(s*.15, 0, .85), (s*.42, 0, 1.15), (s*.42, 0, 1.35), (s*.06, 0, 1.25)], .012) for s in (-1, 1)]
    with c.item('crate', .4): c.block('crate', (0, .10, 0), (1.1, .9, 1.1)); [c.block('crate', (s*.45, 0, 0), (.12, .10, 1.1)) for s in (-1, 1)]
    with c.item('mailbag', .4): c.spin('mailbag', (0, 0, 0), [(0, .21), (.03, .26), (.18, .31), (.36, .29), (.50, .17), (.56, .08), (.60, .07), (.66, .12), (.72, .13)], 16, ez=.75); c.spin('mailbag.band', (0, 0, 0), [(.24, .308), (.30, .302)], 16, ez=.75); c.spin('mailbag.rope', (0, 0, 0), [(.552, .096), (.58, .088), (.606, .082)], 16, ez=.75)
    with c.item('firebucket', .4): c.spin('firebucket', (0, -.8, 0), [(0, .35), (.1, .52), (.8, .62), (.82, .62), (.82, .58), (.64, .555)], 20); [c.rod('firebucket.ropes', (.60*math.cos(a), .01, .60*math.sin(a)), (0, 1.5, 0), .008) for a in np.arange(4)*math.pi/2]      # open at the top; the last ring is the water
    return c
def ordnance_paint(p, L):
    m, x, y, z = L('rocket'); p.put((96, 104, 84), m); p.put((208, 160, 36), m*p.aa(-.48-z)); p.put((60, 62, 64), m*p.aa(z-.48), METAL); p.put((60, 62, 64), L('rocket.fins')[0], METAL)
    m, x, y, z = L('missile'); p.put((226, 228, 230), m); p.put((40, 42, 46), m*p.aa(-1.26-z), GLASS); p.put(ORANGE, m*p.aa(.03-np.abs(z+.80))); p.put((66, 68, 72), m*p.aa(.03-np.abs(z-.2))); p.put((150, 154, 158), L('missile.fins')[0], METAL)
    m, x, y, z = L('bomb*'); p.put((84, 92, 72), m); m = L('bomb')[0]; p.put((214, 176, 44), m*p.aa(.025-np.abs(z+.48))); p.put(ORANGE, m*p.aa(-.70-z)); p.put((200, 60, 40), L('flare')[0])
    m, x, y, z = L('droptank'); p.put((188, 192, 196), m); p.ln(z+.5, m); p.ln(z-.5, m); p.ln(y, m*(np.abs(z) < 1.1)*(np.abs(x) > .1))
    m, x, y, z = L('crate'); p.put((164, 124, 78), m); lines(p, m*(y > .1), np.where(np.abs(p.ny) > .5, x, y), .15, .012, .45, .025); q = np.abs(y-.55)*1.222; e = np.maximum(np.minimum(np.abs(x), q), np.minimum(np.abs(z), np.maximum(np.abs(x), q))); p.put((128, 92, 54), m*(y > .1)*p.aa(e-.43))
    p.put((150, 128, 92), L('mailbag')[0], MATTE); p.put((180, 44, 36), L('mailbag.band')[0], MATTE); p.put((70, 58, 42), L('mailbag.rope')[0], MATTE)
    m, x, y, z = L('firebucket'); p.put((226, 84, 28), m, MATTE); p.put(WHITE, m*p.aa(.05-np.abs(y+.30))*(np.hypot(x, z) > .5+.1*(y+.8)), MATTE); p.put((40, 84, 104), m*(np.abs(y+.16) < .01)*(p.ny > .8), GLASS); p.put((60, 62, 64), L('firebucket.ropes')[0], METAL)

# ------------------------------------------------------------------ combat
def combat():
    c = Set('combat', 'Combat props')
    with c.item('balloon', 1, paint=1.4): c.blob('balloon', (0, 0, 0), (2.4, 2.4, 2.4), 28, 18); c.spin('balloon.foot', (0, -3.0, 0), [(0, .18), (.5, .35), (.8, .75)], 16); c.rod('balloon.foot', (0, -3.0, 0), (0, -9, 0), .02); c.spin('balloon.foot', (0, -9.3, 0), [(0, .25), (.4, .25)], 10)
    with c.item('parachute', 1, paint=1.4):
        n = 24; q = np.arange(n)/n*2*np.pi; r = lambda a: 3.0*math.cos(a)*(1+.035*np.cos(q*12)*math.cos(a)); row = lambda a, k, d: np.stack([np.cos(q)*r(a)*k, np.full(n, 5.2+2.1*math.sin(a)*k-d), np.sin(q)*r(a)*k], 1); A = np.linspace(.12, 1.50, 8)
        c.loft([row(a, .985, 0) for a in A[::-1]]+[row(a, 1, 0) for a in A], 'parachute')      # a hollow dome: up the inside is one side of it, down the outside the other
        for a in np.arange(12)*math.pi/6+.01: s = 1 if math.cos(a) > 0 else -1; c.rod('parachute.lines', (2.95*math.cos(a), 5.5, 2.95*math.sin(a)), (s*.205, .80, .05), .012)
        g = 'parachute.pilot'; c.blob(g, (0, .05, 0), (.22, .34, .15), 14, 10); c.blob(g, (0, .48, 0), (.13, .15, .14), 16, 12); [c.bar(g, (s*.10, -.2, 0), (s*.14, -.62, -.18), .085, .07) for s in (-1, 1)]; [c.bar(g, (s*.14, -.62, -.18), (s*.14, -1.0, .0), .065, .055) for s in (-1, 1)]; [c.bar(g, (s*.22, .22, 0), (s*.20, .70, .05), .06, .05) for s in (-1, 1)]
        [c.bar('parachute.lines', (s*.205, .82, .05), (s*.13, .28, .08), .016, n=5) for s in (-1, 1)]      # straps from the lines to the shoulders
    with c.item('aagun', 1, fire=[[-.35, 1.55, -3.0], [.35, 1.55, -3.0]]):
        for a in range(4): c.bar('aagun', (0, .25, 0), (1.5*math.cos(a*math.pi/2+.785), .08, 1.5*math.sin(a*math.pi/2+.785)), .10, .07)
        c.spin('aagun', (0, 0, 0), [(.1, .5), (.5, .42), (.7, .30)], 16); t = 'aagun.turret'; c.spin(t, (0, .69, 0), [(0, .80), (.15, .80)], 24); [c.block(t, (s*.55, .8, .1), (.12, .9, .8)) for s in (-1, 1)]; c.block(t, (0, .84, .85), (.45, .08, .40)); c.bar(t, (-.64, 1.55, 0), (.64, 1.55, 0), .06, n=10)
        f = lambda x, y: (x, y, -.60+.148*max(0, abs(x)-.26)+.133*(y-1))      # the shield, with a slot for each barrel to swing up through
        for a, b, lo in [(-.26, .26, 1.0)]+[(s*a, s*b, lo) for s in (-1, 1) for a, b, lo in ((.44, .95, 1.0), (.26, .44, 1.0))]: hi = 1.38 if abs(a) == .26 and abs(b) == .44 else 1.9; c.plate(t, [f(a, lo), f(b, lo), f(b, hi), f(a, hi)], .04)
        [c.bar(t, (s*.55, y, -.28), f(s*.55, y), .035, n=6) for s in (-1, 1) for y in (1.12, 1.62)]; c.moves(t, turret=[0, .72, 0], yaw=[-3.14, 3.14])
        g = 'aagun.barrel'; c.box(g, (0, 1.55, .1), (.90, .22, .7)); c.moves(g, turret=[0, 1.55, 0], yaw=[-3.14, 3.14], pitch=[-.05, 1.4])
        for s in (-1, 1): c.bar(g, (s*.35, 1.55, 0), (s*.35, 1.55, -2.9), .055, .04); c.bar(g, (s*.35, 1.55, -2.75), (s*.35, 1.55, -3.0), .06, .075); c.box(g, (s*.35, 1.75, .05), (.14, .22, .3))
    with c.item('patrolboat', 2, fire=[[0, 1.95, -7.35]]):
        b = 'patrolboat'; hullboat(c, b, 19, 4.8, .95, 1.35); d = b+'.house'; c.block(d, (0, 1.30, -.5), (3.1, 1.6, 5.6), .92); c.block(d, (0, 2.88, -1.3), (2.7, 1.27, 2.9), .86); c.block(d, (0, 1.30, 4.2), (2.4, .6, 2.2)); e = b+'.fittings'; c.lattice(e, (0, 4.1, -1.0), 2.6, .8, .3, 3, .04); c.block(e, (0, 6.7, -1.0), (1.5, .14, .2))
        [c.rod(e, (s*2.1, 2.15, z), (s*2.1, 2.15, z+2.2), .025) for s in (-1, 1) for z in (2.5, 4.7, 6.9)]; [c.rod(e, (s*2.1, 1.35, z), (s*2.1, 2.15, z), .03) for s in (-1, 1) for z in (2.5, 4.7, 6.9, 9.1)]
        for n, z, d, y in (('patrolboat.gunF', -5.2, -1, 1.40), ('patrolboat.gunA', 4.3, 1, 1.88)): c.spin(n, (0, y, z), [(0, .75), (.2, .8), (.7, .62), (.85, .35)], 16); c.bar(n, (0, y+.5, z), (0, y+.55, z+d*2.1), .07, .05); c.moves(n, turret=[0, y, z], yaw=[-2.4, 2.4])
    with c.item('radartruck', 1):
        t = 'radartruck'; c.block(t, (0, .80, 0), (1.3, .32, 7.0)); c.block(t, (0, 1.10, -2.6), (2.3, 1.45, 1.7), .93); c.block(t, (0, 1.10, .9), (2.3, 1.6, 4.4)); c.block(t, (0, .62, -3.48), (2.2, .30, .16)); axle(c, t, t+'.wheels', .98, .52, (-2.5, 1.2, 2.5), .52, .34); c.spin(t, (0, 2.7, 1.2), [(0, .3), (.8, .22)], 14)
        d = 'radartruck.dish'; c.plate(d, [(-2.1, 3.5, 1.35), (2.1, 3.5, 1.35), (2.1, 4.8, 1.05), (-2.1, 4.8, 1.05)], .10); c.bar(d, (0, 3.5, 1.2), (0, 3.9, .1), .05); c.moves(d, hinge=[[0, 3.5, 1.2], [0, 4.5, 1.2]], control='spin', gain=1)
    with c.item('targetboard', 1): c.block('targetboard', (0, .5, 0), (5, 5, .15)); [c.rod('targetboard.legs', (s*2, .0, 1.8), (s*2, 4, 0), .08, 4) for s in (-1, 1)]; [c.block('targetboard.legs', (s*2, 0, .1), (.2, .6, .2)) for s in (-1, 1)]
    with c.item('bunker', 1): c.block('bunker', (0, 0, 0), (8, 2.6, 7), .86); c.block('bunker', (0, 1.35, -3.15), (3.6, .45, .5)); c.block('bunker', (0, 2.6, .5), (2.2, .6, 2.2), .8)
    return c
def combat_paint(p, L):
    m, x, y, z = L('balloon'); r = np.hypot(x, z); wedge = lambda r: p.aa(np.sin(np.arctan2(z, x)*6)*r/6); p.put((222, 52, 40), m, MATTE); p.put(WHITE, m*wedge(r)*p.aa(2.15-np.abs(y)), MATTE); p.put((60, 62, 64), L('balloon.foot')[0], MATTE)
    m, x, y, z = L('parachute'); p.put((236, 232, 220), m, MATTE); p.put(ORANGE, m*wedge(np.hypot(x, z)), MATTE); p.put((206, 202, 190), L('parachute.lines')[0], MATTE); m, x, y, z = L('parachute.pilot'); r = np.hypot(x, z); p.put((92, 98, 70), m, MATTE); p.put((230, 230, 232), m*p.aa(y-.37)*(r < .17)); p.put((26, 28, 30), m*p.aa(np.minimum(.055-np.abs(y-.47), .10-np.abs(x)))*(z < -.03), GLASS); p.put(ORANGE, m*p.aa(.13-np.abs(y-.10))*(r < .235), MATTE)
    for n in ('aagun*', 'radartruck*', 'bunker'): m, x, y, z = L(n); p.put((104, 106, 78) if n != 'bunker' else (150, 148, 138), m, MATTE); p.camo([(78, 86, 62), (128, 118, 82)] if n != 'bunker' else [(136, 134, 122)], 1.0 if n == 'radartruck*' else 2.3, mask=m)
    m, x, y, z = L('aagun.barrel'); p.put((58, 60, 62), m*p.aa(-.3-z), METAL); m, x, y, z = L('bunker'); p.put(BLACK, m*p.aa(np.minimum(.16-np.abs(y-1.58), 1.6-np.abs(x)))*(z < -3.3), MATTE); door(p, m*(z > 3), x, 'z+', 0, 1.2, 2.0, leaves=1, col=(90, 92, 88), glass=False)
    m, x, y, z = L('radartruck'); p.put((30, 31, 33), m*(y < 1.09), MATTE); p.glass(np.minimum(.95-np.abs(x), .33-np.abs(y-2.05)), m*(z < -3.2), .03); p.glass(np.minimum(.45-np.abs(z+2.7), .32-np.abs(y-2.05)), m*(np.abs(x) > .9)*(z < -1.7), .03); p.put((250, 246, 226), m*(z < -3.3)*(y > 1.1)*p.aa(.10-np.hypot(np.abs(x)-.85, y-1.36)), GLASS); p.wheels((92, 94, 74))
    m, x, y, z = L('radartruck.dish'); p.put((120, 124, 110), m, MATTE); f = m*(np.abs(p.nz) > .8); lines(p, f*(np.abs(x) < 2.05), x, .35, .05, .4); lines(p, f, y, .325, .05, .4, 3.5)
    p.put((120, 92, 62), L('targetboard.legs')[0], MATTE); m, x, y, z = L('targetboard'); p.put((196, 168, 124), m, MATTE); r = np.hypot(x, y-3); f = m*(np.abs(p.nz) > .8); p.put(WHITE, f, MATTE); [p.put(c, f*p.aa(k-r), MATTE) for k, c in ((2.3, RED), (1.7, WHITE), (1.1, RED), (.5, WHITE))]
    m, x, y, z = L('patrolboat*'); p.put((124, 134, 142), m); p.put((84, 92, 96), m*(p.ny > .8)*(y < 2.2), MATTE); m = L('patrolboat')[0]; p.put(HULL, m*p.aa(.12-y)); p.put((134, 50, 42), m*p.aa(-.12-y)); p.badge('diamond', (ORANGE, BLACK), z, y, -5.9, .85, .48, m*(np.abs(p.nx) > .4)); walls(p, L('patrolboat.house')[0], x, (0, -1.3, 2.5, 2.7), .62, .6, .14, .06, 3.28, 3.88, .14, frame=.03, tint=(70, 78, 86)); walls(p, L('patrolboat.house')[0], x, (0, -.5, 3.1, 5.6), 1.3, .5, .9, .1, 1.95, 2.45, .5, frame=.03)

# ------------------------------------------------------------------ airfield
def airfield():
    c = Set('airfield', 'Airfield buildings')
    with c.item('tower', 3, light=[0, 27.5, 0], paint=1.5):
        t = 'tower'; c.block(t, (0, 0, 0), (9, 4, 9)); c.block(t, (0, 4, 0), (4.6, 15, 4.6), .9); k = dict(n=8, turn=math.pi/8); c.spin(t, (0, 18.6, 0), [(0, 2.9), (1.0, 4.4), (1.6, 4.6)], **k); c.spin(t+'.cab', (0, 20.2, 0), [(0, 4.0), (2.9, 4.7)], **k); [c.bar(t+'.posts', (4.0*math.cos(a), 20.2, 4.0*math.sin(a)), (4.7*math.cos(a), 23.1, 4.7*math.sin(a)), .11, n=4) for a in (np.arange(8)+.5)*math.pi/4]; c.spin(t+'.roof', (0, 23.1, 0), [(0, 5.1), (.5, 5.1), (.9, 3.5)], **k)
        c.spin(t+'.roof', (0, 24, 0), [(0, .9), (1, .9), (1.5, .5)], 12); c.rod(t+'.mast', (1.8, 23.9, 1.2), (1.8, 27.6, 1.2), .05, 5); c.rod(t+'.mast', (-1.6, 23.9, -1.2), (-1.6, 28.4, -1.2), .04, 5)
    with c.item('hangar', 3):
        h = 'hangar'; arch = lambda w, top, e: [(-w/2, 0), (-w/2, e)]+[(-w/2*math.cos(a), e+(top-e)*math.sin(a)) for a in np.linspace(.15, math.pi-.15, 11)]+[(w/2, e), (w/2, 0)]; out, inn = arch(34, 12.5, 7), arch(33.3, 12.15, 7)
        c.prism(h, out+inn[::-1], -14, 15, 3); c.prism(h, out, 14.6, 15); c.prism(h, out+[(13.2, 0), (13.2, 7.6), (-13.2, 7.6), (-13.2, 0)], -14, -13.6); c.block(h+'.floor', (0, 0, .5), (33.4, .04, 28.4))
        rib = arch(33.3, 12.15, 7)+arch(32.5, 11.7, 6.9)[::-1]; [c.prism(h+'.frames', rib, z-.12, z+.12) for z in (-8.5, -3.5, 1.5, 6.5, 11.5)]; [c.block(h+'.posts', (s*13.2, 0, -14.0), (.5, 7.6, .30)) for s in (-1, 1)]; c.block(h+'.annex', (19.5, 0, 3), (5, 3.2, 16))
        for i, far in enumerate((-3.7, -10.3, 10.3, 3.7)): d = f'{h}.door{i}'; c.block(d, (-9.9+6.6*i, 0, -14.27-.18*(i in (1, 2))), (6.7, 7.5, .15)); c.moves(d, slide=[far, 0, 0], control='door')      # the leaves stack two deep on each side and leave a way in 20 m wide
    with c.item('terminal', 3, paint=1.3):
        t = 'terminal'; c.block(t, (0, 0, 0), (62, 6.5, 18)); c.prism(t+'.upper', [(-9, 6.4), (-9, 6.95), (9, 8.6), (9, 6.4)], -31, 31, 6, 'x'); c.prism(t+'.roof', [(-12, 6.5), (-12, 7.6), (-5, 10.2), (4, 11.2), (11, 9.4), (11, 8.6)], -33, 33, 6, 'x')
        c.block(t+'.canopy', (0, 3.1, 12.5), (40, .4, 7)); [c.block(t+'.canopy', (x, 0, 15.4), (.35, 3.1, .35)) for x in np.linspace(-19, 19, 7)]; c.block(t+'.sign', (0, 3.5, 15.7), (25, 2.3, .25)); c.block(t+'.sign', (0, 7.5, -11.75), (25, 2.3, .25)); [c.bar(t+'.canopy', (x, 8.9, -11.6), (x, 8.3, -10.0), .08, n=4) for x in (-11, 0, 11)]
    with c.item('jetbridge', 3, paint=1.5):
        j = 'jetbridge'; c.spin(j, (0, 0, 0), [(0, .6), (1, .6), (3.2, .6)], 16); c.spin(j, (0, 3.2, 0), [(0, 2.1), (3.0, 2.1), (3.3, 1.6)], 20); a = j+'.arm'; c.block(a, (0, 3.5, -9), (2.3, 2.5, 15)); c.block(a, (0, 3.3, -18), (3.2, 2.9, 3.4)); b = j+'.legs'; [c.block(b, (s*1.1, .9, -14.5), (.25, 2.7, .3)) for s in (-1, 1)]; c.block(b, (0, .75, -14.5), (2.8, .35, .5)); [c.block(b, (s*1.1, .36, -14.5), (.12, .5, .16)) for s in (-1, 1)]
        [c.wheel(j+'.wheels', (s*1.1+k*.24, .40, -14.5), .40, .24, 18) for s in (-1, 1) for k in (-1, 1)]; [c.moves(q, hinge=[[0, 0, 0], [0, 1, 0]], control='spin', gain=1) for q in (a, b, j+'.wheels')]
    with c.item('fueltank', 3):
        f = 'fueltank'; [c.spin(f, (0, 0, z), [(.6, 3.6), (5.4, 3.6), (6.1, 2.2), (6.3, .3)], 28) for z in (-4.4, 4.4)]; [c.spin(f+'.band', (0, 0, z), [(3.55, 3.63), (4.25, 3.63)], 28) for z in (-4.4, 4.4)]; c.block(f+'.slab', (0, 0, 0), (9.5, .7, 18)); l = f+'.ladder'
        for z in (-4.4, 4.4): [c.rod(l, (3.82, .6, z+s*.24), (3.82, 6.2, z+s*.24), .035, 4) for s in (-1, 1)]; [c.rod(l, (3.82, y, z-.24), (3.82, y, z+.24), .022) for y in np.arange(1.0, 5.6, .36)]; [c.rod(l, (3.55, y, z+s*.24), (3.82, y, z+s*.24), .03) for y in (1.4, 3.2, 5.2) for s in (-1, 1)]
    with c.item('floodlight', 3, paint=2): f = 'floodlight'; c.bar(f, (0, 0, 0), (0, 16, 0), .22, .12, 10); c.block(f, (0, 15.6, -.15), (3.0, .25, .25)); [tilted(c, f+'.lamps', (x, 15.95, -.42), (.55, .55, .36), -.62) for x in (-1.2, -.4, .4, 1.2)]; [c.bar(f, (x, 15.75, -.15), (x, 15.95, -.40), .05, n=5) for x in (-1.2, -.4, .4, 1.2)]
    return c
def airfield_paint(p, L):
    m, x, y, z = L('tower*'); p.put((214, 212, 206), m, MATTE); q = L('tower')[0]; p.put((178, 92, 52), q*p.aa(y-4.02)*(y < 18.6)*p.aa(.45-np.abs(along(p, x, z)))*(np.abs(p.ny) < .5), MATTE); walls(p, q, x, (0, 0, 9, 9), 2.1, 3, .8, 1.5, .5, 3.5, doors=[('z+', 0, 2.0, 2.3)])
    u, w = facet(x, z, 8, math.pi/8); p.glass(np.minimum(w-.14-np.abs(u), np.minimum(y-20.55, 22.95-y)), L('tower.cab')[0]*(np.abs(p.ny) < .6), .10, (60, 64, 68)); p.put((96, 100, 104), L('tower.roof')[0], MATTE); p.put((206, 52, 40), L('tower.mast')[0])
    W = (188, 194, 198); m, x, y, z = L('hangar'); p.put(W, m, MATTE); k = np.where(np.abs(p.nz) > .6, x, z); inside = m*(np.where(np.abs(p.nz) < .5, p.nx*x+p.ny*(y-3), p.nz*z) < 0); p.put((94, 116, 132), m*(p.ny > .25)*(y > 6), MATTE); lines(p, m, k, .9, .16, .18); p.put((206, 208, 206), inside, MATTE)
    p.put((152, 152, 148), L('hangar.floor')[0], MATTE); m, x, y, z = L('hangar.floor'); p.put((226, 186, 52), m*p.aa(.10-np.abs(x))*(p.ny > .8), MATTE); p.put((120, 126, 130), L('hangar.frames')[0], METAL); m, x, y, z = L('hangar.posts'); p.put((40, 42, 46), m, MATTE); p.put((226, 168, 38), m*p.aa(np.sin((along(p, z, x)+y)*5)/7), MATTE)
    m, x, y, z = L('hangar.door?'); p.put((222, 224, 226), m, MATTE); lines(p, m, x, .825, .10, .16); u = (x+13.2)/3.3; p.glass(np.minimum(.8-np.abs(u % 1-.5)*3.3, .6-np.abs(y-5.9)), m*(np.abs(p.nz) > .8), .08); m, x, y, z = L('hangar.annex'); p.put(W, m, MATTE); walls(p, m, x, (19.5, 3, 5, 16), 2.3, 3, .9, 1.6, .2, 3.2, .4, doors=[('x+', 3, 1.3, 2.2, 0, 1)])
    w = (222, 222, 218); m, x, y, z = L('terminal'); p.put(w, m, MATTE); walls(p, m, x, (0, 0, 62, 18), 2.0, 3.0, .16, .8, .35, 6.35, frame=.09, fc=(96, 104, 112), doors=[(f, a, 3.6, 2.5, 0, 4, (70, 78, 86)) for f, s in (('z+', (-12.2, -4.07, 4.07, 12.2)), ('z-', (-20.3, 0, 20.3))) for a in s])
    m, x, y, z = L('terminal.upper'); p.put(w, m, MATTE); panes(p, m*(p.nz > .8)*(y > 6.7)*(y < 8.35), x+31, y-6.65, 2.0667, 1.75, .18, .2, frame=.08, fc=(96, 104, 112)); m, x, y, z = L('terminal.roof'); p.put((196, 198, 196), m, MATTE); p.put((70, 104, 124), m*(p.ny > .25), METAL); p.put((244, 244, 244), m*(np.abs(p.nx) > .8)); p.put((206, 208, 206), L('terminal.canopy')[0], MATTE)
    m, x, y, z = L('terminal.sign'); p.put((24, 62, 92), m, MATTE); p.decal('ISLAND AIRPORT', -12, 12, 3.72, 5.58, WHITE, (m > 0) & (z > 0) & (p.nz > .8), x, y); p.decal('ISLAND AIRPORT', -12, 12, 7.72, 9.58, WHITE, (m > 0) & (z < 0) & (p.nz < -.8), x, y, True)
    m, x, y, z = L('jetbridge*'); p.put((206, 210, 212), m, MATTE); q = L('jetbridge')[0]; lines(p, q*(y > 3.25)*(np.abs(p.ny) < .5), np.arctan2(z, x)*2.1, 2.1*math.pi/9, .10, .12); p.put((232, 176, 44), q*p.aa(1-y)*(y < 1.02), MATTE); p.put((232, 176, 44), L('jetbridge.legs')[0], MATTE); q = L('jetbridge.arm')[0]; lines(p, q*(z > -16.4), z, .75, .09, .12)
    p.glass(np.minimum(.55-np.abs((z/2) % 1-.5)*2, .35-np.abs(y-5.0)), q*(np.abs(p.nx) > .8)*(z < -2)*(z > -16), .07); p.put((44, 46, 50), q*(z < -19.5)*(p.nz < -.8)*p.aa(np.minimum(1.35-np.abs(x), np.minimum(y-3.45, 5.95-y))), MATTE)
    p.put((232, 234, 234), L('fueltank')[0]); p.put((196, 44, 36), L('fueltank.band')[0]); p.put(CONC, L('fueltank.slab')[0], MATTE); p.put((150, 154, 158), L('fueltank.ladder')[0], METAL); p.put((150, 154, 158), L('floodlight')[0], METAL); m = L('floodlight.lamps')[0]; p.put((92, 96, 100), m, METAL); p.put((255, 246, 214), m*(p.nz*math.cos(.62)+p.ny*math.sin(.62) < -.9), GLASS); p.wheels()

# ------------------------------------------------------------------ vehicles
def vehicles():
    c = Set('vehicles', 'Airfield vehicles')
    with c.item('stairs', 3):
        s_ = 'stairs'; up = lambda z: .45+.235*(1.9-z)/.32; [c.block(s_, (0, .35+.235*i, 1.9-.32*i), (1.5, .10, .36)) for i in range(13)]; c.block(s_, (0, 3.2, -2.6), (1.6, .12, 1.3)); r = s_+'.rails'; [c.plate(r, [(s*.78, up(2.1)-.16, 2.1), (s*.78, up(2.1)+1.0, 2.1), (s*.78, up(-1.95)+1.0, -1.95), (s*.78, up(-1.95)-.16, -1.95)], .05) for s in (-1, 1)]; [c.block(r, (s*.78, 3.16, -2.6), (.05, 1.13, 1.3)) for s in (-1, 1)]
        b = s_+'.base'; c.block(b, (0, .22, -.45), (1.06, .20, 5.3)); axle(c, b, s_+'.wheels', .68, .3, (-2.5, .9), .3, .18, 16, .035); [c.bar(b, (sx*.5, .40, z), (sx*.66, 3.22, z), .05, n=6) for sx in (-1, 1) for z in (-3.0, -2.1)]; [c.bar(b, (sx*.5, .40, a), (sx*.66, 3.2, d), .035, n=5) for sx in (-1, 1) for a, d in ((-3.0, -2.1), (-2.1, -3.0))]; [c.bar(b, (sx*.5, .40, -.3), (sx*.66, 1.95, -.3), .05, n=6) for sx in (-1, 1)]
    with c.item('tug', 3): t = 'tug'; c.block(t, (0, .35, 0), (1.9, .75, 3.6)); c.block(t, (0, 1.1, .5), (1.6, .9, 1.2), .9); axle(c, t, t+'.wheels', .87, .42, (-1.1, 1.1), .42, .30, 18); c.bar(t, (0, .5, -1.8), (0, .45, -3.6), .06)
    with c.item('winch', 3):
        t = 'winch'; c.block(t, (0, .5, 0), (2.2, .5, 5)); c.block(t, (0, 1.0, 1.4), (2, 1.6, 1.6)); axle(c, t, t+'.wheels', 1.04, .45, (-1.7, 1.7), .45, .3, 18); d = t+'.drum'; roll(c, d, (0, 1.75, -1.0), [(-.5, .7), (-.45, .7), (-.45, .4), (.45, .4), (.45, .7), (.5, .7)], 24)
        [c.block(t, (s*.64, .98, -1.0), (.12, .95, .5), .8) for s in (-1, 1)]; c.bar(t, (-.74, 1.75, -1.0), (.74, 1.75, -1.0), .07, n=10); c.moves(d, hinge=[[-1, 1.75, -1], [1, 1.75, -1]], control='spin', gain=1)      # the cable runs off over the back or the front
    with c.item('towtruck', 3, hitch=[0, .52, 2.98], light=[0, 1.92, -.35]):   # pulls the glider up to flying speed; drives towards -z
        t = 'towtruck'; c.block(t, (0, .42, 0), (1.88, .42, 5.2)); c.block(t, (0, .84, -1.85), (1.80, .26, 1.45), .95); c.block(t, (0, .84, -.35), (1.76, .94, 2.0), .82); [c.block(t, (s*.88, .84, 1.56), (.10, .40, 1.86)) for s in (-1, 1)]; c.block(t, (0, .84, 2.54), (1.86, .40, .08)); c.block(t, (0, 1.78, -.35), (1.15, .13, .26)); c.block(t, (0, .34, -2.6), (1.84, .26, .16)); c.block(t, (0, .84, 1.0), (1.5, .30, .5))
        c.bar(t, (0, .52, 2.5), (0, .52, 2.94), .035); c.blob(t, (0, .52, 2.98), (.055, .055, .055), 12, 8); f = t+'.flag'; [c.rod(t, (s*.516, 1.20, 2.5), (s*.516, 2.33, 2.5), .012, 5) for s in (-1, 1)]; c.block(f, (0, 1.75, 2.5), (1.0, .55, .015))
        for n, z in (('towtruck.wheelF', -1.62), ('towtruck.wheelR', 1.55)): [c.wheel(n, (s*.84, .38, z), .38, .26, 20) for s in (-1, 1)]; c.moves(n, hinge=[[-1, .38, z], [1, .38, z]], control='wheelspin', gain=1)
    with c.item('towrope', 3, stretch='z'): c.bar('towrope', (0, 0, 0), (0, 0, 1), .014, n=5)
    return c
def vehicles_paint(p, L):
    m, x, y, z = L('towtruck'); D = (34, 36, 40); p.put((242, 190, 40), m); p.put(D, m*p.aa(.50-y), MATTE); p.put(D, m*(np.abs(p.ny) > .8)*(z > .7)*(z < 2.5)*(y < .9), MATTE); p.put((60, 62, 66), m*(z > .74)*(z < 1.26)*(np.abs(x) < .76)*(y > .85), MATTE)
    cab = m*(y > 1.12)*(y < 1.75)*(z > -1.4)*(z < .7); p.glass(np.minimum(np.where(np.abs(p.nx) > .6, np.minimum(.72-np.abs(z+.35), np.abs(z+.35)-.03), .70-np.abs(x)), .24-np.abs(y-1.44)), cab*(np.abs(p.ny) < .6), .035, (40, 42, 46)); p.put((250, 130, 20), m*(y > 1.79)*(y < 1.93)*(z < 0), GLASS)
    p.put((250, 246, 226), m*(z < -2.55)*p.aa(np.minimum(.16-np.abs(np.abs(x)-.68), .07-np.abs(y-.68))), GLASS); p.put((190, 24, 22), m*(z > 2.56)*p.aa(np.minimum(.08-np.abs(np.abs(x)-.80), .10-np.abs(y-.98))), GLASS); p.put(BLACK, m*(z < -2.55)*p.aa(np.minimum(.48-np.abs(x), .08-np.abs(y-.68))), MATTE); p.decal('GLIDER TOW', -.64, .64, .93, 1.14, BLACK, (m > 0) & (z > 2.56) & (y < 1.3), x, y); arches(p, m, (-1.62, 1.55), .38, .46)
    m, x, y, z = L('towtruck.flag'); p.put(WHITE, m); p.put(BLACK, m*p.aa(np.sin((x+.5)*5*math.pi)*np.sin((y-1.75)/.55*3*math.pi)*.05)); p.put((226, 210, 60), L('towrope')[0], MATTE)
    m, x, y, z = L('stairs'); p.put((92, 96, 100), m, MATTE); m = L('stairs.rails')[0]; p.put((236, 238, 240), m); rail = np.where(z > -1.95, .45+.235*(1.9-z)/.32+.72, 4.02); p.put((36, 70, 128), m*p.aa(.11-np.abs(y-rail))); p.put((236, 186, 52), L('stairs.base')[0])
    Y = (238, 178, 36); m, x, y, z = L('tug'); p.put(Y, m); arches(p, m*(np.abs(x) > .9), (-1.1, 1.1), .42, .49); walls(p, m, x, (0, .5, 1.52, 1.14), .7, .7, .14, .12, 1.22, 1.90, .07, frame=.03, fc=(50, 52, 54)); p.put((250, 246, 226), m*(z < -1.75)*p.aa(.09-np.hypot(np.abs(x)-.65, y-.85)), GLASS); p.put((40, 42, 46), m*(z < -1.9), MATTE)
    G = (60, 104, 74); m, x, y, z = L('winch'); p.put(G, m); p.put((66, 68, 72), m*(p.ny > .8)*(y < 1.05), MATTE); arches(p, m*(np.abs(x) > 1.05), (-1.7, 1.7), .45, .52); walls(p, m*(y > 1.3), x, (0, 1.4, 2, 1.6), .85, .9, .14, .14, 1.45, 2.45, .09, frame=.04, fc=(40, 60, 46)); m, x, y, z = L('winch.drum'); p.put((120, 122, 124), m, METAL); w = m*(np.hypot(y-1.75, z+1) < .42)*(np.abs(x) < .45); p.put((150, 128, 76), w, MATTE); lines(p, w, x, .06, .02, .5); p.wheels()

# ------------------------------------------------------------------ harbour
def harbour():
    c = Set('harbour', 'Harbour and boats')
    with c.item('pier', 3, paint=1.3): c.block('pier', (0, .9, 0), (5, .35, 24)); [c.spin('pier.piles', (x, -5, z), [(0, .24), (7.0 if z in (-10.5, 0, 10.5) else 5.9, .24)], 10) for x in (-2.2, 2.2) for z in (-10.5, -5.25, 0, 5.25, 10.5)]
    with c.item('seaplanedock', 3, paint=1.3): d = 'seaplanedock'; c.block(d, (0, -.35, 0), (11, .75, 11)); c.block(d, (0, -.3, 10.5), (2.2, .6, 10)); [c.spin(d+'.piles', (x, -3, z), [(0, .16), (4.6, .16)], 10) for x in (-5.2, 5.2) for z in (-5, 5)]; [c.lathe(d+'.bumpers', (s*5.55, .05, -3), [(-.9, .16), (-.7, .3), (6.7, .3), (6.9, .16)], 12) for s in (-1, 1)]
    with c.item('crane', 3, light=[0, 33, 0]):
        q = 'crane'; [c.bar(q, (x, 0, z), (x*.8, 15, z*.8), .45, .4, 4) for x in (-6, 6) for z in (-5, 5)]; [c.bar(q, (x*.93, 5, -4.7), (x*.93, 5, 4.7), .28, n=4) for x in (-6, 6)]; c.block(q, (0, 15, 0), (11, 1.2, 9.5)); [c.bar(q, (x*.93, 5, 4.6*s), (-x*.84, 14.5, 4.1*s), .16, n=4) for x in (-6, 6) for s in (-1, 1)]
        b = q+'.boom'; c.block(q+'.cab', (0, 16.2, 1.5), (4.5, 4.2, 6)); c.lattice(b, (0, 20.3, 1), 12, 2.4, .8, 4, .14); c.block(b, (0, 32.2, 1), (1.2, .35, 1.2)); J = lambda s, t: vec(s*(1-.5*t), 20.55+t, 1.5-32.5*t)      # the jib starts on the cab roof, at the foot of the mast
        [c.bar(b, J(s, 0), J(s, 1), .20, .15, 4) for s in (-1, 1)]; [c.bar(b, J(1 if k % 2 else -1, k/9), J(-1 if k % 2 else 1, (k+1)/9), .09, n=3) for k in range(9)]; r = q+'.cables'
        for t in (.48, .93, .97): c.bar(b, J(-1, t), J(1, t), .11, n=4); c.rod(r, (0, 32.3, 1) if t < .95 else tuple(J(0, t)), tuple(J(0, t)) if t < .95 else (0, 7, J(0, t)[2]), .07)
        c.block(q+'.hook', (0, 6, J(0, .97)[2]), (.8, 1, .8)); [c.moves(n, hinge=[[0, 0, 0], [0, 1, 0]], control='spin', gain=1) for n in (b, q+'.cab', r, q+'.hook')]
    with c.item('cargoship', 4, paint=.8):
        s = 'cargoship'; hullboat(c, s, 92, 15, 4, 6, .16, .30, 14); h = s+'.house'; c.block(h, (0, 5.9, 33), (14, 12.5, 10), .97); c.block(h, (0, 18.2, 32), (16.5, 2.8, 6)); c.block(s+'.funnel', (0, 21, 34), (5, 4, 4), .9); c.bar(s+'.funnel', (0, 21, 30.5), (0, 27, 30.5), .18); r = np.random.default_rng(4)
        for i in range(9):
            for k in range(5):
                for j in range(int(r.integers(1, 4))): c.block(s+'.boxes', (-5.3+k*2.65, 6.1+j*2.65, -27+i*6.4), (2.45, 2.6, 6.1))
    with c.item('ferry', 4): f = 'ferry'; hullboat(c, f, 46, 11, 2, 3, .22, .2, 11); h = f+'.house'; c.block(h, (0, 2.95, 2.45), (10, 2.95, 32.1), .98); c.block(h, (0, 5.9, 1), (9, 2.7, 27), .97); c.block(h, (0, 8.6, -7), (8, 2.5, 7), .9); c.block(f+'.funnel', (0, 8.55, 7), (3.2, 3.65, 4), .85); c.bar(h, (0, 11, -6), (0, 15, -5.6), .12)
    with c.item('fishingboat', 3, paint=2.6): f = 'fishingboat'; hullboat(c, f, 12, 3.8, .9, 1.2, .36, .7); c.block(f+'.house', (0, 1.2, -1.2), (2.2, 2.3, 2.7), .9); g = f+'.rig'; c.bar(g, (0, 1.2, .9), (0, 6.4, .9), .09, .06); c.bar(g, (0, 2.2, 1), (0, 4.4, 4.9), .06); [c.rod(g, (0, 6.3, .9), (s*1.6, 1.15, 3.5), .02) for s in (-1, 1)]; c.block(f+'.fishbox', (0, 1.1, 3.4), (1.6, .7, 1.2))
    with c.item('sailboat', 3, paint=2):
        f = 'sailboat'; hullboat(c, f, 9.5, 3, .6, .95, .46, .2); c.block(f, (0, .95, -.4), (1.7, .5, 3.4), .8); c.plate(f, [(0, -.5, -.9), (0, -.5, .9), (0, -1.8, .6), (0, -1.8, -.3)], .12); g = f+'.rig'; c.bar(g, (0, .9, -.9), (0, 12.4, -.9), .07, .05); c.bar(g, (0, 2.1, -.9), (0, 2.1, 3.4), .06); stay = lambda t: (0, 1.10+11.1*t, -4.62+3.70*t); c.rod(g, stay(0), stay(1), .02, 4); [c.rod(g, (s*1.25, .92, -.7), (0, 9.6, -.9), .016) for s in (-1, 1)]
        v = f+'.sails'; sail(c, v, [(0, 2.18, -.84), (0, 12.1, -.86)], [(0, 2.18, 3.3), (.15, 5.6, 2.45), (.12, 9.0, 1.1), (0, 12.1, -.70)], .30); sail(c, v, [stay(.03), stay(.86)], [(.45, 1.56, -1.05), (.30, 6, -1.20), stay(.875)], .22)
    with c.item('lighthouse', 3, light=[0, 24.6, 0], paint=1.4):
        l = 'lighthouse'; c.spin(l+'.rock', (0, -2, 0), [(0, 6), (2.2, 5.2), (2.6, 4.9)], 20); c.spin(l+'.rock', (5.7, -2, 0), [(0, 5.0), (2.0, 4.4), (2.45, 4.1)], 18); c.spin(l, (0, .5, 0), [(0, 3.3), (7, 2.75), (14, 2.3), (21.5, 2.0)], 24); c.spin(l+'.gallery', (0, 21.8, 0), [(0, 2.0), (.3, 3.0), (.6, 3.0)], 24); c.spin(l+'.lamp', (0, 22.4, 0), [(0, 1.55), (2.9, 1.55)], 12); c.spin(l+'.cap', (0, 25.3, 0), [(0, 2.0), (1.5, .7), (2.3, .12), (3.4, .05)], 16)
        h = l+'.house'; c.block(h, (5.2, .3, 0), (5.5, 2.9, 5), 1); c.prism(l+'.roof', [(-3, 3.2), (0, 5.2), (3, 3.2)], 2.4, 8.2, 1, 'x')
    with c.item('buoy', 3, light=[0, 3.3, 0], paint=2.6): c.spin('buoy', (0, -.5, 0), [(0, .6), (.15, 1), (.9, 1), (1.05, .7)], 20); c.spin('buoy.band', (0, -.5, 0), [(.45, 1.012), (.75, 1.012)], 20); c.lattice('buoy', (0, .5, 0), 2.3, 1.1, .4, 2, .05); c.spin('buoy.lamp', (0, 2.8, 0), [(0, .28), (.5, .28), (.6, .1)], 14)
    return c
def harbour_paint(p, L):
    wood = (146, 122, 94)
    for n in ('pier', 'seaplanedock'): m, x, y, z = L(n); p.put(wood, m, MATTE); lines(p, m*(p.ny > .8), z, .60, .05, .30, .3); p.put((92, 76, 60), L(n+'.piles')[0], MATTE)
    m, x, y, z = L('seaplanedock'); p.put(TYRE, L('seaplanedock.bumpers')[0], MATTE); p.put((236, 190, 40), m*(p.ny > .8)*p.aa(.12-np.abs(np.maximum(np.abs(x), np.abs(z))-5.1)), MATTE)
    p.put((232, 142, 34), L('crane*')[0]); m, x, y, z = L('crane.cab'); p.put((228, 230, 230), m); p.glass(np.minimum(1.8-np.abs(x), .8-np.abs(y-18.8)), m*(p.nz < -.8), .1); p.glass(np.minimum(1.0-np.abs(z+.1), .8-np.abs(y-18.8)), m*(np.abs(p.nx) > .8), .1); p.put((60, 62, 66), L('crane.cables')[0], METAL); p.put((40, 42, 46), L('crane.hook')[0])
    w = (238, 238, 234); m, x, y, z = L('cargoship'); p.put((30, 58, 92), m); p.put((150, 52, 42), m*p.aa(-.3-y)); p.put(WHITE, m*p.aa(.15-np.abs(y))); p.put((112, 70, 54), m*(p.ny > .8), MATTE); m, x, y, z = L('cargoship.house'); p.put(w, m); walls(p, m, x, (0, 33, 14, 10), 1.9, 2.9, .95, 1.9, 6.4, 18.0, .6, frame=.1); walls(p, m, x, (0, 32, 16.5, 6), 1.6, 2.8, .18, 1.3, 18.3, 21.1, .35, frame=.1)
    m, x, y, z = L('cargoship.funnel'); p.put((206, 96, 34), m); p.put((40, 42, 46), m*p.aa(y-24.2)*(z > 31.5)); p.put(w, m*(z < 31.5)); b, x, y, z = L('cargoship.boxes'); i = np.floor((x+6.6)/2.65)*7+np.floor((y-6.1+.02)/2.65)*13+np.floor((z+30.1)/6.4)*5
    for k, c in enumerate(((176, 54, 42), (44, 92, 148), (58, 122, 84), (222, 150, 46), (154, 158, 160), (112, 62, 50))): p.put(c, b*(i.astype(int) % 6 == k), MATTE)
    lines(p, b, along(p, x, z), .61, .20, .18)
    T = (20, 104, 118); m, x, y, z = L('ferry'); e = deck(z, 46, 3, .2); p.put(T, m); p.put((150, 52, 42), m*p.aa(-.1-y)); p.put((246, 178, 38), m*p.aa(.15-np.abs(y-e+.45))*(np.abs(p.ny) < .8)); p.put((120, 128, 128), m*(p.ny > .8), MATTE); h, x, y, z = L('ferry.house'); p.put((240, 241, 240), h); p.put((120, 128, 128), h*(p.ny > .8), MATTE); walls(p, h, x, (0, 2.45, 10, 32.1), 1.9, 2.8, .55, 1.6, 3.15, 5.85, .5, frame=.1); walls(p, h, x, (0, 1, 9, 27), 1.9, 2.7, .55, 1.5, 5.95, 8.55, .5, frame=.1); walls(p, h*(y > 8.7), x, (0, -7, 8, 7), 1.5, 2.4, .2, 1.1, 8.8, 11.0, .4, frame=.1)
    p.put(T, L('ferry.funnel')[0]); m, x, y, z = L('ferry.funnel'); p.put((40, 42, 46), m*p.aa(y-11.6)); m, x, y, z = L('fishingboat'); p.put((232, 234, 230), m); p.put((34, 104, 152), m*p.aa(1.0-y)*(np.abs(p.ny) < .95)); p.put((150, 52, 42), m*p.aa(-y)); p.put((158, 128, 92), m*(p.ny > .7), MATTE); m = L('fishingboat.house')[0]; p.put((232, 234, 230), m); walls(p, m, x, (0, -1.2, 2.1, 2.55), .95, .9, .22, .16, 2.28, 3.22, .1, frame=.05); p.put((196, 198, 196), L('fishingboat.rig')[0]); p.put((236, 126, 40), L('fishingboat.fishbox')[0], MATTE)
    m, x, y, z = L('sailboat'); p.put((246, 247, 246), m); p.put((26, 52, 104), m*p.aa(.12-np.abs(y-.62))*(np.abs(p.ny) < .8)); p.put((150, 52, 42), m*p.aa(-y)); p.put((176, 140, 98), m*(p.ny > .8)*(y < 1.2), MATTE); p.put((204, 206, 208), L('sailboat.rig')[0], METAL); s = L('sailboat.sails')[0]; p.put((248, 246, 238), s, MATTE); lines(p, s, y, 1.25, .035, .16); p.put((208, 52, 44), s*p.aa(.35-np.abs(y-8.2)), MATTE)
    m, x, y, z = L('lighthouse'); p.put((240, 240, 236), m, MATTE); bands(p, m, (198, 44, 38), y, 7.0, 3.5, 1.75); p.put(CONC, L('lighthouse.rock')[0], MATTE); p.put((40, 44, 48), L('lighthouse.gallery')[0]); m = L('lighthouse.lamp')[0]; p.put((60, 62, 66), m); u, w_ = facet(x, z, 12); p.put(WARM, m*p.aa(np.minimum(w_-.07-np.abs(u), 1.25-np.abs(y-23.85)))*(np.abs(p.ny) < .5), GLASS); p.put((198, 44, 38), L('lighthouse.cap')[0]); p.put((158, 74, 52), L('lighthouse.roof')[0], MATTE)
    m, x, y, z = L('lighthouse.house'); p.put((240, 240, 236), m, MATTE); walls(p, m*(x > 3.4), x, (5.2, 0, 5.5, 5), 1.7, 2.4, .75, 1.2, .7, 3.1, .3, frame=.1, doors=[('z+', 6.0, 1.0, 2.1, .46, 1, (120, 52, 40))]); m, x, y, z = L('buoy'); p.put((206, 46, 38), m); p.put(WHITE, L('buoy.band')[0]); p.put((255, 210, 90), L('buoy.lamp')[0], GLASS)

# ------------------------------------------------------------------ city and town
def city():
    c = Set('city', 'City towers')
    with c.item('towerA', 6): t = 'towerA'; c.block(t, (0, 0, 0), (34, 9, 34)); c.block(t, (0, 9, 0), (24, 96, 24)); c.block(t, (0, 105, 0), (17, 12, 17)); c.bar(t+'.mast', (0, 117, 0), (0, 140, 0), .6, .15, 6)
    with c.item('towerB', 6): t = 'towerB'; c.spin(t, (0, 0, 0), [(0, 15), (6, 15)], 32); c.spin(t, (0, 6, 0), [(0, 13), (40, 13), (74, 11.5)], 32); c.spin(t, (0, 80, 0), [(0, 9), (5, 8.2), (6, 4)], 32)
    with c.item('towerC', 6): c.prism('towerC', [(-11, 0), (-11, 88), (11, 70), (11, 0)], -10, 10, 1); c.block('towerC', (0, 0, 0), (30, 6, 28))
    with c.item('towerD', 6): [c.block('towerD', (0, y, 0), (w, h, w)) for y, h, w in ((0, 20, 28), (20, 22, 23), (42, 16, 17), (58, 9, 11))]; c.spin('towerD.spire', (0, 67, 0), [(0, 5.5), (10, .3)], 4, turn=math.pi/4)
    with c.item('office', 6): c.block('office', (0, 0, 0), (44, 26, 18)); c.block('office.roof', (-8, 26, 0), (10, 3.5, 8)); c.block('office.roof', (12, 26, 3), (5, 2, 5))
    return c
def city_paint(p, L):
    def tower(n, wall, tiers, pu, pv, gu, gv, tint, fc=None, edge=.6, top=None, doors=()):
        """tiers: width, depth, bottom and top of the window rows. The doors are in the lowest"""
        m, x, y, z = L(n); p.put(wall, m, MATTE); p.put((112, 112, 110), m*(p.ny > .6), MATTE); [walls(p, m, x, (0, 0, w, d), pu, pv, gu, gv, a, b, edge, top, .12, fc or tuple(int(c*.72) for c in wall), tint, () if i else doors) for i, (w, d, a, b) in enumerate(tiers)]; return m, x, y, z
    W = (196, 204, 210); m, x, y, z = tower('towerA', W, [(34, 34, .5, 8.5), (24, 24, 9.7, 104.5), (17, 17, 105.7, 116.5)], 1.5, 3.5, .18, .7, (52, 104, 140), edge=.3, doors=[(f, 0, 6, 3.3, 0, 4) for f in ('z+', 'z-')]); m, x, y, z = L('towerA.mast'); p.put(WHITE, m); bands(p, m, (214, 52, 44), y, 5.7, 2.85, 119)
    W = (222, 216, 202); m, x, y, z = L('towerB'); p.put(W, m, MATTE); p.put((112, 112, 110), m*(p.ny > .6), MATTE); r = np.hypot(x, z); a = np.arctan2(z, x)/(2*math.pi)+.5; side = m*(np.abs(p.ny) < .6)
    for n, v0, v1, rows, gu, gv in ((20, .6, 5.5, 1, .5, .4), (40, 6.7, 79.3, 20, .45, 1.5), (16, 80.5, 84.6, 1, .5, .3)): c = 2*math.pi*r/n; panes(p, side*(y > v0)*(y < v1)*((n != 20) | (np.abs(a*n-15) > 1)), a*n*c, y-v0, c, (v1-v0)/rows, gu, gv, frame=.12, fc=(160, 156, 145), tint=(60, 110, 116))
    door(p, m*(z > 14)*(y < 5), x, 'z+', 0, 5, 3.2, leaves=4)
    W = (128, 138, 150); roof = lambda u, side: np.where(side, np.where(p.nx > 0, 70., 88.), 88-18*(u+11)/22)-.5; m, x, y, z = tower('towerC', W, [(22, 20, 6.4, 88.0)], 2, 3.4, .22, .6, (36, 72, 110), (168, 176, 186), .3, roof); walls(p, m*(y < 6), x, (0, 0, 30, 28), 2.5, 5, .3, .6, .5, 5.6, .3, None, .12, (168, 176, 186), (36, 72, 110), [('z+', 0, 5, 3.2, 0, 4)])
    W = (198, 168, 132); m, x, y, z = tower('towerD', W, [(w, w, y0+.7, y0+h-.5) for y0, h, w in ((0, 20, 28), (20, 22, 23), (42, 16, 17), (58, 9, 11))], 2.3, 3.5, 1.15, 1.3, (54, 66, 76), doors=[(f, 0, 4, 3.2) for f in ('z+', 'z-')]); p.put((66, 128, 112), L('towerD.spire')[0], METAL)
    W = (176, 110, 82); m, x, y, z = tower('office', W, [(44, 18, .4, 25.6)], 2.2, 3.6, .7, 1.6, (70, 96, 118), (226, 222, 212), doors=[('z+', 0, 5, 3.0, 0, 4), ('z-', 12.2, 2, 2.5)]); p.put((150, 150, 146), L('office.roof')[0], MATTE)

def town():
    c = Set('town', 'Town buildings')
    with c.item('flats', 6):
        f = 'flats'; c.block(f, (0, 0, 0), (30, 32, 14)); c.block(f+'.roof', (0, 32, 0), (6, 3, 5)); q = lambda a, b0, b1, y: np.array([[-a, y, b0], [a, y, b0], [a, y, b1], [-a, y, b1]])
        for i in range(1, 10):
            for x in (-10, 0, 10):
                for s in (-1, 1): c.loft([(r+[x, 0, 0])*[1, 1, s] for r in (q(2.2, 6.8, 8.4, 3.2*i-.12), q(2.2, 6.8, 8.4, 3.2*i+1.0), q(2.1, 6.9, 8.3, 3.2*i+1.0), q(2.1, 6.9, 8.3, 3.2*i+.04))], f+'.balconies')      # open at the top, floor level with the room behind
    with c.item('townhall', 14):
        t = 'townhall'; c.block(t, (0, 0, 0), (40, 14, 20)); c.prism(t+'.roof', [(-10.6, 14), (0, 19), (10.6, 14)], -20.6, 20.6, 1, 'x'); c.block(t+'.tower', (0, 13, 0), (8.5, 19, 8.5)); c.spin(t+'.spire', (0, 32, 0), [(0, 6.3), (13, .2)], 4, turn=math.pi/4)
        [c.spin(t+'.portico', (x, 0, 12.6), [(0, 1.0), (.3, 1.0), (.35, .75), (6.1, .62), (6.4, .9)], 14) for x in (-15, -9, -3, 3, 9, 15)]; c.block(t+'.portico', (0, 6.4, 11.5), (34, 1.0, 4)); c.block(t+'.portico', (0, 0, 11.9), (36, .25, 4.2))
    with c.item('stadium', 14, paint=.75):
        n = 56; q = np.arange(n)/n*2*np.pi; R = lambda a, b, y, e: np.stack([np.sign(np.cos(q))*np.abs(np.cos(q))**(2/e)*a, np.full(n, y), np.sign(np.sin(q))*np.abs(np.sin(q))**(2/e)*b], 1)
        c.loft([R(82, 63, 0, 2.8), R(86, 67, 14, 2.8), R(84, 65, 21, 2.8), R(72, 53, 22, 3.2), R(73, 54, 20, 3.2), R(80, 61, 17, 3), R(61.5, 43, 1.4, 6), R(59.5, 41, .4, 6)], 'stadium')      # round a pitch of 105 by 68 m
    with c.item('warehouse', 6): [c.prism('warehouse', [(-9+18*i-9, 0), (-9+18*i-9, 8), (18*i-9, 11), (18*i, 8), (18*i, 0)], -20, 20, 1) for i in (0, 1)]
    return c
def town_paint(p, L):
    W = (232, 224, 208); m, x, y, z = L('flats'); p.put(W, m, MATTE); p.put((112, 112, 110), m*(p.ny > .8), MATTE); walls(p, m, x, (0, 0, 30, 14), 3.334, 3.2, 1.65, 1.5, 0, 32, 0, frame=.12, fc=(168, 162, 150), doors=[(f, 3.334, 2.4, 2.5) for f in ('z+', 'z-')]); p.put((150, 150, 146), L('flats.roof')[0], MATTE)
    for a in (-10, 0, 10): d = np.minimum(.85-np.abs(x-a), np.minimum((y % 3.2)-.10, 2.42-(y % 3.2))); p.glass(np.minimum(d, np.abs(x-a)-.05), m*(np.abs(p.nz) > .8)*(y > 3.2)*(np.abs(x-a) < 1.2), .12, (168, 162, 150))      # a glazed door onto every balcony
    b, x, y, z = L('flats.balconies'); p.put((72, 128, 148), b, MATTE); p.put((170, 166, 158), b*(p.ny > .8)*((y % 3.2) < .5), MATTE)
    W = (226, 212, 180); m, x, y, z = L('townhall'); p.put(W, m, MATTE); walls(p, m, x, (0, 0, 40, 20), 3.3, 6.2, 1.8, 2.5, .9, 13.3, frame=.14, fc=(244, 238, 222), tint=(52, 62, 70), doors=[('z+', a, 2.6, 4.2, .25, 2, (92, 58, 36)) for a in (-11.4, 0, 11.4)]+[('z-', 0, 2.2, 3.0, 0, 2, (92, 58, 36))])
    p.put((172, 86, 58), L('townhall.roof')[0], MATTE); p.put((66, 128, 112), L('townhall.spire')[0], METAL); p.put((206, 196, 172), L('townhall.portico')[0], MATTE); m, x, y, z = L('townhall.tower'); p.put(W, m, MATTE); f = m*(np.abs(p.ny) < .5); a = across(p, x, z); b = y-27.5; r = np.hypot(a, b)
    p.put((40, 42, 46), f*p.aa(2.2-r)); p.put(WHITE, f*p.aa(1.95-r)); t = np.arctan2(a, b); p.put(BLACK, f*p.aa(np.minimum(.09-np.abs(((t*6/math.pi+.5) % 1-.5)*math.pi/6*r), .22-np.abs(r-1.65)))); p.put(BLACK, f*p.aa(np.minimum(.11-np.abs(a), .80-np.abs(b-.65)))); p.put(BLACK, f*p.aa(np.minimum(.13-np.abs(b), .60-np.abs(a-.45)))); p.glass(np.minimum(.8-np.abs(along(p, x, z)), 1.4-np.abs(y-21.7)), f, .16, (244, 238, 222))
    m, x, y, z = L('stadium'); p.put((214, 216, 216), m, MATTE); t = np.arctan2(z/.76, x); R = np.hypot(x, z/.76); w = m*(p.ny < .5)*((p.nx*x+p.nz*z) > 0)*(y < 21.2); bands(p, w, (150, 154, 158), t*R, 2*math.pi*R/44, .9)
    st = m*(p.ny > .2)*(y < 17.1)*(y > 1.45)*((p.nx*x+p.nz*z) < 0); p.put((42, 98, 164), st, MATTE); lines(p, st, y, .78, .28, .30); bands(p, st, WHITE, t*R, 2*math.pi*R/24, .9, 2*math.pi*R/48); p.put((58, 62, 66), m*(y < 1.42)*(y > .42)*((p.nx*x+p.nz*z) < 0), MATTE); g = m*(y < .5)*(p.ny > .8); p.put((72, 138, 62), g, MATTE); p.C *= (1-.12*g*p.aa(np.sin(x*math.pi/5.25)*1.6))[..., None]
    X, Z = np.abs(x), np.abs(z); box = lambda a, b: np.where(X > 52.5-a-.3, np.minimum(np.maximum(np.abs(X-52.5+a)+(Z > b)*9, 0), np.abs(Z-b)+(X < 52.5-a)*9), 9); pitch = g*(X < 52.8)*(Z < 34.3); e = np.minimum(np.abs(X-52.5), np.abs(Z-34)); e = np.minimum.reduce([e, X, np.abs(np.hypot(x, z)-9.15), box(16.5, 20.15), box(5.5, 9.16)]); p.put(WHITE, pitch*p.aa(.14-e), MATTE)
    for c, at, d in ((w*(np.abs(p.nx) > .6), z, 9), (w*(np.abs(p.nz) > .6), x, 9)): q = np.minimum(d/2-np.abs(at), 5-y); p.put((236, 186, 52), c*p.aa(q+.5), MATTE); p.put((40, 44, 50), c*p.aa(q), MATTE)      # a gate on each side
    m, x, y, z = L('warehouse'); W = (156, 168, 172); p.put(W, m, MATTE); p.put((138, 82, 62), m*(p.ny > .5), MATTE); lines(p, m*(p.ny < .5), along(p, x, z), 1.5, .28, .16); lines(p, m*(p.ny > .5), z, 2.0, .2, .14); o = ((x+18)/18) % 1; p.put((226, 178, 54), m*(np.abs(p.nz) > .8)*p.aa(np.minimum(2.6-np.abs(o-.5)*18, 5-y)), MATTE); lines(p, m*(np.abs(p.nz) > .8)*(np.abs(o-.5)*18 < 2.5)*(y < 4.9), y, .8, .12, .2); [door(p, m, x, 'z+', a, 1.2, 2.3, leaves=1, col=(70, 78, 86), glass=False) for a in (-5, 13)]

# ------------------------------------------------------------------ landmarks
def landmarks():
    c = Set('landmarks', 'Landmarks')
    with c.item('windturbine', 5, hub=[0, 62, -3.1]):
        w = 'windturbine'; c.spin(w, (0, 0, 0), [(0, 2.1), (30, 1.6), (61, 1.15)], 20); c.body(w, [[-2.2, 1.2, -1.2, 1.2, 2.2], [-1, 1.5, -1.5, 1.5, 2.6], [5, 1.4, -1.4, 1.5, 2.8], [6, .9, -.9, 1.1, 2.4]], 20, 1.5, 0, 62); b = w+'.rotor'; c.lathe(b, (0, 62, -4.2), [(0, .05), (.5, .9), (1.4, 1.35), (2.0, 1.3)], 20)
        for k in range(3):
            a = k*2*math.pi/3; rows = []
            for t in np.linspace(.03, 1, 11): ch = 1.0+1.6*math.sin(min(t/.22, 1)*math.pi/2)*(1-t)**.75; q = foil(0, 1, .9-.75*min(t/.2, 1), 0, 8); zz, yy = (q[:, 0]-.35)*ch, q[:, 1]*ch; g = math.radians(62)*(1-t)+.06; X, Z = zz*math.cos(g)-yy*math.sin(g), zz*math.sin(g)+yy*math.cos(g); r = 30*t; rows.append(np.stack([X*math.cos(a)-r*math.sin(a), 62+X*math.sin(a)+r*math.cos(a), -3.1+Z], 1))
            c.loft(rows, b)
        c.moves(b, hinge=[[0, 62, -3.1], [0, 62, -2.1]], control='spin', gain=1)
    with c.item('radiomast', 5, light=[0, 90, 0]):
        t = 'radiomast'; c.lattice(t, (0, 0, 0), 88, 9, .9, 11, .22); c.bar(t, (0, 88, 0), (0, 96, 0), .2, .06, 6)
        for y in (58, 66): w = (9-8.1*y/88)/2; c.lathe(t+'.dishes', (0, y, -w-.75), [(-.7, 1.5), (-.5, 1.5), (0, .5), (.1, .2)], 22); [c.bar(t, (-w, h, -w), (w, h, -w), .12, n=6) for h in (y-.55, y+.55)]; [c.bar(t, (0, y+s*.55, -w), (0, y+s*.12, -w-.70), .10, n=6) for s in (-1, 1)]; c.bar(t, (0, y-.55, -w), (0, y+.55, -w), .10, n=6)
    with c.item('pylon', 5):
        t = 'pylon'; c.lattice(t, (0, 0, 0), 30, 6, 1.4, 6, .12)
        for y, w in ((20, 6.5), (24.5, 7.5), (28.6, 5.5)):
            h, k = (6-4.6*y/30)/2, (6-4.6*(y+1.2)/30)/2; [c.bar(t, (-h, y, s*h), (h, y, s*h), .09, n=4) for s in (-1, 1)]; [c.bar(t, (s*h, y, -h), (s*h, y, h), .09, n=4) for s in (-1, 1)]      # a frame round the tower, and arms that run out from its corners
            for s in (-1, 1): [c.bar(t, (s*h, y, r*h), (s*w, y+.5, 0), .13, .08, 4) for r in (-1, 1)]; [c.bar(t, (s*k, y+1.2, r*k), (s*w, y+.5, 0), .08, .06, 4) for r in (-1, 1)]; c.spin(t+'.glass', (s*(w-.05), y-1.3, 0), [(0, .18), (1.75, .18)], 8)
    with c.item('observatory', 5, paint=1.3): o = 'observatory'; c.spin(o, (0, 0, 0), [(0, 8.6), (6, 8.6), (6.4, 9.0), (6.8, 9.0)], 32); d = o+'.dome'; c.spin(d, (0, 6.8, 0), [(8.6*math.sin(a), 8.6*math.cos(a)) for a in np.linspace(0, 1.52, 12)], 48); c.moves(d, hinge=[[0, 6.8, 0], [0, 7.8, 0]], control='spin', gain=1); c.block(o+'.annex', (13, 0, 0), (12, 4, 9))
    with c.item('watertower', 5): w = 'watertower'; [c.bar(w, (4*math.cos(a), 0, 4*math.sin(a)), (3*math.cos(a), 20.2, 3*math.sin(a)), .28, .25, 8) for a in np.arange(6)*math.pi/3]; c.spin(w+'.tank', (0, 18.5, 0), [(0, .6), (1.5, 3.6), (3.5, 5), (8, 5), (10.5, 1.0), (10.8, .2)], 28); c.spin(w, (0, 0, 0), [(0, .5), (19, .5)], 10)
    with c.item('temple', 5):
        t = 'temple'; [c.block(t, (0, .5*i, 0), (22-1.4*i, .5, 32-1.4*i)) for i in range(3)]; r = np.random.default_rng(8); col = [(x, z) for x in (-7.5, 7.5) for z in np.linspace(-12.5, 12.5, 7)]+[(x, z) for x in (-2.5, 2.5) for z in (-12.5, 12.5)]
        for i, (x, z) in enumerate(col): h = 8.2 if z < -3 else float(r.uniform(1.5, 8.2)); c.spin(t, (x, 1.5, z), [(0, .95), (.35, .95), (.4, .78), (h, .64)]+([(h+.1, .7), (h+.5, 1.0)] if h > 8 else []), 14)
        c.block(t, (0, 10.2, -12.5), (17, 1.3, 1.9)); [c.block(t, (x, 10.2, -8.3), (1.9, 1.3, 9)) for x in (-7.5, 7.5)]; c.prism(t, [(-9, 11.5), (0, 14.6), (9, 11.5)], -13.5, -11.6, 1); c.bar(t+'.fallen', (-3, 2.15, 4), (3.4, 2.15, 7), .7, .62, 14)
    with c.item('racepylon', 5, paint=1.5): c.spin('racepylon', (0, 0, 0), [(0, 2.4), (6, 2.0), (18, .7), (20, .1)], 24)
    with c.item('racegate', 5, gate=[0, 11, 0, 9], paint=1.5): ring(c, 'racegate', (0, 11, 0), 9, .55, 56, 10); [c.bar('racegate.posts', (s*4, 0, 0), (s*4, 3, 0), .3, n=10) for s in (-1, 1)]
    with c.item('bridge', 5):
        b = 'bridge'; c.block(b+'.deck', (0, 14, 0), (13, 1.6, 120)); [c.block(b, (x, 15.55, 0), (.3, 1.15, 120)) for x in (-6.2, 6.2)]; [c.block(b, (x, 3, z), (2, 47, 3), .8) for x in (-6.6, 6.6) for z in (-30, 30)]; [c.block(b+'.feet', (x, -8, z), (2.6, 11.2, 3.8), .92) for x in (-6.6, 6.6) for z in (-30, 30)]; [c.block(b, (0, y, z), (13, 2, 2)) for y in (30, 45) for z in (-30, 30)]
        [[c.rod(b, (x*.9, 48, z), (x*.94, 16.66, z+d*k*6.5), .11, 3) for k in (1, 2, 3, 4)] for x in (-6.6, 6.6) for z in (-30, 30) for d in (-1, 1)]
    with c.item('hut', 5, paint=2.6):
        h = 'hut'; c.block(h, (0, .6, 0), (9, 3, 6)); c.prism(h+'.roof', [(-3.7, 3.6), (0, 6.0), (3.7, 3.6)], -5.2, 5.2, 1, 'x'); f = h+'.porch'; [c.block(f, (x, -1, z), (.3, 1.7, .3)) for x in (-4, 4) for z in (-2.5, 2.5)]; c.block(f, (0, .4, 4), (9, .2, 2.2)); [c.block(f, (x, -1, 4.85), (.24, 1.45, .24)) for x in (-4.2, -1.1, 1.1, 4.2)]; c.block(f, (0, .06, 5.35), (1.9, .18, .55)); c.block(f, (0, -1, 5.35), (1.5, 1.08, .3)); c.block(h+'.chimney', (2.8, 3.5, -1.2), (.9, 3.2, .9))
    return c
def landmarks_paint(p, L):
    m, x, y, z = L('windturbine*'); p.put((240, 242, 243), m); p.put((204, 52, 44), L('windturbine.rotor')[0]*p.aa(1.3-np.abs(np.hypot(x, y-62)-26.5))); m, x, y, z = L('radiomast'); p.put(WHITE, m, MATTE); bands(p, m, RED, y, 16, 8, 4); p.put((230, 232, 232), L('radiomast.dishes')[0]); p.put((142, 148, 152), L('pylon')[0], METAL); p.put((116, 78, 56), L('pylon.glass')[0])
    W = (236, 234, 226); m, x, y, z = L('observatory*'); p.put(W, m, MATTE); d = L('observatory.dome')[0]; p.put((208, 214, 220), d, METAL); a = np.arctan2(z, x); R = np.hypot(x, z); bands(p, d*(R > 1.2), (150, 158, 166), a*R, 2*math.pi*R/24, .12, mat=METAL); s = np.minimum(1.0-np.abs(x), np.where(z < 0, 9, .8-z)); p.put((150, 158, 166), d*p.aa(s+.22), METAL); p.put((34, 38, 44), d*p.aa(s), MATTE)
    walls(p, L('observatory.annex')[0], x, (14, 0, 10, 9), 2.5, 3.6, 1.1, 1.9, .3, 3.9, .4, frame=.12, doors=[('z+', 15.15, 1.6, 2.3)]); q = L('observatory')[0]*(x < -8)*(np.abs(p.ny) < .5); p.put((120, 90, 62), q*p.aa(np.minimum(.9-np.abs(z), 2.7-y)), MATTE)
    p.put((168, 190, 200), L('watertower')[0]); m, x, y, z = L('watertower.tank'); p.put(WHITE, m); p.put((36, 104, 142), m*p.aa(.8-np.abs(y-24))); m, x, y, z = L('temple*'); p.put((214, 200, 170), m, MATTE); p.camo([(194, 178, 146), (172, 164, 132)], 3.1, mask=m); m, x, y, z = L('temple'); lines(p, m*(y > 1.55)*(np.abs(p.ny) < .6), y, .95, .07, .14); m, x, y, z = L('temple.fallen'); lines(p, m, (x+3)*.905+(z-4)*.424, 1.2, .07, .14)
    m, x, y, z = L('racepylon'); p.put(WHITE, m, MATTE); bands(p, m, (226, 46, 40), y, 6.6, 3.3, 1.65); p.put((40, 120, 200), L('racegate*')[0], MATTE); m, x, y, z = L('racegate'); a = np.arctan2(y-11, x); p.put(WHITE, m*p.aa(np.sin(a*14)*9/14), MATTE)
    p.put((178, 62, 44), L('bridge')[0], MATTE); p.put(CONC, L('bridge.feet')[0], MATTE); m, x, y, z = L('bridge.deck'); p.put((170, 168, 162), m, MATTE); rd = m*(p.ny > .8); p.put((58, 60, 62), rd*p.aa(5.9-np.abs(x)), MATTE); p.put(WHITE, rd*p.aa(np.minimum(.11-np.abs(x), 1.5-np.abs((z/6) % 1-.5)*6)), MATTE); p.put(WHITE, rd*p.aa(.10-np.abs(np.abs(x)-5.3)), MATTE)
    wood = (134, 92, 58); m, x, y, z = L('hut'); p.put(wood, m, MATTE); lines(p, m*(np.abs(p.ny) < .4), y, .30, .035, .35, .6); walls(p, m, x, (0, 0, 9, 6), 2.8, 2.2, 1.6, 1.15, 1.2, 3.4, .3, frame=.1, fc=(226, 222, 210), doors=[('z+', 0, 1.0, 2.7, .6, 1, (72, 50, 34), False)]); m, x, y, z = L('hut.roof'); p.put((88, 96, 88), m, MATTE); g = m*(np.abs(p.nx) > .7); p.put(wood, g, MATTE); lines(p, g, y, .30, .035, .35, .6); lines(p, m*(p.ny > .3), y, .34, .05, .25); m, x, y, z = L('hut.porch'); p.put((118, 84, 56), m, MATTE); lines(p, m*(p.ny > .8), x, .30, .03, .35); p.put((126, 122, 116), L('hut.chimney')[0], MATTE)

def wrap(f):
    def paint(b, M, out, v, off):
        names = list(b['names']); p = Paint({**b, 'tyres': [(n, [q[0]+off[names.index(n)][0], *q[1:]], R, w) for n, q, R, w in b['tyres']]}, (180, 182, 184)); p.M[:] = 255.
        def L(pat): i = next((i for i, n in enumerate(names) if fnmatch.fnmatch(n, pat)), None); assert i is not None, pat; return p.is_(pat)*1., p.x-off[i][0], p.y, p.z
        f(p, L); p.finish(out, grime=.08)
    return paint
SETS = dict(ordnance=(ordnance, wrap(ordnance_paint), 1024, .25), combat=(combat, wrap(combat_paint), 2048, 1.0), airfield=(airfield, wrap(airfield_paint), 2048, 3.), vehicles=(vehicles, wrap(vehicles_paint), 2048, .5), harbour=(harbour, wrap(harbour_paint), 2048, 3.), city=(city, wrap(city_paint), 2048, 8.), town=(town, wrap(town_paint), 2048, 8.), landmarks=(landmarks, wrap(landmarks_paint), 2048, 4.))
