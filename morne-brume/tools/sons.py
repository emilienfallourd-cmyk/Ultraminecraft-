"""Cris et ambiances : couches d'animaux reels (0 A.D., CC-BY-SA 3.0) ralenties et melangees, plus synthese"""
import numpy as np,subprocess,os,sys
from scipy import signal as sg
S='/tmp/claude-0/s/489448161829/scratchpad/w/snd/';O='../son/';os.makedirs(O,exist_ok=True);SR=32000;rng=np.random.default_rng(3)
def lit(n): r=subprocess.run(['ffmpeg','-v','error','-i',S+n+'.ogg','-ac','1','-ar',str(SR),'-f','f32le','-'],capture_output=True).stdout;a=np.frombuffer(r,np.float32).astype(float);return a/(np.abs(a).max()+1e-9)
def vit(a,k): i=np.arange(0,len(a)-1,k);return np.interp(i,np.arange(len(a)),a)
def bp(a,lo,hi,o=2): return sg.sosfilt(sg.butter(o,[lo/(SR/2),min(hi/(SR/2),.98)],'band',output='sos'),a)
def lp(a,f,o=2): return sg.sosfilt(sg.butter(o,f/(SR/2),output='sos'),a)
def env(n,a,d,s=1.): t=np.arange(n)/SR;T=n/SR;return np.clip(t/a,0,1)*np.clip((T-t)/d,0,1)**s
def mix(*L): n=max(len(a)+int(o*SR) for a,o,g in L);r=np.zeros(n);[r.__setitem__(slice(int(o*SR),int(o*SR)+len(a)),r[int(o*SR):int(o*SR)+len(a)]+a*g) for a,o,g in L];return r
def rev(a,t=1.6,w=.25,f=2600): n=int(t*SR);h=rng.standard_normal(n)*np.exp(-np.arange(n)/SR*5.5/t);h=lp(h,f);h/=np.sqrt((h**2).sum());b=sg.fftconvolve(np.r_[a,np.zeros(n)],h);r=np.r_[a,np.zeros(len(b)-len(a))]+b*w;return r[:len(a)+n]
def sat(a,k): a=a/(np.abs(a).max()+1e-9);return np.tanh(a*k)/np.tanh(k)
def out(n,a,br='96k',st=False,norm=.89): a=a/(np.abs(a).max()+1e-9)*norm;a=a.astype(np.float32);subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac','1','-i','-','-b:a',br,O+n+'.mp3'],input=a.tobytes(),check=True)
def sub(n,f0,f1): f=np.linspace(f0,f1,n);p=np.cumsum(f)/SR*2*np.pi;return np.sin(p)+.5*np.sin(p*2+.4)+.25*np.sin(p*3)
def rale(n,f): # grondement pulse
    t=np.arange(n)/SR;j=np.cumsum(f*(1+.16*np.interp(t,np.arange(0,t[-1]+.2,.06),rng.standard_normal(int(t[-1]/.06)+5)[:len(np.arange(0,t[-1]+.2,.06))])))/SR;p=(j%1);x=np.exp(-p*9)*rng.standard_normal(n);return bp(x,60,900)
def trex(v):
    e=vit(lit(f'elephant_attack{v}'),.52);l=vit(lit(f'lion_attack{1+v%2}'),.55);l2=vit(lit('lion_select1'),.42);n=max(len(e),len(l));s=sub(n,52,33)*env(n,.12,1.2);a=mix((sat(lp(e,2600),2.2),0,.75),(sat(l,2.6),.05,.95),(sat(l2,2.),.25,.7),(s,0,.42),(rale(n,27)*env(n,.3,1.2)*6,.1,.35));return rev(sat(a*env(len(a),.03,.9),2.2),2.6,.30,1800)
def horn(): # crete resonante : tube a deux branches
    n=int(3.4*SR);t=np.arange(n)/SR;f=np.interp(t,[0,.35,1.2,2.2,3.4],[62,96,92,104,74])*(1+.006*np.sin(2*np.pi*5*t));p=np.cumsum(f)/SR*2*np.pi;a=sum(np.sin(p*k+k*.7)*g for k,g in zip(range(1,13),[1,.9,.8,.62,.5,.55,.35,.3,.18,.14,.1,.07]));a=a*(1+.12*lp(rng.standard_normal(n),60)*8);a+=bp(rng.standard_normal(n),200,900)*.25;return rev(sat(a*env(n,.25,.9),1.4),2.4,.4,2200)
