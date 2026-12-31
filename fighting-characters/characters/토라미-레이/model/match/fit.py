"""대기 자세로 세운 모델(pose.npz)의 바지, 팔, 가슴, 코트를 원화의 윤곽까지 옮기는 값을 구해 fit.npz에 적는다
python fit.py <작업 폴더>     (OpenCV, SciPy가 필요하다)"""
import numpy as np,cv2,json,sys,scipy.sparse as sp,scipy.sparse.linalg as sl
from pathlib import Path
HERE=Path(__file__).resolve().parent; OUT=Path(sys.argv[1]); D=np.load(OUT/'pose.npz'); T=json.loads((HERE/'keypose.json').read_text(encoding='utf-8')); K=1.; px,x0,y0=D['frame']; M=D['cam']; r,u=M[:,0],M[:,1]
proj=lambda v:np.stack([x0+v@r/px,y0-v@u/px],-1)/K      # -> display pixels of the drawing
def dens(c,step=3):
    c=np.array(c,float); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c,axis=0),axis=1))]; s=np.linspace(0,L[-1],max(2,int(L[-1]/step))); return np.stack([np.interp(s,L,c[:,i]) for i in (0,1)],1)
def graph(F,n):
    E={tuple(sorted((a,b))) for f in F for g in [[i for i in f if i>=0]] for a,b in zip(g,g[1:]+g[:1])}; return np.array(sorted(E))
