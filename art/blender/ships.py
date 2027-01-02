"""The aircraft carrier for combat mode. It floats on y=0 with the bow towards -z; planes land over the stern and leave over the bow.
The flight deck is flat and clear: everything that stands up is to the right of x=16. The game takes the deck's measures from here."""
import math
import numpy as np
from kit import Set, vec
from paint import *
from scenery import wrap, lines, walls, along, hullboat
TOP, HALF, BOW, STERN = 17., 16., -128., 128.                          # deck height, half width, and its two ends
WIRES, TRACK = (20, 30, 40, 50, 60, 70, 80, 90, 100, 110), (-30, -121)         # where the wires lie, and the launcher's run
EXTRA = [[-27.4, -15.9, -32, -13], [15.9, 26.6, 51, 69], [15.9, 25.6, -47, 47]]      # the two side lifts and the shelf under the tower, all level with the deck: x0, x1, z0, z1
BAY, FRONT, BACK = 8., -88., 96.                                       # the hangar's open sides, in bays, between its two ends
NUMBER = '27'
half = lambda z: HALF-3.2*np.clip((-96-np.asarray(z, float))/32, 0, 1)**1.6-2.2*np.clip((np.asarray(z, float)-108)/20, 0, 1)**1.5     # the deck narrows towards both ends
SHIP = (80, 90, 99); DARK = (50, 56, 62); DECK = (72, 78, 82); INSIDE = (38, 43, 48); CANVAS = (164, 160, 142)

L0, L1 = -126., 121.
def width(z):
    t = (z-L0)/(L1-L0); w = 14.0*min(1, max(t, 0)/.31)**.62; return max(.3, w*(1 if t < .84 else math.sqrt(max(.10, 1-((t-.84)/.168)**2.2))))
def side_at(z, y):                                                      # how far out the hull's side is at a height above the water
    t = (z-L0)/(L1-L0); w = width(z); return w+(max(w, half(z)-1.6)-w)*max(0, 1-t/.30)*np.clip(y/13, 0, 1)**1.35
def hull_rows(zs):
    rows = []
    for z, top in zs:
        t = (z-L0)/(L1-L0); w = width(z); k = 7.4*min(1, .10+max(t, 0)/.10)*(1-.6*max(0, (t-.84)/.16)**1.4); u = min(1, max(t-.012, 0)/.22)**.8
        b = 1.25*np.clip((t-.20)/.10, 0, 1)*np.clip((.88-t)/.10, 0, 1); lean = 13*max(0, 1-t/.11)**1.15
        s = [(0, -k), (w*.55*u+.05, -k*.87), (w*.90*u+.08, -k*.50), (w*.97*u+.1+b*.6, -3*min(1, k/5)), (w*.99+b, -.7), (w+b, 1.9), (w+b*.12, 3.1), (side_at(z, 5.6), 5.6), (side_at(z, top*.84), top*.84), (side_at(z, top), top)]
        p = [[x, y, z-lean*max(0, y)/13] for x, y in s]; rows.append(np.array(p+[[-x, y, q] for x, y, q in p[::-1][:-1]]))
    return rows

