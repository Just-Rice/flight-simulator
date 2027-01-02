"""Aircraft kit: builds a plane from code, bakes it in Blender and exports it for the game.

Game axes: x right, y up, z back, metres, origin near the centre of gravity.
Every moving or breakable piece is a named part. Anything the game needs to know about a part
(hinge line, which control drives it, how far) goes into the JSON next to the mesh.
"""
import bpy, bmesh, json, math, os
import ctypes
import fnmatch
import meshoptimizer as mo
import numpy as np
import pack
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import map_coordinates
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
_z, _p, _f = ctypes.c_size_t, ctypes.c_void_p, ctypes.c_float; mo.simplifier.lib.meshopt_simplifyWithAttributes.argtypes = [_p, _p, _z, _p, _z, _z, _p, _z, _p, _z, _p, _z, _f, ctypes.c_uint, _p]   # the package leaves these out
mo.simplifier.lib.meshopt_simplifyWithAttributes.restype = _z

def vec(*a): return np.array(a, float)
def unit(a): a = np.asarray(a, float); return a/np.linalg.norm(a)
def rotate(p, p0, axis, ang):
    """rotate points p about the line through p0 along axis"""
    k = unit(axis); q = np.asarray(p, float)-p0; c, s = math.cos(ang), math.sin(ang)
    return p0+q*c+np.cross(k, q)*s+np.outer(q@k, k).reshape(q.shape)*(1-c)

def chord(c0, c1, n): return c0+(c1-c0)*(1-np.cos(np.linspace(0, np.pi, n)))/2
def foil(c0, c1, t, m, n=13, x=None):
    """closed outline of an aerofoil between chord fractions c0 and c1; t thickness, m camber. x gives the points to use."""
    x = chord(c0, c1, n) if x is None else np.asarray(x, float)
    yt = 5*t*(.2969*np.sqrt(x)-.126*x-.3516*x**2+.2843*x**3-.1036*x**4); yc = m*4*x*(1-x)
    return np.concatenate([np.stack([x, yc+yt], 1), np.stack([x, yc-yt], 1)[::-1][1 if x[-1] == 1 else 0:len(x)-1 if x[0] == 0 else None]])   # the two edges are one point each

def superring(n, w, lo, hi, e, cx=0., cy=0., base=None):
    """superellipse ring in x,y. With base set, the widest point sits at that height."""
    a = np.arange(n)/n*2*np.pi+np.pi/n; c, s = np.cos(a), np.sin(a)
    mid = (lo+hi)/2 if base is None else base
    x = np.sign(c)*np.abs(c)**(2/e)*w; k = np.sign(s)*np.abs(s)**(2/e)
    return np.stack([cx+x, cy+mid+np.where(k > 0, k*(hi-mid), k*(mid-lo))], 1)

