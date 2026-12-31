"""Panoramas HDR de nuages volumetriques. Trois canaux : lumiere directe diffusee, lumiere du ciel, opacite.
Le jeu les teinte avec la couleur reelle du soleil et du ciel, et les tourne pour garder le soleil du calcul face au soleil du jeu.
python ciels.py [largeur] [noms...]"""
import numpy as np,sys,time
from numba import njit,prange
from PIL import Image
W=int(sys.argv[1]) if len(sys.argv)>1 else 4096;H=W//4
def worley(n,k,seed):
    r=np.random.default_rng(seed);P=r.random((k,k,k,3)).astype(np.float32);return _w(n,k,P)
@njit(parallel=True,fastmath=True)
def _w(n,k,P):
    o=np.empty((n,n,n),np.float32)
    for z in prange(n):
        for y in range(n):
            for x in range(n):
                fx=x/n*k;fy=y/n*k;fz=z/n*k;ix=int(fx);iy=int(fy);iz=int(fz);m=9.
                for c in range(-1,2):
                    for b in range(-1,2):
                        for a in range(-1,2):
                            q=P[(iz+c)%k,(iy+b)%k,(ix+a)%k];d=(ix+a+q[0]-fx)**2+(iy+b+q[1]-fy)**2+(iz+c+q[2]-fz)**2
                            if d<m: m=d
                o[z,y,x]=1-min(m**.5,1.)
    return o
@njit(parallel=True,fastmath=True)
def _v(n,k,P):
    o=np.empty((n,n,n),np.float32)
    for z in prange(n):
        for y in range(n):
            for x in range(n):
                fx=x/n*k;fy=y/n*k;fz=z/n*k;ix=int(fx);iy=int(fy);iz=int(fz);u=fx-ix;v=fy-iy;w=fz-iz;u=u*u*u*(u*(u*6-15)+10);v=v*v*v*(v*(v*6-15)+10);w=w*w*w*(w*(w*6-15)+10);s=0.
                for c in range(2):
                    for b in range(2):
                        for a in range(2): s+=P[(iz+c)%k,(iy+b)%k,(ix+a)%k]*(u if a else 1-u)*(v if b else 1-v)*(w if c else 1-w)
                o[z,y,x]=s
    return o
def valeur(n,k,seed): return _v(n,k,np.random.default_rng(seed).random((k,k,k)).astype(np.float32))
t0=time.time()
def fw(n,ks,s): return sum(a*worley(n,k,s+i) for i,(k,a) in enumerate(ks))
def fv(n,ks,s): return sum(a*valeur(n,k,s+i) for i,(k,a) in enumerate(ks))
nz=lambda a:((a-a.min())/(a.max()-a.min())).astype(np.float32)
BASE=nz(nz(fv(128,[(5,.5),(10,.27),(20,.15),(40,.08)],1))*.62+nz(fw(128,[(5,.6),(10,.28),(20,.12)],11))*.62)
DET=nz(fw(96,[(6,.55),(12,.30),(24,.15)],31))
CARTE=nz(fv(128,[(3,.55),(6,.3),(12,.15)],51))[0]
CIR=nz(fv(128,[(3,.4),(7,.3),(15,.2),(31,.1)],61))
@njit(fastmath=True,inline='always')
def tri(V,x,y,z):
    n=V.shape[0];x*=n;y*=n;z*=n;ix=int(np.floor(x));iy=int(np.floor(y));iz=int(np.floor(z));u=x-ix;v=y-iy;w=z-iz;ix%=n;iy%=n;iz%=n;jx=(ix+1)%n;jy=(iy+1)%n;jz=(iz+1)%n
    a=V[iz,iy,ix]*(1-u)+V[iz,iy,jx]*u;b=V[iz,jy,ix]*(1-u)+V[iz,jy,jx]*u;c=V[jz,iy,ix]*(1-u)+V[jz,iy,jx]*u;d=V[jz,jy,ix]*(1-u)+V[jz,jy,jx]*u
    return (a*(1-v)+b*v)*(1-w)+(c*(1-v)+d*v)*w
