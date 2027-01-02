"""Writes today's plane in the same file format as every other aircraft: assets/aircraft/classic.json and .bin.gz."""
import gzip, json, numpy as np
ABOUT=dict(id='classic', name='Trainer',
 parts=dict(
  ailL=dict(hinge=[[-5.04,1.126,.229],[-2.94,1.067,.387]],control='roll',gain=.34), ailR=dict(hinge=[[2.94,1.067,.387],[5.04,1.126,.229]],control='roll',gain=-.34),
  flapL=dict(hinge=[[-2.9,1.066,.398],[-.66,1.004,.398]],control='flap',gain=1), flapR=dict(hinge=[[.66,1.004,.398],[2.9,1.066,.398]],control='flap',gain=1),
  elev=dict(hinge=[[-1.7,.235,4.62],[1.7,.235,4.62]],control='pitch',gain=-.38), rud=dict(hinge=[[0,.24,4.37],[0,1.82,4.91]],control='yaw',gain=.4),
  cabinC={'with':'cabin'}, nose_in={'with':'nose'}),
 props=[dict(part='prop',c=[0,-.08,-3.2],r=1,blades=2,turn=1)],
 lights=[dict(kind='nav',p=[-5.56,1.13,-.45],c=[1,.05,.03]), dict(kind='nav',p=[5.56,1.13,-.45],c=[.05,1,.2]), dict(kind='beacon',p=[0,1.9,4.9],c=[1,.08,.04]),
  dict(kind='strobe',p=[-5.6,1.14,-.3],c=[1,1,1]), dict(kind='strobe',p=[5.6,1.14,-.3],c=[1,1,1])],
 hide=['cabinC','tail','gear*','stab','elev','fin','rud'], eye=[-.2,.74,.24], cockpit='built-in', format=2, scale=1/5000)
def write(vtx, idx, ranges, out='assets/aircraft/classic'):
    """vtx: 16 bytes a vertex (int16 xyz and part, int8 normal, uint16 uv); idx: uint16, sorted by part; ranges: part -> [first, count]"""
    p=np.frombuffer(vtx,'<i2').reshape(-1,8)[:,:3]/5000; raw=vtx+idx; raw+=b'\0'*(-len(raw)%4)
    about=dict(ABOUT, lods=[dict(nv=len(p),nt=len(idx)//6,ranges=ranges,offset=0)], size=np.ptp(p,0).round(3).tolist(), min=p.min(0).round(3).tolist(), max=p.max(0).round(3).tolist())
    open(out+'.bin.gz','wb').write(gzip.compress(raw,9,mtime=0)); json.dump(about,open(out+'.json','w'),separators=(',',':'))