def solve(P,E,H,lam=1.,eps=1e-3,fix=()):
    """H: [(vertex,(tx,ty),weight)] screen displacement field, smooth over the mesh"""
    n=len(P); w=1/np.maximum(np.linalg.norm(P[E[:,0]]-P[E[:,1]],axis=1),.004); A=sp.coo_matrix((np.r_[w,w],(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),(n,n)).tocsr(); d=np.asarray(A.sum(1)).ravel()+1e-9; L=sp.eye(n)-sp.diags(1/d)@A
    a=np.zeros(n); b=np.zeros((n,2))
    for i,t,k in H: a[i]+=k; b[i]+=k*np.asarray(t)
    for i in fix: a[i]+=50
    Q=(lam*(L.T@L)+sp.diags(a)+eps*sp.eye(n)).tocsc(); return sl.splu(Q).solve(b)
def mask(q,F,S=2):
    m=np.zeros((2000//S,1368//S+300),np.uint8)
    for f in F: g=[i for i in f if i>=0]; cv2.fillPoly(m,[np.round(q[g]/S+[100,0]).astype(np.int32)],255)
    return m
def outline(q,F,used,S=2,tol=5):
    """vertices lying on the part's own silhouette"""
    m=mask(q,F,S); dt=cv2.distanceTransform(cv2.copyMakeBorder(m,2,2,2,2,cv2.BORDER_CONSTANT,value=0),cv2.DIST_L2,3)[2:-2,2:-2]; c=np.round(q/S+[100,0]).astype(int); c[:,0]=c[:,0].clip(0,m.shape[1]-1); c[:,1]=c[:,1].clip(0,m.shape[0]-1); return [i for i in used if dt[c[i,1],c[i,0]]*S<tol]
def side_handles(q,F,sel,left,right,axis,wt=1.):
    H=[]; used=sorted(sel); O=outline(q,F,used); ax=dens(axis,2)
    for i in O:
        y=q[i,1]; a=np.interp(y,ax[:,1],ax[:,0]); c=left if q[i,0]<a else right
        if c is None: continue
        d=np.linalg.norm(c-q[i],axis=1); j=d.argmin()
        if j in (0,len(c)-1) and d[j]>14: continue
        if d[j]<110: H.append((i,c[j]-q[i],wt))
    return H
out={}
def finish(n,P0,P1): out[n]=np.linalg.solve(D[n+'/m'],(P1-P0)[...,None])[...,0]; out[n+'_posed']=P1
def move(P,d): return P+(d[:,:1]*r-d[:,1:]*u)*px*K
# ---- trousers: each leg on its own
P=D['Trousers/v'].copy(); P0=P.copy(); F=D['Trousers/f']; E=graph(F,len(P)); rest=D['Trousers/r']; t=T['trousers']; hem=rest[:,2].min()+.004; top=rest[:,2].max()-.02
for it in range(8):
    q=proj(P); H=[]
    for s,k in((-1,'near'),(1,'far')):
        sel={i for i in range(len(P)) if rest[i,0]*s>-.004}; Fs=[f for f in F if all(i in sel for i in f if i>=0)]
        H+=side_handles(q,Fs,sel,dens(t[k]['back']),dens(t[k]['front']),t[k]['axis'])
        h=[i for i in sel if rest[i,2]<hem]; c=dens(t[k]['hem']); x=q[h,0]; f=(x-x.min())/(x.max()-x.min())
        lo,hi=dens(t[k]['hem_near']),dens(t[k]['hem_far']); mid=np.interp(x,np.sort(x),np.sort(x)); y=q[h,1]
        for i,a in zip(h,f):
            j=int(a*(len(lo)-1)); l=int(a*(len(hi)-1)); near=(P[i]@M[:,2])>np.median(P[h]@M[:,2]); H.append((i,(lo[j] if near else hi[l])-q[i],2.))
    d=solve(P,E,H,lam=6.,fix=[i for i in range(len(P)) if rest[i,2]>top]); P=move(P,d*.7)
finish('Trousers',P0,P)
# ---- arms
ARM_LAM=14.
def sidesign(p,ax):
    best=None
    for a,b in zip(ax[:-1],ax[1:]):
        t=np.clip((p-a)@(b-a)/((b-a)@(b-a)),0,1); q=a+(b-a)*t; dd=np.linalg.norm(p-q)
        if best is None or dd<best[0]: best=(dd,(b-a)[0]*(p-q)[1]-(b-a)[1]*(p-q)[0])
    return best[1]
P=D['Body/v'].copy(); P0=P.copy(); F=D['Body/f']; E=graph(F,len(P)); AW=D['arm']; HW=D['hand']; t=T['arms']; RB=D['Body/r']; MB=D['Body/m']
def solve_rest(X,H,lam,fix):
    """the shift is smooth on the straight arm, not on the folded one: whatever is pushed out here must not show as a lump when the elbow opens.
    X: current rest shift in pixels, H: [(vertex, wanted screen shift, weight)]"""
    I=np.flatnonzero(AW>.02); k=-np.ones(len(AW),int); k[I]=np.arange(len(I)); e=k[E]; e=e[(e>=0).all(1)]; n=len(I); R=RB[I]; w=1/np.maximum(np.linalg.norm(R[e[:,0]]-R[e[:,1]],axis=1),.004); A=sp.coo_matrix((np.r_[w,w],(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),(n,n)).tocsr(); L=sp.eye(n)-sp.diags(1/(np.asarray(A.sum(1)).ravel()+1e-9))@A
    S=np.stack([r,-u]); r_,c_,v_,b_=[],[],[],[]
    for i,g,q in H:
        if k[i]<0: continue
        J=S@MB[i]; g=np.asarray(g)+J@X[i]; m=len(b_); q=q**.5
        for a in (0,1): r_+=[m+a]*3; c_+=[3*k[i]+j for j in range(3)]; v_+=list(J[a]*q); b_.append(g[a]*q)
    B=sp.coo_matrix((v_,(r_,c_)),(len(b_),3*n)).tocsr(); f=np.zeros(3*n); f[(3*k[fix][:,None]+np.arange(3)).ravel()]=50; Q=(lam*sp.kron(L.T@L,sp.eye(3))+B.T@B+sp.diags(f)+1e-3*sp.eye(3*n)).tocsc(); Y=X.copy(); Y[I]=sl.splu(Q).solve(B.T@np.array(b_)).reshape(-1,3); return Y
X=np.zeros_like(P); fixed=np.flatnonzero((AW>.02)&(AW<.25))
for it in range(12):
    q=proj(P); H=[]
    for k,s in(('near',-1),('far',1)):
        sel={i for i in range(len(P)) if AW[i]>.5 and RB[i,0]*s>0}; Fs=[f for f in F if all(i in sel for i in f if i>=0)]; ax=proj(D['bones_'+k]); ca,cb=dens(t[k]['outer']),dens(t[k]['inner'])      # which side of the arm: judged by the model's own bones
        for i in outline(q,Fs,[i for i in sel if HW[i]<.5],2,4):
            c=ca if (sidesign(q[i],ax)>0) else cb; dd=np.linalg.norm(c-q[i],axis=1); j=dd.argmin()
            if dd[j]<70 and 2<j<len(c)-3: H.append((i,c[j]-q[i],1.))
    X=X+(solve_rest(X,H,ARM_LAM,fixed)-X)*.7; P=P0+np.einsum('nij,nj->ni',MB,X)*px*K
    if it in(0,11): print('arms',it,'handles',len(H),'mean miss %.1f px'%np.mean([np.linalg.norm(h[1]) for h in H]))
# front of the chest: found on one side, given to both
q0=proj(P0); t=T['chest']; c=dens(t); Pc=P0.copy(); rest=D['Body/r']; sel={i for i in range(len(P)) if AW[i]<.35 and 1.02<rest[i,2]<1.44}; Fs=[f for f in F if all(i in sel for i in f if i>=0)]
for it in range(5):
    q=proj(Pc); H=[]
    for i in outline(q,Fs,sorted(sel),2,4):
        if q[i,0]<800: continue
        dd=np.linalg.norm(c-q[i],axis=1); j=dd.argmin()
        if dd[j]<60 and 1<j<len(c)-2: H.append((i,c[j]-q[i],1.))
    d=solve(Pc,E,H,lam=10.,fix=[i for i in range(len(P)) if AW[i]>.5 or rest[i,2]>1.45 or rest[i,2]<1.0]); Pc=move(Pc,d*.7)
from scipy.spatial import cKDTree
dr=np.linalg.solve(D['Body/m'],(Pc-P0)[...,None])[...,0]; mi=cKDTree(rest).query(rest*[-1,1,1])[1]; sy=dr+dr[mi]*[-1,1,1]; big=np.maximum(np.linalg.norm(dr,axis=1),np.linalg.norm(dr[mi],axis=1)); n_=np.linalg.norm(sy,axis=1)+1e-9; sy*=np.minimum(1,big/n_)[:,None]; sy[:,0]*=.3
P=P+np.einsum('nij,nj->ni',D['Body/m'],sy)
finish('Body',P0,P)
# ---- coat: a grid, so its edges are known exactly
P=D['Coat/v'].copy(); P0=P.copy(); F=D['Coat/f']; E=graph(F,len(P)); nv,nu=36,43; G=np.arange(nv*nu).reshape(nv,nu); t=T['coat']; extra=np.arange(nv*nu,len(P))
def along(ids,curve,w,q):
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(D['Coat/r'][ids],axis=0),axis=1))]; c=np.array(curve,float); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c,axis=0),axis=1))]; s=s/s[-1]*L[-1]
    return [(i,np.array([np.interp(a,L,c[:,0]),np.interp(a,L,c[:,1])])-q[i],w) for i,a in zip(ids,s)]
