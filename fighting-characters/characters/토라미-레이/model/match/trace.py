"""원화에서 선과 그늘을 뽑아 lines.json에 적는다. 확인 그림은 <작업 폴더>/trace*.png
python trace.py <작업 폴더>     (OpenCV, scikit-image, SciPy가 필요하다)"""
import cv2,numpy as np,json
from skimage.morphology import skeletonize
import sys; from pathlib import Path
HERE=Path(__file__).resolve().parent; OUT=Path(sys.argv[1]); T=json.loads((HERE/'keypose.json').read_text(encoding='utf-8')); rd=lambda k:cv2.imdecode(np.fromfile(str(HERE/T[k]),np.uint8),1); raw=rd('idle'); K=raw.shape[1]/T['width']; a=raw[:,:,::-1].astype(int); H,W=a.shape[:2]
near=lambda c,t:(np.abs(a-np.array(c)).max(2)<t).astype(np.uint8)
fr=rd('front')
dark=(a.max(2)<48).astype(np.uint8); white=(a.min(2)>232).astype(np.uint8); navy=near((54,58,103),24); navyD=near((28,37,66),17); coral=near((213,87,102),40); coralD=near((134,59,66),30)
poly=lambda p:cv2.fillPoly(np.zeros((H,W),np.uint8),[np.round(np.array(p)*K).astype(np.int32)],1)
def strokes(m,inside,minlen=16,cut=7,simp=1.2):
    """centre lines with their widths. pieces hugging the edge of `inside` are the outline, not a line"""
    m=cv2.medianBlur(m*255,3)//255; d=cv2.distanceTransform(m,cv2.DIST_L2,5); e=cv2.distanceTransform(cv2.copyMakeBorder(inside,1,1,1,1,cv2.BORDER_CONSTANT,value=0),cv2.DIST_L2,5)[1:-1,1:-1]
    s=skeletonize(m>0)&(e>cut*K); pts={(int(x),int(y)) for y,x in zip(*np.where(s))}
    nb=lambda p:[(p[0]+i,p[1]+j) for i in(-1,0,1) for j in(-1,0,1) if (i or j) and (p[0]+i,p[1]+j) in pts]
    out=[]
    while pts:
        # longest path through each connected piece, repeatedly
        c=next(iter(pts)); seen={c:None}; q=[c]
        for p in q:
            for n in nb(p):
                if n not in seen: seen[n]=p; q.append(n)
        b=q[-1]; seen={b:None}; q=[b]
        for p in q:
            for n in nb(p):
                if n not in seen: seen[n]=p; q.append(n)
        path=[q[-1]]
        while seen[path[-1]] is not None: path.append(seen[path[-1]])
        for p in path: pts.discard(p)
        for p in path:       # spurs next to the path go too
            for n in nb(p): pts.discard(n)
        if len(path)<minlen*K: continue
        P=np.array(path,float); w=np.array([d[y,x] for x,y in path]); k=np.ones(9)/9
        sm=lambda v:np.convolve(np.pad(v,4,'edge'),k,'valid'); P=np.stack([sm(P[:,0]),sm(P[:,1])],1); w=np.minimum(sm(w),5*K); n=max(4,int(len(P)/(7*K))); i=np.linspace(0,len(P)-1,n).astype(int)
        out.append([[round(P[j,0]/K,1),round(P[j,1]/K,1),round(w[j]/K,2)] for j in i])
    return out
