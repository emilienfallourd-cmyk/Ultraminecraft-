import numpy as np,time,sys
from numba import njit
from scipy import ndimage as ni
sys.argv=['x']
exec(open('scripts/island1.py').read().split('if __name__')[0])
t0=time.time()
n3=fbm(1100,7,11); n4=fbm(420,6,12); n5=fbm(160,5,13)
# deformation du domaine + bruit fractal : cote decoupee
def warp(a,dx,dy): return ni.map_coordinates(a,[np.clip(yy+dy,0,N-1),np.clip(xx+dx,0,N-1)],order=1)
Lw=warp(L,n3*34+n4*10,fbm(1100,7,14)*34+fbm(420,6,15)*10)+n3*.030+n4*.018+n5*.007
# pitons rocheux au large
for (px,py,r) in [(3050,900,90),(3180,1180,60),(2850,1500,70),(-3500,-1250,110),(-3650,-900,65),(150,2700,80),(-250,2950,55),(900,-2750,95),(1150,-2900,50)]:
    q=1-np.hypot(X-px,Y-py)/(r*(1+n5*.22)); Lw=np.maximum(Lw,q*.35)
stack=np.zeros((N,N),np.float32)
for (px,py,r,h) in [(3050,900,90,75),(3180,1180,60,48),(2850,1500,70,60),(-3500,-1250,110,88),(-3650,-900,65,40),(150,2700,80,66),(-250,2950,55,34),(900,-2750,95,80),(1150,-2900,50,38)]:
    q=1-np.hypot(X-px,Y-py)/(r*(1+n5*.2)); stack=np.maximum(stack,h*sm(0,.45,q)*(1+.12*n5))
flat=1-sm(8,60,ni.gaussian_filter(H,14))          # plaines basses du sud-ouest : on leur donne des collines
roll=(18+13*n1+9*n2+3*n4)
H2=H+flat*np.clip(roll,1,70)
cliffy=np.clip(.5+.6*fbm(1300,3,21),0,1)           # cotes hautes ou plages selon l'endroit
wid=.028+.12*(1-cliffy)
shore=sm(-.004,1,np.clip(Lw/wid,-1,1))
H3=H2*shore+2.2*sm(-.004,.012,Lw)
H3=np.maximum(H3,stack)
sea=-1.2-9*sm(0,-.05,Lw)-60*sm(-.05,-.5,Lw)
h=np.where((Lw>0)|(stack>1),H3,sea).astype(np.float32)
h=ni.gaussian_filter(h,.9)+np.where(h>3,(n5*1.1+fbm(60,4,33)*.6),0).astype(np.float32)
@njit(fastmath=True)
def erode(h,nd,seed,cell):
    np.random.seed(seed); N=h.shape[0]
    R=3; br=[];bw=[];s=0.
    for j in range(-R,R+1):
        for i in range(-R,R+1):
            d=(i*i+j*j)**.5
            if d<R: br.append((j,i)); bw.append(R-d); s+=R-d
    for k in range(len(bw)): bw[k]/=s
    for d in range(nd):
        x=np.random.random()*(N-9)+4;y=np.random.random()*(N-9)+4
        if h[int(y),int(x)]<1: continue
        dx=dy=0.;v=1.;w=1.;sed=0.
        for it in range(90):
            ix=int(x);iy=int(y);fx=x-ix;fy=y-iy
            a=h[iy,ix];b=h[iy,ix+1];c=h[iy+1,ix];e=h[iy+1,ix+1]
            gx=(b-a)*(1-fy)+(e-c)*fy; gy=(c-a)*(1-fx)+(e-b)*fx
            h0=a*(1-fx)*(1-fy)+b*fx*(1-fy)+c*(1-fx)*fy+e*fx*fy
            dx=dx*.12-gx*.88;dy=dy*.12-gy*.88;l=(dx*dx+dy*dy)**.5
            if l<1e-6: break
            dx/=l;dy/=l;x+=dx;y+=dy
            if x<4 or y<4 or x>N-5 or y>N-5: break
            jx=int(x);jy=int(y);gx2=x-jx;gy2=y-jy
            h1=h[jy,jx]*(1-gx2)*(1-gy2)+h[jy,jx+1]*gx2*(1-gy2)+h[jy+1,jx]*(1-gx2)*gy2+h[jy+1,jx+1]*gx2*gy2
            dh=(h1-h0)/cell
            if h1<.3: break
            cap=max(-dh,.012)*v*w*5.
            if sed>cap or dh>0:
                dep=min(dh*cell,sed) if dh>0 else (sed-cap)*.3
                sed-=dep
                h[iy,ix]+=dep*(1-fx)*(1-fy);h[iy,ix+1]+=dep*fx*(1-fy);h[iy+1,ix]+=dep*(1-fx)*fy;h[iy+1,ix+1]+=dep*fx*fy
            else:
                er=min((cap-sed)*.3,-dh*cell)
                for k in range(len(br)):
                    q=br[k];z=er*bw[k];h[iy+q[0],ix+q[1]]-=z
                sed+=er
            v=max(v*v-dh*4*cell*.25,.0)**.5;v=min(v,6.);w*=.985
@njit(fastmath=True)
def thermal(h,it,cell,tal):
    N=h.shape[0]
    for k in range(it):
        for y in range(1,N-1):
            for x in range(1,N-1):
                if h[y,x]<.5: continue
                for (j,i) in ((0,1),(1,0),(0,-1),(-1,0)):
                    d=h[y,x]-h[y+j,x+i]
                    if d>tal*cell: q=(d-tal*cell)*.2; h[y,x]-=q;h[y+j,x+i]+=q
erode(h,900000,5,m); thermal(h,2,m,2.4)
np.save('isl/h1.npy',h); np.save('isl/L.npy',Lw.astype(np.float32)); print(h.max(),(h>0).mean()*W*W/1e6,'km2',time.time()-t0)
shade(h,'isl/h1.png',1200)
