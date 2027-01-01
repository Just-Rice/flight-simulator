"""python preview.py out.png id[:variant] ... [--two|--up|--lod1|--lod2]
Renders the exported game files (not the Blender scene), so it checks what the game will load.
Also takes cockpit/<id>, seen from the pilot's eye, and props/<set> or props/<set>/<item>."""
import bpy, sys, os, json, gzip, math
import numpy as np
from mathutils import Vector
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); ASSETS = os.path.abspath(HERE+'/../../assets')
def where(id): k, _, n = id.partition('/'); return f'{ASSETS}/aircraft/{id}' if not n else f'{ASSETS}/{dict(cockpit="cockpits", props="props")[k]}/{n.split("/")[0]}'
def load(id, lod=0):
    M = json.load(open(where(id)+'.json')); raw = gzip.decompress(open(where(id)+'.bin.gz', 'rb').read()); L = M['lods'][lod]; v = np.frombuffer(raw, np.int16, L['nv']*8, L['offset']).reshape(-1, 8); n = np.frombuffer(raw, np.int8, L['nv']*16, L['offset']).reshape(-1, 16)[:, 8:11]; uv = np.frombuffer(raw, np.uint16, L['nv']*8, L['offset']).reshape(-1, 8)[:, 6:8]/65535; i = np.frombuffer(raw, np.uint16, L['nt']*3, L['offset']+L['nv']*16)
    return M, L, v[:, :3]*M['scale'], n/127., uv, i
