"""python check.py   checks every exported model file the way the game will read it, without Blender"""
import glob, gzip, json, os, sys
import numpy as np
from PIL import Image
ROOT = os.path.abspath(os.path.dirname(os.path.abspath(__file__))+'/../..'); bad = []; notes = []; total = 0
for f in sorted(glob.glob(ROOT+'/assets/aircraft/*.json')+glob.glob(ROOT+'/assets/cockpits/*.json')+glob.glob(ROOT+'/assets/props/*.json')):
    M = json.load(open(f)); id = M['id']; raw = gzip.decompress(open(f[:-5]+'.bin.gz', 'rb').read()); end = 0; say = lambda m: bad.append(f'{id}: {m}')
    for n, L in enumerate(M['lods']):
        o = L['offset']; v = np.frombuffer(raw, '<i2', L['nv']*8, o).reshape(-1, 8); i = np.frombuffer(raw, '<u2', L['nt']*3, o+L['nv']*16); names = list(L['ranges']); end = o+L['nv']*16+(L['nt']*6+3)//4*4
        if o != (0 if n == 0 else last): say(f'lod {n} offset')
        last = end
        if i.max() >= L['nv']: say(f'lod {n} index out of range')
        if sum(c for _, c in L['ranges'].values()) != L['nt']*3: say(f'lod {n} ranges do not cover the mesh')
        for k, (s, c) in L['ranges'].items():
            if c == 0:
                if n == 0 or '/aircraft/' in f: say(f'lod {n} part {k} is empty')          # thin parts of a prop, such as railings, are left out further off
                continue
            if not (v[i[s:s+c], 3] == names.index(k)).all(): say(f'lod {n} part {k} holds other triangles')
        nl = np.linalg.norm(np.frombuffer(raw, 'i1', L['nv']*16, o).reshape(-1, 16)[:, 8:11]/127., axis=1)
        if (np.abs(nl-1) > .05).mean() > .002: say(f'lod {n} {int((np.abs(nl-1) > .05).sum())} bad normals')
    if end != len(raw): say('file length')
    P = np.frombuffer(raw, '<i2', M['lods'][0]['nv']*8, 0).reshape(-1, 8)[:, :3]*M['scale']
    if not M.get('items') and np.abs(np.ptp(P, 0)-M['size']).max() > .02: say('size does not match the mesh')
    known = set(M['lods'][0]['ranges'])
    for k in [*M['parts'], *M.get('optional', []), *(p['part'] for p in M['props']), *(w['part'] for w in M.get('wheels', [])), *(q for t in M.get('items', {}).values() for q in t['parts'])]:
        if k not in known: say(f'metadata names a missing part {k}')
    for k, q in M['parts'].items():
        if 'hinge' in q and np.linalg.norm(np.subtract(*q['hinge'])) < .01: say(f'{k} hinge has no length')
    for l, r in (('ailL', 'ailR'), ('flapL', 'flapR')):
        if l in M['parts'] and not (M['parts'][l]['hinge'][1][0] > M['parts'][l]['hinge'][0][0] and M['parts'][r]['hinge'][1][0] > M['parts'][r]['hinge'][0][0]): say(f'{l} or {r} hinge points the wrong way')
    tex = sorted(glob.glob(f[:-5]+'.webp')+glob.glob(f[:-5]+'_*.webp')); kb = [os.path.getsize(t)/1024 for t in tex]; g = os.path.getsize(f[:-5]+'.bin.gz')/1024; total += g+sum(kb)
    for t in tex:
        im = Image.open(t)
        if im.mode != 'RGBA' or im.size[0] != im.size[1]: say(f'{os.path.basename(t)} is {im.mode} {im.size}')
    if not tex: say('no texture')
    if 'aircraft' in f and g+kb[0] > 700: notes.append(f'{id}: {g+kb[0]:.0f} KB, a little over the 700 KB target')
    print(f'{id:12} {M["lods"][0]["nt"]:6} triangles  mesh {g:4.0f} KB  paint {" + ".join(f"{k:.0f}" for k in kb)} KB')
print(f'total {total/1024:.1f} MB'); print('\n'.join('NOTE '+n for n in notes)); print('\n'.join('PROBLEM '+b for b in bad) or 'no problems found'); sys.exit(bool(bad))
