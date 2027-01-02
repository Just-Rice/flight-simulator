"""python make.py [ids...] [--fast]
Builds the expansion's models with Blender. Game files go to assets/aircraft, assets/cockpits and assets/props; editable
.blend files go to art/blend. Ids: a plane (bush), cockpit/<id> or props/<id>. With no ids it builds everything except
the plants, which have their own script (vegetation.py). --fast makes rough textures for a quick look.
--mesh rewrites only the mesh and data, keeping the paint; use it when the shapes and their order haven't changed."""
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(HERE+'/../..'); sys.path.insert(0, HERE)
import planes_light, planes_combat, planes_large, trainer, cockpits, scenery, ships
scenery.SETS.update(ships.SETS)
PLANES = {**trainer.PLANES, **planes_light.PLANES, **planes_combat.PLANES, **planes_large.PLANES}
ALL = list(PLANES)+['cockpit/'+k for k in cockpits.CRAFT]+['props/'+k for k in scenery.SETS]
def make(i, fast=False, mesh=False):
    kind, _, n = i.rpartition('/'); spp = 12 if fast else 48
    if kind == 'props':
        build, paint, res, ao = scenery.SETS[n]; out = ROOT+'/assets/props'; c = build(); b = c.finish(out, res=1024 if fast else res, spp=spp, ao=ao, angle=50, margin=.004 if res > 1024 and not fast else .006, only_mesh=mesh)
        if mesh: return
        paint(b, c.meta, f'{out}/{n}.webp', '', c.off); c.save_blend(f'{ROOT}/art/blend/props_{n}.blend', f'{out}/{n}.webp'); return
    if kind == 'cockpit': (build, paint, variants), out, ao, res, blend = cockpits.CRAFT[n], ROOT+'/assets/cockpits', .35, 2048, 'cockpit_'+n
    else: (build, paint, variants), out, ao, res, blend = PLANES[n], ROOT+'/assets/aircraft', None, 2048, n
    c = build()
    if not kind: c.meta['cockpit'] = cockpits.USE[n]
    b = c.finish(out, res=min(res, 1024) if fast else res, spp=spp, ao=ao or max(1.2, c.meta['specs'].get('span', 8)*.08), only_mesh=mesh, lods=1 if kind else 3)
    if mesh: return
    for v in variants: paint(b, c.meta, f'{out}/{n}{"_"+v if v else ""}.webp', v)
    c.save_blend(f'{ROOT}/art/blend/{blend}.blend', f'{out}/{n}.webp')
if __name__ == '__main__':
    for i in [a for a in sys.argv[1:] if not a.startswith('--')] or ALL: make(i, '--fast' in sys.argv, '--mesh' in sys.argv)
