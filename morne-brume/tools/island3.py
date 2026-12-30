import numpy as np,heapq,json,time
from numba import njit
from scipy import ndimage as ni
from scipy.interpolate import splprep,splev
from PIL import Image,ImageDraw
t0=time.time()
N=2048;W=8192.;m=4.;h=np.load('isl/h1.npy').astype(np.float64)
yy,xx=np.mgrid[0:N,0:N];X=(xx-N/2)*m;Y=(yy-N/2)*m
P=lambda x,y:((x+W/2)/m,(y+W/2)/m)
def at(a,x,y): return ni.map_coordinates(a,[np.atleast_1d((np.asarray(y)+W/2)/m),np.atleast_1d((np.asarray(x)+W/2)/m)],order=1,mode='nearest')
sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
rs=np.random.default_rng(3)
def noise(sc,o,seed):
    r=np.random.default_rng(seed);z=np.zeros((N,N));a=1
    for k in range(o):
        n=max(int(W/sc*2**k),2)+3;z+=a*ni.zoom(r.standard_normal((n,n)),N/(n-3),order=3)[:N,:N];a*=.5
    return z/z.std()
# --- lacs : niveau choisi, le reste des cuvettes est comble
F=np.load('isl/flow.npz');f=ni.zoom(F['f'],2,order=1)[:N,:N]
LK=[dict(n='Lac Noir',x=-650,y=-1560,r=1150),dict(n='Étang aux Brumes',x=250,y=-1100,r=420),dict(n='Lac du Cirque',x=1500,y=520,r=520)]
basin=f-h>1.0; lab,nl=ni.label(basin); keep=np.zeros_like(basin); lakes=[]
for L in LK:
    ix,iy=map(int,P(L['x'],L['y'])); win=lab[iy-25:iy+25,ix-25:ix+25]; v=win[win>0]
    k=np.bincount(v).argmax(); M=(lab==k)&(np.hypot(X-L['x'],Y-L['y'])<L['r']); lev=float(np.percentile(f[M],20))
    d=lev-h[M]; drop=max(min(np.percentile(d,97)*.45,7),1.0) if L['n']=='Lac Noir' else 1.2
    lev-=drop; h=np.where(M&(h<lev),lev-(lev-h)*1.0-1.2*sm(0,2,lev-h),h); lakes.append(dict(n=L['n'],level=round(lev,2),x=L['x'],y=L['y'],r=L['r'])); keep|=M; print(L['n'],lev,'max prof',(lev-h[M]).max(),'surface ha',(h[M]<lev).sum()*16/1e4)
fill=basin&~keep&(h>.5); g=ni.gaussian_filter(np.where(fill,f,h),4); a=ni.gaussian_filter(fill.astype(float),3); h=np.where(h>.5,h*(1-a)+np.maximum(g,h)*a,h)
# --- plateformes
PAD=[('station',450,270,120,92),('port',600,-1985,95,None),('phare',-760,-2660,34,None),('belvedere',120,820,30,None),('turbine',1850,905,26,None),('camp',-1480,1330,55,None),('relais',-1130,60,24,None),('nurserie',220,-520,60,None)]
pads={}
for (n,x,y,r,z) in PAD:
    d=np.hypot(X-x,Y-y)
    if z is None: z=float(np.median(h[d<r]))
    if n=='port': z=3.4
    b=1-sm(r,r*1.75,d); h=h*(1-b)+z*b; pads[n]=dict(x=x,y=y,r=r,z=round(z,2))
