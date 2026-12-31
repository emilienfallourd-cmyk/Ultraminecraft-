"""Outil de sculpture volumique (champs de distance) pour les animaux de Morne-Brume.
Repere : x vers l'avant, y vers le haut, z lateral (symetrie par |z|), en metres, taille reelle."""
import numpy as np, math
from numba import njit, prange
from scipy.interpolate import PchipInterpolator, CubicSpline

UN, SUB = 0, 1
class Sculpt:
    def __init__(s):
        s.P=[]; s.smp=[]; s.asym=False; s.bones=[]; s.bi={}; s.flat=[]
    def bone(s,name,parent,pos):
        s.bi[name]=len(s.bones); s.bones.append((name,parent,tuple(float(v) for v in pos)))
    def _add(s,ty,k,op,bone,tag,par,c,r):
        q=np.zeros(28); q[0]=ty;q[1]=k;q[2]=op;q[3]=s.bi.get(bone,0) if isinstance(bone,str) else bone;q[4]=tag;q[5:8]=c;q[8]=r;q[9:9+len(par)]=par; s.P.append(q)
    def cone(s,a,b,ra,rb,bone,k=.05,tag=0,op=UN,fl=None,f=1.):
        a=np.array(a,float);b=np.array(b,float); n=np.array(fl if fl is not None else (0,0,1),float);n/=np.linalg.norm(n)
        s._add(0,k,op,bone,tag,[*a,*b,ra,rb,*n,f],(a+b)/2,np.linalg.norm(a-b)/2+max(ra,rb)*max(1,f))
    def chain(s,pts,rs,bone,**kw):
        """suite de cones arrondis le long d'une courbe lisse"""
        pts=np.array(pts,float);t=np.linspace(0,1,len(pts));n=kw.pop('n',max(6,(len(pts)-1)*4));u=np.linspace(0,1,n+1)
        q=CubicSpline(t,pts)(u) if len(pts)>2 else np.stack([np.interp(u,t,pts[:,i]) for i in range(3)],1); r=PchipInterpolator(np.linspace(0,1,len(rs)),rs)(u)
        for i in range(n): s.cone(q[i],q[i+1],r[i],r[i+1],bone,**kw)
    def ell(s,c,r,bone,k=.05,tag=0,op=UN,rot=(0,0,0)):
        """ellipsoide ; rot=(tangage z, lacet y, roulis x) en degres"""
        a,b,g=np.radians(rot); Rz=np.array([[math.cos(a),-math.sin(a),0],[math.sin(a),math.cos(a),0],[0,0,1]]);Ry=np.array([[math.cos(b),0,math.sin(b)],[0,1,0],[-math.sin(b),0,math.cos(b)]]);Rx=np.array([[1,0,0],[0,math.cos(g),-math.sin(g)],[0,math.sin(g),math.cos(g)]])
        R=(Ry@Rz@Rx).T; s._add(1,k,op,bone,tag,[*r,*R.ravel()],c,max(r))
    def leaf(s,base,up,fwd,H,w,th,bone,k=.02,tag=0,peak=.38,sharp=1.):
        up=np.array(up,float);up/=np.linalg.norm(up);fwd=np.array(fwd,float);fwd-=up*(fwd@up);fwd/=np.linalg.norm(fwd);nn=np.cross(up,fwd);base=np.array(base,float)
        s._add(3,k,UN,bone,tag,[*up,*fwd,*nn,H,w,th,peak,sharp],base,max(H,w)*1.05)
    def loft(s,rows,bones,k=.05,tag=0,op=UN,n=72,z=0.):
        """rows: x,y,demi-largeur,haut,bas[,exposant] ; bones: [(x_ou_t debut, nom)] le long de la courbe (par x decroissant ou croissant)"""
        R=np.array([list(r)+[2.2]*(6-len(r)) for r in rows],float); d=np.r_[0,np.cumsum(np.hypot(*np.diff(R[:,:2],axis=0).T))];t=d/d[-1]
        u=np.linspace(0,1,n); f=PchipInterpolator(t,R); Q=f(u); xy=CubicSpline(t,R[:,:2])(u) if len(R)>3 else Q[:,:2]
        T=np.gradient(xy,axis=0);T/=np.linalg.norm(T,axis=1)[:,None]
        up=np.stack([-T[:,1],T[:,0]],1); up*=np.where(up[:,1:]*1.0+up[:,:1]*0.0<0,-1,1) if abs(T[:,1]).max()<.97 else np.where((up@np.array([-.3,1.]))[:,None]<0,-1,1)
        bi=[]
        for q in xy:
            best=min(bones,key=lambda b:(b[1][0]-q[0])**2+(b[1][1]-q[1])**2) if isinstance(bones[0][1],tuple) else None; bi.append(s.bi[best[0]])
        i0=len(s.smp)
        for i in range(n): s.smp.append([xy[i,0],xy[i,1],T[i,0],T[i,1],up[i,0],up[i,1],Q[i,2],Q[i,3],Q[i,4],Q[i,5],bi[i],d[-1]*u[i]])
        c=(xy.min(0)+xy.max(0))/2; r=np.linalg.norm(xy.max(0)-xy.min(0))/2+Q[:,2:5].max()+abs(z)
        s._add(2,k,op,bi[0],tag,[i0,n,z],(c[0],c[1],z),r)
    def mid(s,*names):
        """zones d'influence le long du corps : milieu os->enfant"""
        o=[]
        for a,b in zip(names,names[1:]): A=np.array(s.bones[s.bi[a]][2]);B=np.array(s.bones[s.bi[b]][2]);o.append((a,tuple((A+B)[:2]/2)))
        return o
    def arr(s): return np.array(s.P),np.array(s.smp) if s.smp else np.zeros((1,12))

