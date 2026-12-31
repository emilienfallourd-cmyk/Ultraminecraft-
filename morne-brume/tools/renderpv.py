import numpy as np,sculpt as S
from PIL import Image
OUT='/tmp/claude-0/s/489448161829/scratchpad/w/'
def render(r,view,W,H,cen,scale,ss=2):
    import math
    V,F,uv,n0,ao,gl,alb,nor,fe,sc=r; a,b=np.radians(view);R=np.array([[math.cos(a),0,-math.sin(a)],[math.sin(b)*math.sin(a),math.cos(b),math.sin(b)*math.cos(a)],[math.cos(b)*math.sin(a),-math.sin(b),math.cos(b)*math.cos(a)]])
    w,h=W*ss,H*ss;s=w/scale;q=(V-np.array(cen))@R.T;p=np.stack([w/2+q[:,0]*s,h/2-q[:,1]*s,q[:,2]],1); TS=alb.shape[0]
    im=np.zeros((h,w,3));z=np.full((h,w),-1e9);S.raster(p,F.astype(np.int64),n0,np.hstack([uv,ao[:,None]]),w,h,im,z); im2=np.zeros((h,w,3));z2=np.full((h,w),-1e9);S.raster(p,F.astype(np.int64),n0,np.hstack([gl[:,None],n0[:,:2]]),w,h,im2,z2); im3=np.zeros((h,w,3));z3=np.full((h,w),-1e9);S.raster(p,F.astype(np.int64),n0,np.hstack([n0[:,2:],n0[:,:2]]),w,h,im3,z3)
    m=z>-1e8;u=np.clip((im[...,0]*TS).astype(int),0,TS-1);v=np.clip((im[...,1]*TS).astype(int),0,TS-1); c=alb[v,u]**2.2;n=nor[v,u].copy();o=im[...,2:3]; g=im2[...,0:1]; ey=(im[...,1]>.937); n[ey]=np.stack([im2[...,1],im2[...,2],im3[...,0]],-1)[ey]; n/=np.linalg.norm(n,axis=-1,keepdims=True)+1e-9
    L=R.T@np.array([-.5,.7,.55]);L/=np.linalg.norm(L);hv=L+R[2];hv/=np.linalg.norm(hv); d=np.clip(n@L,0,1)[...,None];up=n[...,1:2]*.5+.5; ro=.62-.5*g; ex=2/ro**4; sp=np.clip(n@hv,0,1)[...,None]**ex*(ex+8)/25*.04
    x=c*(d*np.array([2.7,2.4,2.0])*(.4+.6*o)+o*(up*np.array([.42,.52,.66])+(1-up)*np.array([.24,.2,.13])))+sp*d*2.4*o
    bg=np.array([.32,.36,.34]);x[~m]=bg; x=(x*(2.51*x+.03))/(x*(2.43*x+.59)+.14);x=np.clip(x,0,1)**(1/2.2);return (x.reshape(H,ss,W,ss,3).mean((1,3))*255).astype(np.uint8)
def pv(n,r):
    V=r[0];sc=r[-1];c=(V.max(0)+V.min(0))/2;L=np.ptp(V[:,0])*1.04; hh=int(1100*min(max(np.ptp(V[:,1])/np.ptp(V[:,0])*1.08,.45),.85))
    a=render(r,(0,3),1100,hh,c,max(L,np.ptp(V[:,1])*1.08*1100/hh)); b=render(r,(38,8),1100,620,np.array([*sc.hc[:2],0]),sc.hr*2.7)
    Image.fromarray(np.vstack([a,b])).save(OUT+f'bk_{n}.png')