top=[G[i,j] for i in range(3) for j in range(nu) if D['Coat/r'][G[i,j]][0]<.06]+[i for i in extra if D['Coat/r'][i][2]>1.40 and -.14<D['Coat/r'][i][0]<.05]
for it in range(8):
    q=proj(P); H=along(G[4:,0],t['near_edge'],3.,q)+along(G[0:,-1],t['far_edge'],3.,q)+along(G[-1,:nu],t['hem'],2.,q)
    c=dens(t['back']); Fg=[f for f in F if max(f)<nv*nu]; O=outline(q,Fg,range(nv*nu))
    for i in O:
        if i%nu in (0,1,nu-1,nu-2) or i//nu>nv-3 or i//nu<5: continue
        d=np.linalg.norm(c-q[i],axis=1); j=d.argmin()
        if q[i,0]>620:
            if q[i,1]>900: cf=dens(t['far_edge']); e=np.linalg.norm(cf-q[i],axis=1); j=e.argmin(); H.append((i,cf[j]-q[i]-[4,0],1.5))
        elif d[j]<130 and 0<j<len(c)-1: H.append((i,c[j]-q[i],1.))
    d=solve(P,E,H,lam=4.,fix=top)
    R=D['Coat/r']; g=R[:nv*nu]; keep=set(top)
    for i in extra[:119]:
        if i in keep: continue
        e=np.linalg.norm(g-R[i],axis=1); k=np.argsort(e)[:4]; w=1/(e[k]+.004); d[i]=(d[k]*w[:,None]).sum(0)/w.sum()
    P=move(P,d*.7)