@njit(fastmath=True,inline='always')
def _smin(a,b,k):
    h=max(k-abs(a-b),0.)/k; return min(a,b)-h*h*h*k/6.
@njit(fastmath=True)
def prim(q,S,x,y,z):
    ty=q[0]; aux=q[3]; s=0.
    if ty==0:
        ax=x-q[9];ay=y-q[10];az=z-q[11]; f=q[20]
        bx=q[12]-q[9];by=q[13]-q[10];bz=q[14]-q[11]
        if f!=1.:
            nx=q[17];ny=q[18];nz=q[19]; t=(ax*nx+ay*ny+az*nz)*(1/f-1);ax+=nx*t;ay+=ny*t;az+=nz*t; t=(bx*nx+by*ny+bz*nz)*(1/f-1);bx+=nx*t;by+=ny*t;bz+=nz*t
        l2=bx*bx+by*by+bz*bz+1e-12; t=(ax*bx+ay*by+az*bz)/l2; t=min(max(t,0.),1.)
        dx=ax-bx*t;dy=ay-by*t;dz=az-bz*t; d=(dx*dx+dy*dy+dz*dz)**.5-(q[15]*(1-t)+q[16]*t); s=t
        return d*min(f,1.),aux,s
    if ty==1:
        px=x-q[5];py=y-q[6];pz=z-q[7]
        a=(q[12]*px+q[13]*py+q[14]*pz);b=(q[15]*px+q[16]*py+q[17]*pz);c=(q[18]*px+q[19]*py+q[20]*pz)
        u=a/q[9];v=b/q[10];w=c/q[11];k0=(u*u+v*v+w*w)**.5;u/=q[9];v/=q[10];w/=q[11];k1=(u*u+v*v+w*w)**.5+1e-9
        if k0<1e-4: return -min(q[9],q[10],q[11]),aux,.5
        return k0*(k0-1)/k1,aux,.5
    if ty==2:
        i0=int(q[9]);n=int(q[10]);z=z-q[11];bd=1e18;bi=i0;bt=0.
        for i in range(i0,i0+n-1):
            ax=S[i,0];ay=S[i,1];ex=S[i+1,0]-ax;ey=S[i+1,1]-ay;px=x-ax;py=y-ay;t=(px*ex+py*ey)/(ex*ex+ey*ey+1e-12);t=min(max(t,0.),1.)
            dx=px-ex*t;dy=py-ey*t;dd=dx*dx+dy*dy
            if dd<bd: bd=dd;bi=i;bt=t
        # parametre adouci : moyenne ponderee des segments voisins (evite les cassures du cote concave)
        rb=S[bi,6]*.5+S[bi,8]*.5+1e-4; bs=bd**.5; sw=0.;st_=0.; be=7./rb
        for i in range(max(i0,bi-26),min(i0+n-1,bi+27)):
            ax=S[i,0];ay=S[i,1];ex=S[i+1,0]-ax;ey=S[i+1,1]-ay;px=x-ax;py=y-ay;t=(px*ex+py*ey)/(ex*ex+ey*ey+1e-12);t=min(max(t,0.),1.)
            dx=px-ex*t;dy=py-ey*t;e_=((dx*dx+dy*dy)**.5-bs)*be
            if e_<9: g_=math.exp(-e_);sw+=g_;st_+=g_*(i+t)
        st_=st_/sw if sw>0 else bi+bt; at_end=(bi==i0 and bt==0.) or (bi==i0+n-2 and bt==1.)
        raw=bi+bt;m_=min(min(raw-i0,i0+n-1-raw)/7.,1.);st_=raw*(1-m_)+st_*m_
        i=min(int(st_),i0+n-2);t=st_-i;j=i+1
        cx=S[i,0]*(1-t)+S[j,0]*t;cy=S[i,1]*(1-t)+S[j,1]*t;tx=S[i,2]*(1-t)+S[j,2]*t;ty_=S[i,3]*(1-t)+S[j,3]*t;ux=S[i,4]*(1-t)+S[j,4]*t;uy=S[i,5]*(1-t)+S[j,5]*t
        l=(ux*ux+uy*uy)**.5+1e-9;ux/=l;uy/=l
        w=S[i,6]*(1-t)+S[j,6]*t;hu=S[i,7]*(1-t)+S[j,7]*t;hd=S[i,8]*(1-t)+S[j,8]*t;e=S[i,9]*(1-t)+S[j,9]*t
        px=x-cx;py=y-cy;v=px*ux+py*uy;ax=px*tx+py*ty_;h=hu if v>0 else hd
        r=(v*v+z*z)**.5;ro=((abs(z)/w)**e+(abs(v)/h)**e)**(1/e)
        d=-min(w,h) if r<1e-5 else r-r/max(ro,1e-6)
        if d<0: d=max(d,-min(w,h))
        d*=.86
        if at_end:
            a=abs(ax); d=(a*a+d*d)**.5 if d>0 else max(d,a-0.*w) if a>1e-9 else d
        return d,S[i,10] if t<.5 else S[j,10],S[i,11]*(1-t)+S[j,11]*t
    # feuille (plaques, epines plates)
    px=x-q[5];py=y-q[6];pz=z-q[7]; b=px*q[9]+py*q[10]+pz*q[11];a=px*q[12]+py*q[13]+pz*q[14];n=px*q[15]+py*q[16]+pz*q[17]
    H=q[18];W=q[19];th=q[20];pk=q[21];t=b/H;tc=min(max(t,0.),1.)
    g=.62+.38*math.sin(min(tc/pk,1.)*1.5708) if tc<pk else max(1-((tc-pk)/(1-pk))**1.7,0.)**q[22]
    w=max(W*g,1e-4);h=max(th*(1-.62*tc)*(max(1-(a/w)**2*.8,.2)**.5 if abs(a)<w else .45),.004); dx=(abs(a)-w)*.62;dn=abs(n)-h;e=(t-tc)*H
    if dx<0 and dn<0 and e==0: d=max(dx,dn)
    else: d=(max(dx,0.)**2+max(dn,0.)**2+e*e)**.5
    return d*.9,aux,tc