@njit(fastmath=True,inline='always')
def bi(V,x,y):
    n=V.shape[0];x*=n;y*=n;ix=int(np.floor(x));iy=int(np.floor(y));u=x-ix;v=y-iy;ix%=n;iy%=n;jx=(ix+1)%n;jy=(iy+1)%n;return (V[iy,ix]*(1-u)+V[iy,jx]*u)*(1-v)+(V[jy,ix]*(1-u)+V[jy,jx]*u)*v
@njit(fastmath=True,inline='always')
def ss(a,b,x):
    t=min(max((x-a)/(b-a),0.),1.);return t*t*(3-2*t)
B0=850.;RT=6371000.
@njit(fastmath=True)
def dens(x,alt,z,cov,top,BASE,DET,CARTE,fin,orage):
    if alt<B0 or alt>B0+top: return 0.
    c=bi(CARTE,x/17000.+.13,z/17000.+.41)*.5+bi(CARTE,x/5200.+.7,z/5200.+.2)*.5
    c=ss(.5-cov*.42,.5+.34-cov*.30,c)
    if orage: c=.55+.45*c
    if c<=.01: return 0.
    ht=top*(.22+.78*c*c) if not orage else top*(.75+.25*c)
    h=(alt-B0)/ht
    if h>=1.: return 0.
    prof=ss(0.,.07,h)*(1-ss(.35+.35*c,1.,h))
    b=tri(BASE,x/3900.,alt/3600.,z/3900.)
    d=(b*prof-(1-c)*.62-.12)/.45
    if d<=0.: return 0.
    if fin:
        e=tri(DET,x/1500.+b*.12,alt/1300.,z/1500.)*.55+tri(DET,x/520.,alt/480.,z/520.)*.30+tri(DET,x/170.,alt/160.,z/170.)*.15
        k=.80*(1-min(d,1.)*.55);d=(d-(1-e)*k)/(1-k*.6) if not orage else d-(1-e)*k*.75
    return min(max(d,0.),1.)*(.55+.45*h)
