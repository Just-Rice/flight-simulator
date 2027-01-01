"""The original aircraft (art/plane.blend) converted to the new format, plus a target drone repaint."""
import bmesh, bpy, json, os, shutil
import numpy as np
from PIL import Image
from kit import Craft
from paint import *
ROOT = os.path.abspath(os.path.dirname(os.path.abspath(__file__))+'/../..')
class Trainer(Craft):
    def _mesh(self, sc, *_):
        with bpy.data.libraries.load(ROOT+'/art/plane.blend') as (a, b): b.meshes = ['plane']
        me = b.meshes[0]; me.materials.clear(); ob = bpy.data.objects.new('trainer', me); sc.collection.objects.link(ob); bpy.context.view_layer.objects.active = ob; ob.select_set(True)
        co = np.empty(len(me.vertices)*3); me.vertices.foreach_get('co', co); self.V = [tuple(v) for v in co.reshape(-1, 3)]
        fp = np.empty(len(me.polygons), int); me.attributes['part'].data.foreach_get('value', fp); R = json.load(open(ROOT+'/assets/aircraft/classic.json'))['lods'][0]['ranges']; me.calc_loop_triangles(); t = np.bincount([fp[q.polygon_index] for q in me.loop_triangles], minlength=len(self.names))
        assert [R[n][1]//3 for n in self.names] == list(t), 'parts differ from the game model'
        V = np.array(self.V); w, c = (np.isin(fp, [self.names.index(n) for n in k]) for k in (('wingL', 'wingR'), ('cabin',))); a = np.array([(np.abs(V[list(q.vertices), 0]).max(), V[list(q.vertices), 2].mean()) for q in me.polygons]); fp[w & (a[:, 0] < .65)] = self.pid('wingC'); z = V[:, 2]; z0 = float(z[np.abs(z+1.2).argmin()]); fp[c & (a[:, 1] > z0)] = self.pid('cabinC')        # what the cockpit view hides
        self.F = [tuple(q.vertices) for q in me.polygons]; self.FP = fp.tolist(); v, f = len(self.V), len(self.F); self.bulkhead(z0)
        uv = me.uv_layers[0].uv; im = np.asarray(Image.open(ROOT+'/art/plane_paint.png').convert('RGB')).sum(2); at = [tuple(uv[i].vector) for q, p in zip(me.polygons, fp) if self.names[p] == 'gearN' for i in q.loop_indices]; dark = min(at, key=lambda t: im[int((1-t[1])*(im.shape[0]-1)), int(t[0]*(im.shape[1]-1))])
        bm = bmesh.new(); bm.from_mesh(me); la, lu = bm.faces.layers.int['part'], bm.loops.layers.uv[0]; [x.__setitem__(la, int(p)) for x, p in zip(bm.faces, fp)]; nv = [bm.verts.new(p) for p in self.V[v:]]
        for q, p in zip(self.F[f:], self.FP[f:]):
            x = bm.faces.new([nv[i-v] for i in q]); x[la] = p
            for l in x.loops: l[lu].uv = dark        # the new wall takes its colour from a tyre
        bm.to_mesh(me); bm.free()
        return ob
def trainer():
    c = Trainer('trainer', 'Trainer'); R = json.load(open(ROOT+'/assets/aircraft/classic.json'))['lods'][0]['ranges']
    for n in sorted(R, key=lambda n: R[n][0]): c.pid(n)
    for n, a, b, k, g in (('ailL', [-5.04, 1.126, .229], [-2.94, 1.067, .387], 'roll', .34), ('ailR', [2.94, 1.067, .387], [5.04, 1.126, .229], 'roll', -.34), ('flapL', [-2.9, 1.066, .398], [-.66, 1.004, .398], 'flap', 1), ('flapR', [.66, 1.004, .398], [2.9, 1.066, .398], 'flap', 1), ('elev', [-1.7, .235, 4.62], [1.7, .235, 4.62], 'pitch', -.38), ('rud', [0, .24, 4.37], [0, 1.82, 4.91], 'yaw', .4)): c.moves(n, hinge=[a, b], control=k, gain=g)
    c.meta['props'].append(dict(part='prop', c=[0, -.08, -3.2], r=.98, blades=2, turn=1)); c.ground('gearN', (0, -1.42, -2.43), .18, steer=True); [c.ground('gear'+s, (sd*1.33, -1.4, .55), .2, True) for sd, s in ((-1, 'L'), (1, 'R'))]
    c.meta.update(eye=[-.2, .74, .24], hide=['cabinC', 'wingC', 'tail', 'gear*', 'stab', 'elev', 'fin', 'rud'], points=[[0, 0, -3], [0, .3, 5], [-5.55, 1.1, 0], [5.55, 1.1, 0], [0, 1.9, 4.9]], lights=[dict(kind='nav', p=[-5.52, 1.17, -.4], c=[1, .05, .03]), dict(kind='nav', p=[5.52, 1.17, -.4], c=[.05, 1, .2])], specs=dict(mass=1100, maxMass=1110, S=16.2, span=11.1, power=134000, stall=48, cruise=122, vne=163, climb=730, ceiling=14000, flaps=[0, 10, 20, 30]))
    return c
def trainer_paint(b, M, out, v):
    if not v: shutil.copy(ROOT+'/assets/aircraft/classic.webp', out); return
    src = np.array(Image.open(ROOT+'/assets/aircraft/classic.webp').convert('RGBA').resize((b['pos'].shape[1],)*2, Image.LANCZOS)).astype(float)[::-1]; p = Paint(b); ao = (.42+.58*np.clip(p.ao*1.12, 0, 1)**1.1)[..., None]; A = src[..., 3]; X, Y, Z = p.ax, p.y, p.z
    O, Bk = (236, 104, 26), (30, 31, 33); w = p.is_('wing?', 'ail?', 'flap?'); p.put(O, p.part >= 0); p.put(WHITE, w*p.aa(.55-np.abs(X-3.6))); p.put(Bk, w*p.aa(.05-np.abs(np.abs(X-3.6)-.60))); p.put(Bk, p.fus*p.aa(.16-np.abs(np.abs(Z-2.9)-.26))); p.put(WHITE, p.is_('fin', 'rud')*p.aa(Y-1.35)); p.sides('DRONE', .1, 1.3, -.32, -.05, WHITE)
    for sx in (-1, 1): p.badge('diamond', (WHITE, Bk), p.x, Z, sx*4.75, -.05, .30, w*(np.abs(p.ny) > .3))
    metal = w*(np.abs(A-190) < 30)*(X > .6)+p.fus*(Z < 1.6)*(Z > -2.4)*(Y > .3)*(np.abs(A-190) < 30); A = np.where(metal > 0, 255, A); k = np.clip((A-242)/8, 0, 1)[..., None]; C = src[..., :3]*(1-k)+p.C*ao*k; im = np.concatenate([C, A[..., None]], -1).clip(0, 255).astype(np.uint8)[::-1]; Image.fromarray(im, 'RGBA').resize((1024, 1024), Image.LANCZOS).save(out, quality=84, alpha_quality=80, method=6, exact=True); print('  ', os.path.basename(out), os.path.getsize(out)//1024, 'KB')

def helicopter():
    c = Craft('helicopter', 'Helicopter'); from kit import vec
    c.fuselage([[-2.35, .05, -.55, -.38, 2], [-2.2, .34, -.72, -.05, 2], [-1.75, .60, -.86, .42, 2.1], [-1.1, .72, -.92, .80, 2.2], [-.3, .76, -.94, .94, 2.3], [.6, .74, -.90, .92, 2.3], [1.3, .56, -.66, .80, 2.2], [1.9, .30, -.22, .62, 2.1], [2.6, .19, .10, .52, 2], [4.6, .13, .26, .50, 2], [6.1, .09, .38, .52, 2], [6.3, .02, .42, .48, 2]], (-.9, 1.5), 56)
    c.body('mast', [[-.7, .12, .80, 1.0, 2], [-.3, .34, .80, 1.30, 2.3], [.7, .36, .78, 1.34, 2.4], [1.5, .22, .70, 1.10, 2.2], [1.9, .05, .66, .82, 2]], 28, .2); c.bar('mast', (0, 1.2, .1), (0, 1.86, .1), .07, .06, 10); c.bar('exhaust', (.16, 1.00, 1.15), (.30, 1.13, 1.92), .10, .10, 20)
    c.rotor('rotor', (0, 1.90, .1), 4.9, 4, .24); c.rotor('tailrotor', (-.20, .62, 6.05), .85, 4, .13, 'x', .07); c.bar('tail', (-.02, .5, 6.05), (-.2, .62, 6.05), .05)
    c.surface('fin', [[.34, 5.60, .78, 0, .10, 0], [1.55, 6.25, .48, 0, .10, 0]], 1, 'y', .02, tip=.1); c.surface('fin', [[-.34, 5.98, .40, 0, .10, 0], [.34, 5.60, .78, 0, .10, 0]], 1, 'y', .02, tip=0); c.bar('fin', (.02, -.30, 6.16), (.02, -.48, 6.42), .018, n=8)
    for sd in (-1, 1): c.surface('stab', [[0, 4.55, .48, .40, .11, 0], [1.05, 4.62, .40, .40, .10, 0]], sd, 'x', tip=.08)
    for sd, s in ((-1, 'L'), (1, 'R')):
        g = 'skid'+s; c.bar(g, (sd*1.05, -1.50, -1.55), (sd*1.05, -1.50, 1.45), .045); c.bar(g, (sd*1.05, -1.50, -1.52), (sd*1.05, -1.30, -1.92), .045)
        for z in (-.85, .75): c.bar(g, (sd*.14, -.78, z), (sd*.62, -1.03, z), .042, n=12); c.bar(g, (sd*.60, -1.02, z), (sd*1.05, -1.49, z), .042, n=12)
        for z in (-.85, .75): c.ground(g, (sd*1.05, -1.5, z), .045)
    c.meta['lights'] = [dict(kind='nav', p=[-1.06, .40, 4.8], c=[1, .05, .03]), dict(kind='nav', p=[1.06, .40, 4.8], c=[.05, 1, .2]), dict(kind='beacon', p=[0, 1.34, .9], c=[1, .08, .04])]
    c.meta.update(eye=[.30, .42, -.95], hide=['nose', 'cabin', 'tail', 'skid*', 'stab', 'fin', 'mast', 'exhaust'], points=[[0, -.4, -2.3], [0, .5, 6.3], [-4.9, 1.9, 0], [4.9, 1.9, 0], [0, 1.6, 6.5]], specs=dict(mass=1250, maxMass=2250, power=485000, rotorRPM=395, cruise=125, vne=155, climb=1700, ceiling=16000, helicopter=True)); return c
def helicopter_paint(b, M, out, v):
    p = Paint(b, (240, 241, 243)); f = p.fus; X, Y, Z = p.ax, p.y, p.z; R, N = (210, 42, 38), (24, 50, 92); al = f+p.is_('mast'); k = Y-.02-np.interp(Z, [-2.3, 0, 2, 6.3], [-.36, -.18, .18, .44]); p.put(R, f*p.aa(-k)); p.put(N, f*p.aa(.035-np.abs(k-.06))); p.put(R, p.is_('mast')*p.aa(Y-1.12)*(Y < 1.4)); p.put(R, p.is_('fin')*p.aa(Y-.95)); p.put(R, p.is_('stab')*p.aa(X-.85)); p.sides('RESCUE', 1.98, 3.08, .385, .508, R, f.astype(bool))
    p.put((48, 50, 54), p.is_('rotor', 'tailrotor'), MATTE); r = np.hypot(p.x, Z-.1); p.put((236, 190, 40), p.is_('rotor')*p.aa(r-4.5)); p.put((236, 190, 40), p.is_('tailrotor')*p.aa(np.hypot(Y-.62, Z-6.05)-.75)); p.put(STEEL, p.is_('rotor', 'tailrotor')*(np.minimum(r, np.hypot(Y-.62, Z-6.05)) < .12), METAL); p.put((60, 62, 66), p.is_('skid?'), MATTE); p.put((74, 70, 66), p.is_('mast')*(Y > 1.36)*(Z < .3), METAL); p.pipe((.16, 1.00, 1.15), (.30, 1.13, 1.92), .10, 'exhaust')
    p.frames((-.1, 1.35, 2.2, 3.4, 4.6), f); nose = f*(Z < -.35)
    p.glass(np.minimum(p.poly([(-2.42, -.30), (-1.75, -.36), (-1.10, -.10), (-.95, .68), (-1.05, 1.0), (-2.4, 1.0)]), X-.03), nose, .035, (52, 54, 58)); p.glass(p.poly([(-1.55, -.78), (-1.10, -.82), (-1.16, -.46), (-1.66, -.50)], .03), nose*(X > .15), .03, (52, 54, 58)); p.glass(p.poly([(-.84, -.10), (-.05, -.10), (-.05, .62), (-.84, .66)], .05), f*(X > .4), .035, (52, 54, 58)); p.glass(p.poly([(.10, -.02), (.95, .02), (.90, .56), (.10, .62)], .05), f*(X > .4), .035, (52, 54, 58)); p.ln(p.poly([(-.92, -.72), (0, -.72), (0, .74), (-.92, .76)], .04), f*(X > .15), .008); p.ln(p.poly([(.05, -.72), (1.08, -.66), (1.02, .68), (.05, .74)], .04), f*(X > .15), .008); p.lamps(M); p.finish(out)

PLANES = dict(trainer=(trainer, trainer_paint, ['', 'drone']), helicopter=(helicopter, helicopter_paint, ['']))
