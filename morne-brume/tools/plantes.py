"""Vegetation : atlas de feuilles rendu depuis de vraies feuilles 3D, arbres (2 niveaux) et imposteurs"""
import numpy as np,math,json,sys
from numba import njit
from scipy import ndimage as ni
from PIL import Image
from sculpt import fbm
R=np.random.default_rng(42); OUT='../'
@njit(fastmath=True)
def ras(V,F,A,W,H,buf,zb,flip):
    for t in range(F.shape[0]):
        a=V[F[t,0]];b=V[F[t,1]];c=V[F[t,2]];ar=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        if abs(ar)<1e-9: continue
        s=1. if ar>0 else -1.
        for y in range(max(int(min(a[1],b[1],c[1])),0),min(int(max(a[1],b[1],c[1]))+1,H-1)+1):
            for x in range(max(int(min(a[0],b[0],c[0])),0),min(int(max(a[0],b[0],c[0]))+1,W-1)+1):
                w0=((b[0]-x)*(c[1]-y)-(b[1]-y)*(c[0]-x))/ar;w1=((c[0]-x)*(a[1]-y)-(c[1]-y)*(a[0]-x))/ar;w2=1-w0-w1
                if w0<-.001 or w1<-.001 or w2<-.001: continue
                z=w0*a[2]+w1*b[2]+w2*c[2]
                if z>zb[y,x]:
                    zb[y,x]=z
                    for k in range(A.shape[1]): buf[y,x,k]=w0*A[F[t,0],k]+w1*A[F[t,1],k]+w2*A[F[t,2],k]
                    buf[y,x,A.shape[1]]=s
class Card:
    """scene de feuilles : attributs (nx,ny,nz,u,v,alea,type)"""
    def __init__(s): s.V=[];s.F=[];s.A=[];s.n=0
    def add(s,V,F,A): s.V.append(V);s.F.append(F+s.n);s.A.append(A);s.n+=len(V)
    def leaf(s,p,d,L,W,prof,nrm=(0,0,1),curl=.15,fold=.25,ty=0,nu=5,nv=9,droop=0.,rnd=None):
        p=np.array(p,float);d=np.array(d,float);d/=np.linalg.norm(d);nrm=np.array(nrm,float);sd=np.cross(nrm,d);sd/=np.linalg.norm(sd)+1e-9;up=np.cross(d,sd);v=np.linspace(0,1,nv);u=np.linspace(-1,1,nu);rnd=R.random() if rnd is None else rnd
        P=np.zeros((nv,nu,3))
        for i,t in enumerate(v):
            w=W*prof(t);c=p+d*L*t+up*(-curl*L*t*t)+np.array([0,-droop*L*t*t,0]);P[i]=c+np.outer(u,sd*w)+np.outer(np.abs(u),up*w*fold)
        dv=np.gradient(P,axis=0);du=np.gradient(P,axis=1);n=np.cross(du,dv);n/=np.linalg.norm(n,axis=-1,keepdims=True)+1e-9
        U,Vv=np.meshgrid(u*.5+.5,v);A=np.concatenate([n,U[...,None],Vv[...,None],np.full((nv,nu,1),rnd),np.full((nv,nu,1),float(ty))],-1)
        q=np.arange((nv-1)*nu).reshape(nv-1,nu)[:,:-1].ravel();F=np.vstack([np.stack([q,q+1,q+nu],1),np.stack([q+1,q+nu+1,q+nu],1)]);s.add(P.reshape(-1,3),F,A.reshape(-1,7))
    def stem(s,pts,r0,r1,ty=9,n=5):
        pts=np.array(pts,float);m=len(pts);V=[];A=[]
        for i,p in enumerate(pts):
            d=pts[min(i+1,m-1)]-pts[max(i-1,0)];d/=np.linalg.norm(d)+1e-9;a=np.cross(d,[0,0,1.]);a/=np.linalg.norm(a)+1e-9;b=np.cross(d,a);r=r0+(r1-r0)*i/(m-1)
            for k in range(n): q=math.pi*2*k/n;e=a*math.cos(q)+b*math.sin(q);V.append(p+e*r);A.append((*e,k/n,i/m,.5,ty))
        F=[(i*n+k,i*n+(k+1)%n,(i+1)*n+k) for i in range(m-1) for k in range(n)]+[(i*n+(k+1)%n,(i+1)*n+(k+1)%n,(i+1)*n+k) for i in range(m-1) for k in range(n)];s.add(np.array(V),np.array(F),np.array(A))
    def render(s,W,H,x0,x1,y0,y1,pal,ss=3):
        V=np.vstack(s.V);F=np.vstack(s.F).astype(np.int64);A=np.vstack(s.A);w,h=W*ss,H*ss;p=np.stack([(V[:,0]-x0)/(x1-x0)*w,(y1-V[:,1])/(y1-y0)*h,V[:,2]],1);b=np.zeros((h,w,8));z=np.full((h,w),-1e9);ras(p,F,A,w,h,b,z,0)
        m=z>-1e8;n=b[...,:3];fl=np.where(n[...,2:3]<0,-1,1);n=n*fl;u,v,r,ty=[b[...,k] for k in (3,4,5,6)];col=pal(u,v,r,ty,fl[...,0]);
        if hasattr(pal,'relief'):
            H_=ni.gaussian_filter(np.where(m,pal.relief(u,v,ty),0),ss*.6);gy,gx=np.gradient(H_);e=ni.binary_erosion(m,iterations=2);k=np.where(e,ss*5.5,0.);n=n+np.stack([-gx*k,gy*k,0*gx],-1);n/=np.linalg.norm(n,axis=-1,keepdims=True)+1e-9
        # occlusion douce entre feuilles
        zz=np.where(m,z,np.nan);zb=np.where(m,z,z[m].mean() if m.any() else 0);sh=np.clip((ni.maximum_filter(ni.gaussian_filter(zb,ss*2),ss*5)-zb)/((x1-x0)*.10),0,1);col=col*(1-.62*sh)[...,None]
        # grain naturel : marbrures larges, taches fines, poussiere
        g=np.random.default_rng(int(W*7+H));q=lambda k:(lambda e:(e-e.mean())/(e.std()+1e-9))(ni.gaussian_filter(g.standard_normal((h,w)),k));m1,m2,m3=q(ss*5.),q(ss*1.6),q(ss*.55);gr=getattr(pal,'grain',1.);col=col*np.clip(1+gr*(.10*m1+.09*m2+.07*m3),.45,1.6)[...,None];col=col+np.maximum(m2-1.7,0)[...,None]*np.array([.05,.03,.0])
        a=m.astype(float);D=lambda q:q.reshape(H,ss,W,ss,-1).mean((1,3)); al=D(a[...,None])[...,0];c=D(col*a[...,None])/np.maximum(al,1e-3)[...,None];nn=D(n*a[...,None])/np.maximum(al,1e-3)[...,None];i=ni.distance_transform_edt(al<.08,return_distances=False,return_indices=True);c=c[i[0],i[1]];nn=nn[i[0],i[1]];nn/=np.linalg.norm(nn,axis=-1,keepdims=True)+1e-9;return np.clip(c,0,1),nn,np.clip(al*1.2,0,1)
def pal(c0,c1,ve=.25,vf=14,spec=None,dry=.12,stem=(.24,.20,.11)):
    c0,c1=np.array(c0),np.array(c1);stem=np.array(stem)
    def f(u,v,r,ty,fl):
        t=np.clip(r*1.1-.05+(v-.5)*.25,0,1)[...,None];c=c0*(1-t)+c1*t;au=np.abs(u-.5)*2;mid=np.exp(-(au/.09)**2);sv=np.exp(-((np.abs(((v*vf+au*2.2)%1)-.5)-.0)/.10)**2)*.35
        c=c*(1+ve*(mid+sv))[...,None];c=c*(1-.18*au**2)[...,None];d=((r>1-dry)*np.clip((v-.45)*2+au*.5,0,1))[...,None];c=c*(1-d*.75)+np.array([.45,.33,.12])*d*.75;c=np.where((fl<0)[...,None],c*np.array([1.12,1.12,1.05]),c);k=(ty==9)[...,None];c=np.where(k,stem*(.8+.5*v[...,None]),c)
        if spec is not None: k=(ty==1)[...,None];c=np.where(k,np.array(spec)*(.75+.5*r[...,None])*(1-.35*au[...,None]),c)
        return c
    return f
