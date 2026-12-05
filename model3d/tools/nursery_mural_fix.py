import sys,json,struct,io,numpy as np
sys.path.insert(0,'/tmp/claude-0/-home-user-Kirthi/faf36dbd-5653-5766-9b53-830c112cca9f/scratchpad/wallcheck'); import glb
from PIL import Image, ImageFilter
SRC,MURAL,OUT,TEXOUT=sys.argv[1:5]
raw=open(SRC,'rb').read()
n=struct.unpack('<I',raw[12:16])[0]; j=json.loads(raw[20:20+n]); bin_=bytearray(raw[20+n+8:20+n+8+struct.unpack('<I',raw[20+n:24+n])[0]])
ni=[i for i,nd in enumerate(j['nodes']) if nd['name']=='wall__bedroom_1'][0]; nd=j['nodes'][ni]
t=np.array(nd['translation']); sc=nd['scale'][0]; assert 'rotation' not in nd
mesh=j['meshes'][nd['mesh']]
pi=[k for k,p in enumerate(mesh['primitives']) if j['materials'][p['material']]['name']=='mat_bedroom_1_arch'][0]; pr=mesh['primitives'][pi]
L=glb.acc(j,bin_,pr['attributes']['POSITION']); I=glb.acc(j,bin_,pr['indices']).astype(np.int64).reshape(-1,3)
Wp=L*sc+t; T=Wp[I]
nrm=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); a=np.linalg.norm(nrm,axis=1); nrm/=np.maximum(a[:,None],1e-12)
up=np.array([0,1,0.])
WALLS=[('S',2,0.28,-1),('N',2,-3.05,1),('W',0,-7.86,1)]
PPM=1024/2.95; Y0=0.0
sel_all=np.zeros(len(T),bool); rows=[]; newT=[]; newUV=[]
for r,(name,k,pos,sgn) in enumerate(WALLS):
    sel=(np.abs(T[:,:,k]-pos).max(1)<0.05)&(nrm[:,k]*sgn>0.9)&(T[:,:,1].max(1)>0.93)&~sel_all
    sel_all|=sel
    nin=np.zeros(3); nin[k]=sgn; view=-nin; right=np.cross(view,up)
    u=T[sel]@right; u0,u1=u.min(),u.max(); Lw=u1-u0
    uv=np.zeros(T[sel].shape[:2]+(2,))
    uv[...,0]=(u-u0)*PPM/2048
    uv[...,1]=(r*1024+(2.95-T[sel][:,:,1])*PPM)/4096
    newT.append(I[sel]); newUV.append(uv); rows.append((name,Lw,sel.sum()))
print(rows)
# ---- texture
M=Image.open(MURAL).convert('RGB'); MW,MH=M.size
cream=np.asarray(M.crop((40,40,400,200))).reshape(-1,3).mean(0)
tex=Image.new('RGB',(2048,4096),tuple(int(c) for c in cream))
def strip(parts,H):
    s=H/MH; ims=[]
    for x0,x1,mir in parts:
        c=M.crop((int(x0*MW),0,int(x1*MW),MH)); c=c.transpose(Image.FLIP_LEFT_RIGHT) if mir else c
        ims.append(c.resize((max(1,int(c.width*s)),H),Image.LANCZOS))
    w=sum(i.width for i in ims); out=Image.new('RGB',(w,H))
    x=0
    for i in ims: out.paste(i,(x,0)); x+=i.width
    return out
