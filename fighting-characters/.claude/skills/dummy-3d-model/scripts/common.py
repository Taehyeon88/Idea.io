"""shared numpy helpers. every script runs with the work folder as cwd"""
import numpy as np, json, os
def smooth(x,a,b): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def load_base(): return np.load('s1.npz',allow_pickle=True)
def merge(ref,own):
    """own values override the reference spec, nested"""
    out=dict(ref)
    for k,v in own.items(): out[k]=merge(ref[k],v) if isinstance(v,dict) and isinstance(ref.get(k),dict) else v
    return out
def edges(F):
    E=set()
    for f in F:
        f=[int(k) for k in f if k>=0]
        for a,b in zip(f,f[1:]+f[:1]): E.add((min(a,b),max(a,b)))
    return np.array(sorted(E))
def rings(s,fs,F):
    """vertex rings of a face set, from its border inwards"""
    f=F[fs==s]; vs=set(f.ravel())-{-1}; oth=set(F[fs!=s].ravel())-{-1}
    adj={}
    for q in f:
        q=[k for k in q if k>=0]
        for a,b in zip(q,q[1:]+q[:1]): adj.setdefault(a,set()).add(b); adj.setdefault(b,set()).add(a)
    cur=vs&oth; seen=set(cur); R=[]
    while cur:
        R.append(sorted(cur)); cur={b for a in cur for b in adj[a]}-seen; seen|=cur
    return R