# --- enclos : polygones cherchant le terrain le plus doux
gy,gx=np.gradient(ni.gaussian_filter(h,4),m);S=np.hypot(gx,gy)
wat=np.zeros((N,N),bool)
for L in lakes: wat|=(np.hypot(X-L['x'],Y-L['y'])<L['r']+60)&(h<L['level'])&keep
wat|=h<1.5
EN=[('cornes','Prairie des Cornes',-760,-2370,400,250,0),('lac','Rives du Lac Noir',-660,-1500,470,370,20),('vents','Plateau des Vents',235,-1660,280,235,0),('plaques','Vallon des Plaques',-430,-620,330,420,0),('roi','Cirque du Roi',1660,-190,430,520,20),('combe','Haute-Combe',2150,-1500,300,430,25),('geants','Plaine des Géants',-2180,1750,720,820,0)]
enc=[];K=56;Rr=np.linspace(.72,1.25,28)
for (i,n,cx,cy,rx,ry,ang) in EN:
    A=np.linspace(0,2*np.pi,K,endpoint=False);ca,sa=np.cos(np.radians(ang)),np.sin(np.radians(ang))
    ux=rx*np.cos(A);uy=ry*np.sin(A);px=ca*ux-sa*uy;py=sa*ux+ca*uy
    C=np.zeros((K,len(Rr)));wr=np.random.default_rng(len(enc)+5);wob=sum(wr.uniform(.03,.085)*np.sin(k*A+wr.uniform(0,6.3)) for k in (2,3,4,5,7))
    for j,r in enumerate(Rr):
        s=at(S,cx+px*r,cy+py*r);ww=at(wat.astype(float),cx+px*r,cy+py*r);C[:,j]=(s/.25)**2*1.2+ww*25+((r-1-wob)/.3)**2*.7
    best=None
    for st in range(0,len(Rr),3):
        D=np.full(len(Rr),1e9);D[st]=C[0,st];bk=[]
        for k in range(1,K+1):
            T=D[None]+((Rr[:,None]-Rr[None])/.028)**2*.35;b=T.argmin(1);D=T.min(1)+C[k%K];bk.append(b)
        if best is None or D[st]<best[0]: best=(D[st],st,bk)
    q=best[1];idx=[0]*K
    for k in range(K,0,-1):
        q=best[2][k-1][q];idx[(k-1)%K]=q
    r=Rr[idx];r=ni.gaussian_filter1d(r,1.0,mode='wrap');pts=np.stack([cx+px*r,cy+py*r],1)
    enc.append(dict(id=i,n=n,x=cx,y=cy,pts=pts))
def polymask(p):
    I=Image.new('L',(N,N));ImageDraw.Draw(I).polygon([tuple(P(*q)) for q in p],fill=1);return np.asarray(I)>0
