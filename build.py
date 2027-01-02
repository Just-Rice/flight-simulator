"""Builds the game from one source into two versions.

  index.html + data/ + sw.js        the website: a small page that fetches its files when it needs them
  flight-simulator-offline.html     one file with everything inside, to keep and open without a connection

python3 build.py           write both
python3 build.py --check   fail if the files in the repo are not what the source builds
"""
import base64, glob, gzip, hashlib, json, os, sys
import numpy as np
os.chdir(os.path.dirname(os.path.abspath(__file__)))
FIRST = 'classic'                     # the plane a new player starts in
SOURCES = ['a_math', 'a2_files', 'a3_rules', 'b_world', 'b2_ship', 'c_gl', 'd_scene', 'd2_plane', 'd3_fx', 'e0_fly', 'e1_physics', 'e2_box', 'e3_water', 'e4_guns', 'e5_pilots', 'e6_fight', 'e7_hits', 'e_game', 'f_hud', 'f1_fight', 'f2_hangar', 'g_main']
IMAGES = ['ground', 'normal', 'light', 'trees', 'treesn', 'boomA', 'boomB', 'boomC', 'fire', 'puff', 'puffa']
raw = lambda p: open(p, 'rb').read()
text = lambda p: open(p, encoding='utf-8').read()
small = lambda o: json.dumps(o, separators=(',', ':'), ensure_ascii=False)
def over(base, top): return {**base, **{k: over(base[k], v) if isinstance(v, dict) and isinstance(base.get(k), dict) else v for k, v in top.items()}}

def planes():
    """Every definition in planes/. "like" starts from another plane and changes only what is listed."""
    src = {os.path.basename(p)[:-5]: json.loads(text(p)) for p in sorted(glob.glob('planes/*.json'))}
    def whole(i): d = dict(src[i]); like = d.pop('like', None); return over({k: v for k, v in whole(like).items() if k != 'draft'}, d) if like else d
    return {i: whole(i) for i in src}

def packed():
    """The island's numbers, unpacked from art/ output into what compresses best."""
    h = np.fromfile('assets/height.i16', np.int16).reshape(513, 513)
    return {'data/height.gz': np.diff(h.astype(np.int32), axis=1, prepend=0).astype(np.int16).tobytes(), 'data/forest.gz': raw('assets/forest.u4'), 'data/extra.gz': raw('assets/extra.i16'), 'data/houses.gz': raw('assets/houses.i16')}

def same(path, want):
    """Different zlib versions pack the same data differently, so compare what is inside."""
    return os.path.exists(path) and gzip.decompress(raw(path)) == want
def page(head, data, files, name):
    js = 'const DATA='+small(data)+';\n'+f'const {name}='+small(files)+';'
    code = '\n'.join(text(f'src/{f}.js') for f in SOURCES)
    return head.replace('<!--SCRIPTS-->', '<script>\n'+js+'\n</script>\n<script>\n'+code+'\n</script>')

def build(check=False):
    out = {}
    for path, data in packed().items():
        if same(path, data): continue
        if check: sys.exit(f'{path} is out of date. Run python3 build.py')
        os.makedirs('data', exist_ok=True); open(path, 'wb').write(gzip.compress(data, 9, mtime=0))
    P, W = planes(), json.loads(text('world/island.json')); parked = {k['plane'] for f in W['airfields'] for k in f.get('parked', [])}
    ends = ('.json', '.bin.gz', '.webp')
    look = lambda d: [f"assets/aircraft/{d['model']}{e}" for e in ends[:2]]+[f"assets/aircraft/{d.get('skin', d['model'])}.webp"]
    model = lambda i: look(P[i])+([f"assets/cockpits/{P[i]['cockpit']}{e}" for e in ends] if P[i].get('cockpit') else [])
    start = [f'assets/{n}.webp' for n in IMAGES]+list(packed())+[f for i in sorted({FIRST}|parked) for f in model(i)]      # needed before the first flight
    sh = W['ship']; part = json.loads(text(f"assets/{sh['model']}.json"))['items'][sh['model'].split('/')[1]]; sh.update({k: part[k] for k in ('deck', 'solid', 'ball', 'mast')})      # the ship's measures come from its model
    done = [i for i in P if not P[i].get('draft')]
    every = lambda ids: list(dict.fromkeys(start+[f for i in ids for f in model(i)]+[f"assets/{m}{e}" for m in (sh['model'], 'props/combat', 'props/ordnance') for e in ends]))
    head, sums = text('src/page.html'), {}
    for f in every(P): sums[f] = [base64.b64encode(hashlib.sha256(raw(f)).digest()).decode(), os.path.getsize(f)]
    out['index.html'] = page(head, dict(first=FIRST, planes=P, world=W), sums, 'FILES')
    out['flight-simulator-offline.html'] = page(head, dict(first=FIRST, planes={i: P[i] for i in done}, world=W), {f: base64.b64encode(raw(f)).decode() for f in every(done)}, 'EMBEDDED')
    url = lambda f: f+'?v='+''.join(c for c in sums[f][0] if c.isalnum() or c == '_')[:12]
    sw = text('src/sw.js').replace('/*START*/[]', json.dumps([url(f) for f in start])).replace('/*ALL*/[]', json.dumps([url(f) for f in sums]))
    look = hashlib.sha256((out['index.html']+sw).encode()+b''.join(raw(f) for f in ('manifest.webmanifest', 'icon-180.png', 'icon-192.png', 'icon-512.png'))).hexdigest()[:12]
    out['sw.js'] = sw.replace('/*VERSION*/', look)
    for path, t in out.items():
        if check and (not os.path.exists(path) or text(path) != t): sys.exit(f'{path} is out of date. Run python3 build.py')
        if not check: open(path, 'w', encoding='utf-8').write(t)
    first = len(out['index.html'].encode())+sum(sums[f][1] for f in start)
    print('The repo matches its source.' if check else 'Built.', f"First load {first/1e6:.2f} MB ({len(out['index.html'])/1e3:.0f} KB page), download {len(out['flight-simulator-offline.html'])/1e6:.2f} MB")
if __name__ == '__main__': build('--check' in sys.argv)
