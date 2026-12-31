"""sculpt the face in base-mesh space: features -> handles -> bi-Laplacian deformation"""
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sl
from common import *
EC=np.array([.0350,-.0985,1.5175]); ER=.0232          # eyeball centre / radius (base space)
def eye_shape(t,p):
    # t: angle in rim, 0 = outer corner. sharp almond, heavy upper lid, outer corner raised
    c,s=np.cos(t),np.sin(t); x=p['eye_half_width']*c
    up=p['eye_up']*np.abs(s)**.80*(1-.10*c)+.0006*c; lo=-p['eye_low']*np.abs(s)**.95*(1+.22*c)
    z=np.where(s>=0,up,lo)+p['eye_tilt']*c+.0008*c*c
    return x,z
def center(p): return EC*[p['eye_spacing'],1,1]
def sculpt(co,p,fs,F,mir):
    EC=center(p)
    r2=rings(2,fs,F)      # face set 2 = left eyelid and socket
    v=co.copy(); pass
    head=(co[:,2]>1.415)&((co[:,1]<-.055)|(co[:,2]>1.47))
    # --- nose
    q=v-[0,-.146,1.501]; w=np.exp(-((q[:,0]/.021)**2+(q[:,1]/.026)**2+(q[:,2]/.022)**2)**1.6)*head
    v=v+w[:,None]*(q*p['nose']+[0,0,-.0005]-q)
    q=v-[0,-.141,1.525]; w=np.exp(-((q[:,0]/.012)**2+(q[:,2]/.016)**2)**1.5)*(v[:,1]<-.12)*head   # slim bridge
    v[:,0]*=1-.25*w
    # --- mouth
    q=v-[0,-.1465,1.4668]; w=np.exp(-((q[:,0]/.040)**2+(q[:,2]/.017)**2)**2)*smooth(-v[:,1],.10,.125)*head
    v=v+w[:,None]*(q*p['mouth']-q)
    lo=set(F[np.isin(fs,[22])].ravel().tolist())-{-1}; lw=np.zeros(len(v)); lw[list(lo)]=1
    q=v-[0,-.146,1.4662]; v[:,2]+=.0013*lw*np.exp(-((q[:,0]/.022)**2+(q[:,2]/.007)**2))
    # --- jaw / chin taper, narrower face
    z=v[:,2]; k=1-p['jaw_taper']*(1-smooth(z,1.410,1.512))*smooth(-v[:,1],.03,.11)
    v[:,0]*=np.where(head,k*(1-p['face_narrow']*smooth(z,1.44,1.5)),1)
    # --- chin up, jaw line rising towards the ear
    z=v[:,2]; y=v[:,1]; band=smooth(z,1.378,1.418)*(1-smooth(z,1.432,1.466))*smooth(-y,.035,.06)
    slope=smooth(y,-.135,-.085)*(1-smooth(y,-.075,-.045)); v[:,2]+=band*(p['chin_raise']+p['jaw_slope']*slope)
    # --- eyes through handles
    r0=np.array(r2[0]); c0=(co[r0].min(0)+co[r0].max(0))/2
    a=np.arctan2((co[r0,2]-c0[2])/.0078,(co[r0,0]-c0[0])/.0115); o=np.argsort(a); r0=r0[o]
    # equalise angles: corners stay on the extreme-x vertices
    io=co[r0,0].argmax(); r0=np.roll(r0,-io); ii=co[r0,0].argmin(); n=len(r0)
    t=np.r_[np.linspace(0,np.pi,ii+1),np.linspace(np.pi,2*np.pi,n-ii+1)[1:-1]]
    ex,ez=eye_shape(t,p); R=ER+.0012
    tgt=np.stack([EC[0]+ex,EC[1]-np.sqrt(np.maximum(R*R-ex**2-ez**2,0)),EC[2]+ez],1)
    q=np.radians(p['eye_yaw']); o_=tgt-EC; tgt=EC+np.stack([o_[:,0]*np.cos(q)-o_[:,1]*np.sin(q),o_[:,0]*np.sin(q)+o_[:,1]*np.cos(q),o_[:,2]],1)      # wrap the outer corner backwards so the eye reads from the side
    dl=np.zeros_like(v); hd=np.zeros(len(v),bool)
    dl[r0]=tgt-v[r0]; hd[r0]=True
    m0=mir[r0]; dl[m0]=dl[r0]*[-1,1,1]; hd[m0]=True
    far=(~head)|(v[:,2]>1.60)|(v[:,1]>-.05)
    nose=(np.abs(v[:,0])<.013)&(v[:,2]<1.512)&(v[:,2]>1.44)&(v[:,1]<-.12)
    low=(v[:,2]<1.475); hold=far|low; hd2=hd|hold|nose
    dl[nose]=[0,0,0]
    E=edges(F); N=len(v); A=sp.coo_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),(N,N)).tocsr()
    L=sp.diags(np.asarray(A.sum(1)).ravel())-A; L=sp.diags(1/np.asarray(A.sum(1)).ravel())@L; Q=(L.T@L).tocsc()
    fr=np.where(~hd2)[0]; fx=np.where(hd2)[0]
    dl[fr]=sl.spsolve(Q[fr][:,fr],-(Q[fr][:,fx]@dl[fx])); v=v+dl
    # lid thickness: rings 1,2 tuck under the rim; deeper socket faces are removed later
    adj={}
    for a_,b_ in E: adj.setdefault(a_,[]).append(b_); adj.setdefault(b_,[]).append(a_)
    for k,(rad,sh) in enumerate([(-.0014,1.0),(-.004,1.03)],1):
        for i in r2[k]:
            j=[q for q in adj[i] if q in set(r2[k-1])][0]
            c=v[j]-EC; v[i]=EC+c/np.linalg.norm(c)*(np.linalg.norm(c)+rad)*1.0
            v[i]+= (v[j]-(EC+[0,-ER,0]))*(sh-1+.02*k)
            v[mir[i]]=v[i]*[-1,1,1]
    dead=set(np.concatenate(r2[3:]).tolist()); dead|={int(mir[i]) for i in dead}
    v=(v+v[mir]*[-1,1,1])/2
    # gentle relax of cheeks/forehead
    fc=np.zeros(N); sel=head&(v[:,1]<-.06)&(~hd)&(~nose); fc[sel]=1
    for k in (1,2): fc[r2[k]]=0; fc[mir[r2[k]]]=0
    fc*=1-np.exp(-((v[:,0]/.03)**2+((v[:,2]-1.467)/.014)**2)**2); fc*=1-np.exp(-((v[:,0]/.017)**2+((v[:,2]-1.502)/.02)**2)**2)
    dg=np.asarray(A.sum(1)).ravel()[:,None]
    for _ in range(5): v=v+((A@v)/dg-v)*fc[:,None]*.5
    return v,dead,r0