@njit(fastmath=True)
def field(P,S,x,y,z):
    zs=z; za=abs(z); d=1e9; best=1e9; bo=0.;tg=0.;bs=0.
    for i in range(P.shape[0]):
        q=P[i];k=q[1];z=zs if q[27]>0 else za;cx=x-q[5];cy=y-q[6];cz=z-q[7];rr=(cx*cx+cy*cy+cz*cz)**.5-q[8]
        if q[2]==0:
            if rr>d+k and d<1e8 or (d<1e8 and rr>max(d,0)+k): continue
            di,b,s=prim(q,S,x,y,z)
            if di<best: best=di;bo=b;tg=q[4];bs=s
            d=di if d>1e8 else _smin(d,di,k)
        else:
            if -rr<d-k: continue
            di,b,s=prim(q,S,x,y,z)
            nd=-_smin(-d,di,k)
            if -di>d-.004 and q[4]>0: tg=q[4]
            d=nd
    return d,bo,tg,bs
@njit(parallel=True,fastmath=True)
def fieldv(P,S,X):
    n=X.shape[0];D=np.empty(n,np.float32);B=np.empty(n,np.float32);G=np.empty(n,np.float32);U=np.empty(n,np.float32)
    for i in prange(n): D[i],B[i],G[i],U[i]=field(P,S,X[i,0],X[i,1],X[i,2])
    return D,B,G,U