class Craft:
    def __init__(self, id, name):
        self.id, self.name = id, name
        self.V, self.F, self.FP, self.names = [], [], [], []
        self.tyres, self.spins, self.wells, self.focus = [], {}, [], []   # notes for the painter: wheels, spinner shapes, gear wells, areas that need finer paint
        self.plain, self.shade, self.near = (), None, ()   # parts of one colour, which share a speck of paint each; how light it is at x, y, z; parts too thin to see from further off
        self.off = None   # part index -> offset, for sets of props laid out side by side
        self.meta = dict(id=id, name=name, parts={}, props=[], wheels=[], lights=[], points=[], guns=[], hide=[], specs={})

    # ---------------------------------------------------------------- basics
    def pid(self, n):
        if n not in self.names: self.names.append(n)
        return self.names.index(n)
    def moves(self, part, **k): self.pid(part); self.meta['parts'].setdefault(part, {}).update(k)
    def loft(self, rows, part, closeu=True, cap0=True, cap1=True, partfn=None):
        b, n = len(self.V), len(rows[0]); get = (lambda i, k: self.pid(partfn(i, k))) if partfn else (lambda i, k, p=self.pid(part): p)
        for r in rows: self.V.extend(map(tuple, r))
        for i in range(len(rows)-1):
            for k in range(n if closeu else n-1):
                l = (k+1) % n; self.F.append((b+i*n+k, b+i*n+l, b+(i+1)*n+l, b+(i+1)*n+k)); self.FP.append(get(i, k))
        if cap0: self.F.append(tuple(b+k for k in range(n))[::-1]); self.FP.append(get(0, 0))
        if cap1: self.F.append(tuple(b+(len(rows)-1)*n+k for k in range(n))); self.FP.append(get(len(rows)-2, 0))

    # ---------------------------------------------------------------- bodies
    def stations(self, st, step):
        st = np.array(st, float); zs = [st[0, 0]]
        for a, b in zip(st[:-1, 0], st[1:, 0]): zs += list(np.linspace(a, b, max(2, int(math.ceil((b-a)/step)+1)))[1:])
        f = [PchipInterpolator(st[:, 0], st[:, i]) for i in range(1, st.shape[1])]
        return np.array(zs), f
    def body(self, part, st, n=32, step=.25, cx=0., cy=0., partfn=None, base=None, mouth=None, at=()):
        """st rows: z, half width, bottom, top, exponent. mouth=(depth, size) opens the front end as an air intake."""
        zs, f = self.stations(st, step); zs = [z for z in zs if all(abs(z-a) > .03 for a in at)]; zs = np.array(sorted([*zs, *at])); rows = []
        for z in zs:
            w, lo, hi, e = (float(q(z)) for q in f[:4])
            rows.append(np.column_stack([superring(n, w, lo, hi, e, cx, cy, None if base is None else float(np.interp(z, *base)) if isinstance(base, tuple) else base), np.full(n, z)]))
        if mouth: w, lo, hi, e = (float(q(zs[0])) for q in f[:4]); m = (lo+hi)/2; r = superring(n, w*mouth[1], m+(lo-m)*mouth[1], m+(hi-m)*mouth[1], e, cx, cy); rows = [np.column_stack([r, np.full(n, zs[0]+mouth[0])]), np.column_stack([r, np.full(n, zs[0])])]+rows
        self.loft(rows, part, partfn=(lambda i, k: 'nose_in' if mouth and i == 0 else partfn(zs[max(i-2, 0) if mouth else i], k)) if partfn else (lambda i, k: part+'_in' if i == 0 else part) if mouth else None); return f
    def fuselage(self, st, cut, n=56, step=.14, jag=.10, mouth=None, pit=None):
        """splits into nose, cabin and tail along ragged lines so a crash tears it believably.
        pit=(z0, z1): the skin round the cabin becomes noseC or cabinC, which the cockpit view hides, and a wall closes the nose.
        pit=(z0, z1, 'open') is for a cockpit model with its own front wall."""
        r = np.random.default_rng(2); j = [r.uniform(-jag, jag, n//2).repeat(2) for _ in cut]
        name = lambda z, k: 'nose' if z < cut[0]+j[0][k] else 'cabin' if z < cut[1]+j[1][k] else 'tail'; part = name
        if pit: part = lambda z, k: name(z, k)+('C' if pit[0]-1e-6 < z < pit[1]-1e-6 and name(z, k) != 'tail' else '')
        self.fus = self.body(None, st, n, step, partfn=part, mouth=mouth, at=[a for a in pit[:2] if st[0][0] < a < st[-1][0]] if pit else ())
        if pit and len(pit) < 3: self.bulkhead(pit[0])
        return self.fus
    def outline(self, z, on, n=40):
        """the skin of the parts `on` cut across at z"""
        V = np.array(self.V, float); P = []
        for f, p in zip(self.F, self.FP):
            if any(fnmatch.fnmatch(self.names[p], q) for q in on):
                a = V[list(f)]; b = np.roll(a, -1, 0); k = (a[:, 2]-z)*(b[:, 2]-z) < 0; P.extend(a[k]+(b-a)[k]*((z-a[k, 2])/(b-a)[k, 2])[:, None])
        P = np.array(P); c = vec(0, (P[:, 1].min()+P[:, 1].max())/2, z); a = np.arctan2(P[:, 1]-c[1], P[:, 0]); o = np.argsort(a); q = np.arange(n)/n*2*np.pi-np.pi; r = np.interp(q, a[o], np.hypot(P[:, 0], P[:, 1]-c[1])[o], period=2*np.pi); return c+np.stack([np.cos(q)*r, np.sin(q)*r, 0*q], 1)
    def bulkhead(self, z):
        """closes the nose behind, so the cockpit view doesn't look into it once the skin over the cabin is hidden"""
        r = self.outline(z-.012, ('nose', 'cabin')); c = r.mean(0); d = r-c; r = c+d*(1-.008/np.linalg.norm(d, axis=1))[:, None]; self.loft([r-[0, 0, .012], r], 'nose_in')       # just inside the skin, so it can't show through
    def canopy(self, st, part='canopy', n=32, step=.09, sink=.10, **k):
        """st rows: z, half width, base, top, exponent"""
        st = np.array(st, float); self.body(part, np.column_stack([st[:, 0], st[:, 1], st[:, 2]-sink, st[:, 3], st[:, 4]]), n, step, base=(st[:, 0], st[:, 2]), **k)
    def lathe(self, part, c, prof, n=28, ex=1., ey=1., cap0=True, cap1=True, partfn=None):
        q = np.arange(n)/n*2*np.pi
        self.loft([np.stack([c[0]+np.cos(q)*r*ex, c[1]+np.sin(q)*r*ey, np.full(n, c[2]+z)], 1) for z, r in prof], part, cap0=cap0, cap1=cap1, partfn=partfn)
    def spin(self, part, c, prof, n=20, ex=1., ez=1., turn=0.):
        """prof rows: height, radius"""
        q = np.arange(n)/n*2*np.pi+turn; self.loft([np.stack([c[0]+np.cos(q)*r*ex, np.full(n, c[1]+y), c[2]+np.sin(q)*r*ez], 1) for y, r in prof], part)
    def blob(self, part, c, r, n=16, m=10, e=2., fz=None):
        rows = []
        for i in range(m+1):
            a = -math.pi/2+math.pi*i/m; z, s = math.sin(a), max(math.cos(a), .02); k = fz(z) if fz else 1
            p = superring(n, s*r[0]*k, -s*r[1]*k, s*r[1]*k, e, c[0], c[1]); rows.append(np.column_stack([p, np.full(n, c[2]+z*r[2])]))
        self.loft(rows, part)
    def bar(self, part, a, b, r0, r1=None, n=8, flat=1.):
        a, b = np.array(a, float), np.array(b, float); r1 = r0 if r1 is None else r1; d = unit(b-a)
        u = np.cross(d, [0, 0, 1]); u = unit(u) if np.linalg.norm(u) > .1 else vec(1, 0, 0); w = np.cross(d, u); q = np.arange(n)/n*2*np.pi
        self.loft([np.array([p+u*math.cos(t)*r+w*math.sin(t)*r*flat for t in q]) for p, r in ((a, r0), ((a+b)/2, (r0+r1)/2), (b, r1))], part)
    def strut(self, part, a, b, chord, t=.30):
        a, b = np.array(a, float), np.array(b, float); d = unit(b-a); nr = unit(np.cross(d, [0, 0, 1])); rows = []
        for s in np.linspace(0, 1, 4): rows.append(np.array([a+(b-a)*s+nr*q[1]*chord+vec(0, 0, (q[0]-.4)*chord) for q in foil(0, 1, t, 0, 8)]))
        self.loft(rows, part)
    def box(self, part, c, s):
        (x, y, z), (a, b, d) = c, np.array(s)/2
        self.loft([np.array([[x-a, y-b, k], [x+a, y-b, k], [x+a, y+b, k], [x-a, y+b, k]]) for k in (z-d, z+d)], part)
    def plate(self, part, pts, th=.02, move=None):
        """thin slab from a 3D outline; move=(p0,axis,angle) places it from its retracted pose"""
        p = np.array(pts, float); nr = unit(np.cross(p[1]-p[0], p[2]-p[1])); rows = [p-nr*th/2, p+nr*th/2]
        if move: rows = [rotate(r, *move) for r in rows]
        self.loft(rows, part)

    # ---------------------------------------------------------------- flying surfaces
    def surface(self, part, st, sd=1, axis='x', off=0., surfs=(), tip=.25, sub=.45, n=13, stub=False, root=None):
        """st rows: span, leading edge z, chord, height, thickness, camber. axis 'x' wing, 'y' fin.
        surfs: dicts name, a, b, f (chord fraction of the hinge), control, gain. The sections share their points where they meet, so the
        skin is one piece. stub: the piece inboard of the first surface stops at the hinge ('both': the outer end too).
        root: also build a centre part out to there. Each side is closed there by a lid set a few millimetres in, clear of the skin."""
        st = np.array(st, float); g = lambda s, i: float(np.interp(s, st[:, 0], st[:, i])); s0, s1 = st[0, 0], st[-1, 0]; surfs = [dict(f) for f in sorted(surfs, key=lambda f: f['a'])]; G = .003
        for p, q in zip(surfs[:-1], surfs[1:]):
            if q['a']-p['b'] < .3: p['b'] = q['a']-2*G        # neighbours meet, so no finger of wing is left between them
        ts = max(s1-tip, surfs[-1]['b']+G if surfs else s0) if tip else s1; tip = s1-ts
        cuts = sorted({f['f'] for f in surfs}); X = np.unique(np.round(np.concatenate([chord(0, 1, n)] if not cuts else [chord(0, cuts[0], n), *([a, b] for a, b in zip(cuts[:-1], cuts[1:])), cuts[-1]+(1-cuts[-1])*np.array([0, .3, .65, 1])]), 6))
        def ring(s, c0, c1, sd=sd, thin=1., lip=0.):
            k = math.sqrt(max(0., 1-((s-ts)/(tip*1.005))**2)) if tip and s > ts else 1.
            le, ch, h, t, m = (g(abs(s) if root else s, i) for i in range(1, 6)); x = X[(X >= c0-1e-9) & (X <= c1+1e-9)]; x = x if abs(x[0]-c0) < 1e-6 else np.r_[c0, x]
            p = foil(0, 0, max(t*k, .006)*thin, m*k, x=x)
            if lip: q = foil(0, 0, max(t*k, .006)*thin*.4, m*k, x=[c0-lip, c0]); p = np.concatenate([q[:1], p, q[-1:]])
            u = p[:, 0]
            if k < 1: u = .5+(u-.5)*(.72+.28*k)
            z, q = le+u*ch, p[:, 1]*ch; o = np.full(len(p), s)
            return np.stack([sd*o, h+q, z], 1) if axis == 'x' else np.stack([off+q, o, z], 1)
        def spans(a, b):
            k = sorted({a, b, *(x for x in st[:, 0] if a < x < b)}); ss = [a]
            for p, q in zip(k[:-1], k[1:]): ss += list(np.linspace(p, q, max(2, int(math.ceil((q-p)/sub))+1))[1:])
            return ss
        def lid(name, s, way, c1=1, sd=sd):
            thin = max(.4, 1-.008/max(g(s, 4)*g(s, 2), .012)); q = []
            for d in (.002, .004): r = ring(s-way*d, 0, c1, sd, thin=thin); m = (r[:, 2].min()+r[:, 2].max())/2; r[:, 2] = m+(r[:, 2]-m)*.99; q.append(r)
            self.loft(q, name)
        if root and sd > 0: self.loft([ring(s, 0, 1, 1) for s in np.linspace(-root, root, 7)], part[:-1]+'C', cap0=False, cap1=False); [lid(part[:-1]+'C', w*root, w, sd=1) for w in (-1, 1)]
        cur = root or s0; still = []                                     # the fixed pieces: from, to, how far back
        for f in surfs:
            if f['a']-G > cur+.004: still.append((cur, f['a']-G, f['f'] if stub and not still else 1)); cur = f['a']-G
            still.append((cur, f['b']+G, f['f'])); cur = f['b']+G
            self.loft([ring(f['a']-2.4*G, f['f']+.003, 1, thin=.6, lip=.012), *(ring(s, f['f']+.003, 1, lip=.012) for s in spans(f['a'], f['b'])), ring(f['b']+2.4*G, f['f']+.003, 1, thin=.6, lip=.012)], f['name'])      # thin lips reach into the wing all round, so no daylight shows through the gaps
            P = []
            for s in (f['a'], f['b']):
                z = g(s, 1)+f['f']*g(s, 2); h = g(s, 3)+g(s, 5)*4*f['f']*(1-f['f'])*g(s, 2); P.append([sd*s, h, z] if axis == 'x' else [off, s, z])
            if axis == 'x' and sd < 0: P = P[::-1]
            self.moves(f['name'], hinge=[[round(v, 4) for v in p] for p in P], control=f['control'], gain=f['gain'])
        if ts > cur+.004 or tip: still.append((cur, max(ts, cur), surfs[-1]['f'] if stub == 'both' else 1))
        f0, ends = len(self.F), []
        for i, (a, b, c1) in enumerate(still):
            last = i == len(still)-1; ss = spans(a, b)+(list(ts+tip*np.sin(np.linspace(.2, 1.53, 6))) if last and tip else []); rows = [ring(s, 0, c1) for s in ss]; v, n = len(self.V), len(rows[0])
            self.loft(rows, part, cap0=not i and not root, cap1=last); ends.append((range(v, v+n), range(len(self.V)-n, len(self.V))))
        same = {}
        for (_, p), (q, _) in zip(ends[:-1], ends[1:]):
            at = {self.V[i]: i for i in p}; same.update({j: at[self.V[j]] for j in q if self.V[j] in at})
            long, short = (q, p) if len(q) > len(p) else (p, q); has = {self.V[i] for i in short}; n = len(long); free = [k for k in range(n) if self.V[long[k]] not in has]
            if free: self.F.append(tuple(long[k % n] for k in range(free[0]-1, free[-1]+2))); self.FP.append(self.pid(part))          # the wall at the end of the flap's bay
        self.F[f0:] = [tuple(same.get(i, i) for i in f) for f in self.F[f0:]]
        if root: lid(part, root, -1, still[0][2])
        self.last = g
    def wings(self, part, st, ail=None, flap=None, both=True, suffix='', **k):
        for sd, s in ((-1, 'L'), (1, 'R')):
            fs = []
            if ail: fs.append(dict(name='ail'+suffix+s, a=ail[0], b=ail[1], f=ail[2], control='roll', gain=-sd*ail[3] if len(ail) > 3 else -sd*.34))
            for i, q in enumerate([flap] if flap and not isinstance(flap, list) else flap or []): fs.append(dict(name='flap'+suffix+s+(str(i+1) if i else ''), a=q[0], b=q[1], f=q[2], control='flap', gain=1))
            self.surface(part+s, st, sd, 'x', surfs=fs, **k)
    def tailplane(self, st, elev=None, part='stab', gain=-.38, **k):
        for sd, s in ((-1, 'L'), (1, 'R')):
            self.surface(part+s, st, sd, 'x', surfs=[dict(name='elev'+s, a=elev[0], b=elev[1], f=elev[2], control='pitch', gain=gain)] if elev else (), **k)
    def fin(self, st, rud=None, off=0., part='fin', name='rud', **k):
        self.surface(part, st, 1, 'y', off, surfs=[dict(name=name, a=rud[0], b=rud[1], f=rud[2], control='yaw', gain=.42)] if rud else (), **k)

    # ---------------------------------------------------------------- propellers, wheels
    def prop(self, part, c, R, blades=3, chord=.17, spin=(.2, .38), pusher=False, turn=1, n=12):
        c = vec(*c); f = 1 if not pusher else -1; r0, L = spin
        prof = [(f*(-L*.5+L*t), r0*math.sqrt(max(0, 1-(1-t)**2.2)) if t > 0 else .012) for t in np.linspace(0, 1, 9)]
        self.lathe(part, c, prof, 28); tip = .93; self.spins[part] = (r0, L, f)
        for b in range(blades):
            a = 2*math.pi*b/blades; rows = []
            for t in np.linspace(max(.10, r0*.8/R), 1, n):
                r = t*R; ch = chord*(.62+1.05*t-1.05*t**2.2)*(1 if t < tip else math.sqrt(max(.03, 1-((t-tip)/.072)**2))); tw = math.radians(62-42*t); p = foil(0, 1, .17-.10*t, .03, 7)
                zz, yy = (p[:, 0]-.4)*ch, p[:, 1]*ch; X = turn*(zz*math.cos(tw)-yy*math.sin(tw)); Z = zz*math.sin(tw)+yy*math.cos(tw)
                rows.append(np.stack([c[0]+X*math.cos(a)-r*math.sin(a), c[1]+X*math.sin(a)+r*math.cos(a), c[2]+Z], 1))
            self.loft(rows, part)
        self.meta['props'].append(dict(part=part, c=[round(float(v), 4) for v in c], r=R, blades=blades, turn=turn)); self.pid(part)
    def rotor(self, part, c, R, blades=4, chord=.2, axis='y', hub=.12):
        """helicopter rotor: axis 'y' main, 'x' tail"""
        c = vec(*c); m = (lambda p: p) if axis == 'y' else (lambda p: np.stack([p[:, 1], p[:, 0], p[:, 2]], 1)); q = np.arange(16)/16*2*np.pi
        self.loft([c+m(np.stack([np.cos(q)*r, np.full(16, h), np.sin(q)*r], 1)) for h, r in ((-.9*hub, .5*hub), (-.5*hub, hub), (.5*hub, hub), (.9*hub, .4*hub))], part)
        for b in range(blades):
            a = 2*math.pi*b/blades; u, w = vec(math.cos(a), 0, math.sin(a)), vec(-math.sin(a), 0, math.cos(a)); rows = []
            for t in (.5*hub/R, .14, .17, .4, .7, .97, 1):
                ch = chord*(.35 if t < .15 else 1); p = foil(0, 1, .13 if t > .15 else .4, .01, 7); rows.append(c+m(u*t*R+np.outer((p[:, 0]-.3)*ch, w)+np.outer(p[:, 1]*ch-.035*R*t*t, vec(0, 1, 0))))
            self.loft(rows, part)
        self.meta.setdefault('rotors', []).append(dict(part=part, c=[float(v) for v in c], r=R, blades=blades, axis=axis)); self.pid(part)
    def fan(self, part, c, R, n=32):
        """turbofan or intake face, painted with blades"""
        self.lathe(part, c, [(-.45*R, .012), (-.38*R, .10*R), (-.15*R, .24*R), (0, .30*R), (.02*R, R)], n); self.meta['props'].append(dict(part=part, c=list(map(float, c)), r=R, blades=0, turn=1))
    def wheel(self, part, c, R, w, n=22):
        self.tyres.append((part, [float(v) for v in c], R, w)); q = np.arange(n)/n*2*np.pi
        self.loft([np.stack([np.full(n, c[0]+x*w), c[1]+np.cos(q)*r*R, c[2]+np.sin(q)*r*R], 1) for x, r in ((-.5, .42), (-.5, .62), (-.45, .87), (-.28, .975), (0, 1), (.28, .975), (.45, .87), (.5, .62), (.5, .42))], part)
    def ground(self, part, c, R, brake=False, steer=False):
        self.meta['wheels'].append(dict(part=part, p=[round(float(v), 3) for v in c], r=R, brake=brake, steer=steer))
    def leg(self, part, top, axle, R, w, wheels=1, r=.05, retract=None, brake=True, steer=False, gap=None, side=None):
        """sprung leg. One wheel sits in a fork, or beside the leg when side is given (+1 or -1: where the leg is); two wheels sit
        either side of it. retract=(axis, angle) folds the leg away about its top."""
        top, axle = vec(*top), vec(*axle); d = unit(axle-top); o = vec(w/2+r*.95, 0, 0); g = gap if gap is not None else w*1.35
        foot = axle+o*side if side else axle if wheels > 1 else axle-d*(R+r*1.1); mid = top+(foot-top)*.52
        self.bar(part, top, mid, r*1.25, r*1.2, 12); self.bar(part, mid, foot, r*.78, r*.72, 10)
        if side: self.bar(part, foot+vec(side*r*.5, 0, 0), axle-o*side*.3, r*.6); self.blob(part, foot, (r*.95, r*1.05, r*1.05), 10, 6)
        elif wheels > 1: self.bar(part, axle-vec(g/2, 0, 0), axle+vec(g/2, 0, 0), r*.6)
        else:
            self.bar(part, foot-o*1.06, foot+o*1.06, r*.72); self.bar(part, axle-o*1.1, axle+o*1.1, r*.45)
            for s in (-1, 1): self.bar(part, foot+o*s, axle+o*s, r*.55, r*.5)
        for dx in ([0.] if wheels == 1 else [-g/2, g/2]): self.wheel(part, axle+vec(dx, 0, 0), R, w)
        b = unit(np.cross(d, [1, 0, 0])); b = b if b[2] > 0 else -b; k = mid+(foot-mid)*.45+b*r*2.6        # scissor link behind the leg
        self.bar(part, mid+b*r*1.0, k, r*.35, n=6); self.bar(part, k, mid+(foot-mid)*.88+b*r*.5, r*.35, n=6)
        self.ground(part, axle, R, brake, steer)
        if retract: ax, an = retract; self.moves(part, hinge=[[round(float(v), 4) for v in top], [round(float(v), 4) for v in top+unit(ax)]], control='gear', gain=round(an, 4))
    def skin(self, on, P, top=False):
        """height of the lowest (or highest) skin of the parts `on` at each (x, z) of P"""
        ids = [i for i, n in enumerate(self.names) if any(fnmatch.fnmatch(n, p) or n in ('noseC', 'cabinC') and n[:-1] == p for p in on)]; V = np.array(self.V, float); T = np.array([(f[0], f[k], f[k+1]) for f, p in zip(self.F, self.FP) if p in ids for k in range(1, len(f)-1)])
        a, b, c = (V[T[:, i]] for i in range(3)); det = (b[:, 2]-c[:, 2])*(a[:, 0]-c[:, 0])+(c[:, 0]-b[:, 0])*(a[:, 2]-c[:, 2]); ok = np.abs(det) > 1e-9; a, b, c, det = a[ok], b[ok], c[ok], det[ok]; out = []
        for x, z in P:
            u = ((b[:, 2]-c[:, 2])*(x-c[:, 0])+(c[:, 0]-b[:, 0])*(z-c[:, 2]))/det; v = ((c[:, 2]-a[:, 2])*(x-c[:, 0])+(a[:, 0]-c[:, 0])*(z-c[:, 2]))/det; k = (u > -1e-6) & (v > -1e-6) & (u+v < 1+1e-6)
            assert k.any(), f'{self.id}: no skin at x {x:.2f}, z {z:.2f}'; h = (u*a[:, 1]+v*b[:, 1]+(1-u-v)*c[:, 1])[k]; out.append(h.max() if top else h.min())
        return np.array(out)
    def panel(self, part, quad, on, lift=.006, th=.022, n=(7, 5)):
        """a panel that lies on top of the skin. quad: its corners (x, z), front edge first, then the back edge the other way"""
        a, b, c, d = np.array(quad, float); rows = []
        for t in np.linspace(0, 1, n[0]): e = [(a+(b-a)*t)*(1-k)+(d+(c-d)*t)*k for k in np.linspace(0, 1, n[1])]; y = self.skin(on, e, True)+lift; o = np.array([(x, h, z) for (x, z), h in zip(e, y)]); rows.append(np.concatenate([o, (o-[0, th, 0])[::-1]]))
        self.loft(rows, part); return rows[0][0], rows[-1][0]
    def doors(self, part, x, z, on, split=.5, swing=1.62, control='gear'):
        """gear doors for the opening x=(x0, x1), z=(z0, z1): two leaves that lie on the skin when shut and hang from the outer edges when
        the wheels are down. split is where they meet (0 or 1: one leaf). The skin behind them is painted as a dark well.
        Doors for any other control are shut at 0 and open at 1: 'bay', or 'gearbay', which is open only while the wheels are on their way."""
        (x0, x1), (z0, z1) = x, z; xm = x0+(x1-x0)*split; zs = np.linspace(z0, z1, 11); self.wells.append(dict(x=(x0, x1), z=(z0, z1), on=list(on), door=part))
        for tag, h, e in (('a', x0, xm), ('b', x1, xm)):
            if abs(h-e) < .02: continue
            n = part+tag; rows = []; g = np.linspace(h, e, 161); fine = self.skin(on, [(a, q) for q in zs for a in g]).reshape(len(zs), -1); far = [np.concatenate([[0], np.cumsum(np.hypot(np.diff(g), np.diff(f)))]) for f in fine]; N = max(6, int(max(a[-1] for a in far)/.13)+4); ys = []
            for q, f, a in zip(zs, fine, far):       # every row follows the skin: points evenly spaced along it, so that steep sides get their share
                t = np.linspace(0, a[-1], N); P = np.stack([np.interp(t, a, g), np.interp(t, a, f)], 1); S = np.stack([g, f], 1)
                for _ in range(40):       # a bend between two points would come through: push those points out until it does not
                    d = np.diff(P, axis=0); d /= np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]; out = np.stack([d[:, 1], -d[:, 0]], 1)*np.sign(e-h); c = np.clip(np.searchsorted(t, a, side='right')-1, 0, N-2); v = np.zeros(N-1); np.maximum.at(v, c, ((S-P[c])*out[c]).sum(1))
                    if v.max() < .001: break
                    o = np.zeros_like(P); o[:-1] += out*v[:, None]; o[1:] += out*v[:, None]; o[0, 0] = o[-1, 0] = 0; P += o*.5
                d = np.gradient(P, axis=0); d /= np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]; w = np.stack([d[:, 1], -d[:, 0]], 1)*np.sign(e-h); ys.append(P[0, 1]); rows.append(np.array([(x, b, q) for x, b in P+w*(.006+.003*a[-1])]+[(x, b, q) for x, b in (P-w*.012)[::-1]]))
            H = np.array([[h, ys[0]-.004, z0], [h, ys[-1]-.004, z1]]); s = -1 if h < e else 1; g = control == 'gear'; self.loft([rotate(r, H[0], H[1]-H[0], s*swing if g else 0) for r in rows], n)
            self.moves(n, hinge=H.round(4).tolist(), control=control, gain=round(-s*swing if g else s*swing, 4))

    # ---------------------------------------------------------------- Blender: unwrap, bake, export
    def finish(self, out, blend=None, res=2048, spp=48, ao=1.2, only_mesh=False, angle=62, margin=.004, lods=3):
        bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; ob = self._mesh(sc, angle, margin, res); me = ob.data
        sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; bake = None
        if not only_mesh: bake = self._bake(sc, me, res, spp, ao)
        co = self._local(); scale = float(np.abs(co).max())/32000; rec, tri, fp, pc = self._records(me, scale); out_lods = []; blob = b''
        for level in range(lods): data, info = self._pack(rec, *(self._simpler(rec, tri, fp, pc, scale, level) if level else (tri, fp))); info['offset'] = len(blob); blob += data; out_lods.append(info)
        lods = out_lods
        M = self.meta; [self.moves(n, **{'with': w}) for n, w in [(n, 'cabin' if n == 'wingC' else n[:-1] if n in ('noseC', 'cabinC') else n[:-3] if n.endswith('_in') else None) for n in self.names] if w in self.names]; M.update(format=2, scale=scale, lods=lods, size=[round(float(v), 2) for v in co.max(0)-co.min(0)], min=[round(float(v), 3) for v in co.min(0)], max=[round(float(v), 3) for v in co.max(0)])
        if M.get('specs'): self._views(co)
        os.makedirs(out, exist_ok=True)
        pack.write(f'{out}/{self.id}.bin.gz', blob, M)
        json.dump(M, open(f'{out}/{self.id}.json', 'w'), separators=(',', ':'))
        print(self.id, 'size', M['size'], 'tris', [l['nt'] for l in lods], 'verts', lods[0]['nv'], 'KB', os.path.getsize(f'{out}/{self.id}.bin.gz')//1024, flush=True)
        self.ob, self.me = ob, me; return bake
    def _mesh(self, sc, angle, margin, res):
        me = bpy.data.meshes.new(self.id); me.from_pydata(self.V, [], self.F); me.attributes.new('part', 'INT', 'FACE').data.foreach_set('value', self.FP)
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); self._outward(bm); bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(self.id, me); sc.collection.objects.link(ob); bpy.context.view_layer.objects.active = ob; ob.select_set(True)
        me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(38))
        plain = np.isin(self.FP, [self.pid(n) for n in self.plain])
        if len(self.plain): me.polygons.foreach_set('hide', plain); sc.tool_settings.mesh_select_mode = (False, False, True)
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=margin, area_weight=.2); bpy.ops.object.mode_set(mode='OBJECT')
        if self.focus: self._focus(me, margin, plain)
        if len(self.plain): self._specks(me, plain, res)
        return ob
    def _outward(self, bm):
        """turn round any closed piece that came out inside out"""
        bm.faces.ensure_lookup_table(); seen = set()
        for f0 in bm.faces:
            if f0.index in seen: continue
            todo, piece = [f0], []; seen.add(f0.index)
            while todo:
                f = todo.pop(); piece.append(f)
                for e in f.edges:
                    for g in e.link_faces:
                        if g.index not in seen: seen.add(g.index); todo.append(g)
            if any(len(e.link_faces) != 2 for f in piece for e in f.edges): continue
            o = piece[0].verts[0].co; v = sum((a.co-o).cross(b.co-o).dot(f.verts[0].co-o) for f in piece for a, b in zip(f.verts[1:-1], f.verts[2:]))
            if v < 0: bmesh.ops.reverse_faces(bm, faces=piece)
    def _specks(self, me, plain, res):
        """plain parts get a strip along the bottom of the paint: one speck for each part and shade"""
        uv = me.uv_layers[0].uv; q = np.empty(len(uv)*2); uv.foreach_get('vector', q); q = q.reshape(-1, 2); s = 24/res; q[:, 1] = s+q[:, 1]*(1-s); self.specks = {}
        for f, p in zip(me.polygons, self.FP):
            if plain[f.index]: x, y, z = f.center; k = self.specks.setdefault((p, round(float(self.shade(x-self.off[p][0], y, z)) if self.shade else 1., 1)), len(self.specks)); q[list(f.loop_indices)] = (k*12+6)/res, 12/res
        assert len(self.specks)*12 < res, len(self.specks); uv.foreach_set('vector', q.reshape(-1)); me.polygons.foreach_set('hide', np.zeros(len(plain), bool))
    def _focus(self, me, margin, plain):
        """give chosen areas more paint: their pieces of the unwrap grow before everything is packed again"""
        from bpy_extras import mesh_utils
        uv = me.uv_layers[0].uv; q = np.empty(len(uv)*2); uv.foreach_get('vector', q); q = q.reshape(-1, 2)
        for isl in mesh_utils.mesh_linked_uv_islands(me):
            if plain[isl[0]]: continue
            c = np.mean([me.polygons[i].center[:] for i in isl], 0); k = max([k(*c) if callable(k) else k for test, k in self.focus if test(*c)] or [1])
            if k != 1: l = [j for i in isl for j in me.polygons[i].loop_indices]; m = q[l].mean(0); q[l] = m+(q[l]-m)*k
        uv.foreach_set('vector', q.reshape(-1)); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(margin=margin, margin_method='FRACTION', rotate=True); bpy.ops.object.mode_set(mode='OBJECT')
    def _views(self, co):
        """camera mounts, so the game can offer the same views on every plane"""
        R = lambda v: [round(float(q), 2) for q in v]; vs = lambda *p: np.unique([v for f, i in zip(self.F, self.FP) if self.names[i].startswith(p) for v in f]); big = float((co.max(0)-co.min(0))[[0, 2]].max())
        V = dict(chase=dict(back=round(1.31*big, 1), up=round(.20*big, 1)), cockpit=self.meta['eye']); w = vs('wingL', 'ailL'); b = co[vs('nose', 'cabin', 'noseC', 'cabinC')]; t = co[vs('fin')]
        if len(w): q = co[w]; q = q[q[:, 0] < .86*q[:, 0].min()]; V['wing'] = R([q[:, 0].mean(), q[:, 1].max()+.035*big, q[:, 2].mean()])
        top = t[t[:, 1].argmax()]; V['tail'] = R([0, top[1]+.045*big, top[2]+.03*big]); V['belly'] = R([0, b[:, 1].min()-.02*big, b[:, 2].mean()]); self.meta['views'] = V
    def _local(self):
        co = np.array(self.V, float)
        if self.off is not None:
            for f, p in zip(self.F, self.FP): co[list(f)] = np.array([self.V[v] for v in f])-self.off[p]
        return co
    def _bake(self, sc, me, res, spp, dist):
        geo = lambda sock: (lambda nt: nt.nodes.new('ShaderNodeNewGeometry').outputs[sock])
        def part(nt): n = nt.nodes.new('ShaderNodeAttribute'); n.attribute_name = 'part'; return n.outputs['Fac']
        def one(kind, socket=None, s=1, res=res):
            im = bpy.data.images.new('b', res, res, alpha=False, float_buffer=True); im.colorspace_settings.name = 'Non-Color'
            m = bpy.data.materials.new('m'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o = nt.nodes.new('ShaderNodeOutputMaterial'); t = nt.nodes.new('ShaderNodeTexImage'); t.image = im; nt.nodes.active = t
            if socket: e = nt.nodes.new('ShaderNodeEmission'); nt.links.new(socket(nt), e.inputs[0]); nt.links.new(e.outputs[0], o.inputs[0])
            else: b = nt.nodes.new('ShaderNodeBsdfDiffuse'); nt.links.new(b.outputs[0], o.inputs[0])
            me.materials.clear(); me.materials.append(m); sc.cycles.samples = s
            bpy.ops.object.bake(type=kind, margin=6, margin_type='EXTEND'); a = np.empty(res*res*4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); return a.reshape(res, res, 4)[..., :3]
        pos, nor, prt = one('EMIT', geo('Position')), one('EMIT', geo('Normal')), np.rint(one('EMIT', part)[..., 0]).astype(int)
        w = bpy.data.worlds.new('w'); sc.world = w; w.light_settings.distance = dist
        # optional parts and parts that move step aside while shadows are baked, so none of them leaves a mark where it used to be
        group = lambda n: 1 if n in self.meta.get('optional', []) else 2 if any(n == p['part'] for p in self.meta['props']+self.meta.get('rotors', [])) else dict(gear=3, gearbay=10, flap=4, spoiler=5, brake=6, bay=7, spin=8, door=9).get(self.meta['parts'].get(n, {}).get('control'), 0)
        up = [group(n)*200 for n in self.names]; lift = {v: up[p] for f, p in zip(self.F, self.FP) if up[p] for v in f}
        for v, h in lift.items(): me.vertices[v].co.y += h
        a = one('AO', None, spp, res//2)[..., 0]   # soft, so half size is enough and four times quicker
        q = (np.arange(res)+.5)/2-.5; a = map_coordinates(a, np.meshgrid(q, q, indexing='ij'), order=1, mode='nearest')
        for v, h in lift.items(): me.vertices[v].co.y -= h
        for (p, s), k in getattr(self, 'specks', {}).items(): at = np.s_[:22, k*12:k*12+12]; prt[at] = p; a[at] = s; nor[at] = 1, 0, 0; pos[at] = (self.off[p] if self.off else vec(0, 0, 0))+[0, 50, 0]
        return dict(pos=pos, nor=nor, part=prt, ao=a, names=self.names, tyres=self.tyres, spins=self.spins, wells=self.wells, parts=self.meta['parts'], **{k: getattr(self, k, []) for k in ('knobs', 'slots', 'slotsy', 'grids')})
    def _records(self, me, scale):
        """every corner of every triangle as whole numbers, equal ones merged: position, part, normal, paint position"""
        me.calc_loop_triangles(); nt = len(me.loop_triangles); tl, pl = np.empty(nt*3, int), np.empty(nt, int); me.loop_triangles.foreach_get('loops', tl); me.loop_triangles.foreach_get('polygon_index', pl)
        co = np.empty(len(me.vertices)*3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); lv = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', lv)
        cn = np.empty(len(me.loops)*3); me.corner_normals.foreach_get('vector', cn); cn = cn.reshape(-1, 3); uv = np.empty(len(me.loops)*2); me.uv_layers[0].uv.foreach_get('vector', uv); uv = uv.reshape(-1, 2)
        fp = np.empty(len(me.polygons), int); me.attributes['part'].data.foreach_get('value', fp); fp = fp[pl]; v = lv[tl].reshape(-1, 3)
        e = np.concatenate([v[:, :2], v[:, 1:]]); _, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(co),)*2)); pc = lab[v[:, 0]]     # which solid piece each triangle belongs to
        P = co[lv[tl]]-(0 if self.off is None else np.array([self.off[i] for i in range(len(self.names))])[np.repeat(fp, 3)])
        rec = np.concatenate([np.round(P/scale), np.repeat(fp, 3)[:, None], np.round(cn[tl]*127), np.zeros((nt*3, 1)), np.round(uv[tl].clip(0, 1)*65535)], 1).astype(np.int64)
        u, inv = np.unique(rec, axis=0, return_inverse=True); return u, inv.reshape(-1, 3), fp, pc
    def _simpler(self, rec, tri, fp, pc, scale, level):
        """Fewer triangles for a plane seen from further off. Each solid piece is simplified by itself and only as far as would show:
        level 1 is used once the whole thing covers a sixth of the screen's height, level 2 a twentieth. Specks are left out."""
        size = {}; P = rec[:, :3]*scale; N = rec[:, 4:7]/127.; U = rec[:, 8:10]/65535.; keep = []; kp = []
        for i, n in enumerate(self.names): it = next((q for q in self.meta.get('items', {}).values() if n in q['parts']), None); size[i] = max(np.subtract(it['max'], it['min']).max(), .01) if it else float(np.ptp(self._local(), 0).max())
        bits = {}
        for k, t in enumerate(zip(pc, fp)): bits.setdefault(t, []).append(k)
        big = {}
        for (c, p), t in bits.items(): v = P[np.unique(tri[t])]; e = float(np.ptp(v, 0).max()); bits[c, p] = (t, e); big[p] = max(big.get(p, 0), e)
        for (c, p), (t, e) in bits.items():
            if self.names[p] in self.near: continue
            if e < size[p]*(0, .006, .02)[level] and e < big[p]: continue
            T = tri[t]; vs, ix = np.unique(T, return_inverse=True); ix = ix.reshape(-1).astype(np.uint32); q = P[vs]
            if len(t) > 12:
                flat = q-q.mean(0); thin = float(np.ptp(flat@np.linalg.svd(flat, full_matrices=False)[2][2])); err = min(size[p]*(0, .0014, .0045)[level], max(thin*(0, .08, .20)[level], 1e-4)); a = np.concatenate([N[vs], U[vs]], 1).astype(np.float32)
                tl = np.linalg.norm(q[ix[1::3]]-q[ix[::3]], axis=1); ul = np.linalg.norm(a[ix[1::3], 3:]-a[ix[::3], 3:], axis=1); m = float(np.median(tl[ul > 1e-6]/ul[ul > 1e-6])) if (ul > 1e-6).any() else 0        # metres for one whole paint sheet
                out = np.empty_like(ix); ex = float(np.ptp(q, 0).max()); w = np.array([err*.5/ex]*3+[m*.5/ex]*2, np.float32)
                n = mo.simplify_with_attributes(out, ix, np.ascontiguousarray(q, np.float32), a, w, target_index_count=12, target_error=float(err), options=mo.SIMPLIFY_LOCK_BORDER | mo.SIMPLIFY_ERROR_ABSOLUTE)
                if n: ix = out[:n]
            keep.append(vs[ix].reshape(-1, 3)); kp.append(np.full(len(ix)//3, p))
        return np.concatenate(keep), np.concatenate(kp)
    def _pack(self, rec, tri, fp):
        used, inv = np.unique(tri, return_inverse=True); u = rec[used]; inv = inv.reshape(-1, 3); order = np.argsort(fp, kind='stable'); inv = inv[order]; fps = fp[order]; assert len(u) < 65536, len(u)
        buf = np.zeros(len(u), dtype=[('p', '<i2', 4), ('n', 'i1', 4), ('t', '<u2', 2)]); buf['p'] = u[:, :4]; buf['n'] = u[:, 4:8]; buf['t'] = u[:, 8:10]
        rng = {n: [int((fps < i).sum()*3), int((fps == i).sum()*3)] for i, n in enumerate(self.names)}; idx = inv.astype('<u2').tobytes()
        return buf.tobytes()+idx+b'\0'*(-len(idx) % 4), dict(nv=len(u), nt=len(fps), ranges=rng)
    def save_blend(self, path, tex):
        """one object per part, origins on the hinges, standing upright: made for editing by hand"""
        sc = bpy.context.scene; src = self.me; m = bpy.data.materials.new(self.id); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; t = nt.nodes.new('ShaderNodeTexImage')
        t.image = bpy.data.images.load(os.path.abspath(tex)); t.image.filepath = bpy.path.relpath(os.path.abspath(tex), start=os.path.dirname(os.path.abspath(path))); nt.links.new(t.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .3; b.inputs['Coat Weight'].default_value = .5
        src.materials.clear(); src.materials.append(m); root = bpy.data.objects.new(self.name, None); sc.collection.objects.link(root); root.rotation_euler = (math.pi/2, 0, 0)
        for i, n in enumerate(self.names):
            me = src.copy(); me.name = n; bm = bmesh.new(); bm.from_mesh(me); la = bm.faces.layers.int['part']; bmesh.ops.delete(bm, geom=[f for f in bm.faces if f[la] != i], context='FACES')
            h = self.meta['parts'].get(n, {}).get('hinge'); pr = next((p['c'] for p in self.meta['props'] if p['part'] == n), None); o0 = np.mean(h, 0) if h and self.meta['parts'][n]['control'] != 'gear' else h[0] if h else pr or [0, 0, 0]
            o0 = np.array(o0, float)+(0 if self.off is None else self.off[i]); bmesh.ops.translate(bm, verts=bm.verts, vec=[-float(v) for v in o0]); bm.to_mesh(me); bm.free()
            if not len(me.polygons): continue
            o = bpy.data.objects.new(n, me); o.location = [float(v) for v in o0]; o.parent = root; sc.collection.objects.link(o)
            for k, v in self.meta['parts'].get(n, {}).items(): o[k] = json.dumps(v) if isinstance(v, (list, dict)) else v
        bpy.data.objects.remove(self.ob); bpy.ops.outliner.orphans_purge(do_recursive=True); os.makedirs(os.path.dirname(path), exist_ok=True); bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(path), compress=True)

class Set(Craft):
    """several separate props sharing one mesh file and one texture. Each keeps its own origin, on the ground or at its centre."""
    def __init__(self, id, name):
        super().__init__(id, name); self.off = {}; self.cur = 0.; self.meta = dict(id=id, name=name, parts={}, props=[], wheels=[], lights=[], items={})
    def item(self, name, gap=1., paint=1., **k):
        """paint: how much finer than usual its paint is"""
        from contextlib import contextmanager
        @contextmanager
        def go():
            s, n0 = len(self.V), len(self.names); yield
            v = np.array(self.V[s:]); lo, hi = v.min(0), v.max(0); o = vec(self.cur-lo[0], 0, 0); self.cur += hi[0]-lo[0]+gap; self.V[s:] = [tuple(p+o) for p in v]
            for i in range(n0, len(self.names)): self.off[i] = o
            a, b = o[0]+lo[0]-gap*.3, o[0]+hi[0]+gap*.3; ground = lo[1] > -.05 and hi[1] > 1; self.focus.append((lambda x, y, z: a < x < b, lambda x, y, z: .12 if ground and y < .02 else paint))      # nobody sees the underside of a building
            self.meta['items'][name] = dict(parts=self.names[n0:], min=[round(float(q), 3) for q in lo], max=[round(float(q), 3) for q in hi], layout=round(float(o[0]), 3), **k)
        return go()
    # pieces that stand upright
    def block(self, part, c, s, top=1.):
        """box standing on c; top scales the upper end"""
        (x, y, z), (a, h, d) = c, s; self.loft([np.array([[x-a/2*k, yy, z-d/2*k], [x+a/2*k, yy, z-d/2*k], [x+a/2*k, yy, z+d/2*k], [x-a/2*k, yy, z+d/2*k]]) for yy, k in ((y, 1), (y+h, top))], part)
    def prism(self, part, prof, z0, z1, m=1, axis='z'):
        """outline in x,y pushed along z (or outline in z,y pushed along x)"""
        p = np.array(prof, float); self.loft([np.column_stack([p, np.full(len(p), z)]) if axis == 'z' else np.column_stack([np.full(len(p), z), p[:, 1], p[:, 0]]) for z in np.linspace(z0, z1, m+1)], part)
    def lattice(self, part, c, h, w0, w1, n=6, r=.06):
        """four-legged lattice tower"""
        c = vec(*c); P = lambda i, k: c+vec((w0+(w1-w0)*i/n)/2*(1, 1, -1, -1)[k % 4], h*i/n, (w0+(w1-w0)*i/n)/2*(1, -1, -1, 1)[k % 4])
        for k in range(4):
            self.bar(part, P(0, k), P(n, k), r, r, 4)
            for i in range(n): self.bar(part, P(i, k), P(i+1, k+1), r*.6, n=3); self.bar(part, P(i+1, k), P(i+1, k+1), r*.6, n=3)
    def rod(self, part, a, b, r, n=3): a, b = vec(*a), vec(*b); self.bar(part, a, b, r, n=n)
