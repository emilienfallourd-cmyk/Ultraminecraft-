"""Matieres photorealistes entierement fabriquees par calcul : aucune image en entree.
Chaque matiere est construite en relief (brins, feuilles, galets, strates, fibres...) a 2048 px puis reduite a 1024."""
import numpy as np,sys,time
from PIL import Image
from scipy import ndimage as ni, fft as sf
from scipy.special import erf
from multiprocessing import Pool
N=2048;F=np.float32
Y,X=np.mgrid[0:N,0:N].astype(F)
def bruit(s,b=2.,lo=1,hi=N,ay=1.,ax=1.):
    """bruit raccordable, spectre 1/k^b, etirable"""
    f=sf.rfft2(np.random.default_rng(s).standard_normal((N,N)).astype(F));k=np.hypot((sf.fftfreq(N)*N*ay)[:,None],(sf.rfftfreq(N)*N*ax)[None]).astype(F);a=np.where((k>=lo)&(k<=hi),np.maximum(k,.5)**(-b/2-.5),0).astype(F);a[0,0]=0;x=sf.irfft2(f*a,(N,N));return (x/x.std()).astype(F)
u=lambda x:(.5+.5*erf(x*.7071)).astype(F)
def pas(a,b,x): t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def pal(t,S): t=np.clip(t,0,1)*(len(S)-1);S=np.array(S,F);i=np.minimum(t.astype(int),len(S)-2);f=(t-i)[...,None];return S[i]*(1-f)+S[i+1]*f
mix=lambda a,b,t:a*(1-t[...,None])+b*t[...,None]
warp=lambda a,dx,dy:ni.map_coordinates(a,[Y+dy,X+dx],order=1,mode='grid-wrap')
flou=lambda a,s:ni.gaussian_filter(a,s,mode='wrap')
def pose(H,C,x,y,h,c):
    """depose des points : le plus haut l'emporte"""
    i=(np.floor(y).astype(np.int64)%N)*N+np.floor(x).astype(np.int64)%N;o=np.argsort(h,kind='stable');i=i[o];h=h[o];k=h>H.ravel()[i];i=i[k];H.ravel()[i]=h[k];C.reshape(-1,3)[i]=c[o][k]
def brins(H,C,r,n,L,W,S,h0,h1,couche=1):
    """herbe : lames courbes effilees, nervure et pointe seche"""
    nt=int(L[1]*1.25);ns=max(3,int(W[1]*2.4));t=np.linspace(0,1,nt,dtype=F)[None,:,None];s=np.linspace(-1,1,ns,dtype=F)[None,None,:]
    for k in range(0,n,2500):
        m=min(2500,n-k);R=lambda a,b:r.uniform(a,b,(m,1,1)).astype(F);x0,y0=R(0,N),R(0,N);a=R(0,6.283);l=R(*L);w=R(*W);cu=R(-1.5,1.5);an=a+cu*t;dx=np.cos(an);dy=np.sin(an);px=x0+np.cumsum(np.broadcast_to(dx,(m,nt,1)),1)*l/nt;py=y0+np.cumsum(np.broadcast_to(dy,(m,nt,1)),1)*l/nt;e=w*(1-t**2.2)*(.55+.45*np.minimum(t*5,1));x=px-dy*s*e;y=py+dx*s*e;z=R(h0,h1)+l*.13*np.sin(np.minimum(t*1.15,1)*2.3)*couche-np.abs(s)*w*.5
        g=np.clip(r.beta(2,2.4,(m,1,1)).astype(F)+.10*(1-np.abs(s))-.05+.18*np.maximum(t-.72,0)*3,0,1);c=pal(np.broadcast_to(g,x.shape),S)*(.52+.48*np.minimum(t*2.2,1))[...,None]*(1-.16*(np.abs(s)<.18))[...,None];pose(H,C,x.ravel(),y.ravel(),np.broadcast_to(z,x.shape).ravel(),c.reshape(-1,3).astype(F))
