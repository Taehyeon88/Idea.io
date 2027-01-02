"""python mix.py <후보 폴더> <결과 폴더>   Codex가 만든 긴 클립에서 좋은 타격을 잘라 겹치고, 작은 스피커에서도 들리게 배음을 더한다"""
import numpy as np,os,sys,shutil
from scipy.io import wavfile
from scipy import signal
from fractions import Fraction
A,OUT=sys.argv[1:3]; R=44100; os.makedirs(OUT,exist_ok=True)
def long(n):
    r,x=wavfile.read(f'{A}/{n}_long.wav'); x=x.astype(float)/32768; x=x.mean(1) if x.ndim>1 else x; return signal.resample_poly(x,R//300,r//300)
C={n:long(n) for n in ('hit_light_a','hit_heavy_a','hit_heavy_b','hit_finish_a','hit_finish_b','swing_a','swing_b','fall_a','fall_b','block_a','block_b','step_a','step_b','land_a','land_b','cloth_a','cloth_b','crack_a','crack_b','lighter_a','lighter_b','exhale_a','exhale_b','stub_a','stub_b')}
def cut(n,t,length,rate=1.,lead=.004):
    """타격이 시작되는 자리부터. lead: 그 앞에 남기는 초"""
    x=C[n]; i=int(t*R); w=x[max(0,i-int(.06*R)):i+int(.12*R)]; pk=abs(w).max(); on=np.flatnonzero(abs(w)>pk*.10)[0]+max(0,i-int(.06*R)); s=x[max(0,on-int(lead*R)):on+int(length*rate*R)+R//10]
    if rate!=1: q=Fraction(rate).limit_denominator(50); s=signal.resample_poly(s,q.denominator,q.numerator)
    s=np.pad(s,(0,max(0,int(length*R)-len(s))))[:int(length*R)].copy(); return s/abs(s).max()
def fade(x,i=.001,o=.06): a,b=int(i*R),int(o*R); x=x.copy(); x[:a]*=np.linspace(0,1,a); x[-b:]*=np.linspace(1,0,b)**2; return x
def hp(x,f): return signal.sosfilt(signal.butter(2,f,'high',fs=R,output='sos'),x)
def lp(x,f): return signal.sosfilt(signal.butter(2,f,'low',fs=R,output='sos'),x)
def warm(x,d): y=np.tanh(x*d); return y/abs(y).max()
def add(*p):
    n=max(len(x) for x,_ in p); y=np.zeros(n)
    for x,g in p: y[:len(x)]+=x*g
    return y
def save(n,x,peak=-1.): x=fade(hp(x,35)); x=x/abs(x).max()*10**(peak/20); wavfile.write(f'{OUT}/{n}.wav',R,(x*32767).astype(np.int16)); return x
L=[.21,2.07,3.63]; H=[.34,2.13,5.12]; HB=[2.18,3.68,.25]
def light(i): return warm(cut('hit_light_a',L[i],.22),1.8)
def heavy(i,b=.55): return warm(add((cut('hit_heavy_a',H[i],.34),1),(cut('hit_heavy_b',HB[i],.34,.9),b)),2.4)
def finish(i):
    """들어 본 검사에서 hit_finish_a의 첫 타격이 가장 시원하고 묵직했다. 셋 다 그것을 몸통으로 쓰고 높이와 앞소리만 바꾼다"""
    body=cut('hit_finish_a',.33,.55,(1,1.05,.95)[i]); deep=cut(('hit_finish_b','hit_finish_a','hit_finish_b')[i],(.09,3.65,3.52)[i],.55,.72); crack=cut('hit_heavy_a',H[(2,0,1)[i]],.30); mid=hp(warm(body,9),200)      # mid: 낮은 몸통에서 만든 배음. 작은 스피커는 이것을 들려준다
    return warm(add((body,1),(deep,.75),(crack,1.05),(mid,1.0)),3.0)
def swing(n,t,pk):
    x=C[n]; i=int(t*R); e=abs(signal.hilbert(lp(x[i:i+int(.45*R)],6000))); e=np.convolve(e,np.ones(441)/441,'same'); k=i+e.argmax(); s=x[max(0,k-int(.085*R)):k+int(.13*R)]; return fade(hp(s,120),.035,.10)
def fall(n,t,i):
    """빈 상자처럼 울리지 않게 바닥 소리는 줄이고, 속이 찬 가죽이 눌리는 소리와 쓸리는 소리를 얹는다"""
    floor=cut(n,t,.5); stuffed=lp(cut('hit_heavy_b',HB[i],.5,.72),2500); hide=lp(hp(cut('hit_heavy_a',H[2-i],.3,.8),300),3500); scuff=np.concatenate([np.zeros(int(.03*R)),fade(lp(hp(C['swing_b'][int(.34*R):int(.62*R)],400),3000),.03,.15)]); scuff/=abs(scuff).max()
    return warm(add((floor,.55),(stuffed,1),(hide,.45),(scuff,.22)),2.0)
def body(n,t,length,drive,low=.5,rate=1.):
    """움직이는 소리. 생성한 소리가 거의 150Hz 아래라, 낮은 몸통을 줄이고 거기서 만든 배음을 얹는다"""
    x=cut(n,t,length,rate); return warm(add((x,low),(hp(x,180)/max(1e-3,abs(hp(x,180)).max()),.8),(lp(hp(warm(x,drive),180),3200),.7)),1.3)
def flap(n,t,i):
    """두꺼운 코트 자락. 생성한 소리는 앞이 톡 튀어 채찍처럼 들린다. 튀는 앞을 눌러 몸통만 남기고, 높은 쪽을 깎은 쓸림을 천천히 부풀렸다 놓는다"""
    L_=int(.36*R); x=lp(hp(cut(n,t,.36,1,.02),90),700); e=np.sqrt(np.convolve(x**2,np.ones(1323)/1323,'same'))+.02; x=x/e; x/=abs(x).max(); k=int((.33,.57,.36)[i]*R); w=C[('swing_b','swing_a','swing_b')[i]][k:k+L_]; w=lp(lp(hp(np.pad(w,(0,L_-len(w))),140),1300),1300); q=np.linspace(0,1,L_); up=np.sin(np.pi*q**.7)**2
    return fade(lp(add((x*up,.35),(w/abs(w).max()*up,1)),1800),.03,.14)
def part(n,a,b,i,o):
    """a초부터 b초까지 그대로. i, o: 커지고 작아지는 초"""
    x=fade(C[n][int(a*R):int(b*R)],i,o); return x/abs(x).max()
def crack(i):
    """관절 소리. 또렷한 앞소리(a)에 둔한 몸통(b)을 겹친다"""
    return fade(warm(add((cut('crack_a',(2.095,3.60,5.14)[i],.12),.9),(hp(cut('crack_b',(.66,3.594,3.594)[i],.12,(1,1,.9)[i]),160),.7)),1.6),.001,.05)
BLOCK=[('block_a',2.253),('block_b',2.094),('block_b',5.093)]; STEP=[('step_a',2.093),('step_b',2.14),('step_a',3.626),('step_b',5.11)]; LAND=[('land_a',.38),('land_b',2.16),('land_b',5.14)]; CLOTH=[('cloth_a',2.184),('cloth_b',3.741),('cloth_a',3.91)]
if __name__=='__main__':
    for i,(n,t) in enumerate(BLOCK): save(f'block_{i+1}',lp(warm(add((body(n,t,.28,4,1),.6),(lp(cut('hit_heavy_b',HB[i],.28,.8),1100),1)),1.8),1300))      # 막힌 소리라 높은 쪽을 깎고, 속이 찬 몸통을 겹친다. 그대로 쓰면 나무를 두드리는 것 같다
    for i,(n,t) in enumerate(STEP): save(f'step_{i+1}',body(n,t,.17,5,.45))
    for i,(n,t) in enumerate(LAND): save(f'land_{i+1}',body(n,t,.32,7,.8))
    for i in range(3): save(f'crack_{i+1}',crack(i),-3)
    for i,(a,b) in enumerate(((.425,.72),(3.665,3.90))): save(f'lighter_{i+1}',lp(part('lighter_b',a,b,.003,.08),8000),-4)
    for i,q in enumerate(((1,1),(25,23))): save(f'exhale_{i+1}',lp(hp(signal.resample_poly(part('exhale_b',.44,1.50,.09,.35),*q),160),4500),-4)      # exhale_a는 목소리 섞인 한숨처럼 들려 쓰지 않는다
    for i,t in enumerate((.255,3.665)): save(f'stub_{i+1}',lp(lp(cut('stub_a',t,.10),2800),2800),-4)
    for i,(n,t) in enumerate(CLOTH): save(f'cloth_{i+1}',flap(n,t,i),-3)
    for i in range(3): save(f'hit_light_{i+1}',light(i)); save(f'hit_heavy_{i+1}',heavy(i)); save(f'hit_finish_{i+1}',finish(i))
    save('swing_1',swing('swing_a',.59,0),-3); save('swing_2',swing('swing_b',.34,0),-3)
    save('fall_1',fall('fall_a',.13,0)); save('fall_2',fall('fall_b',2.06,1))
