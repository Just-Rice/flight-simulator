"""Four more plants in the format of art/trees.py: palm, acacia, cactus, shrub. python vegetation.py
Renders colour and normal pictures to art/renders/trees and packs assets/trees2.webp and trees2n.webp, laid out like trees.webp."""
import bpy, math, random, os
import numpy as np
from mathutils import Vector as V3
from PIL import Image
from scipy.ndimage import distance_transform_edt
ROOT = os.path.abspath(os.path.dirname(os.path.abspath(__file__))+'/../..'); OUT = ROOT+'/art/renders/trees'
def build(kind, seed):
    random.seed(seed); V, F, C, N = [], [], [], []; U = random.uniform
    def tri(p, col, nr): b = len(V); V.extend(p); F.append(tuple(range(b, b+len(p)))); C.append(col); N.append(nr)
    def limb(a, b, r0, r1, col, n=9, rib=0):
        a, b = V3(a), V3(b); d = (b-a).normalized(); u = d.orthogonal().normalized(); w = d.cross(u); R = lambda i, r: r*(1-(.16 if rib and i % 2 else 0))
        for i in range(n):
            t0, t1 = i/n*6.283, (i+1)/n*6.283; o0, o1 = u*math.cos(t0)+w*math.sin(t0), u*math.cos(t1)+w*math.sin(t1); k = (.72 if i % 2 else 1.12) if rib else 1; tri([a+o0*R(i, r0), a+o1*R(i+1, r0), b+o1*R(i+1, r1), b+o0*R(i, r1)], tuple(c*k for c in col), (o0+o1).normalized())
    vary = lambda c, a=.25: (lambda k: (c[0]*k*U(.85, 1.2), c[1]*k, c[2]*k*U(.8, 1.15)))(1+U(-a, a))
    rnd = lambda: V3((random.gauss(0, 1), random.gauss(0, 1), random.gauss(0, 1))).normalized()
    if kind == 'palm':
        P = [V3((-.07+.10*(t/10)**1.7, 0, .70*t/10)) for t in range(11)]
        for i in range(10): k = U(.92, 1.08); limb(P[i], P[i+1], .024-.0011*i, .0215-.0011*i, (.20*k, .16*k, .115*k)); limb(P[i+1]-V3((0, 0, .008)), P[i+1], .025-.0011*i, .024-.0011*i, (.13, .10, .07))
        top = P[-1]
        for i in range(30):
            a = i*2.4+U(-.2, .2); el = U(-.25, 1.15); d = V3((math.cos(a), math.sin(a), 0)); L = U(.24, .30); col = vary((.085, .175, .045) if el > 0 else (.15, .15, .05), .2); q = top.copy(); dr = V3((d.x*math.cos(el), d.y*math.cos(el), math.sin(el)))
            for k in range(22):
                u = k/21; n = q+dr*(L/22); dr = (dr+V3((0, 0, -.095-.05*u))).normalized(); side = dr.cross(V3((0, 0, 1))).normalized(); upv = side.cross(dr); tri([q-side*.002, q+side*.002, n+side*.0015, n-side*.0015], (.19, .2, .08), upv); l = .085*math.sin(math.pi*min(1, .12+u*.9))**.7+.008
                for s in (-1, 1): tip = q+side*s*l*.85+dr*l*.55-V3((0, 0, l*(.35+U(0, .25)))); tri([q-dr*.004, q+dr*.005, tip], tuple(c*(1+.5*u) for c in vary(col, .14)), (upv*.8+side*s*.35+V3((0, 0, .2))).normalized())
                q = n
        for i in range(6): p = top+V3((U(-.02, .02), -.018, U(-.045, -.015))); [tri([p+a*.014, p+b*.014, p+c*.014], vary((.17, .11, .05)), (a+b+c).normalized()) for a, b, c in ((V3((1, 0, 0)), V3((0, 0, 1)), V3((0, -1, 0))), (V3((-1, 0, 0)), V3((0, 0, 1)), V3((0, -1, 0))), (V3((1, 0, 0)), V3((0, 0, -1)), V3((0, -1, 0))), (V3((-1, 0, 0)), V3((0, 0, -1)), V3((0, -1, 0))))]
    elif kind == 'acacia':
        bark = (.15, .105, .07); limb((0, 0, 0), (.015, 0, .34), .026, .019, bark); cl = []
        for i in range(9):
            a = i/9*6.283+U(-.2, .2); r = U(.08, .215); m = V3((.015+math.cos(a)*r*.45, math.sin(a)*r*.45, U(.48, .56))); e = V3((math.cos(a)*r, math.sin(a)*r, U(.765, .785)+.055*(1-(r/.26)**2))); limb((.015, 0, .33), m, .013, .008, bark, 6); limb(m, e, .008, .003, bark, 5)
        for i in range(95): a = U(0, 6.283); r = .262*math.sqrt(U(0, 1)); cl.append(V3((math.cos(a)*r, math.sin(a)*r, .755+.085*(1-(r/.265)**2)+U(-.03, .03))))
        for c in cl:
            col = vary((.125, .16, .045), .28)
            for k in range(130): o = rnd(); o = V3((o.x*.05, o.y*.05, o.z*.026))*U(.5, 1.15); p = c+o; a = rnd(); b = a.orthogonal().normalized(); tri([p+a*.0105, p+b*.006, p-a*.0105, p-b*.006], vary(col, .2), (V3((o.x*8+c.x, o.y*8+c.y, .45+o.z*10))).normalized())
    elif kind == 'cactus':
        g = (.085, .155, .065)
        def tube(P, r, col):
            for i in range(len(P)-1): a, b = V3(P[i]), V3(P[i+1]); e = (b-a).normalized()*r*.45; limb(a-e*(i > 0), b+e*(i < len(P)-2), r, r, col, 18, 1)
            d = (V3(P[-1])-V3(P[-2])).normalized(); q = V3(P[-1]); [limb(q+d*r*math.sin(a), q+d*r*math.sin(a+.4), r*math.cos(a), max(.001, r*math.cos(a+.4)), col, 18, 1) for a in (0, .4, .8, 1.17)]
        tube([(0, 0, 0), (0, 0, .93)], .058, g); arms = []
        for s, z0, x, z1, r, y in ((-1, .34, .18, .72, .038, -.02), (1, .46, .165, .84, .036, .02), (1, .30, .25, .56, .030, -.05)): tube([(s*.03, y*.3, z0), (s*x*.65, y, z0-.01), (s*x*.93, y, z0+.03), (s*x, y, z0+.09), (s*x, y, z1)], r, vary(g, .1)); arms.append((s*x, y, z0+.08, z1+r*.5, r, int(260*(z1-z0))))
        for cx, cy, z0, z1, r, n in [(0, 0, .03, .95, .058, 700)]+arms:
            for i in range(n): z = U(z0, z1); a = U(0, 6.283); p = V3((cx+math.cos(a)*r*.95, cy+math.sin(a)*r*.95, z)); tri([p+V3((0, 0, .004)), p+V3((.0025, 0, -.003)), p+V3((math.cos(a)*.013, math.sin(a)*.013, U(-.004, .006)))], (.36, .34, .22), V3((math.cos(a), math.sin(a), .1)))
    else:
        for i in range(26): a = U(0, 6.283); r = U(.05, .25); limb((0, 0, 0), (math.cos(a)*r, math.sin(a)*r, U(.12, .34)), .007, .002, (.12, .09, .06), 5)
        for i in range(62):
            a = U(0, 6.283); r = .255*math.sqrt(U(0, 1)); c = V3((math.cos(a)*r, math.sin(a)*r, U(.06, .39)*(1-(r/.285)**2*.62))); col = vary((.115, .155, .060), .32)
            for k in range(150): o = rnd(); p = c+o*.055*U(.5, 1.1); p.z = max(p.z, .002); a_ = rnd(); b = a_.orthogonal().normalized(); tri([p+a_*.0125, p+b*.007, p-a_*.0125, p-b*.007], vary(col, .2), (V3((c.x, c.y, c.z-.02)).normalized()*.6+o*.5+V3((0, 0, .25))).normalized())
    return V, F, C, N
