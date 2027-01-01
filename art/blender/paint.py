"""Paints a baked aircraft: colour plus a material code in alpha (255 paint, 190 metal, 130 glass, 215 rubber or matte)."""
import fnmatch, sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from windows import sdpoly
PAINT, METAL, GLASS, MATTE = 255, 190, 130, 215
WHITE, BLACK, GREY = (238, 240, 242), (24, 25, 27), (150, 154, 158)
STEEL, GLASSC, TYRE = (176, 180, 186), (16, 24, 30), (29, 29, 31)
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
smf = lambda a, b, t: (lambda q: q*q*(3-2*q))(np.clip((t-a)/(b-a), 0, 1))

class Paint:
    def __init__(s, b, base=WHITE):
        s.pos, s.nor, s.part, s.ao, s.names = b['pos'], b['nor'], b['part'], b['ao'], list(b['names']); s.R = s.pos.shape[0]; s.b = b
        s.x, s.y, s.z = (s.pos[..., i] for i in range(3)); s.nx, s.ny, s.nz = (s.nor[..., i] for i in range(3)); s.ax = np.abs(s.x)
        d = np.linalg.norm(np.diff(s.pos[::4], axis=1), axis=-1); s.tx = float(np.median(d[(d > 1e-6) & (d < .2)]))   # metres per texel
        e = np.linalg.norm(np.diff(s.pos, axis=1), axis=-1); e = np.minimum(np.pad(e, ((0, 0), (1, 0)), constant_values=9), np.pad(e, ((0, 0), (0, 1)), constant_values=9)); s.tl = np.clip(e, .2*s.tx, 1.5*s.tx)   # the same, place by place
        s.C = np.broadcast_to(np.array(base, float), s.pos.shape).copy(); s.M = np.full((s.R, s.R), 255.); s.line, s.rv, s.pane = (np.zeros((s.R, s.R)) for _ in range(3))
    def is_(s, *pats): return np.isin(s.part, [i for i, n in enumerate(s.names) if any(fnmatch.fnmatch(n, p) or n in ('noseC', 'cabinC') and n[:-1] == p for p in pats)])
    @property
    def fus(s): return s.is_('nose', 'cabin', 'tail')
    def aa(s, d, w=.004): return np.clip(d/np.maximum(w, 1.3*(s.tl if np.shape(d) == s.tl.shape else s.tx))+.5, 0, 1)
    def put(s, col, m, mat=None):
        m = np.clip(m, 0, 1)*1.; s.C = s.C*(1-m[..., None])+np.asarray(col, float)*m[..., None]
        if mat is not None: s.M = s.M*(1-m)+mat*m
    def ln(s, d, mask, w=.0035, k=1.): w = np.maximum(w, .9*s.tl); s.line = np.maximum(s.line, mask*np.clip(1-np.abs(d)/w, 0, 1)*k*np.minimum(1, .0035/w*2.2))
    def riv(s, d, t, mask, pitch=.045):
        if s.tx < .006: q = np.hypot(d, ((t/pitch) % 1-.5)*pitch); s.rv = np.maximum(s.rv, mask*np.clip(1.4-q/max(.0042, s.tx), 0, 1))
    def frames(s, zs, mask):
        for z in zs: s.ln(s.z-z, mask); s.riv(s.z-z-.022, s.y+s.ax, mask)
    def ribs(s, xs, mask):
        for x in xs: s.ln(s.ax-x, mask, .003); s.riv(s.ax-x-.02, s.z, mask)
    def corrug(s, c, xs, mask):
        for x in xs: s.ln(c-x, mask, .0028, .8)
    def poly(s, pts, rd=0., a=None, b=None): return -(sdpoly(s.z if a is None else a, s.y if b is None else b, pts)-rd)
    def glass(s, d, mask, frame=.028, fc=(196, 199, 204), tint=(44, 60, 70)):
        """d > 0 inside the pane, in metres"""
        if frame: s.put(fc, mask*s.aa(d+frame)*(1-s.aa(d))*.9); s.C *= (1-.5*(mask*np.clip(1-np.abs(d+frame)/max(.0045, s.tx), 0, 1))[..., None])
        s.pane = np.maximum(s.pane, mask*s.aa(d+frame*.5)); s.put(GLASSC, mask*s.aa(d), GLASS); s.put(tint, mask*s.aa(d)*np.clip(s.ny*.5, 0, .45))
    def windscreen(s, mask, zc, posts, sill, brow, post=.045, frame=.045, fc=(52, 56, 60), rd=.07):
        """Panes wrapped round the nose, the same on both sides. Angles are degrees from straight ahead, seen from above about (0, zc):
        posts = the angles between panes, the last one being the rear edge; sill and brow = rows of (angle, height)."""
        r = np.hypot(s.ax, s.z-zc); q = np.degrees(np.arctan2(s.ax, zc-s.z)); up = np.sqrt(np.clip(1-s.ny**2, .09, 1)); h = lambda t: np.interp(q, *zip(*t))
        v = np.minimum(s.y-h(sill), h(brow)-s.y)/up; arc = lambda a: np.radians(q-a)*r; best = np.full(r.shape, -9.)
        for i, b in enumerate(posts):
            left = s.ax-post if i == 0 else arc(posts[i-1])-post; u = np.minimum(left, -arc(b)-(post if i < len(posts)-1 else 0))
            best = np.maximum(best, np.where((u < rd) & (v < rd), rd-np.hypot(rd-u, rd-v), np.minimum(u, v)))      # rounded corners
        s.glass(best, mask, frame, fc)
    def decal(s, txt, u0, u1, v0, v1, col, mask, u, v, flip=False, font=FONT, mat=None):
        W = 1600; H = max(8, int(W*abs((v1-v0)/(u1-u0)))); im = Image.new('L', (W, H)); d = ImageDraw.Draw(im); q = H; f = lambda n: ImageFont.truetype(font, n)
        while d.textlength(txt, font=f(q)) > W*.97: q -= 4
        d.text((W/2, H/2), txt, font=f(q), fill=255, anchor='mm'); s.stamp(np.asarray(im)/255., u0, u1, v0, v1, col, mask, u, v, flip, mat)
    def stamp(s, a, u0, u1, v0, v1, col, mask, u, v, flip=False, mat=None):
        H, W = a.shape[:2]; p = (u-u0)/(u1-u0); p = 1-p if flip else p; q = (v1-v)/(v1-v0); ok = (p > 0) & (p < 1) & (q > 0) & (q < 1) & (mask > 0); k = .5*float(np.median(s.tl[ok]))*W/abs(u1-u0) if ok.any() else 0; a = gaussian_filter(a, k) if k > .6 else a      # no finer than the paint can hold
        t = np.zeros((s.R, s.R)); t[ok] = map_coordinates(a, [q[ok]*(H-1), p[ok]*(W-1)], order=1); s.put(col, t*mask, mat)
    def sides(s, txt, z0, z1, y0, y1, col, mask=None):
        m = s.fus if mask is None else mask; s.decal(txt, z0, z1, y0, y1, col, m & (s.x > .03), s.z, s.y, True); s.decal(txt, z0, z1, y0, y1, col, m & (s.x < -.03), s.z, s.y)
    def badge(s, kind, cols, a, b, ca, cb, r, mask):
        """invented markings: 'chevron' for the player's side, 'diamond' for the other"""
        u, v = (a-ca)/r, (b-cb)/r; k = r
        if kind == 'chevron': s.put(cols[0], mask*s.aa((1-np.hypot(u, v))*k)); d = .20-np.abs(v+.12-.0-(.55-np.abs(u)*.95)*1.+.30); s.put(cols[1], mask*s.aa(d*k)*s.aa((.84-np.hypot(u, v))*k))
        else: d = 1-np.abs(u)-np.abs(v); s.put(cols[0], mask*s.aa(d*k*.7)); s.put(cols[1], mask*s.aa((d-.24)*k*.7)); s.put(cols[0], mask*s.aa((d-.66)*k*.7))
    def gear(s, leg=(196, 198, 201), hub=STEEL, inner=(128, 138, 126), well=(20, 21, 23)):
        """legs, tyres, doors and wells. Call it once the skin is finished: shut doors carry on the paint around them."""
        m = s.is_('gear*')*1.; s.put(leg, m, PAINT); s.line *= 1-m; s.wheels(hub); own = [A.copy() for A in (s.C, s.M, s.line, s.rv, s.ao)]      # doors copy the skin as it was before any well was painted
        for w in s.b['wells']:
            (x0, x1), (z0, z1) = w['x'], w['z']; skin = s.is_(*w['on']) & (s.ny < -.05) & (s.x > x0-.2) & (s.x < x1+.2) & (s.z > z0-.2) & (s.z < z1+.2); near = cKDTree(s.pos[skin]); shut = []
            for n in (w['door']+'a', w['door']+'b'):
                d = s.b['parts'].get(n); m = s.is_(n)
                if d is None or not m.any(): continue
                h = np.array(d['hinge'], float); k = (h[1]-h[0])/np.linalg.norm(h[1]-h[0]); g = d['gain'] if d['control'] == 'gear' else 0; turn = lambda q: q*np.cos(g)+np.cross(k, q)*np.sin(g)+np.outer(q@k, k)*(1-np.cos(g)); q = h[0]+turn(s.pos[m]-h[0]); out = turn(s.nor[m])[:, 1] < .2; i = near.query(q)[1]; shut.append(q[::3])
                for A, B, c in zip((s.C, s.M, s.line, s.rv, s.ao), own, (np.array(inner, float), MATTE, 0, 0, s.ao[m])): A[m] = np.where(out[:, None] if A is s.C else out, B[skin][i], c)
            by = np.zeros((s.R, s.R)); by[skin] = cKDTree(np.concatenate(shut)).query(s.pos[skin])[0] < .05+2*s.tx      # only the skin right behind the door, not a wall further up
            k = by*s.aa(np.minimum(np.minimum(s.x-x0, x1-s.x), np.minimum(s.z-z0, z1-s.z))-.02); s.put(well, k, MATTE); s.line *= 1-k; s.rv *= 1-k
    def pipe(s, a, b, r, part, col=(96, 88, 82), mouth=True):
        """the bar from a to b in dark metal: an exhaust pipe with a black mouth at b, or a gun barrel"""
        a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b-a); k = (b-a)/L; q = s.pos-a; t = q@k; d = np.linalg.norm(q-t[..., None]*k, axis=-1); m = s.is_(part)*(d < r*1.12)*(t > 0)*(t < L+r*.5); s.put(col, m, METAL); mouth and s.put((14, 14, 15), m*(t > L-.004)*s.aa(r*.78-d), MATTE)
    def wheels(s, hub=STEEL):
        for part, c, R, w in s.b['tyres']:
            r = np.hypot(s.y-c[1], s.z-c[2]); m = s.is_(part)*(np.abs(s.x-c[0]) < w*.53)*(r < R*1.03); s.put(TYRE, m, MATTE); k = m*s.aa(R*.56-r); s.put(hub, k, METAL); s.put(BLACK, k*s.aa(.02-np.abs(r-R*.36))*.5)
    def props(s, M, col=(44, 45, 48), tip=(232, 186, 38), hub=None):
        for p in M['props']:
            m = s.is_(p['part']); r = np.hypot(s.x-p['c'][0], s.y-p['c'][1])
            if p['blades']:
                if p['part'] in s.b['spins']: r0, L, f = s.b['spins'][p['part']]; t = np.clip(f*(s.z-p['c'][2])/L+.5, 0, 1); bl = m*s.aa(r-r0*np.sqrt(1-(1-t)**2.2)-.006)      # everything outside the spinner is blade
                else: bl = m*(r > .2*p['r'])
                if hub is not None: s.put(hub, m, PAINT)
                s.put(col, bl, MATTE); s.put(tip, bl*s.aa(r-.91*p['r']))
            else: a = np.arctan2(s.y-p['c'][1], s.x-p['c'][0]); s.put((58, 61, 66), m, METAL); s.put((20, 21, 23), m*s.aa(r-.3*p['r'])*s.aa((np.cos(a*26+r/p['r']*3)-.45)*r/26), MATTE); s.put((225, 225, 225), m*s.aa(.24*p['r']-r)*s.aa((.07-np.abs(((a+r/p['r']*9)/6.283) % 1-.5))*6.283*np.minimum(r, .02*p['r']+r*.8)))
    def lamps(s, M):
        for l in M['lights']:
            if l.get('kind') != 'nav': continue
            d = np.linalg.norm(s.pos-np.array(l['p']), axis=-1); s.put([min(255, 200*c+12) for c in l['c']], s.aa(l.get('r', .09)-d), GLASS)
    def camo(s, cols, scale, seed=3, mask=None):
        g = np.random.default_rng(seed).random((40, 40, 40)); q = lambda k: map_coordinates(g, [s.x/k, s.y/k, s.z/k], order=1, mode='grid-wrap'); f = q(scale)*.75+q(scale*.45)*.25
        for i, c in enumerate(cols): s.put(c, s.aa((f-.5-.07*i)*scale*.6, .02)*(1 if mask is None else mask))
    def finish(s, out, size=None, grime=.10, q=84):
        s.put((17, 18, 19), s.is_('*_in'), MATTE)       # inside the air intakes
        s.C *= (1-.60*(s.line*(1-s.pane))[..., None])*(1-.20*(s.rv*(1-s.pane))[..., None]); g = np.random.default_rng(1).random((48, 48, 48)); k = min(1, .012/s.tx)
        nz = lambda f: map_coordinates(g, [s.x*f, s.y*f, s.z*f], order=1, mode='grid-wrap'); gr = nz(2.3*k)*.6+nz(9*k)*.4
        s.C *= (1-grime*np.clip((gr-.45)*2.4, 0, 1)*(s.M > 240))[..., None]; s.C *= (1-.12*np.clip(-s.ny, 0, 1)*np.clip(gr*1.6-.4, 0, 1))[..., None]
        s.C *= (.42+.58*np.clip(s.ao*1.12, 0, 1)**1.1)[..., None]
        im = Image.fromarray(np.concatenate([s.C.clip(0, 255), s.M[..., None].clip(0, 255)], -1).astype(np.uint8)[::-1], 'RGBA')
        if size and size != s.R: im = im.resize((size, size), Image.LANCZOS)
        im.save(out, quality=q, alpha_quality=80, method=6, exact=True); print('  ', os.path.basename(out), os.path.getsize(out)//1024, 'KB', flush=True)
