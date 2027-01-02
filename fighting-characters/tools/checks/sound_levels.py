import sys,glob,os,numpy as np
from scipy.io import wavfile
from scipy import signal
for p in sorted(glob.glob(sys.argv[1]+'/*.wav')):
    r,x=wavfile.read(p); x=x/32768.; db=lambda v:20*np.log10(max(v,1e-9)); f,P=signal.welch(x,r,nperseg=2048); w=int(.05*r); e=np.sqrt(np.convolve(x**2,np.ones(w)/w,'same')); on=np.flatnonzero(abs(x)>abs(x).max()*.1)[0]/r*1000
    small=signal.sosfilt(signal.butter(4,200,'high',fs=r,output='sos'),x); es=np.sqrt(np.convolve(small**2,np.ones(w)/w,'same')); k=e.argmax(); b=np.flatnonzero(e[k:]<e[k]*.1)
    print(f'{os.path.basename(p):20} {len(x)/r:.2f}s lead {on:4.1f}ms loud {db(e.max()):6.1f} small-speaker {db(es.max()):6.1f} centroid {(f*P).sum()/P.sum():6.0f} tail {(b[0]/r if len(b) else 9):.2f} clip {int((abs(x)>.999).sum())}')
