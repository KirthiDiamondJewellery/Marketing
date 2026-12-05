"""Add the missing room-facing side of a wall: duplicate wall triangles lying in a plane, nudge them 4 mm toward the room,
flip them to face the room, and texture them with the room's own lit plaster colour.
usage: addface.py in.glb out.glb axis pos sign lo1,hi1 lo2,hi2   (axis x|z; sign = direction the NEW face looks; ranges: other horizontal axis, y)"""
import sys,json,struct,io,numpy as np
sys.path.insert(0,'/tmp/claude-0/-home-user-Kirthi/faf36dbd-5653-5766-9b53-830c112cca9f/scratchpad/wallcheck'); import glb
from PIL import Image
src,dst,ax,pos,sgn,r1,r2=sys.argv[1:8]; k=0 if ax=='x' else 2; o=2 if k==0 else 0; pos=float(pos); sgn=float(sgn)
r1=list(map(float,r1.split(','))); r2=list(map(float,r2.split(',')))
raw=open(src,'rb').read(); n=struct.unpack('<I',raw[12:16])[0]; j=json.loads(raw[20:20+n]); bl=struct.unpack('<I',raw[20+n:24+n])[0]; bin_=bytearray(raw[28+n:28+n+bl])
nd=[x for x in j['nodes'] if x['name'].startswith('wall__')][0]; t=np.array(nd.get('translation',[0,0,0])); sc=np.array(nd.get('scale',[1,1,1]))
mesh=j['meshes'][nd['mesh']]; pr=[p for p in mesh['primitives'] if j['materials'][p['material']]['name'].endswith('_arch')][0]
tex=j['materials'][pr['material']]['pbrMetallicRoughness']['baseColorTexture']['index']; bv=j['bufferViews'][j['images'][j['textures'][tex]['source']]['bufferView']]
A=np.asarray(Image.open(io.BytesIO(bytes(bin_[bv.get('byteOffset',0):bv.get('byteOffset',0)+bv['byteLength']]))).convert('RGB')).astype(float); H,W,_=A.shape
Lq=glb.acc(j,bin_,pr['attributes']['POSITION']); Lw=Lq*sc+t; UV=glb.acc(j,bin_,pr['attributes']['TEXCOORD_0']); I=glb.acc(j,bin_,pr['indices']).astype(int).reshape(-1,3)
T=Lw[I]; U=UV[I]; nr=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); a=np.linalg.norm(nr,axis=1); nr/=np.maximum(a[:,None],1e-12)
inplane=(np.abs(T[:,:,k]-pos).max(1)<0.012)&(np.abs(nr[:,k])>0.95)
c=T.mean(1); sel=inplane&(c[:,o]>r1[0])&(c[:,o]<r1[1])&(c[:,1]>r2[0])&(c[:,1]<r2[1])
# room plaster: vertical arch tris facing the same way as the new face (sgn), lit, pick median-ish texel
cand=(np.abs(nr[:,1])<0.2)&(nr[:,k]*sgn>0.95)&~sel&(a>1e-4)
cu=U[cand].mean(1); cols=A[np.clip((cu[:,1]*H).astype(int),0,H-1),np.clip((cu[:,0]*W).astype(int),0,W-1)]; lum=cols.mean(1)
ok=lum>np.percentile(lum,50); idx=np.where(cand)[0][ok]; med=np.median(cols[ok],0); best=idx[np.argmin(np.linalg.norm(cols[ok]-med,axis=1))]
uvc=U[best].mean(0); print('faces',sel.sum(),'colour',med.round(1),'uv',uvc.round(4))
NT=T[sel][:,::-1,:].copy(); NT[:,:,k]+=0.004*sgn
NL=((NT.reshape(-1,3)-t)/sc).astype(np.float32); NUV=np.tile(uvc,(len(NL),1)).astype(np.float32)
def add(data,target=None):
    while len(bin_)%4: bin_.append(0)
    off=len(bin_); bin_.extend(data); d={'buffer':0,'byteOffset':off,'byteLength':len(data)}
    if target: d['target']=target
    j['bufferViews'].append(d); return len(j['bufferViews'])-1
def accn(bv,ct,cnt,typ,**kw):
    d={'bufferView':bv,'componentType':ct,'count':cnt,'type':typ}; d.update(kw); j['accessors'].append(d); return len(j['accessors'])-1
p=accn(add(NL.tobytes(),34962),5126,len(NL),'VEC3',min=NL.min(0).tolist(),max=NL.max(0).tolist())
u=accn(add(NUV.tobytes(),34962),5126,len(NL),'VEC2')
ix=accn(add(np.arange(len(NL),dtype=np.uint32).tobytes(),34963),5125,len(NL),'SCALAR')
mesh['primitives'].append({'attributes':{'POSITION':p,'TEXCOORD_0':u},'indices':ix,'material':pr['material']})
while len(bin_)%4: bin_.append(0)
j['buffers'][0]['byteLength']=len(bin_)
js=json.dumps(j,separators=(',',':')).encode()
while len(js)%4: js+=b' '
open(dst,'wb').write(struct.pack('<4sII',b'glTF',2,28+len(js)+len(bin_))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(bin_),b'BIN\x00')+bytes(bin_))