def scene(id, variant='', lod=0, gear=0., hide=()):
    M, L, P, N, UV, I = load(id, lod); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; P = P.copy(); keep = []
    from kit import rotate
    one = id.split('/')[2] if id.count('/') == 2 else None; at = {q: v['layout'] for k, v in M.get('items', {}).items() for q in v['parts']}
    if one: M['min'], M['max'] = M['items'][one]['min'], M['items'][one]['max']; M['size'] = [b-a for a, b in zip(M['min'], M['max'])]
    for name, (s, n) in L['ranges'].items():
        if one and name not in M['items'][one]['parts']: continue
        if name in hide or (name in M.get('optional', []) and variant not in ('gunship', 'enemy')): continue
        if at and not one: P[np.unique(I[s:s+n]), 0] += at[name]
        keep.append(I[s:s+n]); d = M['parts'].get(name, {})
        if gear and d.get('control') == 'gear' and 'hinge' in d: k = np.unique(I[s:s+n]); h = np.array(d['hinge']); P[k] = rotate(P[k], h[0], h[1]-h[0], d['gain']*gear)
        if gear and d.get('control') == 'gear' and 'slide' in d: k = np.unique(I[s:s+n]); P[k] += np.array(d['slide'])*gear
    F = np.concatenate(keep).reshape(-1, 3); me = bpy.data.meshes.new('m'); me.from_pydata(np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1).tolist(), [], F.tolist()); me.update(calc_edges=True); me.shade_smooth()
    me.uv_layers.new().data.foreach_set('uv', UV[F.reshape(-1)].reshape(-1)); nn = np.stack([N[:, 0], -N[:, 2], N[:, 1]], 1); nn /= np.maximum(np.linalg.norm(nn, axis=1), 1e-6)[:, None]; me.attributes.new('custom_normal', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', nn.astype(np.float32).reshape(-1)); ob = bpy.data.objects.new('m', me); sc.collection.objects.link(ob)
    m = bpy.data.materials.new('p'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f'{where(id)}{"_"+variant if variant else ""}.webp'); t.image.alpha_mode = 'CHANNEL_PACKED'; nt.links.new(t.outputs[0], b.inputs['Base Color'])
    def band(c, w):
        s = nt.nodes.new('ShaderNodeMath'); s.operation = 'COMPARE'; s.inputs[1].default_value = c/255; s.inputs[2].default_value = w/255; nt.links.new(t.outputs[1], s.inputs[0]); return s.outputs[0]
    g, k, mt = band(130, 20), band(190, 14), band(215, 11); r = nt.nodes.new('ShaderNodeMath'); r.operation = 'MULTIPLY_ADD'; nt.links.new(g, r.inputs[0]); r.inputs[1].default_value = -.27; r.inputs[2].default_value = .32; r2 = nt.nodes.new('ShaderNodeMath'); r2.operation = 'MULTIPLY_ADD'; nt.links.new(mt, r2.inputs[0]); r2.inputs[1].default_value = .4; nt.links.new(r.outputs[0], r2.inputs[2]); nt.links.new(r2.outputs[0], b.inputs['Roughness']); nt.links.new(k, b.inputs['Metallic']); me.materials.append(m)
    if at and not one: q = P[np.concatenate(keep)]; M['min'], M['max'] = q.min(0).tolist(), q.max(0).tolist(); M['size'] = [b-a for a, b in zip(M['min'], M['max'])]
    return sc, M
def shoot(sc, M, views, W=760, H=430, floor=True, spp=20):
    R = max(M['size'])*.5; w = bpy.data.worlds.new('w'); w.use_nodes = True; sc.world = w; n = w.node_tree; g = n.nodes.new('ShaderNodeTexGradient'); mp = n.nodes.new('ShaderNodeMapping'); tc = n.nodes.new('ShaderNodeTexCoord'); mp.inputs['Rotation'].default_value = (0, math.pi/2, 0); n.links.new(tc.outputs['Generated'], mp.inputs[0]); n.links.new(mp.outputs[0], g.inputs[0]); cr = n.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (.62, .74, .90, 1); cr.color_ramp.elements[1].color = (.16, .32, .66, 1); n.links.new(g.outputs[0], cr.inputs[0]); n.links.new(cr.outputs[0], n.nodes['Background'].inputs[0]); n.nodes['Background'].inputs[1].default_value = .75
    l = bpy.data.lights.new('s', 'SUN'); l.energy = 3.6; l.angle = .01; lo = bpy.data.objects.new('s', l); lo.rotation_euler = (.75, .25, .6); sc.collection.objects.link(lo)
    if floor:
        gy = min([w['p'][1]-w['r'] for w in M['wheels']] or [M['min'][1] if not M.get('items') else 0.]); gy = min(gy, M['min'][1]) if M.get('floats') else gy; bpy.ops.mesh.primitive_plane_add(size=R*60, location=(0, 0, gy)); gm = bpy.data.materials.new('g'); gm.use_nodes = True; gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.13, .135, .14, 1); gm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .8; bpy.context.object.data.materials.append(gm)
    c = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', c); sc.collection.objects.link(co); sc.camera = co; c.lens = 62; c.clip_end = 5000; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = spp; sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = W, H; sc.view_settings.view_transform = 'Standard'; out = []
    mid = Vector(((M['min'][0]+M['max'][0])/2, -(M['min'][2]+M['max'][2])/2, (M['min'][1]+M['max'][1])/2))
    if M.get('panel'):
        c.angle = math.radians(88); c.clip_start = .02; co.location = (0, 0, 0); co.rotation_euler = (math.radians(90-15), 0, 0); k = sc.render.filepath = f'/tmp/pv_{os.getpid()}.png'; l.energy = 2; n.nodes['Background'].inputs[1].default_value = 1.4
        q = [(x, -z-.004, y) for x, y, z in M['panel']]; me = bpy.data.meshes.new('s'); me.from_pydata([(a, b-.004, d) for a, b, d in q], [], [(0, 1, 2, 3)]); o = bpy.data.objects.new('s', me); sc.collection.objects.link(o); m = bpy.data.materials.new('s'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (.05, .25, .35, 1); m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 1; me.materials.append(m)
        bpy.ops.render.render(write_still=True); out.append(Image.open(k).convert('RGB').copy()); os.remove(k); return out
    for d in views:
        co.location = mid+Vector(d).normalized()*R*d3(d); co.rotation_euler = (mid-co.location).to_track_quat('-Z', 'Y').to_euler(); f = f'/tmp/pv_{os.getpid()}.png'; sc.render.filepath = f; bpy.ops.render.render(write_still=True); out.append(Image.open(f).convert('RGB').copy()); os.remove(f)
    return out
d3 = lambda d: 4.3 if abs(d[2]) < 3 else 4.9
VIEWS = [(1.5, 2.2, .55), (-1.7, -2.0, 1.0), (.02, .01, 6), (3, .05, .05)]
if __name__ == '__main__':
    sys.path.insert(0, HERE); rows = []; opt = [a for a in sys.argv[2:] if a.startswith('--')]; views = VIEWS
    if '--two' in opt: views = VIEWS[:2]
    for a in [a for a in sys.argv[2:] if not a.startswith('--')]:
        id, _, v = a.partition(':'); up = '--up' in opt; sc, M = scene(id, v, 1 if '--lod1' in opt else 2 if '--lod2' in opt else 0, 1. if up else 0.); rows.append(shoot(sc, M, [(1.5, 2.2, -.7), (-1.7, -2, .8)] if up else views, floor=not up and 'panel' not in M))
    W, H = rows[0][0].size; S = Image.new('RGB', (W*len(rows[0]), H*len(rows)))
    for j, r in enumerate(rows):
        for i, im in enumerate(r): S.paste(im, (i*W, j*H))
    S.save(sys.argv[1]); print(S.size)
