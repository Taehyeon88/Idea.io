"""garment regions as signed fields (>0 = covered). always fed with CANONICAL positions, so one set of numbers fits every body"""
import numpy as np
def sm(x,a,b): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def limb(v,s,names):
    """signed-ish garment fields from rest position. returns dict of values > 0 inside"""
    H=s['head']; ix={str(n):i for i,n in enumerate(names)}
    q=np.stack([np.abs(v[:,0]),v[:,1],v[:,2]],1); f={}
    el,wr=H[ix['forearm.L']],H[ix['hand.L']]; ax=wr-el; L=np.linalg.norm(ax); ax/=L
    t=((q-el)@ax)/L; rad=np.linalg.norm((q-el)-((q-el)@ax)[:,None]*ax,axis=1)
    f['arm_t']=t; f['arm_r']=rad; f['q']=q
    sh=H[ix['upper_arm.L']]; f['sh']=sh
    return f
def masks(v,s,names,aw,aws,o):
    f=limb(v,s,names); q=f['q']; x,y,z=q.T
    H=s['head']; ix={str(n):i for i,n in enumerate(names)}
    # sleeveless top: armhole runs from the neck side of the shoulder down to below the armpit
    cut=.118+.30*np.clip(1.455-z,0,None)-.012*sm(-y,.02,.10)+7*np.clip(1.425-z,0,None)**2*sm(-y,-.03,.05)+.5*np.clip(1.345-z,0,None)*(1-sm(-y,-.02,.03))
    side=(.43-aws)*.16; c2=cut-x; h=np.clip(.5+.5*(side-c2)/.030,0,1); body=side*(1-h)+c2*h-.030*h*(1-h)   # smooth union -> round armhole
    top=np.minimum(body,np.minimum(z-o['waist_z'],(o['collar_z']+.36*(y+.030))-z))
    pants=np.minimum(o['waist_z']-z,z-o['pants_hem_z']); pants=np.where(aw>.5,-.01,pants)
    t=f['arm_t']; wrap=np.where((aw>.5),(t-o.get('wrap_from',.30))*.25,-.01) if o['wraps'] else np.full(len(t),-.01)
    if o['sleeve'] is not None:      # 0 = shoulder, 1 = elbow, 2 = wrist
        a,b=f['sh'],H[ix['forearm.L']]; ax=b-a; L=np.linalg.norm(ax); u=((q-a)@(ax/L))/L; u=np.where(t>0,1+t,np.minimum(u,1)); e=(o['sleeve']-u)*.25
        top=np.minimum(np.where(aws>.12,e,.05),np.minimum(np.where(aw>.5,.05,z-o['waist_z']),o['collar_z']+.36*(y+.030)-z))
    shoe=.075-z if o['shoes'] else np.full(len(t),-.01)
    return dict(shoe=shoe,top=top,pants=pants,wrap=wrap,t=t,q=q)
def thickness(V,s,W,names,o):
    aw=s_aw(W,names); m=masks(V,s,names,aw,smooth_aw(aw,s['E']),o); th=np.zeros(len(V))
    th=np.maximum(th,.0022*sm(m['top'],-.004,.006)); th=np.maximum(th,.0040*sm(m['pants'],-.004,.006))
    hand=sum(W[:,i] for i,n in enumerate(names) if str(n).split('_')[0] in('index','middle','ring','pinky','thumb'))
    th=np.maximum(th,.0035*sm(m['wrap'],-.004,.006)*(1-.75*np.clip(hand,0,1)))
    return th
def s_aw(W,names):
    return sum(W[:,i] for i,n in enumerate(names) if str(n)[:-2] in('upper_arm','forearm','hand') or str(n).split('_')[0] in('index','middle','ring','pinky','thumb'))

def smooth_aw(aw,E,n=24):
    deg=np.bincount(E.ravel(),minlength=len(aw)); a=aw.copy()
    for _ in range(n): s=np.bincount(E[:,0],a[E[:,1]],len(a))+np.bincount(E[:,1],a[E[:,0]],len(a)); a=(a+s/deg)/2
    return a