def tampon(H,C,x,y,d,f):
    """tampon carre de demi-cote d : f(u,v)->(hauteur, couleur, masque) en pixels locaux"""
    d=int(d)+2;xi,yi=int(x),int(y);ix=np.arange(xi-d,xi+d+1);iy=np.arange(yi-d,yi+d+1);v,w=np.meshgrid(ix-x,iy-y);h,c,m=f(v,w);J=np.ix_(iy%N,ix%N);m=m&(h>H[J]);A=H[J];A[m]=h[m];H[J]=A;B=C[J];B[m]=c[m];C[J]=B
def galets(H,C,r,n,r0,r1,S,p=2.4,enf=.35):
    for _ in range(n):
        q=r0*(r1/r0)**(r.random()**p);a=r.uniform(0,6.28);e=r.uniform(.62,1.);ph=r.uniform(0,6.28,4);x,y=r.uniform(0,N,2);co=np.array(S[r.integers(len(S))],F)*r.uniform(.72,1.2);fa=r.uniform(-.5,.5,2);base=H[int(y),int(x)]
        def f(v,w):
            c,s=np.cos(a),np.sin(a);U=(v*c+w*s)/q;V=(-v*s+w*c)/(q*e);t=np.arctan2(V,U);R=np.hypot(U,V)/(1+.10*np.sin(2*t+ph[0])+.07*np.sin(3*t+ph[1])+.04*np.sin(7*t+ph[2]));h=base+q*(np.sqrt(np.clip(1-R**2.6,0,1))*.95-enf)+q*.22*(U*fa[0]+V*fa[1]);g=.86+.22*np.sin(v*.9+ph[3])*np.sin(w*1.1+ph[1])*.5+.12*(1-R);return h.astype(F),(co*g[...,None]).astype(F),R<1
        tampon(H,C,x,y,q*1.25,f)
def feuilles(H,C,r,n,l0,l1,S,z):
    for _ in range(n):
        l=r.uniform(l0,l1);a=r.uniform(0,6.28);w=l*r.uniform(.17,.30);x,y=r.uniform(0,N,2);g=r.random();co=pal(np.array(g),S).astype(F)*r.uniform(.62,1.15);cr=r.uniform(-1,1);cl=r.uniform(-.5,.9);b=H[int(y),int(x)]*.55+r.uniform(*z);pq=r.uniform(0,6.28,3);nv=r.integers(7,12)
        def f(v,q):
            c,s=np.cos(a),np.sin(a);U=(v*c+q*s)/l;V=-v*s+q*c;V=V-cr*l*.18*(U*U-.3);t=(U+1)/2;W=w*np.sin(np.pi*np.clip(t,0,1)**.8)*(1+.05*np.sin(t*40+pq[0]));m=(np.abs(V)<W)&(t>0)&(t<1);k=np.clip(np.abs(V)/np.maximum(W,1),0,1);ve=np.abs(((t*nv-k*1.1)%1)-.5);h=b+l*.10*cl*k*k+l*.05*np.sin(t*5+pq[1])-(k<.05)*1.2+(ve<.09)*.9;d=1-.26*(ve<.08)+.22*(k<.05);ta=.80+.24*np.sin(V*.21+pq[2])*np.sin(U*l*.13+pq[1])+.10*np.sin(V*.9)*np.sin(U*l*.7);d=d*ta*(1-.34*(k>.88));return h.astype(F),(co*d[...,None]).astype(F),m
        tampon(H,C,x,y,l*1.05,f)
