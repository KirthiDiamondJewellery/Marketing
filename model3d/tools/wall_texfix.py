"""Pixel-level repaint of baked-black patches inside wall triangles of one plane.
usage: texfix.py in.glb out.glb axis pos sign lo1,hi1 lo2,hi2  (sign = direction the face looks)"""
import sys,json,struct,io,numpy as np
sys.path.insert(0,'/tmp/claude-0/-home-user-Kirthi/faf36dbd-5653-5766-9b53-830c112cca9f/scratchpad/wallcheck'); import glb
from PIL import Image,ImageDraw,ImageFilter
src,dst,ax,pos,sgn,r1,r2=sys.argv[1:8]; k=0 if ax=='x' else 2; o=2 if k==0 else 0; pos=float(pos); sgn=float(sgn)
r1=list(map(float,r1.split(','))); r2=list(map(float,r2.split(',')))
raw=open(src,'rb').read(); n=struct.unpack('<I',raw[12:16])[0]; j=json.loads(raw[20:20+n]); bl=struct.unpack('<I',raw[20+n:24+n])[0]; bin_=bytearray(raw[28+n:28+n+bl])
nd=[x for x in j['nodes'] if x['name'].startswith('wall__')][0]; t=np.array(nd.get('translation',[0,0,0])); sc=np.array(nd.get('scale',[1,1,1]))
mesh=j['meshes'][nd['mesh']]; pr=[p for p in mesh['primitives'] if j['materials'][p['material']]['name'].endswith('_arch')][0]
tex=j['materials'][pr['material']]['pbrMetallicRoughness']['baseColorTexture']['index']; imi=j['textures'][tex]['source']; bv=j['bufferViews'][j['images'][imi]['bufferView']]
Aimg=Image.open(io.BytesIO(bytes(bin_[bv.get('byteOffset',0):bv.get('byteOffset',0)+bv['byteLength']]))).convert('RGB'); A=np.asarray(Aimg).astype(float); H,W,_=A.shape
T=(glb.acc(j,bin_,pr['attributes']['POSITION'])*sc+t)[glb.acc(j,bin_,pr['indices']).astype(int).reshape(-1,3)]
U=glb.acc(j,bin_,pr['attributes']['TEXCOORD_0'])[glb.acc(j,bin_,pr['indices']).astype(int).reshape(-1,3)]
nr=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); nr/=np.maximum(np.linalg.norm(nr,axis=1)[:,None],1e-12); c=T.mean(1)
sel=(np.abs(T[:,:,k]-pos).max(1)<0.012)&(nr[:,k]*sgn>0.95)&(c[:,o]>r1[0])&(c[:,o]<r1[1])&(c[:,1]>r2[0])&(c[:,1]<r2[1])
mask=Image.new('L',(W,H),0); d=ImageDraw.Draw(mask)
for q in np.where(sel)[0]: d.polygon([(U[q,i,0]*W,U[q,i,1]*H) for i in range(3)],fill=255)
m=np.asarray(mask)>0; lum=A.mean(2)
ref=np.percentile(lum[m],85); good=m&(lum>0.7*ref); colour=np.median(A[good],0)
good=m&(lum>0.88*ref); bad=m&~good
from scipy import ndimage
num=np.stack([ndimage.gaussian_filter(A[:,:,c]*good,25) for c in range(3)],2); den=ndimage.gaussian_filter(good.astype(float),25)[:,:,None]
fillc=np.where(den>1e-3,num/np.maximum(den,1e-6),colour)
soft=np.asarray(Image.fromarray((bad*255).astype(np.uint8)).filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(2.5)))/255.0
soft*=m
out=A*(1-soft[:,:,None])+fillc*soft[:,:,None]
print('tris',sel.sum(),'texels',m.sum(),'bad',bad.sum(),'colour',colour.round(1))
buf=io.BytesIO(); Image.fromarray(np.clip(out,0,255).astype(np.uint8)).save(buf,'JPEG',quality=90); jpg=buf.getvalue()
while len(bin_)%4: bin_.append(0)
off=len(bin_); bin_.extend(jpg); j['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':len(jpg)}); j['images'][imi]['bufferView']=len(j['bufferViews'])-1
while len(bin_)%4: bin_.append(0)
j['buffers'][0]['byteLength']=len(bin_)
js=json.dumps(j,separators=(',',':')).encode()
while len(js)%4: js+=b' '
open(dst,'wb').write(struct.pack('<4sII',b'glTF',2,28+len(js)+len(bin_))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(bin_),b'BIN\x00')+bytes(bin_))