@njit(parallel=True,fastmath=True)
def grad(P,S,X,e):
    n=X.shape[0];G=np.empty((n,3),np.float32)
    for i in prange(n):
        x,y,z=X[i]
        a=field(P,S,x+e,y-e,z-e)[0];b=field(P,S,x-e,y-e,z+e)[0];c=field(P,S,x-e,y+e,z-e)[0];d=field(P,S,x+e,y+e,z+e)[0]
        gx=a-b-c+d;gy=-a-b+c+d;gz=-a+b-c+d;l=(gx*gx+gy*gy+gz*gz)**.5+1e-12;G[i,0]=gx/l;G[i,1]=gy/l;G[i,2]=gz/l
    return G
@njit(parallel=True,fastmath=True)
def occl(P,S,X,Nn,scale):
    """occlusion ambiante par echantillonnage du champ"""
    n=X.shape[0];O=np.empty(n,np.float32)
    dirs=np.array([[0,0,1.],[.75,0,.66],[-.75,0,.66],[0,.75,.66],[0,-.75,.66],[.6,.6,.52],[-.6,.6,.52],[.6,-.6,.52],[-.6,-.6,.52]])
    for i in prange(n):
        nx,ny,nz=Nn[i]
        if abs(ny)<.9: ax,ay,az=0.,1.,0.
        else: ax,ay,az=1.,0.,0.
        tx=ay*nz-az*ny;ty=az*nx-ax*nz;tz=ax*ny-ay*nx;l=(tx*tx+ty*ty+tz*tz)**.5+1e-9;tx/=l;ty/=l;tz/=l;bx=ny*tz-nz*ty;by=nz*tx-nx*tz;bz=nx*ty-ny*tx
        o=0.;w=0.
        for k in range(9):
            a,b,c=dirs[k];dx=tx*a+bx*b+nx*c;dy=ty*a+by*b+ny*c;dz=tz*a+bz*b+nz*c
            for m in range(4):
                h=scale*(.12,.35,.8,1.7)[m];d=field(P,S,X[i,0]+dx*h+nx*.01*scale,X[i,1]+dy*h+ny*.01*scale,X[i,2]+dz*h+nz*.01*scale)[0]
                ww=c*(1.,.8,.6,.45)[m];o+=ww*min(max(1-d/(h*c+1e-6),0.),1.);w+=ww
        O[i]=max(1-o/w*1.25,0.)
    return O

