# Ile originale : silhouette et plan a nous, relief reel (USGS, domaine public) recompose + erosion
import numpy as np, time
from numba import njit, prange
from scipy import ndimage as ni
from PIL import Image
t0=time.time()
N=2048; W=8192.; m=W/N; S=8.8526
D=np.load('dem/kauai.npy',mmap_mode='r')
def patch(cx,cy,ang,flip,n=1100):
    a=np.array(D[max(cy-n,0):cy+n,max(cx-n,0):cx+n]); oy=min(cy,n); ox=min(cx,n)
    bar=ni.binary_dilation(a<=.8,iterations=1); lab,k=ni.label(~bar); sz=np.bincount(lab.ravel()); sz[0]=0; land=lab==sz.argmax()
    land=ni.binary_dilation(land,iterations=1); inv=~land; l2,k2=ni.label(inv); s2=np.bincount(l2.ravel()); big=s2>9000; big[0]=False
    sea=big[l2]; hole=inv&~sea; a=np.where(sea,2.,np.maximum(a,2.)); idx=ni.distance_transform_edt(hole,return_distances=False,return_indices=True)
    fil=a[idx[0],idx[1]]; nh=ni.binary_dilation(hole,iterations=5); a=np.where(nh,ni.gaussian_filter(np.where(nh,fil,a),4),a); print('mer',sea.mean(),'trous',hole.sum())
    return a,ox,oy,np.radians(ang),flip
yy,xx=np.mgrid[0:N,0:N].astype(np.float32); X=(xx-N/2)*m; Y=(yy-N/2)*m
def sample(p,tx,ty):
    a,ox,oy,th,fl=p; u=X-tx; v=Y-ty; c,s=np.cos(th),np.sin(th); uu=(c*u+s*v)/S; vv=(-s*u+c*v)/S
    if fl: uu=-uu
    return ni.map_coordinates(a,[vv+oy,uu+ox],order=3,mode='nearest').astype(np.float32)
rng=np.random.default_rng(7)
def fbm(sc,oct=5,seed=0):
    r=np.random.default_rng(seed); o=np.zeros((N,N),np.float32); amp=1
    for k in range(oct):
        n=max(int(W/sc*2**k),2)+3; g=r.standard_normal((n,n)).astype(np.float32)
        z=ni.zoom(g,(N/(n-3)),order=3)[:N,:N]; o+=amp*z; amp*=.5
    return o/o.std()
# crete de l'ile (retournee + tournee) et cirque a falaises
A=sample(patch(4868+330,3666+330,0,True),-250,250) if False else sample(patch(5190,3990,24,True),-500,300)
B=sample(patch(2230,1040,-118,False),1900,-700)
sm=lambda a,b,x:np.clip((x-a)/(b-a),0,1)**2*(3-2*np.clip((x-a)/(b-a),0,1))
n1=fbm(1500,5,1); n2=fbm(700,4,2)
dB=np.hypot((X-2050)/1500,(Y+750)/1700)+n1*.05
wB=1-sm(.75,1.15,dB)
H=A*(1-wB)+np.minimum(B*.58,620)*wB
# silhouette originale : union de lobes bruites
def lobe(cx,cy,rx,ry,a):
    c,s=np.cos(np.radians(a)),np.sin(np.radians(a)); u=X-cx;v=Y-cy
    return 1-np.hypot((c*u+s*v)/rx,(-s*u+c*v)/ry)
def smax(a,b,k=.12):
    h=np.clip(.5+.5*(a-b)/k,0,1); return b*(1-h)+a*h+k*h*(1-h)
L=lobe(-700,-300,2700,1900,12); L=smax(L,lobe(1900,-600,1500,1900,-20)); L=smax(L,lobe(-1700,1500,1050,1300,30)); L=smax(L,lobe(900,1500,1100,800,-35))
L=L-np.clip(lobe(-300,2100,900,750,0),0,1)*1.1
L=L+n1*.045+n2*.02
np.savez('isl/tmp.npz',H=H,L=L)
shore=sm(-.02,.16,L); H=np.maximum(H,2.0)
land=np.minimum(H,1e9)*shore + 3*sm(-.01,.05,L)
sea=-4-70*sm(0,-.45,L)-6*sm(0,-.06,L)
Hf=np.where(L>0,land,sea); Hf=ni.gaussian_filter(Hf,1.2)
np.save('isl/h0.npy',Hf.astype(np.float32)); print(Hf.max(),time.time()-t0)
def shade(Hf,f,size=1000):
    gy,gx=np.gradient(Hf,m);s=np.clip(.62+(-gx*.7-gy*.7)*.5,0,1.1);sl=np.hypot(gx,gy);t=np.clip((sl-.5)/.6,0,1)[...,None]
    c=(np.array([.4,.58,.3])*(1-t)+np.array([.62,.55,.47])*t)*s[...,None]; w=Hf<0; c[w]=np.stack([.1+Hf[w]*.001,.35+Hf[w]*.003,.5+Hf[w]*.003],-1)
    Image.fromarray((np.clip(c,0,1)*255).astype(np.uint8)).resize((size,size),3).save(f)
if __name__=='__main__': shade(Hf,'isl/h0.png')
