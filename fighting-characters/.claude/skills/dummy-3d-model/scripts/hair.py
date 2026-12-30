"""minimal hair: smooth cap + a few big swept locks. separate objects, easy to hide or delete.
works in canonical head space (see build.py), so the numbers fit any head size"""
import numpy as np,math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
def build(c):
    opt=c['opt']; mir=np.array([-1.,1,1]) if opt['mirror'] else np.ones(3)
    bvh=c['bvh']; M=c['M']['hair']; DY=.032; C=np.array([0,-.015+DY,1.660]); NA=72
    def ray(a,ph):
        d=np.array([math.sin(ph)*math.sin(a),-math.sin(ph)*math.cos(a),math.cos(ph)])
        # last hit = outermost surface
        r=bvh.ray_cast(Vector(C+d*.3),Vector(-d)); return np.array(r[0]),d
    za=[0,25,50,68,80,92,108,120,135,155,180]; zz=[1.727,1.722,1.706,1.690,1.676,1.664,1.655,1.625,1.585,1.560,1.555]
    NR=22; P=[];F=[]
    def solve(a,z,hi=2.4):
        lo=.2
        for _ in range(26):
            m=(lo+hi)/2; lo,hi=(m,hi) if ray(a,m)[0][2]>z else (lo,m)
        return lo
    def sst(x): x=min(1,max(0,x)); return x*x*(3-2*x)
    for j in range(NA):
        a=2*math.pi*j/NA; g=abs((math.degrees(a)+180)%360-180); zl=np.interp(g,za,zz); h=sst((g-108)/34); s=sst((g-108)/60)
        zs=max(zl,1.668) if g>108 else zl; ph=solve(a,zs,1.75 if g>108 else 2.4); path=[]
        for t in np.linspace(.13,1,30):
            p,d=ray(a,ph*t); e=(1-t**5) if g<=108 else 1-(1-h)*t**5; path.append(p+d*(.0025+.0135*e))
        if g>108:
            q=path[-1]; ze=zl+(opt['back_end_z']-zl)*(s**.8); dd=np.array([math.sin(a),-math.cos(a),0]); L=q[2]-ze
            for t in np.linspace(.08,1,16): path.append(np.array([q[0],q[1],q[2]-L*t])+dd*h*(.004*math.sin(math.pi*t)-.024*t*t))
        path=np.array(path); u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]; u/=u[-1]; w=np.linspace(0,1,NR)
        P+=[np.array([np.interp(x,u,path[:,k]) for k in range(3)]) for x in w]
    top=len(P); G=np.array(P).reshape(NA,NR,3)
    for _ in range(4): G[:,1:-1]=(G[:,1:-1]*2+G[:,:-2]+G[:,2:])/4
    for n_ in range(6): G=np.where(np.arange(NR)[None,:,None]<NR,(G*2+np.roll(G,1,0)+np.roll(G,-1,0))/4,G)
    P=np.vstack([G.reshape(-1,3),G[:,0].mean(0)+[0,0,.0022]])
    for j in range(NA):
        k=(j+1)%NA; F.append([j*NR,k*NR,top])
        for i in range(NR-1): F.append([k*NR+i,j*NR+i,j*NR+i+1,k*NR+i+1])
    cap=c['mkobj']('Hair_Cap',P,F,[M]); c['rigid'](cap,'head')
    so=cap.modifiers.new('Solid','SOLIDIFY'); so.thickness=.005; so.offset=-1; c['skin'](cap,1)
    vs=[];fs=[]
    def lock(ctrl,w,th,lift,n=22,m=10):
        # ctrl: polyline of rough points, projected to the head then lifted. flat leaf-shaped cross-section
        ctrl=np.array(ctrl,float)*mir+[0,DY,0]; t0=np.linspace(0,1,len(ctrl)); u=np.linspace(0,1,n)
        # Catmull-Rom style resample via cubic interpolation
        deg=min(len(ctrl)-1,4); path=np.stack([np.polyval(np.polyfit(t0,ctrl[:,k],deg),u) for k in range(3)],1)
        lifts=np.interp(u,np.linspace(0,1,len(lift)),lift); pp=[];nn=[]
        for p,l in zip(path,lifts):
            loc,no,_,dist=bvh.find_nearest(Vector(p)); no=np.array(no); loc=np.array(loc); q=p-loc
            h=q@no
            if h<l: p=p+no*(l-h)
            pp.append(p); nn.append(no if h<.03 else (q/np.linalg.norm(q)))
        pp=np.array(pp); nn=np.array(nn)
        for _ in range(3): pp[1:-1]=(pp[:-2]+2*pp[1:-1]+pp[2:])/4; nn[1:-1]=(nn[:-2]+2*nn[1:-1]+nn[2:])/4
        T=np.gradient(pp,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; o=len(vs)
        ws=np.interp(u,np.linspace(0,1,len(w)),w); hs=np.interp(u,np.linspace(0,1,len(th)),th)
        for i in range(n):
            no=nn[i]-T[i]*(nn[i]@T[i]); no/=np.linalg.norm(no); s=np.cross(T[i],no)
            for j in range(m):
                a=2*math.pi*j/m; vs.append(pp[i]+s*math.cos(a)*ws[i]+no*(math.sin(a)*hs[i]-.25*ws[i]*math.cos(a)**2*.5))
        for i in range(n-1):
            for j in range(m): a=o+i*m+j;b=o+i*m+(j+1)%m; fs.append([a,b,b+m,a+m])
        fs.append([o+j for j in range(m)][::-1]); fs.append([o+(n-1)*m+j for j in range(m)])
    if opt['locks'] is False: return
    if isinstance(opt['locks'],list):      # custom locks: control points, half widths, half thickness, lift from the head
        for L in opt['locks']: lock(L['points'],L['width'],L['thickness'],L['lift'])
        done(c,vs,fs,M); return
    pt=(.028,-.115,1.768)   # parting on her left
    # bangs sweeping to her right (viewer's left)
    lock([pt,(-.010,-.150,1.752),(-.050,-.150,1.715),(-.082,-.112,1.665),(-.096,-.085,1.600),(-.098,-.080,1.530),(-.086,-.095,1.455)],[.006,.022,.030,.030,.025,.017,.001],[.004,.008,.009,.009,.008,.006,.0006],[.017,.017,.014,.012,.010,.012,.012])
    lock([(.030,-.125,1.764),(.000,-.163,1.738),(-.032,-.166,1.698),(-.060,-.150,1.662),(-.074,-.133,1.628)],[.005,.016,.018,.011,.0008],[.004,.007,.007,.004,.0005],[.018,.016,.013,.010,.008])
    lock([(.020,-.080,1.782),(-.035,-.105,1.765),(-.078,-.085,1.715),(-.100,-.045,1.650),(-.106,-.030,1.570),(-.100,-.030,1.490)],[.010,.030,.036,.034,.026,.002],[.004,.008,.010,.010,.008,.001],[.014,.017,.016,.014,.014,.014])
    # her left: tucked behind the ear
    lock([pt,(.055,-.128,1.742),(.080,-.090,1.705),(.092,-.045,1.682),(.090,.006,1.655),(.083,.034,1.595),(.074,.030,1.520)],[.005,.020,.026,.024,.022,.019,.002],[.004,.007,.008,.007,.007,.006,.001],[.017,.015,.012,.010,.009,.012,.012])
    done(c,vs,fs,M)
def done(c,vs,fs,M):
    L=c['mkobj']('Hair_Locks',vs,fs,[M]); c['rigid'](L,'head'); c['skin'](L,1)