def carrier():
    c = Set('carrier', 'Aircraft carrier'); c.plain = ('rails', 'frame', 'guns', 'tubs', 'chain', 'rafts', 'mast', 'wires', 'crane', 'radar', 'screen', 'ledge'); c.near = ('rails',)
    def light(x, y, z):                                                 # the plain parts get their shadow from here: dark under the deck, lighter towards its edge
        d = float(half(z))-abs(x); return 1 if y > TOP-.2 else .9 if d < -.5 else .6 if d < 1.5 else .4
    c.shade = light
    def rod(part, a, b, r, r1=None, n=3):                               # thin, and open at its ends
        a, b = vec(*a), vec(*b); d = (b-a)/np.linalg.norm(b-a); u = np.cross(d, [0, 0, 1]) if abs(d[2]) < .9 else np.cross(d, [1, 0, 0]); u /= np.linalg.norm(u); w = np.cross(d, u); q = np.arange(n)/n*2*np.pi; c.loft([np.array([p+u*math.cos(t)*r+w*math.sin(t)*r for t in q]) for p, r in ((a, r), (b, r1 or r))], part, cap0=False, cap1=False)
    def slab(part, plan, y0, y1, k=1., dz=0.):                          # an outline seen from above, pushed up; k narrows its top, dz leans it back
        q = np.array(plan, float); m = q.mean(0); c.loft([np.column_stack([a[:, 0], np.full(len(a), y), a[:, 1]]) for y, a in ((y0, q), (y1, m+(q-m)*k+[0, dz]))], part)
    def house(x0, x1, z0, z1, nose=2.2, tail=.8): return [(x0+nose, z0), (x1-nose, z0), (x1, z0+nose), (x1, z1-tail), (x1-tail, z1), (x0+tail, z1), (x0, z1-tail), (x0, z0+nose)]      # with a faceted front
    def rail(pts, y, h=1.05, step=3.2, part='rails'):
        for (ax, az), (bx, bz) in zip(pts[:-1], pts[1:]):
            for yy in (h*.55, h): rod(part, (ax, y+yy, az), (bx, y+yy, bz), .035, n=3)
            n = max(1, round(math.hypot(bx-ax, bz-az)/step)); [rod(part, (ax+(bx-ax)*i/n, y, az+(bz-az)*i/n), (ax+(bx-ax)*i/n, y+h, az+(bz-az)*i/n), .04, n=3) for i in range(n)]
    def screen(pts, y, h=1.1, th=.10, part='screen'):                   # a solid wall to shelter behind
        for (ax, az), (bx, bz) in zip(pts[:-1], pts[1:]):
            d = vec(bx-ax, 0, bz-az); d = d/np.linalg.norm(d)*th/2; s = vec(-d[2], 0, d[0]); a, b = vec(ax, y, az)-d, vec(bx, y, bz)+d; c.loft([np.array([p-s, p+s, p+s+[0, h, 0], p-s+[0, h, 0]]) for p in (a, b)], part)
    def quad(x, y, z, way, tub=True):                                   # four barrels in a round tub. way: where they point, in degrees from the bow to the right
        if tub: c.spin('tubs', (x, y, z), [(0, 1.7), (.9, 3.0), (2.2, 3.0), (2.2, 2.8), (1.0, 2.8), (1.0, .2)], 18)
        a = math.radians(way); f, r = vec(math.sin(a), 0, -math.cos(a)), vec(math.cos(a), 0, math.sin(a)); o = vec(x, y+(1.0 if tub else 0), z); g = 'guns'; c.spin(g, o, [(0, 1.15), (.45, 1.15), (.5, .7), (1.0, .7)], 12)
        for s in (-1, 1):
            p = o+r*s*.95+[0, .95, 0]; c.loft([np.array([p+f*i+r*(-.28), p+f*i+r*.28, p+f*i+r*.28+[0, 1.0, 0], p+f*i+r*(-.28)+[0, 1.0, 0]]) for i in (-1.0, .9)], g); p = o+r*s*1.5+f*.7+[0, .6, 0]; c.loft([np.array([p+f*i+r*(-.5), p+f*i+r*.5, p+f*i+r*.5+[0, 1.5, 0], p+f*i+r*(-.5)+[0, 1.5, 0]]) for i in (-.04, .04)], g)
            for d in (-.17, .17): q = o+r*(s*.95+d)+f*.8+[0, 1.5, 0]; c.bar(g, q, q+f*2.9+[0, .85, 0], .085, .055, 5)
    def turret(z, y, way):                                              # two long guns in a closed house
        g, x = 'turrets', 20.9; c.spin(g, (x, y, z), [(0, 2.3), (.45, 2.3)], 16); q = lambda p: [(z+way*a, y+b) for a, b in p]; c.prism(g, q([(-2.7, .45), (2.7, .45), (2.9, 1.3), (1.5, 3.1), (-2.5, 3.1), (-2.7, 2.6)]), x-2.25, x+2.25, 1, 'x'); c.box(g, (x, y+3.25, z-way*1.0), (1.6, .5, 1.5))
        for s in (-1, 1): rod('frame', (x+s*.72, y+1.7, z+way*2.2), (x+s*.72, y+2.0, z+way*4.3), .26, .2, 8); rod('frame', (x+s*.72, y+2.0, z+way*4.3), (x+s*.72, y+2.7, z+way*8.0), .15, .115, 8); c.box(g, (x+s*2.3, y+1.9, z-way*1.2), (.5, .5, .8))
    def single(s, z, way):                                              # an open gun on a round platform beside the deck
        g = 'guns'; x = s*20.0; c.spin('tubs', (x, 14.0, z), [(0, 2.2), (.7, 3.5), (1.0, 3.5)], 20); c.box('gallery', (s*16.6, 14.7, z), (4.4, .5, 6.4)); [rod('frame', (s*14.2, 11.2, z+d), (s*19.4, 14.2, z+d*1.3), .22, n=5) for d in (-1.6, 1.6)]
        c.spin(g, (x, 15.0, z), [(0, 1.3), (.35, 1.3), (.4, .8), (1.1, .8)], 12); c.box(g, (x, 16.4, z-way*.1), (1.5, 1.1, 2.6)); rod('frame', (x, 16.5, z+way*1.1), (x, 17.5, z+way*5.4), .17, .11, 8); rail([(x+3.3*math.sin(a)*s, z+3.3*math.cos(a)) for a in np.linspace(.35, math.pi-.35, 7)], 15.0)
    with c.item('carrier', 1, deck=dict(top=TOP, half=HALF, bow=BOW, stern=STERN, wires=list(WIRES), track=list(TRACK), extra=EXTRA), mast=[20.8, 50.2, -5], ball=[-18.7, 18.6, 62],
                solid=[dict(at=[21, 0], size=[7.2, 45], top=26), dict(at=[21, -6.5], size=[8.2, 21], top=33), dict(at=[21, 10.5], size=[6, 14], top=37), dict(at=[20.8, -5], size=[2.4, 2.4], top=50),
                       dict(at=[20.9, -41], size=[4.8, 7], top=20.5), dict(at=[20.9, -32], size=[4.8, 7], top=23), dict(at=[20.9, 41], size=[4.8, 7], top=20.5), dict(at=[20.9, 32], size=[4.8, 7], top=23)]):
        # the hull: a high bow, a low middle that carries the hangar, and a rounded stern with a gun deck. In three lengths, so that its paint is fine enough
        up = lambda z: 11.6+1.5*max(0, (-104-z)/22)**1.5
        zs = [[(z, up(z)) for z in np.r_[np.linspace(-126, -112, 9), np.linspace(-108, FRONT, 6)]]+[(FRONT+.02, 8.8)]+[(z, 8.8) for z in np.linspace(-80, -44, 5)], [(z, 8.8) for z in np.linspace(-44, 40, 8)], [(z, 8.8) for z in np.linspace(40, BACK-.02, 6)]+[(z, 8.2) for z in np.r_[BACK, np.linspace(101, 114, 5), np.linspace(116, 119.5, 5), 120.2, 120.7, 121]]]
        for k, q in enumerate(zs): c.loft(hull_rows(q), 'hull'+'ABC'[k], cap0=k == 0, cap1=k == 2)
        for s in (-1, 1):                                               # a ledge along the side, the anchors and their pipes
            q = np.linspace(-98, 108, 24); w = [side_at(z, 7.2)+.05 for z in q]; c.loft([np.array([[s*(x-.3), 7.0, z], [s*(x+.2), 7.1, z], [s*(x+.2), 7.35, z], [s*(x-.3), 7.45, z]]) for x, z in zip(w, q)], 'ledge')
            x, z = side_at(-113, 8.2)*s, -119.5; c.bar('chain', (x*.80, 9.4, z), (x*1.10, 8.6, z+.2), .75, .6, 10); c.bar('chain', (x*1.12, 8.9, z), (x*1.0, 5.9, z+.9), .22, n=6); c.bar('chain', (x*1.0, 5.9, z-.7), (x*1.0, 6.1, z+2.6), .24, .16, 6)
        # the hangar: walls set back, posts along the edge, and rolling doors in some of the bays
        h = 15.75; c.box('hangar', (0, (8.8+h)/2, (FRONT+BACK)/2), (22.4, h-8.8, BACK-FRONT-1.0)); n = round((BACK-FRONT)/BAY); shut = {-1: {0, 1, 4, 5, 9, 11, 12, 15, 18, 19, 22}, 1: {0, 2, 3, 6, 7, 8, 9, 10, 13, 14, 17, 20, 22}}
        for s in (-1, 1):
            for i in range(n+1):
                z = FRONT+i*BAY; x = min(14.3, side_at(z, 8.8)-.25); c.box('frame', (s*x, (8.7+h)/2, z), (.6, h-8.7, .7)); rod('frame', (s*(x-.2), 12.6, z), (s*11.0, h-.1, z), .2, n=4)
                if i == n: continue
                x = min(14.3, side_at(z+BAY/2, 8.8)-.25)
                if i in shut[s]: c.box('door', (s*(x-.05), 12.0, z+BAY/2), (.22, 6.6, BAY-.7))
                else: rail([(s*(x-.1), z+.4), (s*(x-.1), z+BAY-.4)], 8.8, step=2.4); c.box('frame', (s*x, h-.55, z+BAY/2), (.3, .9, BAY-.6))
        # the storey under the flight deck, and the beams and posts that hold up its two open ends
        g = 'gallery'; c.box(g, (0, 15.1, 4), (29.6, 1.35, 196))
        for z in np.r_[np.arange(-125, -94, 4.2), np.arange(104, 127, 4.2)]: w = float(half(z))-.5; c.box('frame', (0, 15.35, z), (w*2, .75, .35))
        for s in (-1, 1):
            for x in (.42, .9): c.loft([np.array([[s*(float(half(z))*x-.2), 15.0, z], [s*(float(half(z))*x+.2), 15.0, z], [s*(float(half(z))*x+.2), 15.75, z], [s*(float(half(z))*x-.2), 15.75, z]]) for z in np.linspace(-126, -93, 7)], 'frame')
            for z in (-118, -109.6, -101.2, -93): rod('frame', (s*side_at(z, 11.5)*.86, up(z)-.1, z), (s*float(half(z))*.9, 15.3, z), .26, n=6)
            for z in (100.5, 108.2, 116.6): x = side_at(z, 8); rod('frame', (s*x*.9, 8.1, z), (s*min(13, x*.97+1), 15.3, z), .28, n=6); rod('frame', (s*x*.35, 8.1, z), (s*x*.35, 15.3, z), .22, n=6)
        # what stands on the anchor deck and on the stern
        for s in (-1, 1): c.spin('chain', (s*2.1, 11.7, -109), [(0, 1.15), (.5, 1.15), (.6, .7), (1.5, .7), (1.6, 1.05), (1.9, 1.05)], 14); rod('chain', (s*2.1, 12.2, -110), (s*2.3, up(-124)+.25, -124), .17, n=5); rod('chain', (s*2.3, up(-124)+.25, -124), (s*1.5, up(-131)+.3, -133.5), .17, n=5); c.spin('chain', (s*1.5, up(-131), -133.5), [(0, .5), (.35, .5), (.4, .3)], 10); [c.spin('chain', (s*x, up(z)-.05, z), [(0, .26), (.6, .26), (.7, .36)], 8) for x, z in ((6.3, -116), (6.3, -117.2), (3.9, -129), (3.9, -130.2))]; quad(s*3.1, up(-121)+.3, -123.0, s*12); quad(s*5.0, 8.3, 117.2, 180-s*18)
        rod('rails', (0, up(-131)-.1, -137.6), (0, up(-131)+5.6, -138.6), .09, .05, 6); c.prism('screen', [(-6.4, 11.7), (6.4, 11.7), (6.4, 12.7), (-6.4, 12.7)], -113.9, -113.7); pts = [(s*side_at(z, 12)*.97, z-13*max(0, 1-((z-L0)/(L1-L0))/.11)**1.15*.95) for s, zz in ((-1, np.linspace(-94, -125, 9)), (1, np.linspace(-125, -94, 9))) for z in zz]; rail(pts, 11.9)
        q = [BACK+1, 103, 109, 114, 117.5, 120, 120.9]; rail([(-side_at(z, 8)*.97, z) for z in q]+[(side_at(z, 8)*.97, z) for z in q[::-1]], 8.2); rod('rails', (0, 8.2, 120.4), (0, 14.2, 123.5), .09, .05, 6); [c.spin('chain', (s*7.6, 8.2, z), [(0, .3), (.7, .3), (.8, .42)], 10) for s in (-1, 1) for z in (104, 105.4)]
        # the flight deck
        for k, (a, b) in enumerate(((BOW, -43), (-43, 42), (42, STERN))):
            rows = []
            for z in (np.linspace(a, b, 13) if k == 0 else (a, b) if k == 1 else (42, 75, 108, 112, 116, 119, 121, 124, 126.4, 128)): w = float(half(z)); d = .95*min(1, max(0, (z-121)/7))**2+.35*max(0, (-123-z)/5)**2; rows.append(np.array([[-w+.5, TOP-1.3-d*.3, z], [w-.5, TOP-1.3-d*.3, z], [w, TOP-.55-d*.8, z], [w, TOP-d, z], [-w, TOP-d, z], [-w, TOP-.55-d*.8, z]]))
            c.loft(rows, 'deck'+'ABC'[k], cap0=k == 0, cap1=k == 2)
        # two lifts at the side, with the rails they ride on and the arms that hold them
        for s, (x0, x1, z0, z1) in zip((-1, 1), EXTRA[:2]):
            m = (z0+z1)/2; c.box('lift', ((x0+x1)/2, TOP-.27, m), (x1-x0, .5, z1-z0)); e = x0 if s < 0 else x1; [c.box('frame', ((x0+x1)/2, TOP-.85, z), (x1-x0-1, .7, .35)) for z in np.linspace(z0+1.2, z1-1.2, 5)]; c.box('frame', (e-s*.5, TOP-.8, m), (.4, .6, z1-z0-.6))
            for z in (z0+1.5, z1-1.5): c.box('frame', (s*15.0, 10.6, z), (.9, 11.2, .9)); rod('frame', (s*15.3, 8.6, z), (e-s*1.2, 16.2, z), .32, n=6); rod('frame', (s*15.3, 12.6, z), (e-s*5.5, 16.2, z), .2, n=5)
            rail([(e, z0+.3), (e, z1-.3)], 16.9, .55)
        # walkways just below the deck's edges: some with rails, some with a solid wall, and light guns along them
        for s, spans in ((-1, ((-70, -35), (-9, 40), (52, 71), (88, 112))), (1, ((-94, -49), (71, 78), (92, 112)))):
            for a, b in spans:
                w = lambda z: float(half(z)); c.loft([np.array([[s*(w(z)-.2), 15.25, z], [s*(w(z)+2.3), 15.25, z], [s*(w(z)+2.3), 15.45, z], [s*(w(z)-.2), 15.45, z]]) for z in np.linspace(a, b, 4)], g); q = np.linspace(a+.1, b-.1, max(3, round((b-a)/7)+1))
                for i, (z0, z1) in enumerate(zip(q[:-1], q[1:])): p = [(s*(w(z0)+2.2), z0), (s*(w(z1)+2.2), z1)]; (screen if i % 3 == 1 else rail)(p, 15.45)
                for z in q: rod('frame', (s*14.3, 12.3, z), (s*(w(z)+2.0), 15.25, z), .15, n=4)
                for z in q[1:-1:2]: x = s*(w(z)+1.7); c.spin('guns', (x, 15.45, z), [(0, .3), (1.0, .16)], 6); c.bar('guns', (x-s*.5, 16.4, z), (x+s*1.7, 16.9, z), .09, .05, 5); c.loft([np.array([[x+s*.35, 16.0, z+d], [x+s*.42, 16.0, z+d], [x+s*.42, 16.9, z+d], [x+s*.35, 16.9, z+d]]) for d in (-.55, .55)], 'guns')
        for s, z in ((-1, -50), (-1, 46), (-1, 104), (1, -62), (1, -98), (1, 84), (1, 106)): x = s*(float(half(z))+4.3); quad(x, 13.6, z, s*(68 if z < 0 else 112)); c.bar(g, (s*13.6, 9.9, z), (x-s*.6, 13.9, z), .55, .42, 7); c.box(g, (s*(float(half(z))+.6), 14.5, z), (4, .35, 3.4))
        for z, w in ((-86, -1), (-77, -1), (76, 1), (84, 1)): single(-1, z, w)
        for s, z0, z1 in ((-1, -7, 30), (1, -84, -66), (1, 94, 104)):
            for z in np.arange(z0, z1, 3.1): c.lathe('rafts', (s*(float(half(z))+3.0), 14.5, z), [(-.95, .25), (-.8, .44), (.8, .44), (.95, .25)], 8, ey=1.3)
        for z in (-56, -70, -90):                                        # radio masts, laid flat over the side while planes fly
            x = float(half(z)); P = lambda i, k: vec(x+2.2+i*2.2, 15.5+(k == 2)*(.9-.13*i), z+(k-.5)*(.9-.13*i)*(k < 2)); [rod('rails', P(0, k), P(5, k), .07, .04, 4) for k in range(3)]; [rod('rails', P(i, a), P(i, b), .04, n=3) for i in range(5) for a, b in ((0, 1), (1, 2), (2, 0))]; [rod('rails', P(i, 0), P(i+1, 2), .035, n=3) for i in range(5)]
        # boats hung under the walkways
        for s, z in ((1, 84), (1, 33), (-1, 20)):
            a = len(c.V); hullboat(c, 'boats', 8.4, 2.5, .55, .75, n=6); c.V[a:] = [(x+s*16.4, y+10.6, q+z) for x, y, q in c.V[a:]]
            for d in (-2.9, 2.9): rod('frame', (s*14.2, 11.4, z+d), (s*15.6, 14.4, z+d), .14, n=5); rod('frame', (s*15.6, 14.4, z+d), (s*16.4, 14.2, z+d), .12, n=5); rod('rails', (s*16.4, 14.2, z+d), (s*16.4, 11.2, z+d), .04, n=3)
        # the landing officer's platform with its wind screen, the wires, the launcher's shoe, and the light that shows the way down
        c.box(g, (-18.7, 15.9, 96.5), (4.6, .22, 4.6)); rod('frame', (-14.2, 12.4, 96.5), (-18.4, 15.8, 96.5), .25, n=5); c.box('canvas', (-18.5, 17.0, 94.3), (3.4, 2.1, .10)); [rod('rails', (-18.5+d, 15.9, 94.2), (-18.5+d, 18.1, 94.2), .06, n=4) for d in (-1.7, 1.7)]
        w = 'wires'
        for z in WIRES: rod(w, (-13.6, TOP+.07, z), (13.6, TOP+.07, z), .045, n=5); [c.box(w, (s*13.9, TOP+.10, z), (.9, .24, .7)) for s in (-1, 1)]
        c.box('shoe', (0, TOP+.06, TRACK[0]), (.55, .2, 1.3)); c.moves('shoe', slide=[0, 0, TRACK[1]-TRACK[0]], control='launch')
        l = 'ball'; c.box(g, (-18.6, 15.9, 62), (4.6, .25, 4.4)); rod('frame', (-14.6, 12.6, 62), (-18.4, 15.8, 62), .3, n=5); c.box(l, (-18.7, 16.9, 61.4), (.5, 1.9, .5)); c.box(l, (-18.7, 18.6, 61.6), (1.15, 2.3, .6)); c.box(l, (-18.7, 18.6, 61.6), (5.2, .5, .35)); c.box(l, (-16.9, 15.6, 47), (.4, .6, .4))
        # the shelf that grows out of the right side, with turrets at both ends of the tower
        b = 'base'; x0, x1, z0, z1 = EXTRA[2]; c.loft([np.array([[13.2, 15.2-d, z], [x1-1.6*t, 15.9-t*.3, z], [x1-t*.8, TOP-.02, z], [13.2, TOP-.02, z]]) for z, d, t in ((z0, 1.0, 1), (z0+4, 4.6, 0), (z0+16, 6.4, 0), (z1-16, 6.4, 0), (z1-4, 4.6, 0), (z1, 1.0, 1))], b)
        for z in np.arange(-40, 41, 10.): c.prism(b, [(13.8, 7.6), (15.2, 7.6), (24.6, 15.6), (13.8, 15.6)], z-.2, z+.2)
        for w in (-1, 1): turret(w*41, TOP, w); c.spin(b, (20.9, TOP, w*32), [(0, 2.5), (2.5, 2.5), (2.7, 2.75), (2.8, 2.75)], 18); turret(w*32, TOP+2.8, w)
        rail([(25.3, -45), (25.3, -24)], TOP); rail([(25.3, 24), (25.3, 45)], TOP)
        # the tower, storey by storey
        t = 'tower'; slab(t, house(17.5, 24.6, -23, 23, 2.4, 1.6), TOP-.05, 21.2); slab('floors', house(17.0, 25.3, -24.5, 23.8, 2.8, 1.6), 21.2, 21.42); slab(t, house(17.8, 24.4, -19.5, 18.5, 2.2), 21.4, 25.7); slab('floors', house(16.9, 25.4, -21, 20, 3.0, 1.2), 25.7, 25.92)
        slab(t, house(17.5, 24.7, -16.5, 3.2, 2.4), 25.9, 29.0); slab('floors', house(16.4, 25.9, -18.2, 3.8, 3.0), 29.0, 29.2); slab(t, house(18.0, 24.2, -14.8, -3.5, 2.1), 29.2, 32.2); slab('floors', house(17.4, 24.8, -15.8, -1.5, 2.3), 32.2, 32.4); slab(t, house(19.2, 23.0, -13.0, -8.0, .8, .4), 32.4, 33.8)
        screen([(16.5, 3.6), (16.5, -15.1), (19.4, -18.1), (22.9, -18.1), (25.8, -15.1), (25.8, 3.6)], 29.2, 1.15); screen([(17.5, -2.0), (17.5, -13.4), (19.7, -15.7), (22.5, -15.7), (24.7, -13.4), (24.7, -2.0)], 32.4, 1.0); rail([(17.0, 19.5), (17.0, -18), (19.9, -20.9), (22.4, -20.9), (25.3, -18), (25.3, 19.5)], 25.92); rail([(17.1, 23), (17.1, -21.7), (19.8, -24.4), (22.5, -24.4), (25.2, -21.7), (25.2, 23)], 21.42, step=4)
        slab(t, [(16.3, 5.2), (19, 5.2), (19, 10.8), (16.3, 10.8)], 26.9, 29.7); slab('floors', [(16.0, 4.9), (19, 4.9), (19, 11.1), (16.0, 11.1)], 29.7, 29.9); [rod('frame', (18.2, 25.9, z), (16.6, 26.9, z), .15, n=4) for z in (5.8, 10.2)]      # where the landings are watched from
        quad(21.1, 21.42, -22.2, 0, False); quad(21.1, 25.92, 17.2, 180, False)
        # directors: a box on a drum with a dish on its front
        for x, y, z, w in ((21.1, 33.8, -10.5, -1), (21.1, 29.6, 21.2, 1)):
            if w > 0: c.spin(t, (x, 21.4, z), [(0, 1.3), (8.2, 1.3)], 14)
            c.spin(t, (x, y, z), [(0, 1.0), (.9, 1.0), (.95, 1.7)], 14); c.box(t, (x, y+1.9, z), (3.2, 1.9, 3.0)); c.bar(t, (x-2.4, y+2.0, z), (x+2.4, y+2.0, z), .3, n=8); c.bar(t, (x, y+2.9, z), (x, y+3.5, z), .25, n=6); [c.loft([np.stack([x+np.cos(q)*r, y+3.9+np.sin(q)*r, np.full(14, z+w*d)], 1) for d, r in ((.1, .25), (.25, 1.0), (.5, 1.25), (.56, 1.2), (.3, .2))], 'radar3') for q in [np.arange(14)/14*2*math.pi]]
        # the funnel: rounded, leaning back a little, with its pipes inside a raked cap
        f = 'funnel'; oval = lambda w, d, x, z, n=20: [(x+w*np.sign(math.cos(a))*abs(math.cos(a))**.6, z+d*np.sign(math.sin(a))*abs(math.sin(a))**.6) for a in np.arange(n)/n*2*math.pi]
        ring = lambda w, d, y, z, tilt=0: np.array([[x, y+(q-z)*tilt, q] for x, q in oval(w, d, 21.1, z)]); c.loft([ring(2.75, 6.0, 25.9, 10.3), ring(2.6, 5.7, 31.5, 10.7), ring(2.5, 5.5, 34.6, 11.0, -.06)], f); c.loft([ring(2.5, 5.5, 34.4, 11.0, -.06), ring(2.95, 6.0, 35.0, 11.1, -.06), ring(2.95, 6.0, 36.3, 11.2, -.06), ring(2.6, 5.65, 36.3, 11.2, -.06), ring(2.5, 5.5, 35.0, 11.1, -.06)], f+'.cap')
        for z, r in ((7.3, .85), (9.3, .85), (11.3, .85), (13.3, .85), (15.1, .6)): c.spin(f+'.cap', (21.1, 34.4, z), [(0, r), (2.5-(z-11)*.06, r), (2.5-(z-11)*.06, r*.82), (1.4, r*.8)], 12)
        slab('floors', oval(3.5, 6.9, 21.1, 10.6), 31.2, 31.36); rail([(x, z) for x, z in oval(3.4, 6.8, 21.1, 10.6, 14)]+[oval(3.4, 6.8, 21.1, 10.6, 14)[0]], 31.36)
        for x, z in ((17.9, 8), (17.9, 13), (24.3, 8), (24.3, 13)): c.spin(t, (x, 31.36, z), [(0, .2), (.9, .2)], 6); c.lathe('lamps', (x, 32.7, z), [(-.55, .2), (-.45, .6), (.5, .68), (.55, .6)], 12)      # searchlights
        for z in (5.1, 16.6): c.bar(f, (23.2, 25.9, z), (22.8, 36.9, z+.5), .22, n=7)
        # a mast on three legs, with two floors, yards and the radars
        m = 'mast'; X, Z = 20.8, -5.; c.bar(m, (X, 32.3, Z), (X, 47.4, Z), .42, .30, 10); [c.bar(m, (X+s*2.1, 32.3, Z+3.4), (X+s*.2, 44.0, Z+.2), .27, .2, 8) for s in (-1, 1)]; [c.bar(m, (X-1.6+.16*i, 35+i*2.2, Z+2.6-.5*i), (X+1.6-.16*i, 35+i*2.2, Z+2.6-.5*i), .1, n=5) for i in range(4)]
        for y, w in ((38.6, 1.9), (43.6, 1.5)): slab('floors', oval(w, w, X, Z-.2, 12), y, y+.16); rail([(a, b) for a, b in oval(w-.1, w-.1, X, Z-.2, 8)]+[oval(w-.1, w-.1, X, Z-.2, 8)[0]], y+.16, 1.0)
        for y, w in ((40.9, 6.2), (45.6, 4.0)): c.bar(m, (X-w, y, Z), (X+w, y, Z), .10, n=6); [c.bar(m, (X+s*w*k, y, Z), (X+s*w*k, y+1.5, Z), .05, n=4) for s in (-1, 1) for k in (.55, 1)]; [rod('rails', (X+s*w*.9, y, Z), (X+s*3.4, 32.5, Z+1.5), .025, n=3) for s in (-1, 1)]
        c.lattice(m, (21.1, 36.2, 14.4), 4.2, 1.3, .6, 3, .07); c.bar(m, (X, 48.9, Z), (X, 50.1, Z), .08, .04, 5)
        r = 'radar'; y0, y1, w, D = 46.9, 49.1, 3.3, .55; P = lambda u, y: (X+w*u, y, Z-.55+D*u*u)
        for y in np.linspace(y0, y1, 5): [c.bar(r, P(a, y), P(b, y), .05, n=3) for a, b in zip(np.linspace(-1, 1, 7)[:-1], np.linspace(-1, 1, 7)[1:])]
        for u in np.linspace(-1, 1, 11): c.bar(r, P(u, y0), P(u, y1), .045, n=3)
        c.bar(r, (X, 47.3, Z), (X, 48.8, Z), .2, n=6); c.bar(r, (X-2, 47.5, Z-.3), (X+2, 47.5, Z-.3), .1, n=4); c.moves(r, hinge=[[X, 0, Z], [X, 1, Z]], control='spin', gain=1)
        r = 'radar2'; q = np.arange(18)/18*2*math.pi; c.loft([np.stack([21.1+np.cos(q)*k, 41.9+np.sin(q)*k*.8, np.full(18, 14.4+d)], 1) for d, k in ((-.35, .2), (-.3, 1.2), (.1, 2.0), (.18, 2.0), (-.1, 1.1), (-.18, .15))], r); c.bar(r, (21.1, 41.9, 14.3), (21.1, 41.9, 15.9), .07, n=5); c.moves(r, hinge=[[21.1, 0, 14.4], [21.1, 1, 14.4]], control='spin', gain=-.7)
        # a crane behind the tower, air pipes, ladders, and rafts stowed on the walls
        c.spin('crane', (23.6, TOP, 26), [(0, .9), (4.6, .7), (4.7, .95), (5.3, .95)], 12); A, B = vec(23.6, 22.2, 26), vec(31.5, 30.5, 28.5); [rod('crane', A+[0, a, b], B+[0, a*.4, b*.4], .11, .08, 5) for a, b in ((.7, 0), (-.3, .55), (-.3, -.55))]; [rod('crane', A+(B-A)*i/6+[0, .7, 0], A+(B-A)*(i+.5)/6+[0, -.3, s*.5], .05, n=3) for i in range(6) for s in (-1, 1)]; rod('rails', B, B-[0, 11, 0], .04, n=3); c.box('crane', B-[0, 11.3, 0], (.5, .8, .5))
        for x, y, z in ((19.2, 25.92, 5.0), (23.4, 25.92, 4.2), (18.9, 21.42, 20.6), (23.6, 21.42, -20.4)): c.spin(t, (x, y, z), [(0, .28), (1.2, .28), (1.25, .62), (1.55, .55), (1.7, .2)], 10)
        for x, z, y0, y1 in ((17.35, 12, 17, 21.2), (17.65, -8, 21.4, 25.7), (24.75, 0, 21.4, 25.7)): [rod('rails', (x, y0, z+d), (x, y1+1, z+d), .04, n=3) for d in (-.25, .25)]; [rod('rails', (x, y, z-.25), (x, y, z+.25), .03, n=3) for y in np.arange(y0+.3, y1, .6)]
        for s, x in ((-1, 17.5), (1, 24.7)):
            for z in (-13, -10.6, -.4, 2, 15): c.lathe('rafts', (x+s*.22, 24.2, z), [(-.95, .12), (-.85, .28), (.85, .28), (.95, .12)], 8, ey=2.0)
    off = c.off[0][0]; here = c.focus[-1][0]
    def fine(x, y, z):
        X = x-off
        if y > TOP-1.2 and abs(X) < HALF+.1 and y < TOP+.3: return 1.5
        if X > 16 and y > TOP: return 1.2
        return .2 if y < -1.2 else .15 if abs(X) < 14 and 8 < y < 16 and -87 < z < 95 else .8
    c.focus[-1] = (here, fine); return c