def limbe(c0,c1,vf=13,sl=3.2,fin=5,bord=.10,stem=(.24,.30,.10),jau=.0):
    """grande feuille tropicale : cote claire, nervures laterales montantes, gaufrage entre les nervures"""
    c0,c1=np.array(c0),np.array(c1);stem=np.array(stem);tri=lambda p:np.abs((p%1)-.5)*2
    def ner(u,v): au=np.abs(u-.5)*2;p=v*vf-au**1.25*sl;return au,p,np.exp(-((1-tri(p))/.085)**2)*(1-.55*au)
    def f(u,v,r,ty,fl):
        au,p,n1=ner(u,v);t=np.clip(r*.8+(v-.5)*.3+.12*np.sin(v*9+r*20),0,1)[...,None];c=c0*(1-t)+c1*t;mid=np.exp(-(au/(.055*(1.25-v)))**2);n2=np.exp(-((1-tri(p*fin))/.22)**2)*.5
        c=c*(1-.20*tri(p)*(1-au*.4)+.16*n2*(1-n1))[...,None];c=c+(np.array([.16,.21,.07])*(.75*n1+0*mid)[...,None])*.55+np.array([.26,.31,.13])*mid[...,None]*.62
        e=np.clip((au-.86)/.14,0,1)[...,None]**2;c=c*(1-e*.6)+np.array([.30,.22,.07])*e*.6*(bord*8)
        if jau: k=np.clip(np.sin(v*5.1+r*30)+np.sin(p*1.7)-1.45,0,1)[...,None]*jau;c=c*(1-k)+np.array([.36,.29,.07])*k
        c=np.where((fl<0)[...,None],c*np.array([1.10,1.10,1.05]),c);k=(ty==9)[...,None];return np.where(k,stem*(.8+.5*v[...,None]),c)
    def rel(u,v,ty): au,p,n1=ner(u,v);return np.where(ty==9,0,(np.sin(np.pi*(p%1))**.6)*(1-au**3)*.55-np.exp(-(au/.05)**2)*.5+.10*np.sin(np.pi*((p*fin)%1)))
    f.grain=.42;f.relief=rel;return f
ov=lambda t:(np.sin(np.pi*min(max(t,0),1)**.75)**.8 if 0<t<1 else 0.02)
lin=lambda t:max(min(t*9+.25,1)*(1-t**2.2),.02)
ATLAS=2048;at=np.zeros((ATLAS,ATLAS,4));an=np.zeros((ATLAS,ATLAS,3));an[:]=[.5,.5,1];UV={};cur=[0,0,0]
POS=dict(palme=(0,0),fougarb=(384,0),araucaria=(768,0),liane=(960,0),bananier=(1120,0),cycas=(1376,0),fougere=(1568,0),ficus=(0,1024),kapok=(512,1024),albizia=(1024,1024),fleurs=(1536,1024),monstera=(0,1536),herbes=(384,1536),alocasia=(896,1536),eventail=(1280,1536),bambou=(1792,1536),philo=(1824,0),tapis=(1568,512),canne=(1568,784))
def put(name,W,H,ext,card,p):
    x,y=POS[name];c,n,a=card.render(W,H,*ext,p);assert x+W<=ATLAS and y+H<=ATLAS,name
    at[y:y+H,x:x+W,:3]=c;at[y:y+H,x:x+W,3]=a;an[y:y+H,x:x+W]=n*.5+.5;g=2;UV[name]=((x+g)/ATLAS,(y+g)/ATLAS,(x+W-g)/ATLAS,(y+H-g)/ATLAS)
