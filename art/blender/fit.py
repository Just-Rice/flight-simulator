"""python fit.py [ids...]   checks the shape of planes before they are painted (run it with Blender's Python, like make.py):
wheels and legs that stick out of the skin when folded, pieces that touch nothing, and struts or bars whose ends hang in the air."""
import sys
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import kit
def inside(p, T):
    """winding number of triangles T (n,3,3) about points p: about 1 inside, 0 outside"""
    w = np.zeros(len(p))
    for k in range(0, len(T), 400):
        a, b, c = (T[None, k:k+400, i]-p[:, None] for i in range(3)); la, lb, lc = (np.linalg.norm(q, axis=2) for q in (a, b, c))
        w += np.arctan2(np.einsum('ijk,ijk->ij', a, np.cross(b, c)), la*lb*lc+(a*b).sum(2)*lc+(b*c).sum(2)*la+(c*a).sum(2)*lb).sum(1)
    return np.abs(w/(2*np.pi)) > .5
def near(p, T):
    """distance from points p to the nearest triangle of T"""
    d = np.full(len(p), 9e9); n = np.cross(T[:, 1]-T[:, 0], T[:, 2]-T[:, 0]); l = np.linalg.norm(n, axis=1); T, n = T[l > 1e-12], n[l > 1e-12]/l[l > 1e-12, None]
    for i, q in enumerate(p):
        h = ((q-T[:, 0])*n).sum(1); f = q-h[:, None]*n; s = [((np.cross(T[:, (k+1) % 3]-T[:, k], f-T[:, k])*n).sum(1) >= 0) for k in range(3)]; best = np.where(s[0] & s[1] & s[2], np.abs(h), 9e9).min()
        for k in range(3): a, e = T[:, k], T[:, (k+1) % 3]-T[:, k]; t = np.clip(((q-a)*e).sum(1)/np.maximum((e*e).sum(1), 1e-12), 0, 1); best = min(best, np.linalg.norm(q-a-t[:, None]*e, axis=1).min())
        d[i] = best
    return d
def pieces(c):
    V = np.array(c.V, float); e = np.array([(f[0], v) for f in c.F for v in f[1:]]); n, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(V),)*2)); out = [dict(v=np.where(lab == i)[0], f=[], n=set()) for i in range(n)]
    for f, p in zip(c.F, c.FP): q = out[lab[f[0]]]; q['f'] += [(f[0], f[k], f[k+1]) for k in range(1, len(f)-1)]; q['n'].add(c.names[p])
    for q in out: q['T'] = V[np.array(q['f'])]; q['P'] = V[q['v']]; q['lo'], q['hi'] = q['P'].min(0), q['P'].max(0); q['name'] = '/'.join(sorted(q['n']))
    return [q for q in out if len(q['f'])]
def check(c):
    say = []; Q = pieces(c); parts = c.meta['parts']; isgear = lambda q: q['name'].startswith('gear') and parts.get(q['name'], {}).get('control') == 'gear'; skip = lambda q: q['name'].startswith(('door', 'bay')) or any(q['name'] == p['part'] for p in c.meta['props'])
    body = [q for q in Q if not isgear(q) and not skip(q) and not q['name'].startswith('arm')]
    for n in sorted({q['name'] for q in Q if isgear(q)}):
        d = parts[n]; P = np.concatenate([q['P'] for q in Q if q['name'] == n]); P = kit.rotate(P, np.array(d['hinge'][0]), np.subtract(d['hinge'][1], d['hinge'][0]), d['gain']) if 'hinge' in d else P+np.array(d['slide']); o = np.ones(len(P), bool)
        for q in body: k = o & ((P > q['lo']-.01) & (P < q['hi']+.01)).all(1); o[np.where(k)[0][inside(P[k], q['T'])]] = False
        if o.any(): h = near(P[o], np.concatenate([q['T'] for q in body])); w = P[o][h.argmax()]; say.append(f'  folded {n}: {o.mean()*100:.0f}% of it is outside the skin, worst {h.max()*100:.1f} cm at {w.round(2).tolist()}; below {h[P[o][:, 1] < np.median(P[:, 1])].max(initial=0)*100:.1f} cm, above {h[P[o][:, 1] >= np.median(P[:, 1])].max(initial=0)*100:.1f} cm; wheel box {P.min(0).round(2).tolist()} {P.max(0).round(2).tolist()}')
    for i, q in enumerate(Q):
        if q['name'].startswith('door') or parts.get(q['name'], {}).get('control') in ('roll', 'pitch', 'yaw', 'flap', 'spoiler', 'brake') or sum(q['name'] == r['name'] for r in Q) == 1 and not q['name'].startswith('arm') and i == 0: continue
        R = [r for r in Q if r is not q and (r['lo'] < q['hi']+.02).all() and (r['hi'] > q['lo']-.02).all()]
        if not any(inside(q['P'], r['T']).any() or inside(r['P'][:400], q['T']).any() for r in R):
            T = np.concatenate([r['T'] for r in Q if r is not q]); h = near(q['P'][::max(1, len(q['P'])//40)], T).min(); say.append(f'  {q["name"]}: a piece around {((q["lo"]+q["hi"])/2).round(2).tolist()} goes into nothing, nearest {h*100:.1f} cm') if h > .003 else None
        if len(q['P']) in (18, 24, 30, 36) or len(q['P']) % 4 == 0 and 40 <= len(q['P']) <= 64 and q['name'].startswith(('strut', 'gear', 'tail', 'stab', 'float')):       # bars have three rings, struts four
            rings = 4 if len(q['P']) % 4 == 0 and len(q['P']) not in (24, 36) else 3; r = len(q['P'])//rings
            for end, at in ((q['P'][:r], 'start'), (q['P'][-r:], 'end')):
                m = end.mean(0)[None]; 
                if not any(inside(m, o['T'])[0] for o in Q if o is not q and (o['lo'] < m[0]+.001).all() and (o['hi'] > m[0]-.001).all()): h = near(m, np.concatenate([o['T'] for o in Q if o is not q]))[0]; say.append(f'  {q["name"]}: {at} of a bar at {m[0].round(2).tolist()} is free, nearest {h*100:.1f} cm') if h > .002 else None
    return say
if __name__ == '__main__':
    import make
    for i in sys.argv[1:] or make.PLANES: c = make.PLANES[i][0](); print(i); print('\n'.join(check(c)) or '  fine')
