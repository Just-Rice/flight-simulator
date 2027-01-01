"""Makes a mesh file compress better without visible change: positions to about 1 mm (finer on small things, coarser on
huge ones), texture positions to a quarter of a texel, and vertices in the order the triangles use them."""
import gzip
import numpy as np
V = np.dtype([('p', '<i2', 3), ('part', '<i2'), ('n', 'i1', 4), ('t', '<u2', 2)])
def tidy(raw, M):
    size = max(M['size']); step = max(1, int(round(min(max(size/12000, .0002), .004)/M['scale']))); out = b''
    for L in M['lods']:
        v = np.frombuffer(raw, V, L['nv'], L['offset']).copy(); i = np.frombuffer(raw, '<u2', L['nt']*3, L['offset']+L['nv']*16)
        v['p'] = np.clip(np.round(v['p']/step)*step, -32767, 32767); v['t'] = np.minimum(np.round(v['t']/16)*16, 65520)
        u, inv = np.unique(v, return_inverse=True); i = inv.reshape(-1)[i]                       # merge what became equal
        first = np.full(len(u), len(i)); np.minimum.at(first, i, np.arange(len(i))); order = np.argsort(first, kind='stable'); rank = np.empty(len(u), int); rank[order] = np.arange(len(u))
        used = int((first < len(i)).sum()); idx = rank[i].astype('<u2').tobytes(); L['offset'] = len(out); L['nv'] = used; out += u[order][:used].tobytes()+idx+b'\0'*(-len(idx) % 4)
    return out
def write(path, raw, M):
    with open(path, 'wb') as f: f.write(gzip.compress(tidy(raw, M), 9, mtime=0))
