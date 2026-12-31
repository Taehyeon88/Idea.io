"""paint the flat colour map: rasterise canonical positions into UV space, then colour by garment fields"""
import numpy as np,garment,json
from PIL import Image,ImageFilter
SS=4096
d=np.load('s1.npz',allow_pickle=True); s=np.load('s2.npz'); names=[str(n) for n in d['names']]; V=s['vc']; W=s['W']; sc=dict(head=s['headc'],E=s['E']); spec=json.load(open('spec.json')); O,K=spec['outfit'],spec['colors']; uv=np.load('uv.npz')['uv']; F=d['faces']
aw=garment.s_aw(W,names); fing=sum(W[:,i] for i,n in enumerate(names) if n.split('_')[0] in('index','middle','ring','pinky','thumb'))
tip=sum(W[:,i] for i,n in enumerate(names) if n[:-2] in('index_2','middle_2','ring_2','pinky_2','index_3','middle_3','ring_3','pinky_3','thumb_2','thumb_3'))
if O['finger_lines']: tip=sum(W[:,i] for i,n in enumerate(names) if n[:-2] in('index_3','middle_3','ring_3','pinky_3','thumb_3'))      # fingers wrapped down to the last joint
A=np.column_stack([V,aw,fing,tip,garment.smooth_aw(aw,s['E'])]); P=np.zeros((SS,SS,7),np.float32); hit=np.zeros((SS,SS),np.uint8)
l=0
for f in F:
    n=int((f>=0).sum()); U=uv[l:l+n]*SS; l+=n; idx=f[:n]
    for tri in ([0,1,2],[0,2,3]) if n==4 else ([0,1,2],):
        a,b,c=U[tri]; x0,y0=np.floor(np.minimum(np.minimum(a,b),c)-1).astype(int); x1,y1=np.ceil(np.maximum(np.maximum(a,b),c)+1).astype(int)
        x0,y0=max(x0,0),max(y0,0); x1,y1=min(x1,SS-1),min(y1,SS-1)
        X,Y=np.meshgrid(np.arange(x0,x1+1)+.5,np.arange(y0,y1+1)+.5); D=(b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
        if abs(D)<1e-9: continue
        w1=((X-a[0])*(c[1]-a[1])-(c[0]-a[0])*(Y-a[1]))/D; w2=((b[0]-a[0])*(Y-a[1])-(X-a[0])*(b[1]-a[1]))/D; w0=1-w1-w2
        k=(w0>=-.02)&(w1>=-.02)&(w2>=-.02)
        if not k.any(): continue
        P[Y[k].astype(int),X[k].astype(int)]=w0[k][:,None]*A[idx[tri[0]]]+w1[k][:,None]*A[idx[tri[1]]]+w2[k][:,None]*A[idx[tri[2]]]
        hit[Y[k].astype(int),X[k].astype(int)]+=0; hit[Y[k].astype(int),X[k].astype(int)]=1
assert hit.mean()>.5,'uv atlas is mostly empty'
h=lambda c:np.array([int(c[i:i+2],16) for i in(1,3,5)],float)
yy,xx=np.where(hit); p=P[yy,xx]; m=garment.masks(p[:,:3],sc,names,p[:,3],p[:,6],O); C=np.tile(h(K['skin']),(len(p),1))
q=m['q']; 
def lay(mask,c,a=1.): C[mask]=C[mask]*(1-a)+h(c)*a
# lips
up,lo=V[8004],V[7985]; mc=dict(z=(up[2]+lo[2])/2,y=up[1],hw=.0215)      # 8004/7985: lip vertices on the centre line
lx=q[:,0]/mc['hw']; lz=(q[:,2]-mc['z'])/spec['face']['lip_height']; front=(q[:,1]<mc['y']+.03)
upl=.0062*(1-np.clip(lx,0,1)**2)*(1-.25*np.exp(-(lx/.18)**2)); lol=.0072*np.sqrt(np.clip(1-lx**2,0,1))
lay(front&(lx<1)&(lz<upl)&(lz>-lol),K['lips'],.75)
gz=np.degrees(np.arctan2(q[:,0],-(q[:,1]+.015-.032))); zl=np.interp(gz,[0,25,50,68,80,92,108,120,135,155,180],[1.727,1.722,1.706,1.690,1.676,1.664,1.655,1.625,1.585,1.560,1.555])
ear=(q[:,0]>.080)&(q[:,1]>-.028)&(q[:,1]<.077)&(q[:,2]<1.682); lay(spec['hair']['enabled']&(q[:,2]>zl)&~ear,K['hair'])
lay(m['top']>0,K['top']); lay(m['pants']>0,K['pants']); lay(m['shoe']>0,K['shoes'])
wr=(m['wrap']>0)&(p[:,5]<.5); lay(wr,K['wraps'])
# wrap lines follow the forearm axis, slightly tilted
H=s['headc']; ix={n:i for i,n in enumerate(names)}
tl=m['t']*.248+.10*(q[:,1]-H[ix['hand.L']][1]); ph=(tl/.0165)%1; lay(wr&(ph<O['wrap_line'])&((p[:,4]<.5)|(not O['finger_lines'])),K['wrap_lines'])
# finger lines: ink where a finger faces its neighbour, and across the middle knuckle, so a fist reads as fingers
if O['finger_lines']:
    FN=['index','middle','ring','pinky']; pt=lambda n:H[ix[n+'.L']]; best=np.full(len(p),9.); seam=np.zeros(len(p)); joint=np.zeros(len(p),bool); lat=pt('pinky_1')-pt('index_1'); hw=O['finger_lines']
    for k,f in enumerate(FN):
        a,b,c=pt(f+'_1'),pt(f+'_2'),pt(f+'_3'); e=s['tailc'][ix[f+'_3.L']]
        for u,v_ in((a,b),(b,c),(c,e)):
            d=v_-u; n=np.linalg.norm(d); d/=n; t=(q-u)@d; r=q-u-np.clip(t,0,n)[:,None]*d; g=np.linalg.norm(r,axis=1); l=lat-(lat@d)*d; l/=np.linalg.norm(l); x=(r@l)/(g+1e-9); near=g<best
            side=np.maximum(x if k<3 else -1,-x if k>0 else -1); best=np.where(near,g,best); seam=np.where(near,np.where(t>-.002,side,-1),seam); joint=np.where(near,(u is b)&(np.abs(t)<.0009),joint)
    on=(p[:,4]>.6)&(best<.02); w_=on&((seam>1-hw)|joint); lay(w_&(p[:,5]<.5),K['wrap_lines']); lay(w_&(p[:,5]>=.5)&(seam>1-hw),K['lines'])
for k,e in(('top',m['top']),('wrap',m['wrap']*4)): lay((np.abs(e)<.0011)&(p[:,3]<2)&((k!='wrap')|(p[:,3]>.5)),K['lines'] if k=='top' else K['wrap_lines'])
im=np.zeros((SS,SS,3),np.float32); im[yy,xx]=C
# bleed
I=im; mk=hit.astype(bool)
for _ in range(10):
    acc=np.zeros_like(I); n=np.zeros((SS,SS),np.float32)
    for dy,dx in((0,1),(0,-1),(1,0),(-1,0)): r=np.roll(mk,(dy,dx),(0,1)); acc+=np.roll(I,(dy,dx),(0,1))*r[...,None]; n+=r
    new=(~mk)&(n>0); I[new]=acc[new]/n[new][:,None]; mk|=new
I[~mk]=h(K['skin'])
Image.fromarray(I.astype(np.uint8)[::-1]).resize((2048,2048),Image.LANCZOS).save('body_color.png')
