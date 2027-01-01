"""Aircraft kit: builds a plane from code, bakes it in Blender and exports it for the game.

Game axes: x right, y up, z back, metres, origin near the centre of gravity.
Every moving or breakable piece is a named part. Anything the game needs to know about a part
(hinge line, which control drives it, how far) goes into the JSON next to the mesh.
"""
import bpy, bmesh, json, math, os
import pack
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import map_coordinates

def vec(*a): return np.array(a, float)
def unit(a): a = np.asarray(a, float); return a/np.linalg.norm(a)
def rotate(p, p0, axis, ang):
    """rotate points p about the line through p0 along axis"""
    k = unit(axis); q = np.asarray(p, float)-p0; c, s = math.cos(ang), math.sin(ang)
    return p0+q*c+np.cross(k, q)*s+np.outer(q@k, k).reshape(q.shape)*(1-c)

def foil(c0, c1, t, m, n=13):
    """closed outline of an aerofoil between chord fractions c0 and c1; t thickness, m camber"""
    u = (1-np.cos(np.linspace(0, np.pi, n)))/2; x = c0+(c1-c0)*u
    yt = 5*t*(.2969*np.sqrt(x)-.126*x-.3516*x**2+.2843*x**3-.1036*x**4); yc = m*4*x*(1-x)
    return np.concatenate([np.stack([x, yc+yt], 1), np.stack([x, yc-yt], 1)[::-1][1 if c1 == 1 else 0:]])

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
    def body(self, part, st, n=32, step=.25, cx=0., cy=0., partfn=None, base=None):
        """st rows: z, half width, bottom, top, exponent"""
        zs, f = self.stations(st, step); rows = []
        for z in zs:
            w, lo, hi, e = (float(q(z)) for q in f[:4])
            rows.append(np.column_stack([superring(n, w, lo, hi, e, cx, cy, None if base is None else float(np.interp(z, *base)) if isinstance(base, tuple) else base), np.full(n, z)]))
        self.loft(rows, part, partfn=(lambda i, k: partfn(zs[i], k)) if partfn else None); return f
    def fuselage(self, st, cut, n=56, step=.14, jag=.10):
        """splits into nose, cabin and tail along ragged lines so a crash tears it believably"""
        r = np.random.default_rng(2); j = [r.uniform(-jag, jag, n//2).repeat(2) for _ in cut]
        name = lambda z, k: 'nose' if z < cut[0]+j[0][k] else 'cabin' if z < cut[1]+j[1][k] else 'tail'
        self.fus = self.body(None, st, n, step, partfn=name); return self.fus
    def canopy(self, st, part='canopy', n=32, step=.09, sink=.10, **k):
        """st rows: z, half width, base, top, exponent"""
        st = np.array(st, float); self.body(part, np.column_stack([st[:, 0], st[:, 1], st[:, 2]-sink, st[:, 3], st[:, 4]]), n, step, base=(st[:, 0], st[:, 2]), **k)
    def lathe(self, part, c, prof, n=28, ex=1., ey=1., cap0=True, cap1=True):
        q = np.arange(n)/n*2*np.pi
        self.loft([np.stack([c[0]+np.cos(q)*r*ex, c[1]+np.sin(q)*r*ey, np.full(n, c[2]+z)], 1) for z, r in prof], part, cap0=cap0, cap1=cap1)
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
    def surface(self, part, st, sd=1, axis='x', off=0., surfs=(), tip=.25, sub=.45, n=13):
        """st rows: span, leading edge z, chord, height, thickness, camber. axis 'x' wing, 'y' fin.
        surfs: dicts name, a, b, f (chord fraction of the hinge), control, gain"""
        st = np.array(st, float); g = lambda s, i: float(np.interp(s, st[:, 0], st[:, i])); s0, s1 = st[0, 0], st[-1, 0]; ts = s1-tip if tip else s1
        def ring(s, c0, c1):
            k = math.sqrt(max(0., 1-((s-ts)/(tip*1.005))**2)) if tip and s > ts else 1.
            le, ch, h, t, m = (g(s, i) for i in range(1, 6)); p = foil(c0, c1, max(t*k, .006), m*k, n); u = p[:, 0]
            if k < 1: u = .5+(u-.5)*(.72+.28*k)
            z, q = le+u*ch, p[:, 1]*ch; o = np.full(len(p), s)
            return np.stack([sd*o, h+q, z], 1) if axis == 'x' else np.stack([off+q, o, z], 1)
        def run(name, a, b, c0, c1, end=False):
            k = sorted({a, b, *(x for x in st[:, 0] if a < x < b)}); ss = [a]
            for p, q in zip(k[:-1], k[1:]): ss += list(np.linspace(p, q, max(2, int(math.ceil((q-p)/sub))+1))[1:])
            if end and tip: ss += list(ts+tip*np.sin(np.linspace(.2, 1.53, 6)))
            self.loft([ring(s, c0, c1) for s in ss], name)
        cur = s0
        for f in sorted(surfs, key=lambda f: f['a']):
            if f['a'] > cur+.02: run(part, cur, f['a']-.012, 0, 1)
            run(part, f['a']-.012 if f['a'] > s0 else s0, f['b']+.012, 0, f['f']); run(f['name'], f['a'], f['b'], f['f']+.008, 1)
            P = []
            for s in (f['a'], f['b']):
                z = g(s, 1)+f['f']*g(s, 2); h = g(s, 3)+g(s, 5)*4*f['f']*(1-f['f'])*g(s, 2); P.append([sd*s, h, z] if axis == 'x' else [off, s, z])
            if axis == 'x' and sd < 0: P = P[::-1]
            self.moves(f['name'], hinge=[[round(v, 4) for v in p] for p in P], control=f['control'], gain=f['gain']); cur = f['b']+.012
        if ts > cur+.01 or tip: run(part, cur, ts, 0, 1, True)
        self.last = g
    def wings(self, part, st, ail=None, flap=None, both=True, suffix='', **k):
        for sd, s in ((-1, 'L'), (1, 'R')):
            fs = []
            if ail: fs.append(dict(name='ail'+suffix+s, a=ail[0], b=ail[1], f=ail[2], control='roll', gain=-sd*ail[3] if len(ail) > 3 else -sd*.34))
            if flap: fs.append(dict(name='flap'+suffix+s, a=flap[0], b=flap[1], f=flap[2], control='flap', gain=1))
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
        self.lathe(part, c, prof, 20); tip = .93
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
            for t in (.04, .14, .17, .4, .7, .97, 1):
                ch = chord*(.35 if t < .15 else 1); p = foil(0, 1, .13 if t > .15 else .4, .01, 7); rows.append(c+m(u*t*R+np.outer((p[:, 0]-.3)*ch, w)+np.outer(p[:, 1]*ch-.035*R*t*t, vec(0, 1, 0))))
            self.loft(rows, part)
        self.meta.setdefault('rotors', []).append(dict(part=part, c=[float(v) for v in c], r=R, blades=blades, axis=axis)); self.pid(part)
    def fan(self, part, c, R, n=32):
        """turbofan or intake face, painted with blades"""
        self.lathe(part, c, [(-.45*R, .012), (-.38*R, .10*R), (-.15*R, .24*R), (0, .30*R), (.02*R, R)], n); self.meta['props'].append(dict(part=part, c=list(map(float, c)), r=R, blades=0, turn=1))
    def wheel(self, part, c, R, w, n=22):
        q = np.arange(n)/n*2*np.pi
        self.loft([np.stack([np.full(n, c[0]+x*w), c[1]+np.cos(q)*r*R, c[2]+np.sin(q)*r*R], 1) for x, r in ((-.5, .42), (-.5, .62), (-.45, .87), (-.28, .975), (0, 1), (.28, .975), (.45, .87), (.5, .62), (.5, .42))], part)
    def ground(self, part, c, R, brake=False, steer=False):
        self.meta['wheels'].append(dict(part=part, p=[round(float(v), 3) for v in c], r=R, brake=brake, steer=steer))
    def leg(self, part, top, axle, R, w, wheels=1, r=.05, retract=None, door=None, brake=True, steer=False, tandem=0., gap=None):
        """straight oleo leg. retract=(axis, angle) folds it away about its top; door is an outline in the folded position"""
        top, axle = vec(*top), vec(*axle); mid = top+(axle-top)*.52; self.bar(part, top, mid, r*1.25, r*1.2, 10); self.bar(part, mid, axle, r*.78, r*.72, 8)
        g = gap if gap is not None else w*1.35; xs = [0.] if wheels == 1 else [-g/2, g/2]; zs = [0.] if not tandem else [-tandem/2, tandem/2]
        if tandem: self.bar(part, axle-vec(0, 0, tandem/2), axle+vec(0, 0, tandem/2), r*.8)
        for dz in zs:
            if wheels > 1: self.bar(part, axle+vec(-g/2, 0, dz), axle+vec(g/2, 0, dz), r*.6)
            else:   # half fork
                s = 1 if top[0] >= 0 else -1; self.bar(part, axle+vec(-s*w*.75, 0, dz), axle+vec(s*w*.3, 0, dz), r*.55)
            for dx in xs: self.wheel(part, axle+vec(dx, 0, dz), R, w)
        self.bar(part, mid+vec(0, .02, r*1.1), mid+(axle-mid)*.45+vec(0, 0, r*2.6), r*.35, n=6); self.bar(part, mid+(axle-mid)*.45+vec(0, 0, r*2.6), mid+(axle-mid)*.9+vec(0, 0, r), r*.35, n=6)
        self.ground(part, axle, R, brake, steer)
        if retract:
            ax, an = retract; self.moves(part, hinge=[[round(float(v), 4) for v in top], [round(float(v), 4) for v in top+unit(ax)]], control='gear', gain=round(an, 4))
            if door: self.plate(part, door, .025, (top, ax, -an))

    # ---------------------------------------------------------------- Blender: unwrap, bake, export
    def finish(self, out, blend=None, res=2048, spp=48, ao=1.2, only_mesh=False, angle=62, margin=.0022):
        bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; ob = self._mesh(sc, angle, margin); me = ob.data
        sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; bake = None
        if not only_mesh: bake = self._bake(sc, me, res, spp, ao)
        co = self._local(); ext = float(np.abs(co).max()); scale = ext/32000; lods = []; blob = b''
        for ratio in (1, .30, .08):
            m = me if ratio == 1 else self._lod(sc, ob, ratio); data, info = self._pack(m, scale); info['offset'] = len(blob); blob += data; lods.append(info)
        M = self.meta; M.update(format=2, scale=scale, lods=lods, size=[round(float(v), 2) for v in co.max(0)-co.min(0)], min=[round(float(v), 3) for v in co.min(0)], max=[round(float(v), 3) for v in co.max(0)])
        if M.get('specs'): self._views(co)
        os.makedirs(out, exist_ok=True)
        pack.write(f'{out}/{self.id}.bin.gz', blob, M)
        json.dump(M, open(f'{out}/{self.id}.json', 'w'), separators=(',', ':'))
        print(self.id, 'size', M['size'], 'tris', [l['nt'] for l in lods], 'verts', lods[0]['nv'], 'KB', os.path.getsize(f'{out}/{self.id}.bin.gz')//1024, flush=True)
        self.ob, self.me = ob, me; return bake
    def _mesh(self, sc, angle, margin):
        me = bpy.data.meshes.new(self.id); me.from_pydata(self.V, [], self.F); me.attributes.new('part', 'INT', 'FACE').data.foreach_set('value', self.FP)
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(self.id, me); sc.collection.objects.link(ob); bpy.context.view_layer.objects.active = ob; ob.select_set(True)
        me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(38))
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=margin, area_weight=.2); bpy.ops.object.mode_set(mode='OBJECT')
        return ob
    def _views(self, co):
        """camera mounts, so the game can offer the same views on every plane"""
        R = lambda v: [round(float(q), 2) for q in v]; vs = lambda *p: np.unique([v for f, i in zip(self.F, self.FP) if self.names[i].startswith(p) for v in f]); big = float((co.max(0)-co.min(0))[[0, 2]].max())
        V = dict(chase=dict(back=round(1.31*big, 1), up=round(.20*big, 1)), cockpit=self.meta['eye']); w = vs('wingL', 'ailL'); b = co[vs('nose', 'cabin')]; t = co[vs('fin')]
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
        # optional parts step aside while shadows are baked, so the plain version carries no trace of them
        opt = {self.names.index(n) for n in self.meta.get('optional', [])}; far = {v for f, p in zip(self.F, self.FP) if p in opt for v in f}
        for v in far: me.vertices[v].co.y += 200
        a = one('AO', None, spp, res//2)[..., 0]   # soft, so half size is enough and four times quicker
        q = (np.arange(res)+.5)/2-.5; a = map_coordinates(a, np.meshgrid(q, q, indexing='ij'), order=1, mode='nearest')
        for v in far: me.vertices[v].co.y -= 200
        return dict(pos=pos, nor=nor, part=prt, ao=a, names=self.names)
    def _lod(self, sc, ob, ratio):
        """simplify part by part, so the moving pieces keep their own outline"""
        src = ob.data; fp = np.empty(len(src.polygons), int); src.attributes['part'].data.foreach_get('value', fp); bm = bmesh.new()
        join = None; obs = []
        thin = ('wing', 'stab', 'fin', 'ail', 'flap', 'elev', 'rud', 'prop', 'rotor', 'tailrotor', 'spoil', 'strut', 'abrk', 'bay', 'nose', 'canopy')   # these tear open, or tear their windows, if simplified as hard as the body
        for i, name in enumerate(self.names):
            if not (fp == i).any(): continue
            me = src.copy(); b = bmesh.new(); b.from_mesh(me); la = b.faces.layers.int['part']
            bmesh.ops.delete(b, geom=[f for f in b.faces if f[la] != i], context='FACES'); b.to_mesh(me); b.free()
            o = bpy.data.objects.new('l', me); sc.collection.objects.link(o)
            if len(me.polygons) > 24: d = o.modifiers.new('d', 'DECIMATE'); d.ratio = min(1, max(ratio*(1 if not name.startswith(thin) else 1.5 if ratio > .2 else 3.5), 24/max(len(me.polygons)*2, 1))); d.use_collapse_triangulate = True
            obs.append(o)
        dg = bpy.context.evaluated_depsgraph_get(); out = bmesh.new()
        for o in obs: t = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); out.from_mesh(t); bpy.data.meshes.remove(t)
        m = bpy.data.meshes.new('lod'); out.to_mesh(m); out.free(); m.shade_smooth(); m.set_sharp_from_angle(angle=math.radians(42))
        for o in obs: d = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(d)
        return m
    def _pack(self, me, scale):
        me.calc_loop_triangles(); nt = len(me.loop_triangles); tl, pl = np.empty(nt*3, int), np.empty(nt, int); me.loop_triangles.foreach_get('loops', tl); me.loop_triangles.foreach_get('polygon_index', pl)
        co = np.empty(len(me.vertices)*3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); lv = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', lv)
        cn = np.empty(len(me.loops)*3); me.corner_normals.foreach_get('vector', cn); cn = cn.reshape(-1, 3); uv = np.empty(len(me.loops)*2); me.uv_layers[0].uv.foreach_get('vector', uv); uv = uv.reshape(-1, 2)
        fp = np.empty(len(me.polygons), int); me.attributes['part'].data.foreach_get('value', fp); fp = fp[pl]
        P = co[lv[tl]]-(0 if self.off is None else np.array([self.off[i] for i in range(len(self.names))])[np.repeat(fp, 3)])
        rec = np.concatenate([np.round(P/scale), np.repeat(fp, 3)[:, None], np.round(cn[tl]*127), np.zeros((nt*3, 1)), np.round(uv[tl].clip(0, 1)*65535)], 1).astype(np.int64)
        u, inv = np.unique(rec, axis=0, return_inverse=True); inv = inv.reshape(-1, 3); order = np.argsort(fp, kind='stable'); inv = inv[order]; fps = fp[order]; assert len(u) < 65536, len(u)
        buf = np.zeros(len(u), dtype=[('p', '<i2', 4), ('n', 'i1', 4), ('t', '<u2', 2)]); buf['p'] = u[:, :4]; buf['n'] = u[:, 4:8]; buf['t'] = u[:, 8:10]
        rng = {n: [int((fps < i).sum()*3), int((fps == i).sum()*3)] for i, n in enumerate(self.names)}; idx = inv.astype('<u2').tobytes()
        return buf.tobytes()+idx+b'\0'*(-len(idx) % 4), dict(nv=len(u), nt=nt, ranges=rng)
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
    def item(self, name, gap=1., **k):
        from contextlib import contextmanager
        @contextmanager
        def go():
            s, n0 = len(self.V), len(self.names); yield
            v = np.array(self.V[s:]); lo, hi = v.min(0), v.max(0); o = vec(self.cur-lo[0], 0, 0); self.cur += hi[0]-lo[0]+gap; self.V[s:] = [tuple(p+o) for p in v]
            for i in range(n0, len(self.names)): self.off[i] = o
            self.meta['items'][name] = dict(parts=self.names[n0:], min=[round(float(q), 3) for q in lo], max=[round(float(q), 3) for q in hi], layout=round(float(o[0]), 3), **k)
        return go()
    # pieces that stand upright
    def spin(self, part, c, prof, n=20, ex=1., ez=1., turn=0.):
        """prof rows: height, radius"""
        q = np.arange(n)/n*2*np.pi+turn; self.loft([np.stack([c[0]+np.cos(q)*r*ex, np.full(n, c[1]+y), c[2]+np.sin(q)*r*ez], 1) for y, r in prof], part)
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