encM=np.zeros((N,N),np.int32)
for k,e in enumerate(enc): encM[polymask(e['pts'])]=k+1
# --- routes : A* limite en pente
c4=4;M=N//c4;hs=ni.gaussian_filter(h,3)[::c4,::c4].copy();ws=ni.binary_dilation(wat,iterations=5)[::c4,::c4];es=ni.binary_dilation(encM>0,iterations=5)[::c4,::c4]
@njit
def astar(h,block,road,sx,sy,gx,gy,cell):
    N=h.shape[0];D=np.full((N,N),1e18);prev=np.full((N,N),-1,np.int64);D[sy,sx]=0;q=[(0.,sy*N+sx)]
    mv=[(a,b) for a in range(-3,4) for b in range(-3,4) if (a or b) and not (a%2==0 and b%2==0) and not (a%3==0 and b%3==0)]
    while q:
        f,c=heapq.heappop(q);y=c//N;x=c%N
        if x==gx and y==gy: break
        if f>D[y,x]+cell*((x-gx)**2+(y-gy)**2)**.5+1e-6: continue
        for (j,i) in mv:
            v=y+j;u=x+i
            if v<1 or u<1 or v>N-2 or u>N-2 or block[v,u]: continue
            d=cell*(i*i+j*j)**.5;s=abs(h[v,u]-h[y,x])/d
            cs=(((h[v,u+1]-h[v,u-1])**2+(h[v+1,u]-h[v-1,u])**2)**.5)/(2*cell)
            k=1+(s/.10)**2*1.6+(12*(s-.17)/.05 if s>.17 else 0)+cs*2.2
            if road[v,u] : k*=.35
            w=D[y,x]+d*k
            if w<D[v,u]: D[v,u]=w;prev[v,u]=c;heapq.heappush(q,(w+cell*((u-gx)**2+(v-gy)**2)**.5,v*N+u))
    p=[(gx,gy)]
    while prev[p[-1][1],p[-1][0]]>=0: c=prev[p[-1][1],p[-1][0]];p.append((c%N,c//N))
    return p
road=np.zeros((M,M),np.bool_);roads=[]
def gate(eid,tx,ty):
    e=next(e for e in enc if e['id']==eid);p=e['pts'];s=at(S,p[:,0],p[:,1]);d=np.hypot(p[:,0]-tx,p[:,1]-ty);k=int((d+s*900).argmin());a=p[k];n=p[(k+1)%K]-p[k-1];n=np.array([n[1],-n[0]]);n/=np.hypot(*n)
    if (a-[e['x'],e['y']])@n<0: n=-n
    e['gate']=k;return a+n*34
G={i:gate(i,x,y) for i,x,y in [('cornes',-350,-2150),('lac',-250,-1300),('vents',420,-1500),('plaques',-60,-560),('roi',1420,200),('combe',2050,-1080),('geants',-1500,1450)]}
R=[((450,270),(600,-1960)),((450,270),(220,-470)),((450,270),G['roi']),(G['roi'],G['combe']),((220,-470),G['plaques']),((300,-900),G['lac']),((600,-1900),G['vents']),(G['vents'],G['cornes']),(G['cornes'],(-760,-2630)),((450,270),(120,800)),((120,800),(-1450,1330)),((-1450,1330),G['geants']),(G['roi'],(1835,880)),((220,-470),(-1110,70))]
for a,b in R:
    q=[int((v+W/2)/16) for v in (*a,*b)];blk=(ws|es)
    for (cx,cy) in ((q[0],q[1]),(q[2],q[3])): blk[max(cy-2,0):cy+3,max(cx-2,0):cx+3]=False
    p=astar(hs,blk,road,*q,16.)
    if len(p)<3: print('ECHEC',a,b);continue
    p=np.array(p[::-1],float)*16-W/2+8;p[0]=a;p[-1]=b
    kp=[0];  # retire les troncons deja traces
    seg=[];cur=[p[0]]
    for i in range(1,len(p)):
        u,v=((p[i]+W/2)/16).astype(int);u0,v0=((p[i-1]+W/2)/16).astype(int)
        if road[v,u] and road[v0,u0] and 1<i<len(p)-1:
            if len(cur)>2: seg.append(np.array(cur))
            cur=[p[i]]
        else: cur.append(p[i])
    if len(cur)>2: seg.append(np.array(cur))
    for s in seg:
        L=np.r_[0,np.cumsum(np.hypot(*np.diff(s,axis=0).T))];n=max(int(L[-1]/6),4)
        q=np.stack([np.interp(np.linspace(0,L[-1],n),L,s[:,k]) for k in (0,1)],1);e0,e1=q[0].copy(),q[-1].copy()
        q=ni.gaussian_filter1d(q,2.6,axis=0,mode='nearest');q[0]=e0;q[-1]=e1;roads.append(q)
    for i in range(1,len(p)):
        for t in np.linspace(0,1,8): u,v=((p[i-1]*(1-t)+p[i]*t+W/2)/16).astype(int);road[v,u]=True
print('routes',len(roads),sum(np.hypot(*np.diff(r,axis=0).T).sum() for r in roads)/1000,'km',time.time()-t0)
# profil en long lisse puis terrassement
@njit
def carve(h,num,den,dist,px,py,pz,rad,cell,W):
    N=h.shape[0]
    for i in range(len(px)-1):
        ax,ay,bx,by=px[i],py[i],px[i+1],py[i+1];l2=(bx-ax)**2+(by-ay)**2+1e-9
        x0=int((min(ax,bx)-rad+W/2)/cell);x1=int((max(ax,bx)+rad+W/2)/cell)+1;y0=int((min(ay,by)-rad+W/2)/cell);y1=int((max(ay,by)+rad+W/2)/cell)+1
        for y in range(max(y0,0),min(y1,N)):
            for x in range(max(x0,0),min(x1,N)):
                qx=x*cell-W/2;qy=y*cell-W/2;t=((qx-ax)*(bx-ax)+(qy-ay)*(by-ay))/l2;t=min(max(t,0.),1.)
                d=((qx-ax-t*(bx-ax))**2+(qy-ay-t*(by-ay))**2)**.5
                if d<rad: w=1/(d+.6)**4;num[y,x]+=w*(pz[i]*(1-t)+pz[i+1]*t);den[y,x]+=w
                if d<dist[y,x]: dist[y,x]=d
num=np.zeros((N,N));den=np.zeros((N,N));dist=np.full((N,N),1e3);rz=[]
ends={}
hh=ni.gaussian_filter(h,2)
for r in roads:
    z=at(hh,r[:,0],r[:,1]);zz=ni.gaussian_filter1d(z,9,mode='nearest');n=len(z);b=np.clip(np.minimum(np.arange(n),np.arange(n)[::-1])/8,0,1);z=zz*b+z*(1-b);z=np.maximum(z,2.6)
    rz.append(z);carve(h,num,den,dist,r[:,0],r[:,1],z,34.,m,W)
b=1-sm(4.5,26,dist);tz=np.where(den>0,num/np.maximum(den,1e-12),h);h=h*(1-b)+tz*b
# lisse le terrain sous les clotures
fd=np.full((N,N),1e3);z0=np.zeros((N,N))
for e in enc:
    p=np.vstack([e['pts'],e['pts'][:1]]);carve(h,z0,z0.copy(),fd,p[:,0],p[:,1],p[:,0]*0,24.,m,W)
b=(1-sm(5,20,fd))*(dist>8);h=h*(1-b)+ni.gaussian_filter(h,3.2)*b
np.savez('isl/final.npz',h=h.astype(np.float32),road=dist.astype(np.float32),fence=fd.astype(np.float32),enc=encM.astype(np.uint8))
import pickle;pickle.dump(dict(roads=roads,rz=rz,enc=enc,lakes=lakes,pads=pads,keep=keep),open('isl/layout.pkl','wb'))
# apercu
gy,gx=np.gradient(h,m);s=np.clip(.65+(-gx*.7-gy*.7)*.5,0.1,1.1);t=np.clip((np.hypot(gx,gy)-.5)/.6,0,1)[...,None]
c=(np.array([.4,.58,.3])*(1-t)+np.array([.6,.52,.45])*t)*s[...,None];c[h<0]=[.08,.27,.42]
for L in lakes: c[keep&(h<L['level'])&(np.hypot(X-L['x'],Y-L['y'])<L['r'])]=[.12,.36,.5]
I=Image.fromarray((np.clip(c,0,1)*255).astype(np.uint8)).crop((200,200,1850,1850));d=ImageDraw.Draw(I);Q=lambda q:tuple(np.array(P(*q))-200)
for r in roads: d.line([Q(q) for q in r],fill=(250,225,160),width=3)
for e in enc:
    p=[Q(q) for q in e['pts']];d.line(p+p[:1],fill=(230,60,40),width=3);g=p[e['gate']];d.ellipse((g[0]-7,g[1]-7,g[0]+7,g[1]+7),fill='yellow');d.text(Q((e['x']-80,e['y'])),e['id'],fill='white',font_size=26)
for n,p in pads.items(): q=Q((p['x'],p['y']));d.ellipse((q[0]-6,q[1]-6,q[0]+6,q[1]+6),fill='cyan');d.text((q[0]+8,q[1]-8),n+' %d'%p['z'],fill='white',font_size=22)
I.resize((1240,1240)).save('isl/layout.png');print(time.time()-t0)
for e in enc: print(e['id'],'pente max cloture',float(at(np.hypot(gx,gy),e['pts'][:,0],e['pts'][:,1]).max()))