# ---------- bruits 3D
@njit(fastmath=True,inline='always')
def _h(i,j,k,s):
    n=(i*73856093)^(j*19349663)^(k*83492791)^(s*2654435761); n=(n^(n>>13))*1274126177; n=n^(n>>16); return (n&0xffffff)/16777215.
@njit(fastmath=True)
def _vn(x,y,z,s):
    i=math.floor(x);j=math.floor(y);k=math.floor(z);u=x-i;v=y-j;w=z-k;i=int(i);j=int(j);k=int(k);u=u*u*u*(u*(u*6-15)+10);v=v*v*v*(v*(v*6-15)+10);w=w*w*w*(w*(w*6-15)+10)
    a=_h(i,j,k,s)*(1-u)+_h(i+1,j,k,s)*u;b=_h(i,j+1,k,s)*(1-u)+_h(i+1,j+1,k,s)*u;c=_h(i,j,k+1,s)*(1-u)+_h(i+1,j,k+1,s)*u;d=_h(i,j+1,k+1,s)*(1-u)+_h(i+1,j+1,k+1,s)*u
    return (a*(1-v)+b*v)*(1-w)+(c*(1-v)+d*v)*w
@njit(parallel=True,fastmath=True)
def fbm(X,f,oct,seed):
    n=X.shape[0];O=np.empty(n,np.float32)
    for i in prange(n):
        a=.5;s=0.;g=f;t=0.
        for o in range(oct): s+=a*_vn(X[i,0]*g+o*17.3,X[i,1]*g-o*9.1,X[i,2]*g+o*5.7,seed+o);t+=a;a*=.5;g*=2.03
        O[i]=s/t*2-1
    return O
@njit(parallel=True,fastmath=True)
def worley(X,f,seed):
    """F1, F2-F1 et alea par cellule"""
    n=X.shape[0];A=np.empty(n,np.float32);B=np.empty(n,np.float32);C=np.empty(n,np.float32)
    for q in prange(n):
        x=X[q,0]*f;y=X[q,1]*f;z=X[q,2]*f;i0=int(math.floor(x));j0=int(math.floor(y));k0=int(math.floor(z));a=9.;b=9.;c=0.
        for i in range(i0-1,i0+2):
            for j in range(j0-1,j0+2):
                for k in range(k0-1,k0+2):
                    d=(i+.15+.7*_h(i,j,k,seed)-x)**2+(j+.15+.7*_h(i,j,k,seed+1)-y)**2+(k+.15+.7*_h(i,j,k,seed+2)-z)**2
                    if d<a: b=a;a=d;c=_h(i,j,k,seed+3)
                    elif d<b: b=d
        A[q]=a**.5;B[q]=b**.5-a**.5;C[q]=c
    return A,B,C

def mesh(sc,h,lo=None,hi=None):
    """marching cubes par bande etroite"""
    from skimage.measure import marching_cubes
    P,S=sc.arr()
    if lo is None:
        u=P[(P[:,2]==0)];lo=(u[:,5:8]-u[:,8:9]).min(0);hi=(u[:,5:8]+u[:,8:9]).max(0); hi[2]=max(hi[2],-lo[2])
    lo=np.array(lo)-3*h;hi=np.array(hi)+3*h;lo[2]=-hi[2] if sc.asym else -2*h
    c=6;n=np.ceil((hi-lo)/(h*c)).astype(int)+1
    G=np.stack(np.meshgrid(*[lo[i]+(np.arange(n[i])+.5)*h*c for i in range(3)],indexing='ij'),-1).reshape(-1,3)
    D=fieldv(P,S,G)[0].reshape(n); act=np.abs(D)<h*c*1.45
    V=np.where(np.repeat(np.repeat(np.repeat(D,c,0),c,1),c,2)>0,h*3,-h*3).astype(np.float32)
    I=np.argwhere(act); o=np.stack(np.meshgrid(*[np.arange(c)]*3,indexing='ij'),-1).reshape(-1,3); J=(I[:,None]*c+o[None]).reshape(-1,3)
    V[J[:,0],J[:,1],J[:,2]]=fieldv(P,S,lo+J*h)[0]
    v,f,_,_=marching_cubes(V,0.,allow_degenerate=False); v=v*h+lo
    if sc.asym: return v.astype(np.float64),f[:, ::-1].copy(),P,S
    # coupe et miroir en z=0
    keep=(v[f][:,:,2]>=-h*.51).all(1); f=f[keep]; u,inv=np.unique(f,return_inverse=True); v=v[u];f=inv.reshape(-1,3); v[v[:,2]<h*.51,2]=0
    on=v[:,2]==0; m=np.arange(len(v)); m[~on]=len(v)+np.arange((~on).sum()); v2=np.vstack([v,v[~on]*[1,1,-1]]); f2=np.vstack([f,m[f][:,::-1]])
    a,b,c_=v2[f2[:,0]],v2[f2[:,1]],v2[f2[:,2]]; ok=np.linalg.norm(np.cross(b-a,c_-a),axis=1)>1e-12
    return v2.astype(np.float64),f2[ok][:, ::-1],P,S