@njit(fastmath=True,inline='always')
def hg(m,g): return .0795775*(1-g*g)/(1+g*g-2*g*m)**1.5
@njit(parallel=True,fastmath=True)
def rend(W,H,el,cov,top,orage,BASE,DET,CARTE,CIR,seed):
    o=np.zeros((H,W,3),np.float32);sx=np.cos(el);sy=np.sin(el);sig=.045 if not orage else .030
    for j in prange(H):
        v=(j+.5)/H;e=v*v*1.5707963;ce=np.cos(e);dy=np.sin(e)
        for i in range(W):
            a=((i+.5)/W-.5)*6.2831853;dx=np.cos(a)*ce;dz=np.sin(a)*ce;mu=dx*sx+dy*sy
            # entree et sortie de la couche, terre courbe
            R0=RT+100.;b=R0*dy;t0=-b+np.sqrt(b*b+(RT+B0)**2-R0**2);t1=min(-b+np.sqrt(b*b+(RT+B0+top)**2-R0**2),110000.)
            T=1.;S=0.;A=0.;dm=0.;dw=0.;g=(i*7+j*13)%64/64.;q=52.9829189*((.06711056*i+.00583715*j)%1);g=q%1
            t=t0+g*(30.+t0*.004);k=0
            p0=hg(mu,.72)*.62+hg(mu,-.18)*.38;p1=hg(mu,.42)*.7+hg(mu,-.1)*.3;p2=hg(mu,.15)
            while t<t1 and T>.012 and k<900:
                k+=1;dt=26.+t*.0030;x=dx*t+3000.;z=dz*t-1500.;y=dy*t+100.;alt=y+(dx*t*dx*t+dz*t*dz*t)/(2*RT)
                d=dens(x,alt,z,cov,top,BASE,DET,CARTE,False,orage)
                if d<=0.: t+=dt*1.5;continue
                d=dens(x,alt,z,cov,top,BASE,DET,CARTE,True,orage)
                if d>.004:
                    od=0.;q=60.;lx=x;ly=alt;lz=z
                    for n in range(7):
                        lx+=sx*q*.5;ly+=sy*q*.5;od+=dens(lx,ly,lz,cov,top,BASE,DET,CARTE,n<4,orage)*q;lx+=sx*q*.5;ly+=sy*q*.5;q*=1.62
                    od*=sig;h=(alt-B0)/top;hh=min(h*2.2,1.)
                    pw=1-.55*np.exp(-d*sig*220.)*np.exp(-od*.6) if mu<.7 else 1.
                    s=(p0*np.exp(-od)+p1*.55*np.exp(-od*.38)+p2*.42*np.exp(-od*.12)+.030*np.exp(-od*.035))*6.6*pw
                    am=(.30+.70*hh)*np.exp(-od*.02)+.10*(1-hh)
                    x_=1-np.exp(-d*sig*dt);S+=T*x_*s;A+=T*x_*am;dm+=T*x_*t;dw+=T*x_;T*=1-x_
                t+=dt
            di=dm/dw if dw>0 else 0.;br=np.exp(-di*.000022*(1.7 if orage else 1.));op=(1-T)*br;S*=br;A*=br
            # cirrus fins et altocumulus tres haut, etires par le vent
            if not orage and dy>.015:
                tc=8200./(dy+.045);cx=dx*tc;cz=dz*tc;w1=tri(CIR,cx/52000.,.3,cz/52000.);w=tri(CIR,(cx+w1*2600.)/15000.,.1+w1*.08,(cz+cx*.35)/24000.)*.6+tri(CIR,(cx+w1*1200.)/4200.,.6,(cz+cx*.35)/8200.)*.4
                f=ss(.46,.86,w)*ss(.42,.72,w1)*ss(.08,.55,dy)*.08;S+=(1-op)*f*(p1*2.6+.16);A+=(1-op)*f*.55;op=op+(1-op)*f*.62
            o[j,i,0]=S;o[j,i,1]=A;o[j,i,2]=op
    return o
SS=2 if 1024<W<=2048 else 1
KM=24.;TMP='/tmp/claude-0/s/489448161829/scratchpad/w'
def enc(a):
    s=np.log2(1+np.clip(a[...,0],0,8)*KM)/np.log2(1+8*KM);A=np.sqrt(np.clip(a[...,1],0,1.2)/1.2);o=np.clip(a[...,2],0,1);r=np.random.default_rng(1).random(s.shape+(3,))-.5
    return np.round(np.clip(np.stack([s,A,o],-1)*255+r*.8,0,255)).astype(np.uint8)
VUES=dict(b0=(2.5,-.02,2300,0),b1=(10,-.02,2300,0),b2=(26,-.02,2300,0),b3=(58,-.02,2300,0),o1=(30,.9,4200,1))
if __name__=='__main__':
    print('bruits',round(time.time()-t0,1))
    for n in (sys.argv[2:] or VUES):
        el,cov,top,orage=VUES[n];a=rend(W*SS,H*SS,np.radians(el),cov,top,bool(orage),BASE,DET,CARTE,CIR,1);a=a.reshape(H,SS,W,SS,3).mean((1,3));im=Image.fromarray(enc(a));im.save(f'../tex/ciel_{n}.jpg',quality=88,subsampling=0,optimize=True)
        np.save(f'{TMP}/ciel_{n}.npy',a) if W<=2048 else None;print(n,round(time.time()-t0,1),'couverture %.2f'%a[...,2].mean(),'S max %.2f moy %.2f'%(a[...,0].max(),a[...,0][a[...,2]>.5].mean() if (a[...,2]>.5).any() else 0),flush=True)