def cri(n,k,lo=40,hi=5000,dr=1.6,r=.22,t=1.4): a=vit(lit(n),k);a=bp(a,lo,hi);return rev(sat(a*env(len(a),.01,.12),dr),t,r)
D=dict(trex1=lambda:trex(1),trex2=lambda:trex(2),trex_gr=lambda:rev(mix((sat(vit(lit('lion_select1'),.40),2.4),0,1),(rale(int(2.6*SR),23)*env(int(2.6*SR),.4,1.)*7,.0,.6)),1.8,.25,1500),
 tricera1=lambda:cri('cattle_03',.52,40,3000),tricera2=lambda:cri('cattle_06',.58,40,3000),
 brachio1=lambda:rev(mix((sat(vit(lit('cattle_04'),.30),1.6),0,.9),(sat(vit(lit('elephant_select1'),.42),1.5),.4,.5),(sub(int(3*SR),58,41)*env(int(3*SR),.8,1.4),0,.35)),3.4,.5,1500),brachio2=lambda:rev(mix((sat(vit(lit('cattle_02'),.27),1.6),0,1),(sub(int(3*SR),48,66)*env(int(3*SR),.8,1.4),0,.3)),3.4,.5,1500),
 para1=horn,para2=lambda:rev(sat(vit(horn(),1.32)[:int(1.6*SR)]*env(int(1.6*SR),.1,.5),1.5),2,.3),petit=lambda:rev(mix((vit(horn(),2.6)[:int(.8*SR)]*env(int(.8*SR),.05,.3),0,1),(vit(horn(),2.9)[:int(.6*SR)]*env(int(.6*SR),.05,.3),.9,.8)),1.2,.25),
 stego1=lambda:cri('cattle_07',.45,40,2400),stego2=lambda:cri('pig_10',.42,40,2400),ankylo1=lambda:cri('pig_12',.38,35,2000),ankylo2=lambda:cri('camel_10',.5,40,2200),
 spino1=lambda:rev(sat(mix((vit(lit('camel_10'),.50),0,.8),(vit(lit('lion_attack2'),.62),.05,.8),(vit(lit('death_camel_10'),.5),.1,.6)),2.4),2.4,.3,2400),spino2=lambda:cri('lion_select1',.5,40,2500,2.2),
 utah1=lambda:rev(sat(mix((vit(lit('flamingo_10'),.60),0,.8),(vit(lit('horse_attack2'),.72),.02,.7)),2.2),1.3,.22),utah2=lambda:rev(sat(mix((vit(lit('peacock_call_01'),.55),0,.7),(vit(lit('pig_death'),.7),.05,.6)),2.2),1.4,.25),utah_gr=lambda:rev(sat(vit(lit('lion_select1'),.8),1.8),.9,.18),
 galli1=lambda:cri('goat_13',1.25,200,6000),galli2=lambda:cri('flamingo_10',1.05,200,6000),compso1=lambda:cri('chicken_11',1.55,400,9000,1.4,.12,.7),compso2=lambda:cri('chicken_12',1.7,400,9000,1.4,.12,.7),ptera1=lambda:cri('peacock_call_01',.85,250,7000,1.6,.35,2.2),ptera2=lambda:cri('flamingo_10',.78,250,7000,1.6,.35,2.2),
 pas=lambda:rev(mix((sub(int(.5*SR),62,28)*env(int(.5*SR),.004,.45,2),0,1),(lp(rng.standard_normal(int(.35*SR)),420)*env(int(.35*SR),.003,.33,3)*4,0,.8)),.5,.15,700))
def boucle(a,f=1.5): k=int(f*SR);b=a[:-k].copy();w=np.linspace(0,1,k);b[:k]=b[:k]*np.sqrt(w)+a[-k:]*np.sqrt(1-w);return b
def nuit():
    n=int(20*SR);t=np.arange(n)/SR;a=np.zeros(n)
    for i in range(9): f=rng.uniform(3200,5600);r=rng.uniform(9,22);g=rng.uniform(.03,.10);p=rng.uniform(0,6);a+=g*np.sin(2*np.pi*f*t+p)*np.clip(np.sin(2*np.pi*r*t+p),0,1)**2*np.clip(np.sin(2*np.pi*t/rng.choice([2.,2.5,4.,5.])+p)*2+.7,0,1)
    for i in range(34): f=rng.uniform(700,1700);d=int(.11*SR);o=rng.integers(0,n-SR);[a.__setitem__(slice(o+k*int(.19*SR),o+k*int(.19*SR)+d),a[o+k*int(.19*SR):o+k*int(.19*SR)+d]+.10*np.sin(2*np.pi*(f+240*np.arange(d)/d)*np.arange(d)/SR)*np.hanning(d)) for k in range(rng.integers(2,5))]
    return a+lp(rng.standard_normal(n),500)*.06
A=dict(jour=lambda:boucle(mix((lit('day_tropical_10'),0,.7),(lit('day_tropical_11'),1.5,.6))),nuit=nuit,mer=lambda:boucle(mix((lit('wave_21'),0,1),(lit('wavecrash_21'),1,.5))),riviere=lambda:boucle(lit('river_med_21')),cascade=lambda:boucle(lit('waterfall_31')),pluie=lambda:boucle(lit('rain_12')),feuilles=lambda:boucle(lit('windleaves_10')),tonnerre1=lambda:lit('thunder_10'),tonnerre2=lambda:lit('thunder_11'))
def fait(i):
    n,(f,b)=i; a=f(); out(n,a,b); return n,round(len(a)/SR,1)
if __name__=='__main__':
    T={**{k:(v,'80k') for k,v in D.items()},**{k:(v,'80k') for k,v in A.items()}}
    for i in T.items():
        try: print(*fait(i),end=' | ')
        except Exception as e: print('ECHEC',i[0],e)