def carrier_paint(p, L):
    names = lambda *q: [L(n)[0] for n in q]; m = sum(names('hullA', 'hullB', 'hullC')); _, x, y, z = L('hullA'); rng = np.random.default_rng(5); W = (232, 234, 232)
    p.put(SHIP, m, MATTE); p.put((112, 44, 38), m*p.aa(-1.0-y)); p.put((34, 36, 40), m*p.aa(.8-np.abs(y+.2))); lines(p, m*(y > 1), y, 2.6, .07, .20); lines(p, m*(y > 1), z, 9.2, .07, .14); p.put(DECK, m*(p.ny > .8)*(y > 5), MATTE)
    side = m*(np.abs(p.nx) > .5); hole = lambda h, a, b: p.put((32, 40, 48), side*p.aa(.24-np.hypot(((z/3.1+.5) % 1-.5)*3.1, y-h))*(z > a)*(z < b)); hole(4.5, -98, 104); hole(6.2, -90, 100); hole(9.4, -108, FRONT-1)
    for s in (-1, 1): p.decal(NUMBER, -106, -96, 5.6, 10.8, (226, 230, 232), side*(np.sign(p.nx) == s), z, y, flip=s > 0)
    for a in rng.uniform(-110, 110, 52): h = rng.uniform(1.5, 5); w = rng.uniform(.12, .4); p.put((104, 72, 54), side*.34*np.clip(1-np.abs(z-a)/w, 0, 1)*np.clip((6.8-y)/h, 0, 1)*(y < 6.8)*(y > .6))
    back = m*(p.nz > .5); p.decal(NUMBER, -2.5, 2.5, 3.0, 7.0, (226, 230, 232), back*(z > 110), x, y)
    for q in ('ledge', 'frame', 'gallery', 'tubs', 'base', 'tower', 'funnel', 'ball', 'rails', 'boats', 'crane'): p.put(SHIP, L(q)[0], MATTE)
    d = L('door')[0]; p.put((92, 102, 110), d, MATTE); lines(p, d, y, .44, .06, .42); p.put(INSIDE, L('hangar')[0], MATTE); lines(p, L('hangar')[0], z, BAY, .5, .35); p.put((58, 66, 72), L('hangar')[0]*p.aa(.35-np.abs(y-12.4)))
    # the flight deck
    t = sum(names('deckA', 'deckB', 'deckC'))*1.; top = t*(p.ny > .5); p.put(SHIP, t, MATTE); p.put(DECK, top, MATTE); n = np.sin(x*3.1+np.sin(z*.37)*2)*np.sin(z*2.3+np.sin(x*.9)*2); p.C *= (1+.035*n*top)[..., None]
    lines(p, top, z, 1.52, .05, .16); lines(p, top, x, 7.6, .05, .14, 3.8); lines(p, top, z, 24.4, .22, .45, 6)
    dots = np.hypot(((x/3.05+.5) % 1-.5)*3.05, ((z/3.05+.5) % 1-.5)*3.05); p.put((44, 48, 52), top*p.aa(.13-dots)*.8)
    run = np.exp(-((x-.2)/2.6)**2)*np.exp(-((z-70)/28)**2); streak = .5+.5*np.sin(x*5.3+np.sin(z*.05)*3)*np.sin(x*2.1+1); p.put((38, 40, 43), top*np.clip(run*(.35+.6*streak), 0, .72)); p.put((48, 50, 52), top*.5*np.exp(-((np.abs(x)-1.35)/.45)**2)*(z < -20))
    edge = half(z)-np.abs(x); p.put(W, top*p.aa(.22-np.abs(edge-1.15))); p.put(W, top*p.aa(.24-np.abs(x))*((z/9.15) % 1 < .62)*(z > -24)*(z < 119)); p.put((206, 66, 48), top*p.aa(.16-np.abs(x-13.3))*((z/3) % 1 < .62)*(np.abs(z) < 46))      # don't park beyond this line: the tower is close
    p.put(W, top*(z > 121.2)*(z < 125.4)*((x/2.0) % 1 < .5)*(np.abs(x) < 13)); p.put(W, top*p.aa(.2-np.abs(z-119.6))*(np.abs(x) < 13.6)); p.put((226, 178, 52), top*(np.abs(x) > 12.1)*(np.abs(x) < 13.1)*np.isin(np.round(z/10)*10, WIRES)*(np.abs(z-np.round(z/10)*10) < .7))
    slot = top*(z < TRACK[0]+2)*(z > TRACK[1]-2); p.put((226, 178, 52), slot*p.aa(.12-np.abs(np.abs(x)-.75))); p.put((30, 32, 35), slot*p.aa(.16-np.abs(x))); p.put((96, 102, 106), slot*p.aa(.10-np.abs(np.abs(x)-.34)), METAL); p.put(W, top*p.aa(.16-np.abs(z-TRACK[0]-3.2))*(np.abs(x) < 7))
    cx, cz, a, b = -6, 2, 6.4, 7.4; q = np.maximum(np.abs(x-cx)-a, np.abs(z-cz)-b); p.put((40, 43, 46), top*p.aa(.10-np.abs(q))); p.C *= (1-.07*top*p.aa(-q))[..., None]; p.put((226, 178, 52), top*p.aa(.14-np.abs(q+.45))*(np.maximum(np.abs(np.abs(x-cx)-a), np.abs(np.abs(z-cz)-b)) < 3.0))     # the lift in the middle
    p.decal(NUMBER, -7, 7, 103, 116, W, top*(z < -100), x, -z)
    m = L('lift')[0]; up = m*(p.ny > .5); p.put(SHIP, m, MATTE); p.put(DECK, up, MATTE); lines(p, up, z, 1.52, .05, .16)
    for x0, x1, z0, z1 in EXTRA[:2]: q = -np.maximum(np.abs(x-(x0+x1)/2)-(x1-x0)/2, np.abs(z-(z0+z1)/2)-(z1-z0)/2); p.put((226, 178, 52), up*p.aa(.16-np.abs(q-.5))*(q > 0)*(((x+z)/1.6) % 1 < .5))
    # everything else
    b = L('base')[0]; lines(p, b*(p.ny < .5), y, 2.6, .07, .2); lines(p, b*(p.ny < .5), z, 9.2, .07, .14); p.put(DECK, b*(p.ny > .8), MATTE); p.put(DECK, L('gallery')[0]*(p.ny > .8), MATTE); p.put(DARK, L('guns')[0], METAL); p.put((86, 96, 105), L('turrets')[0], MATTE); p.put(DARK, L('turrets')[0]*(np.abs(z) > 44.6), METAL); p.put((196, 200, 202), L('rafts')[0], MATTE); p.put((64, 70, 76), L('mast')[0], MATTE)
    p.put((88, 96, 102), L('radar')[0], METAL); p.put((206, 210, 212), L('radar2')[0], MATTE); p.put((186, 192, 196), L('radar3')[0], MATTE); p.put((128, 136, 142), L('rails')[0], MATTE); p.put(DARK, L('chain')[0], METAL); p.put(SHIP, L('floors')[0], MATTE); p.put(DECK, L('floors')[0]*(p.ny > .8), MATTE); p.put((90, 100, 108), L('screen')[0], MATTE); p.put(CANVAS, L('canvas')[0], MATTE); p.put((210, 214, 216), L('boats')[0]*(p.ny > .8), MATTE); p.put((40, 44, 48), L('lamps')[0], MATTE); p.put((228, 232, 226), L('lamps')[0]*(np.abs(p.nz) > .8), GLASS)
    m, x, y, z = L('tower'); lines(p, m*(p.ny < .5), y, 2.9, .06, .18, 2.3); p.put(DARK, m*(p.ny > .8), MATTE); wall = m*(np.abs(p.ny) < .5); q = np.where(np.abs(p.nx) > .8, z+8.5, x-21.1); glass = lambda d, k: p.glass(d, k, .07, (132, 140, 146), (70, 92, 108))
    glass(np.minimum(.62-np.abs(((q/1.5+.5) % 1-.5)*1.5), .50-np.abs(y-31.0)), wall*(y > 29.3)*(y < 32.1)*(z < -3.6)*(x > 17)); glass(np.minimum(.55-np.abs(((q/2.1+.5) % 1-.5)*2.1), .42-np.abs(y-27.7)), wall*(y > 26.2)*(y < 28.9)*(z < 3.1)*(x > 17.2))
    glass(np.minimum(.8-np.abs(((z-8)/1.86+.5) % 1-.5)*1.86, .62-np.abs(y-28.6)), wall*(x < 16.5)*(z > 5.2)*(z < 10.8)*(y > 26.9)); k = wall*(y < 25.6)*(z < 23.5); rowy = np.minimum(np.abs(y-19.6), np.abs(y-23.9)); p.put((34, 42, 50), k*p.aa(.23-np.hypot(((q/3.2+.5) % 1-.5)*3.2, rowy))*(np.abs(z) < 18))
    for a in (-15.4, -3, 14.4):
        for h in (18.2, 22.6): d = np.minimum(.5-np.abs(z-a), 1.05-np.abs(y-h)); p.put((118, 126, 132), k*(np.abs(p.nx) > .7)*p.aa(d+.1)); p.put((58, 64, 70), k*(np.abs(p.nx) > .7)*p.aa(d))
    for s in (-1, 1): p.decal(NUMBER, 5.4, 11.8, 21.6, 25.5, W, k*(np.sign(p.nx) == s)*(np.abs(p.nx) > .7), z, y, flip=s > 0)
    f, x, y, z = L('funnel'); lines(p, f, y, 2.4, .06, .2); p.put((214, 168, 52), f*p.aa(.6-np.abs(y-33.0))); p.put((32, 34, 37), L('funnel.cap')[0], MATTE); p.put((28, 30, 33), L('wires')[0], METAL); p.put((206, 66, 48), L('shoe')[0], METAL)
    m, x, y, z = L('ball'); p.put((30, 34, 38), m, MATTE); p.put((236, 196, 72), m*(p.nz > .7)*p.aa(.34-np.maximum(np.abs(x+18.7)-.1, np.abs(y-18.6)-.0)), GLASS); p.put((70, 200, 120), m*(p.nz > .7)*(np.abs(x+18.7) > .8)*p.aa(.13-np.abs(y-18.6))*(((x+18.7)/.42) % 1 < .6), GLASS)

SETS = dict(carrier=(carrier, wrap(carrier_paint), 2048, 4.))