def brindilles(H,C,r,n,L,W,S):
    for _ in range(n):
        l=r.uniform(*L);w=r.uniform(*W);k=int(l*1.4);t=np.linspace(0,1,k);a=r.uniform(0,6.28)+np.cumsum(r.normal(0,.035,k));px=r.uniform(0,N)+np.cumsum(np.cos(a))*l/k;py=r.uniform(0,N)+np.cumsum(np.sin(a))*l/k;s=np.linspace(-1,1,int(w*3)+3);x=px[:,None]-np.sin(a)[:,None]*s*w;y=py[:,None]+np.cos(a)[:,None]*s*w;z=H[int(py[k//2])%N,int(px[k//2])%N]+w*1.6*np.sqrt(np.clip(1-s*s,0,1))+3+0*t[:,None];co=np.array(S[r.integers(len(S))],F)*r.uniform(.7,1.1);c=co*(.75+.35*np.sqrt(np.clip(1-s*s,0,1))+.12*np.sin(t[:,None]*l*.5))[...,None];pose(H,C,x.ravel(),y.ravel(),z.ravel().astype(F),c.reshape(-1,3).astype(F))
def creux(H,E=((3,.10),(10,.055),(34,.022))):
    """occlusion : ce qui est sous ses voisins s'assombrit"""
    o=np.zeros_like(H)
    for s,k in E: o+=np.maximum(flou(H,s)-H,0)*k
    return np.exp(-o)
def sort(nom,H,C,cible,k=1.,sol=True,ao=1.,q=88):
    C=C*(1-ao+ao*creux(H))[...,None];C=C*(1+.045*bruit(991,.2,300,N)[...,None]);m=C.reshape(-1,3).mean(0);c=np.array(cible,F);C=C*(c/m)**.85;C=np.where(C>.75,.75+(C-.75)*.55,C);C=np.clip(C,0,1);R=lambda a:a.reshape(1024,2,1024,2,*a.shape[2:]).mean((1,3))
    C=(R(np.maximum(C,0)**2.2))**(1/2.2);h=R(H)/2;C=np.clip(C+.55*(C-ni.gaussian_filter(C,(.9,.9,0),mode='wrap')),0,1)
    dx=(np.roll(h,-1,1)-np.roll(h,1,1))/2*k;dy=(np.roll(h,-1,0)-np.roll(h,1,0))/2*k;l=np.sqrt(1+dx*dx+dy*dy);a,b=np.percentile(h,(1,99));z=np.clip((h-a)/(b-a+1e-6),0,1) if sol else .5+.5/l
    Image.fromarray((C*255+.5).astype(np.uint8)).save(f'../tex/{nom}_c.jpg',quality=q);Image.fromarray((np.stack([-dx/l*.5+.5,dy/l*.5+.5,z],-1)*255+.5).astype(np.uint8)).save(f'../tex/{nom}_n.jpg',quality=q,subsampling=0)
TERRE=[(.13,.095,.065),(.25,.185,.125),(.38,.29,.20),(.50,.41,.30)]
def terre(s,S=TERRE,g=1.): a=bruit(s,1.5,3);b=bruit(s+1,.7,60);return (a*5+b*2.6)*g,pal(u(a*.5+b*.75),S)
# ---- sols
def herbe():
    r=np.random.default_rng(1);H,C=terre(10);H-=26;V=[(.13,.17,.05),(.22,.29,.09),(.31,.38,.13),(.42,.47,.20),(.60,.58,.33)];feuilles(H,C,r,1500,14,30,[(.20,.29,.10),(.30,.40,.15)],(-14,0));brins(H,C,r,15000,(70,150),(2.2,4.6),[(.36,.31,.18),(.55,.49,.30),(.68,.62,.42)],-24,-8,.7);brins(H,C,r,46000,(60,170),(2.0,4.8),V,-20,10);sort('sol0',H,C,(.265,.315,.125),.55)
def prairie():
    r=np.random.default_rng(2);H,C=terre(20);H-=18;P=[(.30,.26,.13),(.46,.40,.21),(.61,.54,.31),(.76,.70,.47)];galets(H,C,r,500,3,12,[(.42,.36,.29),(.30,.26,.22)]);brins(H,C,r,20000,(80,190),(1.8,3.8),P,-18,4,.8);brins(H,C,r,17000,(60,150),(2.,4.4),[(.20,.23,.08),(.32,.35,.13),(.46,.46,.20)],-16,8);sort('sol1',H,C,(.40,.375,.195),.5)
def sousbois():
    r=np.random.default_rng(3);H,C=terre(30,[(.07,.05,.035),(.15,.105,.07),(.24,.17,.115),(.33,.24,.16)]);A=[(.17,.11,.07),(.30,.19,.11),(.43,.29,.16),(.54,.41,.24),(.36,.36,.17)];feuilles(H,C,r,5200,26,62,A[:3],(-6,4));brindilles(H,C,r,420,(60,320),(1.5,5),[(.30,.23,.16),(.42,.35,.27),(.20,.15,.11)]);feuilles(H,C,r,3000,30,84,A,(2,14));brindilles(H,C,r,130,(100,420),(2,7),[(.36,.29,.21),(.24,.18,.13)]);sort('sol2',H,C,(.225,.165,.11),.6)
def strates(s,ay=5.,amp=46.):
    wx,wy=bruit(s,2.4,1,12)*34,bruit(s+1,2.4,1,12)*30;b=warp(bruit(s+2,1.9,2,N,1.,ay),wx,wy);c=warp(bruit(s+3,1.8,2),wx,wy);e=np.floor(b*2.6+c*.5);d=(b*2.6+c*.5)-e;return e/2.6*amp*.55+pas(.0,.26,d)*amp*.22+c*amp*.12,e,c
def facettes(s,n,ax=1.):
    """eclats de roche : plans inclines par cellule, aretes vives"""
    from scipy.spatial import cKDTree
    m=N//2;r=np.random.default_rng(s);P=r.uniform(0,m,(n,2));wx,wy=bruit(s+1,1.7,3,60)[::2,::2]*9,bruit(s+2,1.7,3,60)[::2,::2]*9;q=np.stack([(Y[::2,::2]/2+wy)%m,(X[::2,::2]/2+wx)%m],-1).reshape(-1,2);P[:,0]*=1;d,i=cKDTree(P,boxsize=m).query(np.minimum(q,m-1e-3),k=2);v=(q-P[i[:,0]]+m/2)%m-m/2;t=r.normal(0,.55,(n,2))[i[:,0]];h=(v*t).sum(1)/np.sqrt(m*m/n)+r.uniform(-.6,.6,n)[i[:,0]];e=(d[:,1]-d[:,0]);z=lambda a:ni.zoom(a.reshape(m,m).astype(F),2,order=1,mode='grid-wrap',grid_mode=True);return z(h),z(e),z(r.uniform(-1,1,n)[i[:,0]])
def fissures(s,lo=2,hi=40,l=.035): a=np.abs(warp(bruit(s,1.7,lo,hi),bruit(s+1,1.6,6)*7,bruit(s+2,1.6,6)*7));return pas(l,0,a)
def falaise():
    H,e,c=strates(40,3.2,40);a,ea,ia=facettes(300,70);b,eb,ib=facettes(310,620);g=bruit(44,1.5,20);h2=bruit(45,2.,3);f=np.maximum(fissures(46,2,14,.020),fissures(49,3,30,.014)*.7);H=H*.55+flou(a,2)*30+flou(b,1.5)*9+g*2.2+h2*6-f*30-pas(5,0,ea)*9-pas(3,0,eb)*4;t=np.clip(.50+.11*h2+.08*g+.13*ia+.07*ib+.05*np.sin(e*2.1),0,1);C=pal(t,[(.20,.185,.165),(.30,.28,.25),(.40,.37,.33),(.52,.485,.435)]);ro=pas(.5,1.9,bruit(52,1.9,2)+.25*g);C=mix(C,np.array((.42,.285,.19),F)*(.7+.5*t[...,None]),ro*.6);co=pas(.5,1.9,bruit(53,1.6,4,N,6.,1.));C=C*(1-.42*co)[...,None];li=pas(1.15,1.4,bruit(55,1.4,14)+.5*bruit(56,2,2));C=mix(C,np.array((.50,.505,.43),F)*(.9+.08*g[...,None]),li*.6);C*=(1-.6*f)[...,None];sort('sol3',H,C,(.335,.30,.262),.62)
def piste():
    r=np.random.default_rng(5);H,C=terre(60,[(.29,.185,.12),(.41,.275,.185),(.51,.36,.25),(.61,.46,.33)],.8);H+=bruit(63,2.4,2,14)*9;S=[(.52,.42,.34),(.40,.31,.25),(.60,.52,.44),(.34,.28,.25),(.50,.34,.24)];galets(H,C,r,9000,2.2,8,S,1.5,.5);galets(H,C,r,1300,7,34,S,2.6,.62);p=pas(-.4,1.3,bruit(64,2,3))*.75;H=H*(1-.3*p);C=mix(C,pal(u(bruit(65,.8,30)),[(.42,.285,.19),(.54,.385,.27)]),p*.8);sort('sol4',H,C,(.44,.325,.235),.75)
def sable():
    r=np.random.default_rng(6);ph=(Y/N*22+bruit(70,2.6,1,7)*.75)*6.2832;H=np.sin(ph+.55*np.sin(ph))*5*pas(-1.2,.9,bruit(71,2.4,1,6))+bruit(72,2.2,2,40)*4;g=bruit(73,-.2,350);g2=bruit(74,.4,120);H+=g*.8+g2*.7;C=pal(u(g*.8+g2*.4),[(.50,.43,.33),(.66,.58,.45),(.77,.70,.57),(.88,.83,.72)])*(1+.02*H[...,None]/3);n=bruit(75,.0,420);C=np.where((n>2.5)[...,None],np.array((.24,.21,.19),F),C);galets(H,C,r,380,3,13,[(.86,.80,.70),(.70,.55,.44),(.48,.42,.36),(.90,.86,.80)],2.4,.55);sort('sol5',H,C,(.70,.635,.525),.95,ao=.8)
def roche():
    a_,ea,ia=facettes(400,46);b_,eb,ib=facettes(410,420);g=bruit(84,1.5,26);gg=bruit(88,.6,150);H=flou(a_,3)*34+flou(b_,2)*8+g*2.2+gg*.7+bruit(85,2.1,3)*7;v=pas(1.7,2.3,bruit(86,.7,45,170));f=fissures(87,2,12,.016);H-=v*8+f*26;t=np.clip(.48+.09*g+.05*gg+.12*ia+.07*ib+.09*bruit(89,2.,2),0,1);C=pal(t,[(.15,.152,.15),(.235,.236,.228),(.32,.318,.302),(.42,.41,.385)]);a=bruit(90,1.6,9)+.6*bruit(91,2.2,2);l1=pas(.95,1.15,a);l2=pas(1.35,1.5,bruit(92,1.5,16)+.5*bruit(93,2.2,2));C=mix(C,pal(np.clip(.5+.12*bruit(94,1.1,40),0,1),[(.40,.42,.35),(.56,.58,.50)]),l1*.8);C=mix(C,pal(np.clip(.5+.14*bruit(95,1.,50),0,1),[(.40,.35,.14),(.56,.48,.21)]),l2*.8);mo=pas(.4,1.5,bruit(96,2.,3)-H/34);C=mix(C,pal(u(bruit(97,.4,160)*.7),[(.11,.135,.045),(.215,.255,.08),(.32,.355,.14)]),mo*.85);H+=l1*1.4+l2*1.6+mo*(5+2*bruit(98,.2,220));C*=(1-.6*np.maximum(v*.7,f))[...,None];sort('sol6',H,C,(.275,.275,.235),.7)
def boue():
    r=np.random.default_rng(8);H,C=terre(100,[(.15,.105,.07),(.235,.165,.115),(.31,.225,.155),(.40,.30,.21)],1.1);H+=bruit(103,2.4,2,18)*12;galets(H,C,r,5200,4,20,[(.25,.18,.125),(.31,.23,.16),(.20,.145,.10)],2.,.45);galets(H,C,r,220,14,38,[(.27,.20,.14),(.33,.25,.18)],1.5,.5);w=pas(.1,-1.1,H/14+.4*bruit(104,2,2));C=mix(C,C*np.array((.56,.55,.56),F),w);H=np.where(w>.7,H*.6,H);feuilles(H,C,r,120,18,40,[(.24,.15,.09),(.38,.27,.15)],(0,6));sort('sol7',H,C,(.255,.185,.13),.7)
# ---- materiaux de construction
def bois(s,nb,S,vertical=False,noeuds=5,joint=5.,use=0.):
    """planches : cernes, fibres, noeuds, gerces"""
    r=np.random.default_rng(s);a,b=(X,Y) if vertical else (Y,X);L=N/nb;i=np.floor(a/L).astype(int);l=a-i*L;off=r.uniform(0,N,nb)[i];of2=r.uniform(-1,1,nb)[i];sy,sx=(16,1) if not vertical else (1,16)
    W=lambda q,be,lo,ay,ax:ni.map_coordinates(bruit(q,be,lo,N,*((ax,ay) if vertical else (ay,ax))),[(Y+(off if vertical else i*331))%N,(X+(i*331 if vertical else off))%N],order=1,mode='grid-wrap')
    gr=W(s+1,2.2,1,1,14);fi=W(s+2,.55,30,1,26);f2=W(s+3,.9,14,1,12);ch=l/L*(2.6+1.6*of2)+gr*.55;kn=np.zeros_like(H0:=np.zeros((N,N),F))
    for _ in range(noeuds):
        j=r.integers(nb);y0=r.uniform(.25,.75)*L;x0=r.uniform(0,N);R=r.uniform(7,17);d=(b-x0+N/2)%N-N/2;m=i==j;e=np.where(m,np.sqrt((d/2.0)**2+(l-y0)**2),1e4);ch=ch+np.sign(l-y0)*np.exp(-(e/(R*2.6))**2)*1.3*m;kn=np.maximum(kn,pas(R*1.05,R*.72,e));ch=np.where(e<R,e/R*3.2,ch)
    c=(ch*3.1)%1;ce=np.where(c<.82,c/.82,(1-c)/.18)**2.1;t=np.clip(.30+.36*ce+.13*fi+.10*f2+.15*of2,0,1);C=pal(1-t,S)*(1+.13*r.uniform(-1,1,nb)[i])[...,None];ge=pas(1.75,2.5,W(s+7,1.1,8,1,34));C=C*(1-.62*ge)[...,None];C=mix(C,C*np.array((.42,.34,.28),F),kn*.85);jo=pas(joint,0,np.minimum(l,L-l));H=-ce*1.7+fi*.55-ge*5-jo*13-kn*1.5+of2*2.4;C=C*(1-.80*jo)[...,None]
    if use: gz=pas(-.3,1.4,bruit(s+9,1.8,2)+.5*fi);G=C.mean(-1,keepdims=True)*np.array((1.06,1.05,1.02),F);C=mix(C,G,gz*use)
    return H,C,i,l,L
def planches():
    H,C,i,l,L=bois(110,6,[(.23,.165,.12),(.40,.31,.235),(.55,.45,.36),(.67,.58,.48)],use=.75,noeuds=6,joint=3);H+=(l/L)*15;co=pas(-10,40,l)*pas(60,0,l);C*=(1-.45*pas(26,0,l))[...,None];r=np.random.default_rng(3)
    for j in range(6):
        for x in (N*.25,N*.75):
            y=(j+.80)*N/6;d=np.hypot((X-x-j*7+N/2)%N-N/2,Y-y);H=np.where(d<6,H-2.5,H);C=np.where((d<6)[...,None],np.array((.20,.17,.15),F),C);C=C*(1-.35*pas(9,0,np.abs(X-x-j*7))*pas(0,8,Y-y)*pas(110,10,Y-y))[...,None]
    sort('planches',H,C,(.53,.465,.395),.7,False,.7)
def parquet():
    H,C,i,l,L=bois(130,9,[(.20,.12,.07),(.36,.23,.135),(.50,.34,.205),(.62,.45,.29)],True,7,2.6);r=np.random.default_rng(4);jy=r.uniform(0,N,9)[i];d=np.abs((Y-jy+N/2)%N-N/2);j=pas(2.6,0,d);H-=j*8;C*=(1-.7*j)[...,None];C*=(1+.05*bruit(140,1.2,6)[...,None]);sort('parquet',H,C,(.42,.30,.20),.5,False,.5)
def ecorce():
    wx=bruit(150,2.2,2,24)*22;Z=0*wx;a=warp(bruit(151,1.8,3,N,5.,1.),wx,Z);b=warp(bruit(152,1.6,10,N,4.,1.),wx*.6,Z);r=1-np.abs(a)*1.2;f=pas(.50,.98,r);f2=pas(.72,1.,1-np.abs(b)*1.3)*.6;fi=np.maximum(f,f2);tr=pas(.84,1.,1-np.abs(warp(bruit(153,1.6,9,N,1.,2.4),wx,wx*.4))*2.)*.42*(1-f);g=bruit(154,1.2,40,N,3.,1.);H=-flou(fi,1)*34-tr*13+g*2.6+bruit(155,1.9,4)*4;t=np.clip((.55+.11*g+.12*bruit(156,1.9,3))*(1-.66*fi)*(1-.35*tr),0,1);C=pal(t,[(.09,.07,.052),(.225,.182,.142),(.36,.305,.25),(.50,.45,.385)]);m=pas(.7,1.9,bruit(157,2.,2,N,2.,1.)+.25*g)*(1-.5*fi);C=mix(C,pal(np.clip(.5+.16*bruit(158,.6,120),0,1),[(.17,.20,.085),(.30,.35,.155)]),m*.55);l=pas(1.45,1.62,bruit(159,1.5,12)+.4*bruit(160,2,2));C=mix(C,np.array((.53,.55,.47),F),l*.5);sort('ecorce',H,C,(.315,.272,.222),.62,False)
def basalte():
    """appareil de moellons de basalte tailles, joints au mortier"""
    r=np.random.default_rng(17);wx,wy=bruit(170,1.6,5,90)*4.2,bruit(171,1.6,5,90)*4.2;x,y=(X+wx)%N,(Y+wy)%N;nr=5;hs=np.array([.21,.17,.23,.18,.21])*N;yo=np.r_[0,np.cumsum(hs)];j=np.clip(np.searchsorted(yo,y.ravel(),'right').reshape(N,N)-1,0,nr-1);D=np.zeros((N,N),F);I=np.zeros((N,N),int);k=0
    for a in range(nr):
        n=r.integers(3,5);w=r.uniform(.7,1.35,n);xo=np.r_[0,np.cumsum(w/w.sum()*N)]+r.uniform(0,N);m=j==a;q=(x-xo[0])%N;b=np.clip(np.searchsorted(xo-xo[0],q.ravel(),'right').reshape(N,N)-1,0,n-1);l=q-(xo-xo[0])[b];e=(xo-xo[0])[b+1]-(xo-xo[0])[b];v=y-yo[a];dx=np.minimum(l,e-l);dy=np.minimum(v,hs[a]-v);d=np.where(np.minimum(dx,dy)<34,34-np.hypot(np.maximum(34-dx,0),np.maximum(34-dy,0)),np.minimum(dx,dy));D=np.where(m,d,D);I=np.where(m,b+k,I);k+=n
    to=r.uniform(-1,1,k)[I];px=r.uniform(-1,1,(k,2))[I];P=pas(9,30,D);g=bruit(172,1.0,24);c=bruit(173,1.8,4);v=pas(1.7,2.3,bruit(174,.6,60,220));H=P*(26+to*6+g*2.6+c*5-v*7)+(1-P)*(bruit(175,.6,60)*1.8);C=pal(np.clip(.5+.09*g+.10*c+.16*to,0,1),[(.15,.148,.145),(.24,.236,.23),(.325,.318,.305),(.42,.405,.385)])*(1+np.stack([to*.05,0*to,-to*.05],-1));C=mix(C,pal(u(bruit(176,.5,80)),[(.42,.40,.36),(.57,.55,.50)]),1-P);l=pas(1.1,1.5,bruit(177,1.3,12)+.5*bruit(178,2,2));C=mix(C,np.array((.47,.485,.41),F),l*.55);C*=(1-.5*v*P)[...,None];sort('basalte',H,C,(.29,.285,.27),.62,False)
def toile():
    k=2*np.pi*150/N;j=bruit(180,1.4,8)*.35;a=np.sin(X*k+j);b=np.sin(Y*k+bruit(181,1.4,8)*.35);d=np.sign(np.sin(X*k/2+.785)*np.sin(Y*k/2+.785));H=np.where(d>0,1.6*np.abs(a)+.5,1.6*np.abs(b)+.5)*2.2;g=bruit(182,.2,200)*.5+bruit(183,1.,6,N,30,1)*.5+bruit(184,1.,6,N,1,30)*.5;C=pal(np.clip(.5+.10*g+H*.06,0,1),[(.26,.255,.245),(.40,.395,.38),(.52,.515,.50)])*(1+.05*bruit(185,2,2)[...,None]);H+=bruit(186,2.4,2,9)*5;sort('toile',H,C,(.385,.38,.37),.55,False,.6)
def beton():
    """beton brut coffre a la planche : empreinte des fibres, levres de joint, bulles, coulures, trous de banche"""
    r=np.random.default_rng(19);nb=16;L=N/nb;i=np.floor(Y/L).astype(int);l=Y-i*L;dv=r.uniform(-1,1,nb)[i];of=r.uniform(0,N,nb)[i];W=lambda s,b,lo,ax:ni.map_coordinates(bruit(s,b,lo,N,1,ax),[(Y+i*331)%N,(X+of)%N],order=1,mode='grid-wrap');fi=W(195,1.1,18,22);gr=W(196,1.9,3,12);n1,n2=bruit(200,2.1,2),bruit(201,1.1,30);lv=pas(4.5,0,np.minimum(l,L-l))*pas(-.8,.9,bruit(202,1.6,6,N,1,8));bt=pas(3,0,np.abs((X-of+N/2)%N-N/2));H=dv*5.5+fi*1.0+gr*1.1+n2*.6+lv*6-bt*4;t=np.clip(.52+.10*n1+.045*n2+.13*dv+.055*fi+.05*gr,0,1);C=pal(t,[(.38,.365,.338),(.50,.485,.455),(.60,.585,.55),(.70,.69,.655)]);C*=(1-.20*pas(6,0,np.minimum(l,L-l))-.0*lv)[...,None]*(1-.25*bt)[...,None];co=pas(.5,2.2,bruit(203,1.7,3,N,9.,1.)+.3*n1);C=C*(1-.36*co)[...,None]*(1+np.stack([.02*co,0*co,-.035*co],-1));ef=pas(1.4,2.4,bruit(204,1.7,4,N,4.,1.));C=mix(C,np.array((.74,.73,.71),F),ef*.45)
    for _ in range(1500):
        q=1.4*(8/1.4)**(r.random()**3.4);x,y=r.uniform(0,N,2);d=int(q)+2;ix=np.arange(int(x)-d,int(x)+d+1);iy=np.arange(int(y)-d,int(y)+d+1);v,w=np.meshgrid(ix-x,iy-y);m=pas(q,q*.5,np.hypot(v,w*1.25));J=np.ix_(iy%N,ix%N);H[J]-=m*q*1.5;C[J]*=(1-.45*m)[...,None]
    for x in (N*.25,N*.75):
        for y in (N*.25,N*.75): d=np.hypot(X-x,Y-y);m=pas(17,14,d);H-=m*22;C*=(1-.55*m)[...,None];C*=(1-.20*pas(20,0,np.abs(X-x+n1*4))*pas(0,20,Y-y)*pas(300,30,Y-y))[...,None]
    sort('beton',H,C,(.555,.54,.505),.55,False,.5)
T=[herbe,prairie,sousbois,falaise,piste,sable,roche,boue,planches,parquet,ecorce,basalte,toile,beton]
def un(i):
    t=time.time()
    try: T[i]();return f'{T[i].__name__} {time.time()-t:.0f}s'
    except Exception as e:
        import traceback;return T[i].__name__+' ECHEC '+traceback.format_exc()[-600:]
if __name__=='__main__':
    Q=[i for i,f in enumerate(T) if len(sys.argv)<2 or f.__name__ in sys.argv[1:]]
    with Pool(3) as p:
        for s in p.imap_unordered(un,Q): print(s,flush=True)