# the folded lapel lies flat under the outer cloth here; the drawing only has a white line for it
n5=(len(P)-nv*nu-119)//10; e0=2; cen=np.array([0,0,0.])
rc=D['Coat/r']; inside=D['headM'][:3,:3]@np.array([0,.02,1.62])+D['headM'][:3,3]; P[nv*nu+119:]=inside      # not drawn from the side: folded away
finish('Coat',P0,P)
# ---- sleeves
P=D['Coat_Sleeves/v'].copy(); P0=P.copy(); F=D['Coat_Sleeves/f']; E=graph(F,len(P)); rest=D['Coat_Sleeves/r']; t=T['sleeve']; n=len(P)//2; ring=12
for it in range(1):
    q=proj(P)
    for s,o in((1,0),(-1,n)):
        c=q[o:o+n].reshape(-1,ring,2).mean(1); near=rest[o:o+n,0].mean()<0; k=t['near' if near else 'far']; a,b=[np.array(k[x],float) for x in('back','front')]; m=len(c); f=np.linspace(0,1,m)
        def at(c_): L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c_,axis=0),axis=1))]; return np.stack([np.interp(f*L[-1],L,c_[:,i]) for i in (0,1)],1)
        A,B=at(a),at(b); d=np.zeros((len(P),2))
        for i in range(m):
            v=q[o+i*ring:o+(i+1)*ring]; h=v[:,0]-c[i,0]; h=h/max(abs(h).max(),1e-6); mid,hw=(A[i]+B[i])/2,(B[i]-A[i])/2; tz=v[:,1]-c[i,1]; d[o+i*ring:o+(i+1)*ring]=mid+hw*h[:,None]+np.stack([0*tz,tz*.4],1)-v
        P=move(P,d)
finish('Coat_Sleeves',P0,P)
np.savez_compressed(HERE/'fit.npz',**{k:v.astype(np.float32) for k,v in out.items() if not k.endswith('_posed')},**{'n_'+k:len(D[k+'/v']) for k in out if not k.endswith('_posed')})
raw=cv2.imdecode(np.fromfile(str(HERE/T['idle']),np.uint8),1); a=cv2.resize(raw,(T['width'],round(raw.shape[0]*T['width']/raw.shape[1])))
for n,col in(('Coat',(0,140,255)),('Coat_Sleeves',(0,220,0)),('Trousers',(255,0,255)),('Body',(0,0,255))):
    q=proj(out[n+'_posed']); 
    for f in D[n+'/f']:
        if n=='Body' and min(AW[[i for i in f if i>=0]])<.5: continue
        cv2.polylines(a,[np.round(q[[i for i in f if i>=0]]).astype(np.int32)],True,col,1,cv2.LINE_AA)
cv2.imwrite(str(OUT/'fit.png'),a)
