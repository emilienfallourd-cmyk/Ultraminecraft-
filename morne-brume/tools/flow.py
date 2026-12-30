import numpy as np,heapq
from numba import njit
from PIL import Image,ImageDraw
from scipy import ndimage as ni
h=np.load('isl/h1.npy').astype(np.float64); M=1024; h2=h.reshape(M,2,M,2).mean((1,3)); m=8.
@njit
def flood(h):
    N=h.shape[0];f=h.copy();rec=np.full(N*N,-1,np.int64);done=np.zeros(N*N,np.bool_);order=np.empty(N*N,np.int64);k=0
    q=[(0.0,0)];q.pop()
    for i in range(N):
        for j in range(N):
            if h[i,j]<=0: 
                heapq.heappush(q,(h[i,j],i*N+j));done[i*N+j]=True
    while q:
        z,c=heapq.heappop(q);order[k]=c;k+=1;i=c//N;j=c%N
        for a in (-1,0,1):
            for b in (-1,0,1):
                y=i+a;x=j+b
                if (a or b) and 0<=y<N and 0<=x<N and not done[y*N+x]:
                    d=y*N+x;done[d]=True;rec[d]=c;f[y,x]=max(h[y,x],z+1e-3);heapq.heappush(q,(f[y,x],d))
    acc=np.ones(N*N)
    for t in range(k-1,-1,-1):
        c=order[t]
        if rec[c]>=0: acc[rec[c]]+=acc[c]
    return f,rec,acc.reshape(N,N)
f,rec,acc=flood(h2); np.savez('isl/flow.npz',f=f,rec=rec,acc=acc)
gy,gx=np.gradient(ni.gaussian_filter(h2,3),m);sl=np.degrees(np.arctan(np.hypot(gx,gy)))
im=np.zeros((M,M,3));land=h2>0
im[land]=[.75,.2,.15];im[land&(sl<25)]=[.85,.6,.2];im[land&(sl<14)]=[.4,.65,.3];im[land&(sl<7)]=[.55,.85,.5]
g2y,g2x=np.gradient(h2,m);im*=np.clip(.75+(-g2x-g2y)*.5,.35,1.2)[...,None];im[~land]=[.1,.25,.45]
im[(acc>900)&land]=[.1,.4,1];im[land&(f-h2>2.5)]=[.3,.8,1]
I=Image.fromarray((np.clip(im,0,1)*255).astype(np.uint8)).resize((1280,1280),0);d=ImageDraw.Draw(I)
for k in range(-4000,4001,500):
    p=(k+4096)/8192*1280;d.line([(p,0),(p,1280)],fill=(255,255,255,) if k==0 else (90,90,90));d.line([(0,p),(1280,p)],fill=(255,255,255) if k==0 else (90,90,90));d.text((p+2,2),str(k),fill='white');d.text((2,p+2),str(k),fill='white')
for y in range(-3500,3500,500):
    for x in range(-3500,3500,500):
        v=h2[int((y+4096)/8),int((x+4096)/8)]
        if v>0: d.text(((x+4096)/6.4+2,(y+4096)/6.4+2),str(int(v)),fill='black')
I.save('isl/flow.png')