from scipy.spatial import Delaunay
def tri(m,step=9,minarea=60,smooth=5):
    """a filled mask -> flat triangles in display pixels, holes kept"""
    big=cv2.resize(m*255,None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC); big=cv2.GaussianBlur(big,(0,0),smooth*.4); big=(big>127).astype(np.uint8); n,l,st,_=cv2.connectedComponentsWithStats(big,connectivity=4); out=[]
    for k in range(1,n):
        if st[k,4]<minarea*4*K*K: continue
        x0,y0,w,h=st[k,:4]; q=cv2.copyMakeBorder((l[y0:y0+h,x0:x0+w]==k).astype(np.uint8),2,2,2,2,cv2.BORDER_CONSTANT,value=0); c,_=cv2.findContours(q,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE); P=[]
        for g in c:
            if len(g)<8: continue
            e=cv2.approxPolyDP(g,.8,True)[:,0].astype(float); d=np.roll(e,-1,0)-e
            for i,(p,v) in enumerate(zip(e,d)): r=max(1,int(np.linalg.norm(v)/(step*K))); P+=[p+v*j/r for j in range(r)]
        g=int(step*2*K); dt=cv2.distanceTransform(q,cv2.DIST_L2,3); P+=[(x,y) for y in range(g//2,q.shape[0],g) for x in range(g//2,q.shape[1],g) if dt[y,x]>g*.45]; P=np.array(P)
        if len(P)<3: continue
        D_=Delaunay(P+np.random.default_rng(0).normal(0,1e-3,P.shape)); ce=P[D_.simplices].mean(1); F=[t.tolist() for t,(x,y) in zip(D_.simplices,ce) if q[int(round(y)),int(round(x))]]
        out.append([np.round((P-2+[x0,y0])/2/K,2).tolist(),F])
    return out
def ribbon(s,scale=1.,taper=.25):
    """a stroke as a flat pen line, thin at both ends"""
    s=np.array(s); P=s[:,:2]; w=s[:,2]*scale; w=w*np.interp(np.linspace(0,1,len(w)),[0,.18,.82,1],[taper,1,1,taper]); t=np.gradient(P,axis=0); t/=np.linalg.norm(t,axis=1)[:,None]+1e-9; n=np.stack([-t[:,1],t[:,0]],1); V=np.concatenate([P+n*w[:,None],P-n*w[:,None]]); k=len(P)
    return [np.round(V,2).tolist(),[f for i in range(k-1) for f in([i,i+1,k+i],[i+1,k+i+1,k+i])]]
t=T['trousers']; L={}
def leg(k): return poly(t[k]['back']+t[k]['hem_near']+t[k]['front'][::-1])
op=lambda m,k:cv2.morphologyEx(m,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(k,k)))
dil=lambda m,k:cv2.dilate(m,np.ones((k,k),np.uint8))
C=T['coat']; near_panel=poly(C['back']+C['near_edge'][::-1]); n=leg('near')&(1-dil(near_panel,9)); f=leg('far')&(1-leg('near')); sash=dil(coral|coralD,9); sash&=(1-poly([[340,1000],[340,1600],[460,1600],[460,1000]]))
add=lambda name,mat,kind,items:L.setdefault(name,[]).extend([mat,kind,g] for g in items)
for nm,m in(('near',n),('far',f)):
    ins=m&(1-sash); add('Trousers','Navy_Shade','patch' if nm=='near' else 'patch1',tri(dil(op(navyD&m,7),5)&m,step=5.5)); add('Trousers','Lines','ink' if nm=='near' else 'ink1',[ribbon(q) for q in strokes(dark&m,ins)])
# coat: white pen lines on the outside, black ones on the lining
zone=poly([[150,360],[640,360],[600,520],[560,700],[420,1000],[400,1800],[150,1820]]); hand=poly([[700,480],[1000,480],[1000,740],[700,740]])
add('Coat','Edge_Line','ink',[ribbon(q,1.,.8) for q in strokes(dil(white,3)&zone&(1-hand),zone,cut=2)])
lin=poly([[512,662],[590,790],[575,850],[505,905],[462,980],[470,1110],[440,1420],[385,1540],[362,1430],[355,1180],[400,950],[470,790]]); add('Coat','Lines','ink',[ribbon(q) for q in strokes(dark&lin,lin,cut=5)])
S_=poly(T['sash']); add('Sash','Coral_Shade','patch1',tri(op(coralD&S_,5),step=6)); add('Sash','Lines','ink1',[ribbon(q) for q in strokes(dark&S_,S_,minlen=14,cut=4)])
# arms: muscle lines only, the hand has its own geometry
A=T['arms']
for i in range(1,A['far_wrap_more']+1):      # the drawn far wrap is shorter than the model's, which matches the near arm
    add('Body','Lines','ink1',[ribbon([[1056-3*i+(82-i)*t_,626+14*i+36*t_+5*np.sin(np.pi*t_),1.7] for t_ in np.linspace(0,1,9)],1.,.6)])
# front view of the trousers, in the front drawing's own pixels
FT=T['trousers_front']; fim=cv2.resize(fr,None,fx=4,fy=4,interpolation=cv2.INTER_CUBIC).astype(int)[:,:,::-1]; keepK=K; K=4.; fp=lambda p:cv2.fillPoly(np.zeros(fim.shape[:2],np.uint8),[np.round(np.array(p)*4).astype(np.int32)],1)
nD=((np.abs(fim-np.array((28,37,66))).max(2)<16)).astype(np.uint8); dk=(fim.max(2)<44).astype(np.uint8)
z=np.zeros(fim.shape[:2],np.uint8)
for p in FT['trousers']: z|=fp(p)
for p in FT['cut']: z&=1-fp(p)
add('Trousers_Front','Navy_Shade','patch1',tri(dil(op(nD&z,9),7)&z,step=3.5,minarea=30)); add('Trousers_Front','Lines','ink1',[ribbon(q,1.,.3) for q in strokes(dk&z,z,minlen=9,cut=2.5)]); K=keepK
for k,p in(('near',[[566,480],[566,600],[602,720],[650,800],[690,808],[735,790],[803,718],[735,648],[707,672],[690,620],[675,560],[668,505],[655,480]]),('far',[[958,690],[985,770],[1030,803],[1080,790],[1120,735],[1138,676],[1056,640],[1031,683],[1012,650],[985,600],[982,640]])):
    z=poly(p); add('Body','Lines','ink',[ribbon(q,1.1,.15) for q in strokes(dark&z,z,minlen=14,cut=3.5)])
# ---- faces: enlarged first, so one-pixel lines keep their shape. everything drawn inside the zone becomes a patch
def face(img,box,zone,cut,up,per,mats,skip=()):
    """box in drawing units, per = image pixels per unit"""
    global K
    x0,y0,x1,y1=box; q=img[int(y0*per):int(y1*per),int(x0*per):int(x1*per)]; q=cv2.resize(q,None,fx=up,fy=up,interpolation=cv2.INTER_CUBIC).astype(int)[:,:,::-1]; keep=K; K=up*per; zm=lambda p:cv2.fillPoly(np.zeros(q.shape[:2],np.uint8),[np.round((np.array(p,float)-[x0,y0])*K).astype(np.int32)],1); z=zm(zone)
    for p in skip: z&=1-zm(p)
    lum=q.max(2); r,g,b=q[...,0],q[...,1],q[...,2]; red=(r-g>62)&(r>120)&(r-b>40); cl=dict(Eye_White=(q.min(2)>200)&(r-b<22),Iris=red&(r<238),Lines=lum<cut); out=[]
    for m in mats:
        k=cl[m].astype(np.uint8)&z
        if m=='Eye_White': k=dil(k,int(1.2*K)|1)&z
        if m=='Iris': k=dil(k,int(1.5*K)|1)&z
        for (V,F) in tri(k,step=3.2,minarea={'Lines':.7,'Eye_White':5,'Iris':5}[m],smooth=3): out.append([m,'patch' if m!='Lines' else 'ink',[(np.array(V)+[x0,y0]).round(3).tolist(),F]])
    K=keep; return out
f_=lambda P,ox=740,oy=130,s=4.865:[[ox+x/s,oy+y/s] for x,y in P]
up=rd('side_ear')[:,::-1].copy()      # 똑바로 선 옆그림. 좌우를 뒤집어 게임처럼 오른쪽을 보게 한다
side=[(511,45),(514,49),(518,59),(521,69),(522.3,80),(522.5,87),(521,93),(518.5,97),(516.8,101),(516.8,105),(518.5,110),(523,115.5),(528,120.5),(532,124),(529,130),(524.5,136),(525.5,141),(522,145),(517,148),(520,153),(518.5,156.5),(513.5,160),(510.5,167),(508,174),(505,176.2),(497,174.5),(487,170.8),(482,184),(470,183),(423,170.5),(431,140),(431,131),(424,112),(424,104),(430,93),(437,89),(445,90),(455,92),(478,72),(497,48)]
L['Face_Side']=face(up,(415,36,545,192),side,112,8,1.,('Eye_White','Iris','Lines'),T['ear_skip'])
# 얼굴 너머의 머리
K_,K=K,6.; big=cv2.resize(up,None,fx=6,fy=6,interpolation=cv2.INTER_CUBIC).astype(int)[:,:,::-1]; zc=cv2.fillPoly(np.zeros(big.shape[:2],np.uint8),[np.round(np.array(T['curtain_zone'])*6).astype(np.int32)],1); fc=cv2.fillPoly(np.zeros(big.shape[:2],np.uint8),[np.round(np.array(T['curtain_face'])*6).astype(np.int32)],1)
gy,gx=np.mgrid[0:big.shape[0],0:big.shape[1]]; zc[(gx>537.5*6)&(gy>140*6)&(gy<175*6)]=0
r_,g__,b_=big[...,0],big[...,1],big[...,2]; bg=(np.abs(big-np.array((213,220,220))).max(2)<26).astype(np.uint8); red_=((r_-g__>60)&(r_-b_>30)&(r_>90)).astype(np.uint8); blk=(big.max(2)<95).astype(np.uint8); whole=op(zc&(1-bg),9); cg=cv2.fillPoly(np.zeros(big.shape[:2],np.uint8),[np.round(np.array([[515,145],[556,158],[552,168],[515,156]])*6).astype(np.int32)],1); blk=np.where(cg,(np.mgrid[0:big.shape[0],0:big.shape[1]][1]>526*6),blk).astype(np.uint8)
for m,mat,sm in((op(whole&(1-np.where(np.mgrid[0:big.shape[0],0:big.shape[1]][1]>537.5*6,cg,0).astype(np.uint8)),5),'Under',5),(whole&dil(red_|cg,13),'Coral',5),(op(dil(blk&(1-fc)&zc,5),3),'Hair',3)):
    for g in tri(m,step=4,minarea=6,smooth=sm): L.setdefault('Curtain_Up',[]).append([mat,'patch',g])
L['Curtain_Up'].append(['Under','patch',[[[480,205],[531,240],[538,240],[538,262],[533,300],[522,268],[512,286],[500,258],[480,240]],[[0,1,8],[1,7,8],[1,5,7],[5,6,7],[1,3,5],[1,2,3],[3,4,5]]]])
ear=cv2.fillPoly(np.zeros(big.shape[:2],np.uint8),[np.round(np.array(T['ear'])*6).astype(np.int32)],1); skin_=((r_>225)&(r_-b_>45)&(r_-b_<100)&(g__>180)).astype(np.uint8); ps=lambda p:cv2.fillPoly(np.zeros(big.shape[:2],np.uint8),[np.round(np.array(p)*6).astype(np.int32)],1)
for m,mat in((ear,'Skin'),((big.max(2)<115).astype(np.uint8)&ear,'Lines')):
    for g in tri(m,step=3,minarea=.7,smooth=3): L.setdefault('Ear_Up',[]).append([mat,'patch',g])
L['Face_Side']=[['Skin','patch',g] for g in tri(dil(skin_,5)&ps(T['hairline']),step=3,minarea=2,smooth=3)]+L['Face_Side']; L['Ear_Up']+=[['Coral','patch',g] for g in tri(dil(op(red_&ps(T['behind_ear']),3),3),step=3,minarea=6,smooth=3)]
wht=dil((big.min(2)>120).astype(np.uint8),3)&(1-dil(op(bg,15),9)); hz=ps([(375,50),(492,46),(437.5,93),(421,96),(375,167)])
L['Face_Side']+=[['Edge_Line','ink',ribbon(q,.7,.3)] for q in strokes(wht&hz,hz,minlen=9,cut=1.)]
L['Ear_Up']+=[['Hair','patch',g] for g in tri((1-red_)&(1-dil(skin_,5))&(1-dil(bg,9))&ps([[402,188],[402,150],[424,112],[431,122],[433,132],[428,150],[420,172],[414,188]]),step=4,minarea=10,smooth=3)]
K=K_
g_=lambda P:f_(P,320,20,7.)
front=g_([(860,60),(980,120),(1080,300),(1075,560),(1045,640),(1024,700),(1024,860),(960,940),(840,1030),(560,1030),(500,1015),(420,1040),(330,1050),(180,1050),(200,560),(260,260),(420,110),(640,50)])
L['Face_Front']=face(fr,(342,24,478,172),front,105,7,1.,('Eye_White','Iris','Lines'),T['face_skip'])
# fists, over the plain white wraps
for k,p in(('near',[[806,722],[735,648],[790,604],[836,570],[845,530],[880,496],[915,505],[940,540],[942,575],[925,598],[880,612]]),('far',[[1056,630],[1140,668],[1150,600],[1205,572],[1220,530],[1200,496],[1155,480],[1110,492],[1097,530],[1102,570]])):
    z=poly(p); add('Fists','Lines','ink',[ribbon(q,.95,.45) for q in strokes(dark&z,z,minlen=9,cut=2.)])
json.dump(L,open(HERE/'lines.json','w'))
v=(a[:,:,::-1]//2+110).astype(np.uint8); v=cv2.resize(v,(1368,2000)); col=dict(Navy_Shade=(0,160,0),Lines=(0,0,255),Edge_Line=(255,60,0),Coral_Shade=(0,160,0),Eye_White=(0,200,255),Iris=(255,0,200),Skin=(150,190,250),Coral=(90,90,220))
for n_,g in L.items():
    if n_.endswith('Front') or n_ in ('Face_Side','Curtain_Up','Ear_Up'): continue
    for mat,kind,(V,F) in g:
        for t_ in F: cv2.fillPoly(v,[np.round(np.array(V)[t_]).astype(np.int32)],col[mat])
cv2.imwrite(str(OUT/'trace.png'),v[340:1830,140:1260])

v=cv2.resize(fr[50:172,360:475],None,fx=8,fy=8,interpolation=cv2.INTER_CUBIC)//2+120
for m,k,(V,F) in L['Face_Front']:
    for t_ in F: cv2.fillPoly(v,[np.round((np.array(V)[t_]-[360,50])*8).astype(np.int32)],col[m])
w=cv2.resize(cv2.imread(str(OUT/'trace.png'))[0:330,600:1120],None,fx=2.,fy=2.); q=cv2.resize(up[36:192,415:545]//2+120,None,fx=8,fy=8,interpolation=cv2.INTER_CUBIC)
for m,k,(V,F) in L['Face_Side']:
    for t_ in F: cv2.fillPoly(q,[np.round((np.array(V)[t_]-[415,36])*8).astype(np.int32)],col[m])
h=1000; r=lambda i:cv2.resize(i,None,fx=h/i.shape[0],fy=h/i.shape[0]); cv2.imwrite(str(OUT/'trace_face.png'),np.concatenate([r(v.astype(np.uint8)),r(q),r(w)],1))

v=cv2.resize(fr[440:1200,240:600],None,fx=2,fy=2)//2+120
for m,k,(V,F) in L['Trousers_Front']:
    for t_ in F: cv2.fillPoly(v,[np.round((np.array(V)[t_]-[240,440])*2).astype(np.int32)],col[m])
cv2.imwrite(str(OUT/'trace_front.png'),v)