DADO=0.93; TOP=2.90
Hm=int((TOP-DADO)*PPM)
for r,(name,Lw,_) in enumerate(rows):
    wpx=int(Lw*PPM)+2
    if name=='S':  # hero: full scene, width fit, crop sky from top
        s=strip([(0,1,False)],int(wpx/2)); s=s.resize((wpx,int(wpx/2)),Image.LANCZOS); s=s.crop((0,s.height-Hm,wpx,s.height))
    elif name=='N':
        s=strip([(0.71,1.0,True),(0.0,0.36,False),(0.71,1.0,False)],Hm); s=s.resize((wpx,Hm),Image.LANCZOS)
    else:
        s=strip([(0.0,0.36,True),(0.71,1.0,False)],Hm); s=s.resize((wpx,Hm),Image.LANCZOS)
    A=np.asarray(s).astype(float)
    # fade lowest 150 mm into cream, light paper grain, 2700K-ish warm shading with gentle vertical gradient
    fh=int(0.15*PPM); f=np.ones(Hm); f[-fh:]=np.linspace(1,0,fh)**1.3
    A=A*f[:,None,None]+cream*(1-f[:,None,None])
    rng=np.random.default_rng(r); A+=rng.normal(0,2.2,A.shape[:2])[:,:,None]
    yy=TOP-np.arange(Hm)/PPM
    shade=(0.80+0.08*(yy-DADO)/(TOP-DADO))[:,None,None]*np.array([1.0,0.93,0.81])
    A=np.clip(A*shade,0,255).astype(np.uint8)
    y_top=r*1024+int((2.95-TOP)*PPM)
    tex.paste(Image.fromarray(A),(0,y_top))
    # cream below dado (hidden behind wainscot) with same shading
    below=Image.new('RGB',(wpx,1024-(y_top-r*1024)-Hm),tuple(int(c) for c in cream*np.array([0.8,0.74,0.65])))
    tex.paste(below,(0,y_top+Hm))
tex.save(TEXOUT,quality=86)
jpg=open(TEXOUT,'rb').read()
# ---- write geometry
keep=I[~sel_all]
NI=np.concatenate(newT); NUV=np.concatenate(newUV).reshape(-1,2).astype(np.float32)
NP=L[NI.reshape(-1)].astype(np.float32)
def add(data,target=None):
    while len(bin_)%4: bin_.append(0)
    off=len(bin_); bin_.extend(data); bv={'buffer':0,'byteOffset':off,'byteLength':len(data)}
    if target: bv['target']=target
    j['bufferViews'].append(bv); return len(j['bufferViews'])-1
def accn(bv,ct,cnt,typ,**kw):
    d={'bufferView':bv,'componentType':ct,'count':cnt,'type':typ}; d.update(kw); j['accessors'].append(d); return len(j['accessors'])-1
pr['indices']=accn(add(keep.astype(np.uint32).tobytes(),34963),5125,keep.size,'SCALAR')
pos=accn(add(NP.tobytes(),34962),5126,len(NP),'VEC3',min=NP.min(0).tolist(),max=NP.max(0).tolist())
uv=accn(add(NUV.tobytes(),34962),5126,len(NUV),'VEC2')
idx=accn(add(np.arange(len(NP),dtype=np.uint32).tobytes(),34963),5125,len(NP),'SCALAR')
j['images'].append({'name':'mural_bedroom_1','mimeType':'image/jpeg','bufferView':add(jpg)})
j['textures'].append({'source':len(j['images'])-1,'sampler':0})
mat=json.loads(json.dumps(j['materials'][pr['material']])); mat['name']='mat_bedroom_1_mural'; mat['pbrMetallicRoughness']['baseColorTexture']={'index':len(j['textures'])-1}
j['materials'].append(mat)
mesh['primitives'].append({'attributes':{'POSITION':pos,'TEXCOORD_0':uv},'indices':idx,'material':len(j['materials'])-1})
while len(bin_)%4: bin_.append(0)
j['buffers'][0]['byteLength']=len(bin_)
js=json.dumps(j,separators=(',',':')).encode()
while len(js)%4: js+=b' '
out=struct.pack('<4sII',b'glTF',2,12+8+len(js)+8+len(bin_))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(bin_),b'BIN\x00')+bytes(bin_)
open(OUT,'wb').write(out); print('wrote',len(out),'removed tris',sel_all.sum(),'new verts',len(NP))