def mat(mode):
    m = bpy.data.materials.new(mode); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); nw = nt.nodes.new; o = nw('ShaderNodeOutputMaterial'); e = nw('ShaderNodeEmission'); nt.links.new(e.outputs[0], o.inputs[0]); at = nw('ShaderNodeAttribute'); at.attribute_name = 'col' if mode == 'c' else 'nr'
    if mode == 'n': nt.links.new(at.outputs['Vector'], e.inputs[0]); return m
    ao = nw('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = .13; ao.samples = 8; mr = nw('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = .30; mr.inputs['To Max'].default_value = 1.18; nt.links.new(ao.outputs['AO'], mr.inputs['Value']); mul = nw('ShaderNodeVectorMath'); mul.operation = 'SCALE'; nt.links.new(at.outputs['Vector'], mul.inputs[0]); nt.links.new(mr.outputs[0], mul.inputs['Scale']); g = nw('ShaderNodeGamma'); g.inputs['Gamma'].default_value = 1/2.2; nt.links.new(mul.outputs[0], g.inputs['Color']); nt.links.new(g.outputs[0], e.inputs[0]); return m
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; r = sc.render; r.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 24; sc.cycles.use_denoising = False; r.film_transparent = True; r.resolution_x, r.resolution_y = 256, 384; sc.view_settings.view_transform = 'Raw'; r.filter_size = 1.2; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'
cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = 1.02; co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); co.location = (0, -5, .5); co.rotation_euler = (math.pi/2, 0, 0); sc.camera = co; M = {k: mat(k) for k in 'cn'}; KINDS = ['palm', 'acacia', 'cactus', 'shrub']; obs = []
for i, kind in enumerate(KINDS):
    V, F, C, N = build(kind, 30+i); me = bpy.data.meshes.new(kind); me.from_pydata([tuple(v) for v in V], [], F); me.attributes.new('col', 'FLOAT_VECTOR', 'FACE').data.foreach_set('vector', [x for c in C for x in c]); me.attributes.new('nr', 'FLOAT_VECTOR', 'FACE').data.foreach_set('vector', [x for n in N for x in (n.x*.5+.5, n.z*.5+.5, -n.y*.5+.5)])
    ob = bpy.data.objects.new(kind, me); sc.collection.objects.link(ob)
    for k in 'cn': me.materials.clear(); me.materials.append(M[k]); r.filepath = f'{OUT}/{kind}_{k}.png'; bpy.ops.render.render(write_still=True)
    me.materials.clear(); me.materials.append(M['c']); ob.hide_render = True; obs.append(ob)
def fill(a):   # spread the edge colours into the empty area, so no dark fringe shows at a distance
    k = distance_transform_edt(a[..., 3] < 200, return_indices=True)[1]; b = a.copy(); b[..., :3] = a[k[0], k[1], :3]; return b
c = np.concatenate([fill(np.array(Image.open(f'{OUT}/{k}_c.png'))) for k in KINDS], 1); n = np.concatenate([fill(np.array(Image.open(f'{OUT}/{k}_n.png'))) for k in KINDS], 1)
Image.fromarray(c, 'RGBA').save(ROOT+'/assets/trees2.webp', quality=82, alpha_quality=90, method=6, exact=True); Image.fromarray(n[..., :3]).save(ROOT+'/assets/trees2n.webp', quality=90, method=6)
for i, o in enumerate(obs): o.hide_render = False; o.location.x = i*.8
bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=ROOT+'/art/blend/plants.blend', compress=True); print('plants', [os.path.getsize(f'{ROOT}/assets/{f}')//1024 for f in ('trees2.webp', 'trees2n.webp')], 'KB')