def atlas():
    # palme de cocotier (rachis + folioles)
    c=Card();c.stem([(0,y,.02*math.sin(y*3)) for y in np.linspace(0,1,14)],.012,.002)
    for i in range(74):
        t=.10+.90*i/73
        for s in (-1,1): L=.30*math.sin(min(t*1.15+.22,1)*math.pi*.62+.35)*(1-max(t-.8,0)*2.2);a=math.radians(38+34*t);c.leaf((0,t*.99,0),(s*math.cos(a)*1.,math.sin(a),-.12),L*R.uniform(.92,1.05),.0135,lin,(0,.1,1),curl=.10+R.uniform(0,.15),fold=.5,nu=3,nv=6,droop=R.uniform(.0,.12))
    put('palme',384,1024,(-.32,.32,0,1.02),c,pal((.13,.22,.05),(.25,.33,.09),.35,1,dry=.06,stem=(.42,.40,.16)))
    # fougere arborescente (bipennee)
    c=Card();c.stem([(0,y,0) for y in np.linspace(0,1,10)],.010,.002,)
    for i in range(30):
        t=.08+.9*i/29;L=.27*math.sin(min(t*1.3+.25,1)*math.pi*.5)*(1-max(t-.35,0)**1.4*1.35)
        for s in (-1,1):
            a=math.radians(12+22*t);d=np.array([s*math.cos(a),math.sin(a),-.1]);p0=np.array([0,t,0]);c.stem([p0,p0+d*L*.5,p0+d*L],.003,.0008,n=3)
            for j in range(15):
                q=(j+.5)/15;l=.050*(1-q*.8)*min(L/.2,1.1)
                for e in (-1,1): dd=np.array([-d[1]*e*s,d[0]*e*s,0])*.9+d*.45;c.leaf(p0+d*L*q,dd,l,.0085,ov,(0,0,1),curl=.1,nu=3,nv=4,rnd=R.uniform(.1,.8))
    put('fougarb',384,768,(-.30,.30,0,1.03),c,pal((.09,.19,.045),(.20,.32,.08),.2,1,dry=.03,stem=(.20,.13,.07)))
    def twig(n,Ls,W,pr,sp,hang=0,flower=None):
        c=Card();c.stem([(0,0,-.1),(.03,.35,-.08),(-.02,.7,-.1),(0,.92,-.12)],.013,.003);B=[((0,.10,-.1),(0,.95,-.12))]
        for i in range(sp): y=.12+.72*i/sp;s=1 if i%2 else -1;a=math.radians(R.uniform(15,55));l=R.uniform(.28,.46)*(1.1-.35*y);p=np.array([0,y,-.09]);q=p+np.array([s*math.cos(a)*l,math.sin(a)*l,R.uniform(-.1,.12)]);c.stem([p,(p+q)/2+[0,.02,0],q],.007,.002,n=4);B.append((p,q))
        for i in range(n):
            p,q=B[R.integers(len(B))];p=np.array(p);q=np.array(q);t=R.uniform(.12,1.05);b=p+(q-p)*t;a=R.uniform(0,2*math.pi);dd=(q-p)/np.linalg.norm(q-p)*.55+np.array([math.cos(a),math.sin(a)-hang,R.uniform(-.4,.7)])*.8;c.leaf(b,dd,R.uniform(*Ls),W,pr,(R.normal(0,.35),R.normal(.15,.3),1),curl=R.uniform(.05,.3),fold=R.uniform(.1,.35),nu=3,nv=5,ty=1 if flower and R.random()<flower else 0)
        return c
    def branche(n,Ls,W,pr,ns,nt,hang=0,amas=.055):
        """grande branche d'arbre, 4 a 5 m : trois niveaux de rameaux, petites feuilles en bouquets"""
        c=Card();c.stem([(0,0,-.1),(.02,.3,-.08),(-.015,.62,-.1),(0,.9,-.12)],.012,.002);T=[]
        for i in range(ns):
            y=.10+.78*i/(ns-1);s=1 if i%2 else -1;a=math.radians(R.uniform(12,58));l=R.uniform(.30,.50)*(1.12-.42*y);p=np.array([0,y,-.09]);d=np.array([s*math.cos(a),math.sin(a),R.uniform(-.25,.25)]);q=p+d*l;m=(p+q)/2+np.array([0,.025,0]);c.stem([p,m,q],.0055,.0012,n=4)
            for k in range(nt):
                t=.22+.78*(k+R.random()*.6)/nt;b=p+(q-p)*t+np.array([0,.025*4*t*(1-t),0]);e=a+(1 if k%2 else -1)*R.uniform(.35,1.1);dd=np.array([s*math.cos(e),math.sin(e)-hang,R.uniform(-.35,.35)]);g=b+dd*R.uniform(.06,.15)*(1.2-.5*t);c.stem([b,g],.0022,.0008,n=3);T.append((b,g,R.random(),R.uniform(-.07,.07)))
        w=np.array([1. if R.random()<.86 else .12 for _ in T]);w/=w.sum()
        for _ in range(n):
            b,g,h,z=T[R.choice(len(T),p=w)];t=R.uniform(.1,1.08);o=R.normal(0,amas*.30,3)*np.array([1,1,.6]);a=R.uniform(0,2*math.pi);dd=(g-b)/np.linalg.norm(g-b)*.5+np.array([math.cos(a),math.sin(a)-hang,R.uniform(-.3,.7)])*.8;c.leaf(b+(g-b)*t+o+[0,0,z],dd,R.uniform(*Ls),W,pr,(R.normal(0,.45),R.normal(.15,.35),1),curl=R.uniform(.05,.3),fold=R.uniform(.1,.35),nu=3,nv=3,rnd=np.clip(h*.72+R.normal(.12,.16),0,.999))
        return c
    put('ficus',512,512,(-.55,.55,-.02,1.08),branche(4600,(.020,.032),.0068,ov,17,8),pal((.034,.082,.022),(.135,.212,.052),.16,3,dry=.012))
    put('kapok',512,512,(-.55,.55,-.02,1.08),branche(4800,(.019,.030),.0052,ov,19,8,.22),pal((.050,.102,.028),(.180,.250,.068),.14,3,dry=.014))
    c=Card() # albizia : feuillage tres fin
    c.stem([(0,0,0),(0,.5,.02),(0,.95,0)],.010,.002)
    for i in range(30):
        y=.06+.88*(i//2)/15;s=1 if i%2 else -1;a=math.radians(R.uniform(8,50));l=R.uniform(.30,.50)*(1.1-.3*y);p=np.array([0,y,R.uniform(-.1,.1)]);d=np.array([s*math.cos(a),math.sin(a),R.uniform(-.15,.15)]);c.stem([p,p+d*l],.0035,.001,n=3)
        for k in range(9):
            for e in (-1,1):
                b=p+d*l*(k+1.2)/9.4;g=np.array([-d[1]*e*s,d[0]*e*s,R.uniform(-.3,.3)])*.8+d*.6;g/=np.linalg.norm(g);lg=R.uniform(.045,.085);h=R.random()
                if R.random()<.1: continue
                for q in range(8):
                    for u in (-1,1): c.leaf(b+g*lg*(q+1)/8,np.array([-g[1]*u,g[0]*u,R.uniform(-.2,.3)])+g*.5,.0185,.0042,ov,(R.normal(0,.3),R.normal(0,.3),1),nu=3,nv=3,rnd=np.clip(h*.7+R.normal(.14,.14),0,.999))
    put('albizia',512,512,(-.52,.52,0,1.06),c,pal((.085,.145,.038),(.230,.295,.085),.14,1,dry=.012))
    c=Card();c.stem([(0,0,0),(0,1,0)],.02,.006) # araucaria : rameau d'ecailles
    for i in range(520): y=(i/520);a=i*2.39996;d=np.array([math.cos(a)*.85,.55,math.sin(a)*.85]);c.leaf((d[0]*.014,y*.97,d[2]*.014),d,.062*(1-.45*y),.0125,ov,(-d[0]*.4,.8,1-abs(d[0])*.3),curl=-.12,fold=.35,nu=3,nv=4,rnd=R.uniform(.15,.85))
    put('araucaria',192,1024,(-.095,.095,0,1.02),c,pal((.055,.115,.045),(.13,.20,.07),.2,1,dry=.02))
    c=Card() # fougere au sol
    c.stem([(0,0,0),(0,.5,.02),(0,1,0)],.007,.002)
    for i in range(34):
        t=.10+.88*i/33;L=.21*math.sin(min(t*1.6+.35,1)*math.pi*.5)*(1-max(t-.3,0)**1.3*1.25)
        for s in (-1,1): c.leaf((0,t,0),(s,.30+.35*t,-.05),L,.0175,lin,(0,0,1),curl=.12,fold=.2,nu=3,nv=7,rnd=R.uniform(.2,.9))
    put('fougere',256,512,(-.25,.25,0,1.02),c,pal((.12,.24,.05),(.25,.37,.09),.3,9,dry=.02))
    c=Card();c.stem([(0,-.05,.0),(0,.18,.0)],.022,.014,n=6);c.leaf((0,.15,0),(0,1,0),.84,.135,lambda t:max(min((t*5)**.6,1)*(1-t**5)**.7,.02),(0,0,1),curl=.05,fold=.22,nu=11,nv=40,rnd=.5)
    put('bananier',256,768,(-.17,.17,-.02,1.02),c,limbe((.070,.150,.030),(.135,.240,.050),24,2.6,4,.10,(.26,.33,.11),jau=.35))
    c=Card();c.stem([(0,0,0),(0,.32,0)],.012,.009) # monstera
    def mon(t): return max((min((t*3.6)**.55,1)*(1-t**2.6)**.8),.02)
    c.leaf((0,.26,0),(0,1,0),.70,.36,mon,(0,0,1),curl=.10,fold=.16,nu=25,nv=60,rnd=.45);A=c.A[-1];V=c.V[-1];F=c.F[-1]-c.n+len(V)
    u=np.abs(A[:,3]-.5)*2;v=A[:,4];cut=(u>.42+.12*np.sin(v*9))&((((v*7.5-u*1.15)%1))<.23)&(v>.10)&(v<.93);ok=~cut[F].any(1);c.F[-1]=F[ok]+c.n-len(V)
    put('monstera',384,512,(-.38,.38,0,1.0),c,limbe((.045,.120,.030),(.090,.190,.045),8,1.6,4,.06,(.14,.21,.07)))
    c=Card() # cycas
    c.stem([(0,0,0),(0,1,0)],.013,.004)
    for i in range(58):
        t=.08+.91*i/57;L=.155*math.sin(min(t*1.8+.4,1)*math.pi*.5)*(1-max(t-.55,0)*1.6)
        for s in (-1,1): c.leaf((0,t,0),(s,.55,.10),L,.0075,lin,(0,0,1),curl=-.05,fold=.6,nu=3,nv=5,rnd=R.uniform(.2,.8))
    put('cycas',192,768,(-.17,.17,0,1.03),c,pal((.06,.13,.045),(.14,.22,.07),.3,1,dry=.03,stem=(.25,.26,.10)))
    put('fleurs',512,512,(-.55,.55,-.02,1.08),twig(620,(.055,.095),.0215,ov,15,0,.035),pal((.050,.120,.033),(.150,.245,.062),.26,7,spec=(.40,.030,.045),dry=.02))
    c=Card()
    for i in range(130): x=R.uniform(-.85,.85);h=R.uniform(.45,1.)*(1-.35*abs(x));c.leaf((x,0,R.uniform(-.2,.2)),(R.normal(0,.24),1,R.uniform(-.1,.2)),h,.0125,lin,(R.normal(0,.5),0,1),curl=R.uniform(-.25,.35),fold=.3,nu=3,nv=8,droop=0)
    put('herbes',512,320,(-1.05,1.05,0,1.05),c,pal((.115,.185,.045),(.29,.31,.115),.2,1,dry=.16))
    c=Card();c.stem([(.02*math.sin(y*17),y,0) for y in np.linspace(0,1,40)],.010,.007,n=5) # liane
    for i in range(70): y=R.random();a=R.uniform(0,6.28);c.leaf((0,y,0),(math.cos(a),-.5,math.sin(a)),R.uniform(.05,.085),.02,ov,(R.normal(0,.4),.3,1),nu=3,nv=5)
    put('liane',160,1024,(-.10,.10,0,1),c,pal((.08,.17,.045),(.19,.29,.08),.3,4,dry=.08))
    c=Card() # oreille d'elephant : grande feuille en coeur
    c.leaf((0,.25,0),(0,1,0),.74,.36,lambda t:max((.80+.75*t-1.05*t*t)**1.0*max(1-t**2.6,0)**.72,.02),(0,0,1),curl=.10,fold=.15,nu=19,nv=46,rnd=.5)
    for sg in (-1,1): c.leaf((sg*.135,.33,-.004),(sg*.24,-1,0),.33,.165,lambda t:max((1-t**2.4),.0)**.6+.02,(0,0,1),curl=.06,fold=.10,nu=11,nv=20,rnd=.5)
    c.stem([(0,0,-.03),(0,.25,-.01)],.012,.012)
    put('alocasia',384,512,(-.39,.39,0,1.0),c,limbe((.050,.130,.030),(.100,.205,.045),9,2.0,4,.05,(.17,.25,.08)))
    c=Card();c.stem([(0,0,0),(0,.42,0)],.016,.012) # palmier eventail
    for i in range(25):
        a=math.radians(-58+296*i/24);c.leaf((0,.42,.002*(i%2)),(math.cos(a),math.sin(a),-.10+.05*(i%2)),R.uniform(.50,.56),.052,lambda t:max(.10+.95*t if t<.93 else (1-t)*12,.02),(0,0,1),curl=.10,fold=.75,nu=3,nv=10,rnd=R.uniform(.25,.75))
    put('eventail',512,512,(-.60,.60,-.10,1.02),c,pal((.055,.145,.035),(.125,.235,.055),.25,22,dry=.02,stem=(.14,.20,.06)))
    c=Card();c.stem([(0,0,0),(.03,.45,0),(-.02,.95,0)],.008,.003) # rameau de bambou
    for i in range(210):
        t=R.uniform(.06,1.);a=R.uniform(-.5,math.pi+.5);b=np.array([math.cos(a)*R.uniform(0,.24)*(1.1-t*.5),t,0]);c.leaf(b,(math.cos(a),math.sin(a)*.5-.55,R.uniform(-.3,.5)),R.uniform(.12,.20),.0125,lin,(R.normal(0,.4),R.normal(.2,.3),1),curl=R.uniform(.1,.4),fold=.25,nu=3,nv=5)
    put('bambou',256,512,(-.26,.26,0,1.04),c,pal((.085,.150,.035),(.215,.275,.075),.2,3,dry=.05,stem=(.22,.27,.08)))
    c=Card();c.stem([(0,0,-.05),(.01,.5,-.05),(0,1,-.05)],.010,.008) # grimpante plaquee aux troncs
    for i in range(120): y=R.uniform(0,1.03);x=R.normal(0,.085);c.leaf((x,y,R.uniform(-.04,.04)),(R.normal(0,.45),-1,.12),R.uniform(.075,.135),.042,lambda t:max(min(t*8+.4,1)**.6*max(1-t**1.6,0)**.8,.02),(R.normal(0,.3),.25,1),curl=.12,fold=.18,nu=5,nv=8)
    put('philo',224,512,(-.22,.22,0,1.0),c,pal((.045,.120,.030),(.130,.225,.055),.35,6,dry=.03,stem=(.16,.12,.07)))
    c=Card() # couvre-sol : jeunes pousses, petites feuilles rondes
    for i in range(230):
        x=R.uniform(-.92,.92);h=R.uniform(.12,.80)*(1-.45*abs(x)**3);z=R.uniform(-.25,.25);t=np.array([x+R.normal(0,.07),h,z]);c.stem([(x,0,z),(x*.99,h*.5,z),t],.004,.002,n=3)
        for k in range(R.integers(2,5)): a=R.uniform(0,6.28);c.leaf(t-[0,k*.04,0],(math.cos(a),R.uniform(-.1,.5),math.sin(a)*.8),R.uniform(.10,.19),.045,ov,(R.normal(0,.5),R.uniform(.2,.9),1),curl=.12,fold=.2,nu=5,nv=6)
    put('tapis',480,256,(-1.02,1.02,-.01,1.05),c,pal((.050,.125,.030),(.150,.240,.060),.35,6,dry=.05,stem=(.15,.20,.07)))
    c=Card() # canne de bambou : noeuds clairs
    c.leaf((0,-.02,0),(0,1,0),1.06,.040,lambda t:1.,(0,0,1),curl=0,fold=-.9,nu=9,nv=60,rnd=.5)
    def pc(u,v,r,ty,fl): n=np.abs((v*7)%1-.5);k=np.exp(-((n)/.035)**2)[...,None];c0=np.array([.20,.265,.075])*(1-.35*np.abs(u-.5)[...,None]*2);return c0*(1-k*.75)+np.array([.36,.34,.20])*k*.75
    put('canne',64,240,(-.045,.045,0,1),c,pc)
    e=at.copy();e[...,:3]=np.clip(e[...,:3]*1.05,0,1)**(1/2.1);Image.fromarray((e*255).astype(np.uint8),'RGBA').save(OUT+'tex/feuilles.png');Image.fromarray((an*255).astype(np.uint8)).save(OUT+'tex/feuilles_n.jpg',quality=88,subsampling=0)
# ---------- geometrie des arbres
class Tree:
    def __init__(s): s.v=[];s.n=[];s.uv=[];s.w=[];s.f=[];s.bv=[];s.bn=[];s.buv=[];s.bw=[];s.bf=[]
    def tube(s,pts,rs,sides=8,sway=0.,vs=1.,flare=None):
        pts=np.array(pts,float);m=len(pts);i0=len(s.bv);L=0;up=np.array([1.,0,.01])
        for i in range(m):
            d=pts[min(i+1,m-1)]-pts[max(i-1,0)];d/=np.linalg.norm(d)+1e-9;a=np.cross(d,up);a/=np.linalg.norm(a)+1e-9;b=np.cross(a,d)
            if i: L+=np.linalg.norm(pts[i]-pts[i-1])
            for k in range(sides+1):
                q=2*math.pi*k/sides;r=rs[i]*(1 if flare is None else flare(q,pts[i][1]));e=a*math.cos(q)+b*math.sin(q);s.bv.append(pts[i]+e*r);s.bn.append(e);s.buv.append((k/sides*max(round(rs[0]*2.4),1),L*.35*vs));s.bw.append((sway*(i/(m-1)) if sway else 0.,0.))
        for i in range(m-1):
            for k in range(sides): a=i0+i*(sides+1)+k;s.bf+=[(a,a+1,a+sides+1),(a+1,a+sides+2,a+sides+1)]
    def feuille(s,cell,p,d,no,L,W,sway=.5,seg=4,droop=0.,pli=.35,ph=None,torsion=0.):
        """grande feuille : trois rangs de sommets, pliee en V le long de la nervure, arquee par son poids"""
        x0,y0,x1,y1=UV[cell];p=np.array(p,float);d=np.array(d,float);d/=np.linalg.norm(d);sd=np.cross(d,no);sd/=np.linalg.norm(sd)+1e-9;i0=len(s.v);ph=R.random() if ph is None else ph;c=p.copy();t_=d.copy();pas=L/seg
        for i in range(seg+1):
            t=i/seg;up=np.cross(sd,t_);up/=np.linalg.norm(up)+1e-9
            if up[1]<0 and no[1]>0 and i==0: up=-up
            q=torsion*t;sr=sd*math.cos(q)+up*math.sin(q);ur=up*math.cos(q)-sd*math.sin(q);w=W*.5
            for e in (-1,0,1):
                k=pli*(.55+.45*t);v=c+sr*w*e*math.cos(k)-ur*abs(e)*w*math.sin(k);n=ur*math.cos(k)+sr*e*math.sin(k)*1.;n/=np.linalg.norm(n);s.v.append(v);s.n.append(n);s.uv.append((x0+(x1-x0)*(e*.5+.5),y1-(y1-y0)*t));s.w.append((sway*(.30+.70*t),ph))
            t_=t_+np.array([0,-1,0])*droop*2/seg*(.35+t);t_/=np.linalg.norm(t_);c=c+t_*pas
        for i in range(seg):
            a=i0+3*i
            for k in (0,1): s.f+=[(a+k,a+k+1,a+k+3),(a+k+1,a+k+4,a+k+3)]
    def palme(s,p,d,no,L,nf=36,lf=.62,droop=.55,sway=.8,ph=0.,chute=.5):
        """palme veritable : rachis arque et folioles separees, chacune pliee vers le bas"""
        x0,y0,x1,y1=UV['bananier'];p=np.array(p,float);d=np.array(d,float);d/=np.linalg.norm(d);sd=np.cross(d,no);sd/=np.linalg.norm(sd)+1e-9;c=p.copy();t_=d.copy();m=40;C=[];D=[]
        for i in range(m+1): C.append(c.copy());D.append(t_.copy());c=c+t_*L/m;t_=t_+np.array([0,-1,0])*droop*2/m*(.25+i/m);t_/=np.linalg.norm(t_)
        rx=[C[k] for k in range(0,m+1,8)];i0=len(s.v)
        for k in range(0,m+1,5):
            w=.045*(1-.85*k/m)*L/4.6;tt=D[k];up=np.cross(sd,tt);n=up*(1 if up[1]>0 else -1)
            for e in (-1,1): s.v.append(C[k]+sd*w*e);s.n.append(n);s.uv.append((x0+(x1-x0)*(.5+.02*e),y1-(y1-y0)*(.10+.12*k/m)));s.w.append((sway*(.3+.7*k/m),ph))
        for k in range(m//5): a=i0+2*k;s.f+=[(a,a+1,a+2),(a+1,a+3,a+2)]
        for i in range(nf):
            t=.14+.86*i/(nf-1);k=min(int(t*m),m);tt=D[k];up=np.cross(sd,tt);up*=1 if up[1]>0 else -1;lg=lf*L/4.6*math.sin(min(t*1.25+.22,1.)*math.pi*.5)*(1-max(t-.62,0)*1.75)*1.45
            for sg in (-1,1):
                a=math.radians(30+30*t+R.normal(0,4));dd=sd*sg*math.cos(a)+tt*math.sin(a)+up*(.30-.25*t);dd/=np.linalg.norm(dd);l=lg*R.uniform(.88,1.08);w=.030*L/4.6*R.uniform(.9,1.25);b=C[k];j=len(s.v);vv=R.uniform(.22,.5);uu=R.uniform(.25,.62);cr=np.cross(dd,up);cr/=np.linalg.norm(cr)+1e-9;q=b.copy();g=dd.copy()
                for z,(lu,ww) in enumerate(((0,.55),(.42,1.),(.76,.72),(1.,.06))):
                    n=np.cross(g,cr);n*=1 if np.dot(n,up)>0 else -1;n=n/np.linalg.norm(n)+up*.25+sd*sg*.18;n/=np.linalg.norm(n)
                    for e in (-1,1): s.v.append(q+cr*w*ww*e);s.n.append(n);s.uv.append((x0+(x1-x0)*(uu+.05*e),y1-(y1-y0)*(vv+.34*lu)));s.w.append((min(sway*(.3+.7*t)+.12*lu,1.),ph))
                    if z<3: g=g+np.array([0,-1,0])*chute*(.35+lu)*(.8+.5*t);g/=np.linalg.norm(g);q=q+g*l*((.42,.34,.24)[z])
                for z in range(3): a_=j+2*z;s.f+=[(a_,a_+1,a_+2),(a_+1,a_+3,a_+2)]
    def card(s,cell,p,d,no,L,W,sway=.5,seg=1,droop=0.,cen=None,ph=None,v0=0.,v1=1.):
        """carte texturee : base p, direction d, normale no"""
        x0,y0,x1,y1=UV[cell];p=np.array(p,float);d=np.array(d,float);d/=np.linalg.norm(d);sd=np.cross(d,no);sd/=np.linalg.norm(sd)+1e-9;up=np.cross(sd,d);i0=len(s.v);ph=R.random() if ph is None else ph
        for i in range(seg+1):
            t=i/seg;c=p+d*L*t+np.array([0,-1,0])*droop*L*t*t;tt=d-np.array([0,1,0])*2*droop*t;nn=np.cross(sd,tt);nn/=np.linalg.norm(nn)
            for e in (0,1):
                q=c+sd*W*(e-.5);n=nn if cen is None else (lambda k:k/np.linalg.norm(k))((q-cen)/np.linalg.norm(q-cen)+nn*.35);s.v.append(q);s.n.append(n if n[1]>-.9 else -n);s.uv.append((x0+(x1-x0)*e,y1-(y1-y0)*(v0+(v1-v0)*t)));s.w.append((sway*(.45+.55*t),ph))
        for i in range(seg): a=i0+2*i;s.f+=[(a,a+1,a+2),(a+1,a+3,a+2)]
def big_tree(H,crown,cell,n1=6,flat=.55,butt=1.,cards=300,cs=3.0,tr=.62,lod=0,lian=6,fork=.55,seed=1,rac=0,phi=9):
    global R;R=np.random.default_rng(seed);T=Tree();sd=10 if lod==0 else 5
    lean=R.normal(0,.03,2);f=lambda q,y:1+butt*max(0,1-y/(H*.16))**2.2*(.9+1.5*max(0,math.cos(q*5+1))**3)
    ys=np.r_[0,H*np.array([.02,.05,.10,.16,.3,.45,fork,.68])] if lod==0 else H*np.array([0,.06,.16,.4,.68]);T.tube([(lean[0]*y+.25*math.sin(y*.3),y,lean[1]*y) for y in ys],[tr*(1-.55*y/(H*.75)) for y in ys],sd+(6 if lod==0 else 0),0,1,f)
    top=np.array([lean[0]*H*fork,H*fork,lean[1]*H*fork]);ends=[];cen=np.array([0,H*(1-.36*flat),0])
    for i in range(n1):
        a=2*math.pi*(i+R.uniform(-.25,.25))/n1;y0=H*(fork-.08+.22*i/n1);b=np.array([lean[0]*y0,y0,lean[1]*y0]);l=crown*R.uniform(.70,1.0);e=b+np.array([math.cos(a)*l,(H-y0)*R.uniform(.45,.85)*(1.15-flat*.3),math.sin(a)*l]);mid=(b+e)/2+np.array([0,-l*.06,0])
        T.tube([b,b*.55+mid*.45+[0,.2,0],mid,(mid+e)/2+[0,.25,0],e],[tr*.46,tr*.36,tr*.26,tr*.17,tr*.08],6 if lod==0 else 3,.25)
        for j in range(5 if lod==0 else 0):
            t=R.uniform(.35,.95);p=b+(e-b)*t;aa=a+R.normal(0,.9);l2=crown*R.uniform(.25,.5);q=p+np.array([math.cos(aa)*l2,R.uniform(.05,.5)*l2+.3,math.sin(aa)*l2]);T.tube([p,(p+q)/2+[0,.15,0],q],[tr*.15,tr*.09,tr*.04],4,.4);ends.append(q)
        ends+= [e,(mid+e)/2]
    n=cards if lod==0 else int(cards*.30);cs2=cs if lod==0 else cs*1.75
    for i in range(n):
        # coquille de couronne irreguliere (paquets de feuillage)
        a=R.uniform(0,2*math.pi);u=R.random()**.55;v=R.uniform(-.25,1);lob=1+.22*math.sin(a*3+seed)+.14*math.sin(a*5+v*4+seed*2);r=crown*lob*u if v<.2 else crown*lob*math.sqrt(max(1-((v-.2)/.85)**2,0))*R.uniform(.72,1.02);p=np.array([math.cos(a)*r,H*(1-.40*flat)+(H*.36*flat)*(v+.12*math.sin(a*4+seed)),math.sin(a)*r])
        o=(p-cen)*np.array([1,1.6,1]);o/=np.linalg.norm(o)+1e-9;d=o*.6+R.normal(0,.55,3);d[1]=d[1]*.6+.1;no=o+R.normal(0,.35,3);T.card(cell,p-d/np.linalg.norm(d)*cs2*.45,d,no,cs2*R.uniform(.8,1.2),cs2*R.uniform(.8,1.15),.7,cen=cen-[0,H*.18,0])
    for i in range(lian if lod==0 else 0):
        a=R.uniform(0,6.28);r=crown*R.uniform(.3,.8);y=H*(1-.55*flat);l=y*R.uniform(.35,.8);T.card('liane',(math.cos(a)*r,y,math.sin(a)*r),(0.02,-1,0),(math.cos(a),0,math.sin(a)),l,.55,.9)
    if lod==0 and phi:
        ry=lambda y:tr*(1-.55*y/(H*.75))*(1+butt*max(0,1-y/(H*.16))**2.2*1.3)
        for i in range(phi): # plantes grimpantes
            a=R.uniform(0,6.28);y=H*fork*R.uniform(.02,.80);k=np.array([math.cos(a),0,math.sin(a)]);q=ry(y)*1.02;g=R.uniform(1.7,2.7);T.card('philo',k*(q+.10)+[lean[0]*y+.25*math.sin(y*.3),y,lean[1]*y],(0,1,0),k,g,g*R.uniform(.50,.72),.05,1,0,cen=np.array([0,y-.4,0]))
        for i in range(5): # fougeres epiphytes sur les fourches
            e=ends[R.integers(len(ends))]*np.array([.42,1,.42]);e[1]=top[1]+(e[1]-top[1])*.45+.2
            for j in range(6): a=j*1.05+i;dd=np.array([math.cos(a),.35,math.sin(a)]);T.card('fougere',e,dd,(-dd[0]*.35,1,-dd[2]*.35),1.05,.5,.5,2,.55)
        for i in range(max(lian//2,2)): # lianes ligneuses, du feuillage au sol
            a=R.uniform(0,6.28);r0=crown*R.uniform(.35,.85);r1=r0*R.uniform(.35,1.);a1=a+R.normal(0,.35);y=H*R.uniform(.45,.62);P=[(math.cos(a+(a1-a)*t)*(r0+(r1-r0)*t)+.35*math.sin(t*9+i),y*(1-t)-.1*t,math.sin(a+(a1-a)*t)*(r0+(r1-r0)*t)+.35*math.cos(t*7+i)) for t in np.linspace(0,1,8)];T.tube(P,[.035+.02*R.random()]*8,3,.12,2.)
    for i in range(rac if lod==0 else rac//3): # racines aeriennes
        a=R.uniform(0,6.28);r0=crown*R.uniform(.10,.46);y=H*(fork+.06);P=[(math.cos(a)*r0*(1+.10*(1-t)),y*(1-t)-.15*t,math.sin(a)*r0*(1+.10*(1-t))) for t in np.linspace(0,1,5 if lod==0 else 3)];w=R.uniform(.05,.16);T.tube(P,[w*.7,w*.8,w,w*1.25,w*2.1] if lod==0 else [w*.8,w,w*1.6],5 if lod==0 else 3,.05,2.)
    return T
def bamboo(n,H,lod=0,seed=1):
    global R;R=np.random.default_rng(seed);T=Tree();n=n if lod==0 else n//2+1
    for i in range(n):
        a=i*2.39996+R.normal(0,.25);b=np.array([math.cos(a),0,math.sin(a)]);p=b*R.uniform(.12,.85);h=H*R.uniform(.62,1.05);inc=R.uniform(.10,.34);d=b*inc+np.array([0,1,0]);d/=np.linalg.norm(d);dr=R.uniform(.16,.34)
        for k in range(2 if lod==0 else 1): no=np.cross(d,[math.cos(a+k*1.57),0,math.sin(a+k*1.57)]);T.card('canne',p-[0,.1,0],d,no,h,.13 if lod==0 else .19,.55,7 if lod==0 else 3,dr,ph=(i*.37)%1)
        m=11 if lod==0 else 4
        for j in range(m):
            t=.24+.76*(j+R.random())/m;c=p+d*h*t-np.array([0,dr*h*t*t,0]);q=a+R.normal(0,1.5);dd=np.array([math.cos(q)*.9,R.uniform(-.15,.55),math.sin(q)*.9]);L=(1.75 if lod==0 else 2.9)*(1.15-.35*t);T.card('bambou',c,dd,(-dd[0]*.3+R.normal(0,.4),1,-dd[2]*.3+R.normal(0,.4)),L,L*.62,.9,2 if lod==0 else 1,.35,cen=np.array([0,h*.35,0]),ph=(i*.37)%1)
    return T
def palm(H,lean,n,lod=0,seed=1,fr=4.6):
    global R;R=np.random.default_rng(seed);T=Tree();ys=np.linspace(0,1,9 if lod==0 else 4);P=[(lean*H*(t**1.8),H*t,lean*.3*H*math.sin(t*2)) for t in ys];T.tube(P,[.24*(1-.42*t)+.16*math.exp(-t*22) for t in ys],9 if lod==0 else 5,.55,2.2);top=np.array(P[-1])
    m=n+4 if lod==0 else n*3//4
    for i in range(m):
        u=i/m;a=i*2.39996+R.normal(0,.10);e=1.28-1.95*u**1.15+R.normal(0,.07);d=np.array([math.cos(a)*math.cos(e),math.sin(e),math.sin(a)*math.cos(e)]);no=np.array([-math.cos(a)*math.sin(e),math.cos(e),-math.sin(a)*math.sin(e)]);l=fr*R.uniform(.88,1.08)*(1-.12*(u>.85));dr=.42+.42*u+R.uniform(-.06,.10);b=top+d*.10+np.array([0,.12-.22*u,0])
        if lod==0: T.palme(b,d,no,l,40,.62,dr,.95,(i*.37)%1,.34+.25*u)
        else: T.feuille('palme',b,d,no,l,l*.42,1.,5,dr*1.0,.62,ph=(i*.37)%1)
    if lod==0: # noix et gaines
        for i in range(7): a=i*2.4;c=top+np.array([math.cos(a)*.26,-.22-.10*(i%3),math.sin(a)*.26]);T.tube([c+[0,.13,0],c+[0,.09,0],c,c-[0,.10,0],c-[0,.13,0]],[.01,.085,.12,.08,.01],7,.55,3.)
    return T
def treefern(H,n,lod=0,seed=1):
    global R;R=np.random.default_rng(seed);T=Tree();P=[(.12*math.sin(t*3),H*t,.1*math.sin(t*2)) for t in np.linspace(0,1,6 if lod==0 else 3)];T.tube(P,[.20,.15,.13,.13,.15,.17] if lod==0 else [.18,.13,.16],8 if lod==0 else 4,.3,2.5);top=np.array(P[-1])
    for i in range(n):
        a=i*2.39996;e=.75-1.05*(i/n);d=np.array([math.cos(a)*math.cos(e),math.sin(e),math.sin(a)*math.cos(e)]);no=np.array([-math.cos(a)*math.sin(e),math.cos(e),-math.sin(a)*math.sin(e)]);L=2.7*R.uniform(.85,1.08);T.feuille('fougarb',top,d,no,L,L*.60,.9,7 if lod==0 else 3,.62+.25*R.random(),.40,ph=(i*.37)%1,torsion=R.normal(0,.22))
    return T
def arauc(H,lod=0,seed=1):
    global R;R=np.random.default_rng(seed);T=Tree();T.tube([(0,H*t,0) for t in np.linspace(0,1,8 if lod==0 else 4)],[.55*(1-.93*t)+.03 for t in np.linspace(0,1,8 if lod==0 else 4)],10 if lod==0 else 5,.25);nw=17 if lod==0 else 10
    for w in range(nw):
        t=.30+.69*w/(nw-1);y=H*t;l=H*.23*((1-t)/.7)**.85+.5;k=7 if lod==0 else 5
        for i in range(k):
            a=2*math.pi*(i+.5*(w%2)+R.uniform(-.12,.12))/k;d=np.array([math.cos(a),.16,math.sin(a)]);b=np.array([0,y,0]);
            if lod==0: T.tube([b,b+d*l*.5+[0,-.04*l,0],b+d*l*.9+[0,.06*l,0]],[.09,.06,.03],4,.3)
            m=4 if lod==0 else 1
            for j in range(m):
                q=(j+1)/m;s=(-1)**j;dd=d*(1 if j==m-1 else .7)+np.array([-d[2],.25,d[0]])*(0 if j==m-1 else .75*s);L=l*(.42 if lod==0 else .95);T.card('araucaria',b+d*l*(q*.62 if lod==0 else .1),dd,(0,1,0),L,L*(.30 if lod==0 else .22),.5,2 if lod==0 else 1,-.12,cen=np.array([0,y-l*.7,0]));
                if lod==0: T.card('araucaria',b+d*l*q*.62,dd,np.cross(dd,[0,1,0]),L,L*.26,.5,1,0,cen=np.array([0,y-l*.7,0]))
    return T
def rosette(cell,n,L,W,e0,e1,droop,seg=3,h=0.,seed=1,stem=None,jit=.12):
    global R;R=np.random.default_rng(seed);T=Tree()
    if stem: T.tube([(0,0,0),(0,h*.5,0),(0,h,0)],[stem*1.15,stem,stem*.95],7,.1,2.)
    for i in range(n):
        a=i*2.39996+R.normal(0,.1);e=e0+(e1-e0)*(i/max(n-1,1))+R.normal(0,jit);d=np.array([math.cos(a)*math.cos(e),math.sin(e),math.sin(a)*math.cos(e)]);no=np.array([-math.cos(a)*math.sin(e),math.cos(e),-math.sin(a)*math.sin(e)]);l=L*R.uniform(.75,1.1);T.feuille(cell,(R.normal(0,.05),h,R.normal(0,.05)),d,no,l,l*W,.8,seg+2,droop*R.uniform(.9,1.7),{'fougere':.38,'bananier':.42,'cycas':.55}.get(cell,.22),ph=(i*.37)%1,torsion=R.normal(0,.30))
    return T
def bush(cell,n,r,h,cs,seed=1):
    global R;R=np.random.default_rng(seed);T=Tree()
    for i in range(n): a=R.uniform(0,6.28);u=R.random()**.5;p=np.array([math.cos(a)*r*u,h*R.uniform(.0,.75)*(1-.5*u*u),math.sin(a)*r*u]);d=np.array([math.cos(a)*u,.9,math.sin(a)*u])+R.normal(0,.3,3);T.card(cell,p-[0,cs*.25,0],d,np.array([math.cos(a),.5,math.sin(a)])+R.normal(0,.3,3),cs*R.uniform(.8,1.2),cs*R.uniform(.8,1.1),.6,cen=np.array([0,-h*.5,0]))
    return T
def touffe(cell,tiges,L,W,h,e0,e1,droop,larg,seed=1,seg=2):
    """grandes feuilles portees par de longs petioles"""
    global R;R=np.random.default_rng(seed);T=Tree()
    for i in range(tiges):
        a=i*2.39996+R.normal(0,.2);b=np.array([math.cos(a),0,math.sin(a)]);p=b*R.uniform(.02,.16);u=(i+.5)/tiges;hh=h*R.uniform(.75,1.15)*(1.12-.55*u);v=b*(.30+.75*u)+np.array([0,1.,0]);v/=np.linalg.norm(v);q=p+v*hh
        T.card('canne',p-[0,.05,0],v,np.cross(v,[-b[2],0,b[0]]),hh*1.04,.055,.5,2,.0,ph=(i*.37)%1);e=e0+(e1-e0)*u+R.normal(0,.12);d=b*math.cos(e)+np.array([0,math.sin(e),0]);no=np.array([0,math.cos(e),0])-b*math.sin(e)+R.normal(0,.12,3);l=L*R.uniform(.78,1.12);T.feuille(cell,q-d*l*larg,d,no,l,l*W,.8,seg+2,droop*R.uniform(.8,1.6),.20,ph=(i*.37)%1,torsion=R.normal(0,.2))
    return T
def heliconia(seed=1):
    global R;R=np.random.default_rng(seed);T=Tree()
    for k in range(7):
        a=k*2.39996;o=np.array([math.cos(a),0,math.sin(a)])*.16*k**.6
        for i in range(3): q=a+i*2.1+R.normal(0,.3);e=1.42-.26*i+R.normal(0,.07);d=np.array([math.cos(q)*math.cos(e),math.sin(e),math.sin(q)*math.cos(e)]);no=np.array([-math.cos(q)*math.sin(e),math.cos(e),-math.sin(q)*math.sin(e)]);l=2.35*R.uniform(.72,1.1);T.feuille('bananier',o,d,no,l,l*.26,.7,6,.42*R.uniform(.6,1.5),.40,ph=(k*.31)%1,torsion=R.normal(0,.4))
    return T
def tapis(seed=1):
    global R;R=np.random.default_rng(seed);T=Tree()
    for i in range(6): a=math.pi*i/3+R.normal(0,.2);b=np.array([math.cos(a),0,math.sin(a)]);T.card('tapis',b*R.uniform(.05,.45)-[0,.04,0],b*.55*(1 if i%2 else -1)+np.array([0,1.,0]),np.cross(b,[0,1,0])*0+b,.52*R.uniform(.8,1.25),1.45,.45,1,0,cen=np.array([0,-.8,0]))
    return T
def gaulis(H,seed=1):
    global R;R=np.random.default_rng(seed);T=Tree();P=[(.22*math.sin(t*4),H*t,.18*math.cos(t*3)-.18) for t in np.linspace(0,1,5)];T.tube(P,[.045,.038,.03,.02,.008],5,.35,2.)
    for i in range(22): t=.22+.78*(i+R.random())/22;a=i*2.39996;d=np.array([math.cos(a),R.uniform(.0,.55),math.sin(a)]);g=(1.55-.75*t)*R.uniform(.85,1.15);T.card('kapok' if i%4 else 'ficus',(.22*math.sin(t*4),H*t,.18*math.cos(t*3)-.18),d,(-d[0]*.4+R.normal(0,.3),1,-d[2]*.4+R.normal(0,.3)),g,g*.9,.6,1,0,cen=np.array([0,H*.25,0]))
    return T
def grass(seed=1):
    global R;R=np.random.default_rng(seed);T=Tree()
    for i in range(3): a=math.pi*i/3+.3;T.card('herbes',(0,-.03,0),(0,1,0),(math.sin(a),0,math.cos(a)),1.,1.9,1.,1,0,cen=np.array([0,-3.,0]))
    return T
def brins(seed=1):
    """touffe d'herbe : brins veritables, effiles et courbes"""
    global R;R=np.random.default_rng(seed);T=Tree();x0,y0,x1,y1=UV['bananier']
    for i in range(15):
        a=R.uniform(0,6.283);p=np.array([math.cos(a),0,math.sin(a)])*R.uniform(.02,.46);b=R.uniform(0,6.283);o=np.array([math.cos(b),0,math.sin(b)]);h=R.uniform(.5,1.05);cb=R.uniform(.15,.75);w=R.uniform(.0045,.0085);sd=np.array([-o[2],0,o[0]]);j=len(T.v);vv=R.uniform(.2,.5);uu=R.uniform(.2,.4)
        for z,(t,ww) in enumerate(((0,.8),(.5,1.),(1.,0.))):
            c=p+o*cb*h*t*t+np.array([0,h*(t-.18*cb*t*t),0])-[0,.03*(z==0),0]
            for e in ((-1,1) if ww else (0,)): T.v.append(c+sd*w*ww*e);T.n.append(np.array([0,1.,0]));T.uv.append((x0+(x1-x0)*(uu+.06*e),y1-(y1-y0)*(vv+.3*t)));T.w.append((t,(i*.37)%1))
        T.f+=[(j,j+1,j+2),(j+1,j+3,j+2),(j+2,j+3,j+4)]
    return T
DEF=[ # nom, constructeur(lod), rayon imposteur
 ('kapok1',lambda l:big_tree(27,9.5,'kapok',7,.62,1.0,330,3.3,.72,l,8,.55,1)),('kapok2',lambda l:big_tree(22,8,'ficus',6,.75,.8,320,2.9,.62,l,7,.42,2)),('ficus',lambda l:big_tree(15,7,'ficus',7,.95,.6,280,2.6,.55,l,9,.30,3)),('albizia',lambda l:big_tree(15,10.5,'albizia',7,.34,.35,260,3.4,.46,l,0,.45,4)),
 ('sousbois',lambda l:big_tree(8.5,3.6,'kapok',5,.95,.0,110,1.9,.17,l,0,.32,5)),('coco1',lambda l:palm(12.5,.22,22,l,6)),('coco2',lambda l:palm(9.5,.34,20,l,7,4.3)),('fougarb',lambda l:treefern(4.8,19 if l==0 else 12,l,8)),('araucaria',lambda l:arauc(26,l,9)),('bambou',lambda l:bamboo(17,11.5,l,10)),('etrangleur',lambda l:big_tree(33,12.5,'ficus',8,.60,1.5,400,3.7,1.02,l,12,.46,11,26,12))]
SHR=[('fougere',lambda:rosette('fougere',13,1.35,.50,1.15,.30,.45,3,0,1)),('monstera',lambda:rosette('monstera',15,1.25,.76,1.2,.35,.30,2,0,2)),('bananier',lambda:rosette('bananier',11,2.7,.33,1.35,.45,.42,4,1.3,3,.13)),('cycas',lambda:rosette('cycas',22,1.5,.30,1.2,.05,.28,3,.7,4,.20)),('buisson',lambda:bush('ficus',26,1.25,1.5,1.15,5)),('fleurs',lambda:bush('fleurs',24,1.0,1.4,1.05,6)),('herbe',lambda:grass(7)),('heliconia',lambda:heliconia(8)),('alocasia',lambda:touffe('alocasia',11,1.05,.80,1.05,-.15,-.55,.22,.25,9)),('eventail',lambda:touffe('eventail',13,1.15,1.05,1.25,.95,-.25,.16,.0,10)),('tapis',lambda:tapis(11)),('gaulis',lambda:gaulis(4.4,12)),('brins',lambda:brins(13))]
@njit(fastmath=True)
def rtex(V,F,N,UV,tex,W,H,buf,zb,cut,bark):
    S=tex.shape[0]
    for t in range(F.shape[0]):
        a=V[F[t,0]];b=V[F[t,1]];c=V[F[t,2]];ar=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        if abs(ar)<1e-9: continue
        for y in range(max(int(min(a[1],b[1],c[1])),0),min(int(max(a[1],b[1],c[1]))+1,H-1)+1):
            for x in range(max(int(min(a[0],b[0],c[0])),0),min(int(max(a[0],b[0],c[0]))+1,W-1)+1):
                w0=((b[0]-x)*(c[1]-y)-(b[1]-y)*(c[0]-x))/ar;w1=((c[0]-x)*(a[1]-y)-(c[1]-y)*(a[0]-x))/ar;w2=1-w0-w1
                if w0<0 or w1<0 or w2<0: continue
                z=w0*a[2]+w1*b[2]+w2*c[2]
                if z<=zb[y,x]: continue
                u=(w0*UV[F[t,0],0]+w1*UV[F[t,1],0]+w2*UV[F[t,2],0])%1.;v=(w0*UV[F[t,0],1]+w1*UV[F[t,1],1]+w2*UV[F[t,2],1])%1.;q=tex[min(int(v*S),S-1),min(int(u*S),S-1)]
                if cut and q[3]<.4: continue
                zb[y,x]=z
                for k in range(3): buf[y,x,k]=q[k];buf[y,x,3+k]=w0*N[F[t,0],k]+w1*N[F[t,1],k]+w2*N[F[t,2],k]
def impost(trees,size=256):
    bark=np.dstack([(np.asarray(Image.open(OUT+'tex/ecorce_c.jpg').resize((512,512)))/255.)**2.1*[.75,.75,.7],np.ones((512,512))]);K=8;A=np.zeros((size*len(trees),size*K,4));Nn=np.zeros((size*len(trees),size*K,3));info=[]
    for ti,(n,T) in enumerate(trees):
        V=np.array(T.v);B=np.array(T.bv,float).reshape(-1,3);al=np.vstack([V,B]);r=np.hypot(al[:,0],al[:,2]).max()*1.02;h=al[:,1].max()*1.02;ss=2;S_=size*ss;info.append((n,float(r),float(h)))
        for k in range(K):
            a=2*math.pi*k/K;c,s=math.cos(a),math.sin(a);M=np.array([[c,0,-s],[0,1,0],[s,0,c]]);buf=np.zeros((S_,S_,6));z=np.full((S_,S_),-1e9)
            for vv,ff,nn,uv,tx,cu in ((B,T.bf,T.bn,T.buv,bark,False),(V,T.f,T.n,T.uv,at,True)):
                if not len(ff): continue
                q=vv@M.T;p=np.stack([(q[:,0]/r*.5+.5)*S_,(1-q[:,1]/h)*S_,q[:,2]],1);rtex(p,np.array(ff,np.int64),np.array(nn)@M.T,np.array(uv),tx,S_,S_,buf,z,cu,0)
            m=(z>-1e8).astype(float);dz=np.where(m>0,z,-r);sh=np.clip((r*.55-dz)/(r*1.5),0,1)*.45;D=lambda q:q.reshape(size,ss,size,ss,-1).mean((1,3));al_=D(m[...,None]);c_=D(buf[...,:3]*(m*(1-sh))[...,None])/np.maximum(al_,1e-3);n_=buf[...,3:]*np.where(buf[...,5:6]<0,1,1);n_=D(n_*m[...,None])/np.maximum(al_,1e-3);i=ni.distance_transform_edt(al_[...,0]<.05,return_distances=False,return_indices=True);c_=c_[i[0],i[1]];n_=n_[i[0],i[1]];n_/=np.linalg.norm(n_,axis=-1,keepdims=True)+1e-6
            A[ti*size:(ti+1)*size,k*size:(k+1)*size]=np.dstack([c_,np.clip(al_*1.3,0,1)]);Nn[ti*size:(ti+1)*size,k*size:(k+1)*size]=n_*.5+.5
    A=np.clip(A,0,1);A[...,:3]**=1/2.1;Image.fromarray((A*255).astype(np.uint8),'RGBA').save(OUT+'tex/imposteurs.png');Image.fromarray((np.clip(Nn,0,1)*255).astype(np.uint8)).save(OUT+'tex/imposteurs_n.jpg',quality=85,subsampling=0);return info
def pack(T,o,blob):
    d={}
    for k,(v,n,uv,w,f) in dict(f=(T.v,T.n,T.uv,T.w,T.f),b=(T.bv,T.bn,T.buv,T.bw,T.bf)).items():
        if not len(f): continue
        v=np.array(v,np.float32);a=[v,np.round(np.array(n)*127).astype(np.int8),np.array(uv,np.float32),np.round(np.clip(np.array(w),0,1)*255).astype(np.uint8),np.array(f,np.uint32).astype(np.uint16).ravel()];off=[]
        for q in a: blob.extend(b'\0'*(-len(blob)%4));off.append(len(blob));blob.extend(q.tobytes())
        d[k]=dict(n=len(v),i=int(a[-1].size),o=off)
    return d
if __name__=='__main__':
    import time,sys,os;t0=time.time();CA=os.environ.get('MB_CACHE','')
    # « geo » : ne refait que la géométrie, avec l'atlas gardé dans MB_CACHE
    if 'geo' in sys.argv and os.path.exists(CA): z=np.load(CA,allow_pickle=True);at[:]=z['at'];UV.update(json.loads(str(z['uv'])))
    else:
        atlas()
        if CA: np.savez(CA,at=at.astype(np.float32),uv=json.dumps(UV))
    print('atlas',cur,round(time.time()-t0,1))
    blob=bytearray();J=dict(arbres=[],plantes=[]);tr=[]
    for n,f in DEF:
        T=[f(0),f(1)];tr.append((n,T[0]));J['arbres'].append(dict(n=n,lod=[pack(t,0,blob) for t in T],r=float(max(T[0].bv[k][0]**2+T[0].bv[k][2]**2 for k in range(9))**.5) if T[0].bv else .9));print(n,[(len(t.f),len(t.bf)) for t in T])
    for n,f in SHR: T=f();J['plantes'].append(dict(n=n,lod=[pack(T,0,blob)]));print(n,len(T.f))
    for a,(n,r,h) in zip(J['arbres'],impost(tr)): a['ir']=r;a['ih']=h
    J['uv']=UV;hj=json.dumps(J,separators=(',',':')).encode();hj+=b' '*(-len(hj)%4);open(OUT+'data/plantes.bin','wb').write(np.uint32(len(hj)).tobytes()+hj+bytes(blob));print(len(blob),round(time.time()-t0,1),'s')