@njit(fastmath=True)
def raster(V,F,Nn,C,W,H,img,zb):
    for t in range(F.shape[0]):
        a=V[F[t,0]];b=V[F[t,1]];c=V[F[t,2]];ar=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        if abs(ar)<1e-12: continue
        x0=max(int(min(a[0],b[0],c[0])),0);x1=min(int(max(a[0],b[0],c[0]))+1,W-1);y0=max(int(min(a[1],b[1],c[1])),0);y1=min(int(max(a[1],b[1],c[1]))+1,H-1)
        for y in range(y0,y1+1):
            for x in range(x0,x1+1):
                w0=((b[0]-x)*(c[1]-y)-(b[1]-y)*(c[0]-x))/ar;w1=((c[0]-x)*(a[1]-y)-(c[1]-y)*(a[0]-x))/ar;w2=1-w0-w1
                if w0<-1e-3 or w1<-1e-3 or w2<-1e-3: continue
                z=w0*a[2]+w1*b[2]+w2*c[2]
                if z>zb[y,x]:
                    zb[y,x]=z
                    for k in range(3): img[y,x,k]=w0*C[F[t,0],k]+w1*C[F[t,1],k]+w2*C[F[t,2],k]
def shade(v,f,n,col,ao,view,W,H,center,scale,sun=(.45,.8,.5),ss=2):
    """rendu d'apercu orthographique : view=(lacet,tangage)"""
    a,b=np.radians(view);R=np.array([[math.cos(a),0,-math.sin(a)],[math.sin(b)*math.sin(a),math.cos(b),math.sin(b)*math.cos(a)],[math.cos(b)*math.sin(a),-math.sin(b),math.cos(b)*math.cos(a)]])
    W*=ss;H*=ss;s=W/scale;q=(v-np.array(center))@R.T; p=np.stack([W/2+q[:,0]*s,H/2-q[:,1]*s,q[:,2]],1); m=n@R.T
    L=R.T@np.array([-.5,.65,.6]);L/=np.linalg.norm(L); d=np.clip(n@L,0,1);up=n[:,1]*.5+.5;hv=L+R[2];hv/=np.linalg.norm(hv);sp=np.clip(n@hv,0,1)**24*.10
    lin=col**2.2; o=ao[:,None]; c=lin*(d[:,None]*np.array([2.3,2.1,1.8])*(.35+.65*o)+o*(up[:,None]*np.array([.42,.5,.62])+(1-up[:,None])*np.array([.22,.2,.15])))+sp[:,None]*o
    img=np.full((H,W,3),.32);zb=np.full((H,W),-1e9); raster(p,f.astype(np.int64),m,c,W,H,img,zb); img=(img*(2.51*img+.03))/(img*(2.43*img+.59)+.14); img=np.clip(img,0,1)**(1/2.2)
    return (img.reshape(H//ss,ss,W//ss,ss,3).mean((1,3))*255).astype(np.uint8)
