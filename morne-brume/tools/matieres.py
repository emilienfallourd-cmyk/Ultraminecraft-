"""Matieres calculees du parc de visiteurs. Chaque matiere : _c (couleur, claire quand elle se teinte) et _n (normale x,y ; canal bleu : usure ou brillance)
python matieres.py [noms...]"""
import numpy as np,sys,time
from scipy import ndimage as ni
from PIL import Image,ImageFile
ImageFile.MAXBLOCK=1<<24 # le compresseur optimise a besoin de place pour les matieres tres fines
N=1024;OUT='../tex/';yy,xx=np.mgrid[0:N,0:N]/N
def bruit(f,o=4,s=0,g=.5,ax=1.,ay=1.):
    """bruit periodique ; ax, ay : etirement"""
    r=np.random.default_rng(s);z=np.zeros((N,N));a=1;t=0
    for k in range(o):
        n=max(int(round(f*2**k*ay)),1);m=max(int(round(f*2**k*ax)),1)
        if n>N//2 or m>N//2: break
        p=np.pad(r.standard_normal((n,m)),3,mode='wrap');y=np.arange(N)/N*n+3;x=np.arange(N)/N*m+3;c=ni.spline_filter(p,3);z+=a*ni.map_coordinates(c,np.meshgrid(y,x,indexing='ij'),order=3,prefilter=False);t+=a*a;a*=g
    return z/z.std()
sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def flou(a,s): return ni.gaussian_filter(a,s,mode='wrap')
def cavite(h,s): return np.clip((flou(h,s)-h),-9,9)
def sauve(n,c,h,k,b,q=90):
    """c couleur 0..1 (deja en sRGB), h relief en pixels, k force, b canal bleu"""
    gx=(np.roll(h,-1,1)-np.roll(h,1,1))*.5*k;gy=(np.roll(h,-1,0)-np.roll(h,1,0))*.5*k;l=np.sqrt(1+gx*gx+gy*gy);nm=np.stack([-gx/l*.5+.5,gy/l*.5+.5,np.clip(b,0,1)],-1)
    r=np.random.default_rng(5).random((N,N,1))-.5;Image.fromarray(np.uint8(np.clip(c*255+r,0,255))).save(OUT+n+'_c.jpg',quality=q,subsampling=0,optimize=True);Image.fromarray(np.uint8(np.clip(nm*255+.5,0,255))).save(OUT+n+'_n.jpg',quality=82,subsampling=0,optimize=True)
C=lambda *v:np.array(v,float)[None,None]
def mix(a,b,t): return a*(1-t[...,None])+b*t[...,None]
def veine(s,n=6,nx=1.3): # fibres horizontales (axe x)
    a=bruit(3,5,s,.6,ax=.7,ay=9);w=bruit(2,3,s+1,.5,ax=1,ay=2);return np.sin((yy*n*6.283*3+w*1.7*nx)+a*.6)*.5+a*.5
def bardage():
    """bardage a clins peint, 12 lames sur 2 m"""
    L=12;v=(yy*L)%1;i=np.floor(yy*L).astype(int);R=np.random.default_rng(3);jo=R.random(L);jl=R.random(L)*.0;d=np.abs(((xx-jo[i]+.5)%1)-.5)*N;joint=sm(2.2,.8,d)
    fib=bruit(4,5,7,.62,ax=.8,ay=26);gros=bruit(3,4,8);h=(1-v)*0+v*7.0;h=np.where(v>.955,-9*(v-.955)/.045+7,h);h+=fib*.55+bruit(24,3,9)*.18;h-=joint*5
    ec=bruit(9,5,11,.62,ax=1,ay=3.2)+.55*bruit(3,3,12)+sm(.80,.95,v)*1.1+sm(6,1,d)*.9;m=sm(1.75,1.95,ec);cr=sm(1.52,1.75,ec)*(1-m);clou=np.zeros((N,N));
    for k in range(L):
        for u in (.0,.25,.5,.75):
            x=(jo[k]+u+.012)%1;y=(k+.80)/L;q=np.hypot(((xx-x+.5)%1-.5),yy-y)*N;clou=np.maximum(clou,sm(4.2,2.6,q))
    h-=m*1.5+clou*1.2;peint=C(.93,.925,.90)*(1+.018*gros[...,None]+.012*fib[...,None]);sale=sm(.6,2.2,bruit(3,5,13,.6,ax=3,ay=.8)+(1-v)*.6-.2);peint=mix(peint,C(.80,.77,.69),sale*.42);peint=mix(peint,C(.70,.66,.58),cr*.35)
    bois=C(.60,.52,.42)*(1+.10*fib[...,None]);bois=mix(bois,C(.42,.36,.30),sm(-.3,1.6,bruit(14,3,14,ax=.5,ay=6)));c=mix(peint,bois,m);ao=np.exp(-((v-.985)/.022)**2)*.62+np.exp(-v/.05)*.22+joint*.6;c*=(1-np.clip(ao,0,.8))[...,None];c=mix(c,C(.42,.27,.17),clou*sm(.2,1,bruit(30,2,15))*.55)
    sauve('bardage',c,h,.55,m)
def enduit():
    """enduit a la chaux lisse a la taloche, 2,5 m"""
    g=bruit(4,5,21,.55);t=bruit(7,5,22,.62,ax=1.4,ay=.8);f=bruit(60,3,23);h=t*2.2+np.abs(bruit(11,4,24,.6))*1.8+f*.35;w=bruit(3,4,25,.55);fi=np.abs(bruit(3,6,26,.55));fi=sm(.030,.006,fi)*sm(.3,1.3,bruit(2,3,27));h-=fi*6
    c=C(.93,.915,.875)*(1+.022*g+.014*t+.008*f)[...,None];c=mix(c,C(.80,.75,.66),sm(.3,2.3,w)*.40);cou=bruit(3,5,28,.6,ax=5,ay=.55);c=mix(c,C(.66,.63,.55),sm(1.0,2.6,cou)*.38);c=mix(c,C(.36,.31,.26),fi*.75);c*=(1-.07*np.clip(cavite(h,3),0,3))[...,None];sauve('enduit',c,h,.42,.5+.12*g)
def bardeaux():
    """bardeaux de cedre, 11 rangs sur 2 m"""
    L=11;R=np.random.default_rng(31);h=np.zeros((N,N));c=np.ones((N,N,1))*C(.27,.225,.185)[0]
    fib=bruit(5,5,32,.62,ax=22,ay=.9);tone=bruit(3,3,33);
    for k in range(L):
        y0=k/L;w=[];s=0
        while s<1: q=R.uniform(.045,.105);w.append(q);s+=q
        w=np.array(w)/s;e=np.r_[0,np.cumsum(w)];o=R.random();x=(xx-o)%1;j=np.clip(np.searchsorted(e,x,side='right')-1,0,len(w)-1);u=(x-e[j])/w[j];d=np.minimum(u,1-u)*w[j]*N;ra=R.random(len(w)+1);bas=R.normal(0,.055,len(w)+1);v=((yy-y0)*L);v=v+bas[j]*.6;m=(v>=-.0)&(v<1.12)
        jo=sm(2.6,.9,d);hh=v*13+(ra[j]-.5)*3+fib*1.1-jo*11+(u-.5)*(ra[j]-.5)*7;col=C(.56,.48,.40)*(.72+.52*ra[j])[...,None];gris=np.clip(.55+.4*tone+(ra[(j+3)%len(w)]-.5),0,1);col=mix(col,C(.60,.585,.56)*(.75+.4*ra[j])[...,None],gris*.75);col*=(1+.10*fib)[...,None];col*=(1-.72*jo)[...,None];col*=(1-.38*np.exp(-np.clip(v,0,1)/.10))[...,None];col*=(1-.35*sm(.93,1.0,v))[...,None]
        ok=m&(hh>h) if k else m;h=np.where(ok,hh,h);c=np.where(ok[...,None],col,c)
        if k==0: h=np.where((yy>1-.0),h,h)
    mo=sm(.9,2.1,bruit(6,5,34,.6)+.35*cavite(h,5)*.4);c=mix(c,C(.33,.37,.17)*(1+.15*bruit(50,2,35))[...,None],mo*.62);h+=mo*2;sauve('bardeaux',c,h,.40,.15+.2*mo)
def cellules(k,s,jit=.86,ax=1.):
    R=np.random.default_rng(s);kx=int(k*ax);P=np.stack(np.meshgrid(np.arange(kx),np.arange(k)),-1).astype(float)+.5+(R.random((k,kx,2))-.5)*jit;P[...,0]/=kx;P[...,1]/=k;P=P.reshape(-1,2);Q=np.vstack([P+[a,b] for a in(-1,0,1) for b in(-1,0,1)]);from scipy.spatial import cKDTree
    t=cKDTree(Q*[ax,1]);d,i=t.query(np.stack([xx*ax,yy],-1).reshape(-1,2),k=2);return d[:,0].reshape(N,N)*k,d[:,1].reshape(N,N)*k,(i[:,0]%len(P)).reshape(N,N),P
def pave():
    """opus de gres et de lave, 3 m, joints moussus"""
    w1=bruit(5,3,41)*.006;w2=bruit(5,3,42)*.006;global xx,yy;X,Y=xx,yy;xx,yy=(X+w1)%1,(Y+w2)%1;a,b,i,P=cellules(6,43,.72);xx,yy=X,Y;e=b-a;R=np.random.default_rng(44);r=R.random((len(P),4));jo=sm(.10,.045,e);bo=sm(.055,.22,e)
    f=bruit(26,5,45,.6);g=bruit(5,4,46);h=bo*9+f*1.0+g*1.2+(r[i,0]-.5)*3;teint=np.stack([C(.62,.55,.46)[0,0],C(.70,.62,.50)[0,0],C(.50,.47,.44)[0,0],C(.66,.52,.41)[0,0],C(.56,.54,.50)[0,0]]);c=teint[(r[i,1]*5).astype(int)]*(.86+.26*r[i,2])[...,None]*(1+.055*f+.05*g)[...,None];strie=bruit(3,4,47,.6,ax=2,ay=16);c*=(1+.035*strie*(r[i,3]>.5))[...,None]
    jc=mix(C(.36,.31,.25)*np.ones((N,N,1)),C(.30,.34,.16)*np.ones((N,N,1)),sm(-.4,.9,bruit(9,4,48)));c=mix(c,jc*(1+.12*bruit(70,2,49))[...,None],jo);c*=(1-.20*sm(.22,.05,e)*(1-jo))[...,None];sale=sm(.4,2.2,bruit(4,5,50,.6));c=mix(c,c*C(.70,.68,.62),sale*.6);h-=jo*3;sauve('pave',c,h,.50,jo)
def granito():
    """granito poli, 1,2 m : eclats de marbre, laiton entre les dalles"""
    c=C(.80,.765,.69)*np.ones((N,N,1));R=np.random.default_rng(61);h=np.zeros((N,N));cols=[(.93,.90,.84),(.55,.42,.32),(.32,.36,.31),(.70,.60,.46),(.22,.21,.20),(.62,.33,.23)]
    for k,s in ((22,62),(40,63),(74,64)):
        a,b,i,P=cellules(k,s,.95);q=R.random((len(P),3));t=(b-a);m=sm(.10+.22*q[i,0],.16+.22*q[i,0],t)*(q[i,1]>(.35 if k<30 else .55));col=np.array(cols)[(q[i,2]*6).astype(int)]*(1+.05*bruit(60,2,s+9))[...,None];c=mix(c,col,m)
    d=np.minimum(np.minimum(xx,1-xx),np.minimum(yy,1-yy))*N;l=sm(3.4,2.4,d);c=mix(c,C(.62,.47,.24),l);c*=(1+.02*bruit(3,4,65))[...,None];sauve('granito',c,bruit(5,3,66)*.25-l*.6,.35,.5+.18*bruit(4,5,67)-l*.3,92)
def tissu():
    """toile tissee, 25 cm"""
    n=64;u=xx*n;v=yy*n;p=((np.floor(u)+np.floor(v))%2);fu=np.sin(np.pi*(u%1));fv=np.sin(np.pi*(v%1));h=np.where(p>0,fv**.6*(.55+.45*fu),fu**.6*(.55+.45*fv))*4;h+=bruit(90,2,71)*.35;ti=bruit(2,3,72,.6,ax=1,ay=50)*.5+bruit(2,3,73,.6,ax=50,ay=1)*.5;c=C(.90,.89,.87)*(.62+.095*h+.035*ti+.02*bruit(3,3,74))[...,None];sauve('tissu',c,h,.55,.5+0*h)
def rotin():
    """cannage de rotin, 32 cm"""
    n=16;u=xx*n;v=yy*n;p=((np.floor(u)+np.floor(v))%2);a=np.abs((u%1)-.5)*2;b=np.abs((v%1)-.5)*2;br=lambda w:np.sqrt(np.clip(1-((w*3)%1*2-1)**2,0,1));hu=br(v%1)*(1-.55*(1-np.cos(np.pi*a))*.5)+(1-a*a)*.9;hv=br(u%1)*(1-.55*(1-np.cos(np.pi*b))*.5)+(1-b*b)*.9;h=np.where(p>0,hu,hv)*9;f=bruit(30,3,81);k=np.random.default_rng(82).random((n*3,n*3));t=np.where(p>0,k[np.floor(yy*n*3).astype(int),np.floor(u).astype(int)],k[np.floor(v).astype(int),np.floor(xx*n*3).astype(int)]);c=C(.80,.64,.43)*(.45+.034*h+.22*t+.03*f)[...,None];ex=sm(.90,1.,np.maximum(a,b));c*=(1-.55*ex)[...,None];sauve('rotin',c,h,.55,.5+0*h)
def cuir():
    """cuir grene, 40 cm"""
    a,b,i,P=cellules(58,91,.95);e=b-a;pl=np.abs(bruit(4,5,92,.6));h=sm(.02,.34,e)*4+sm(.0,.09,pl)*2.4+bruit(6,3,93)*.8;us=sm(.5,2.,bruit(4,4,94));c=C(.90,.88,.86)*(.70+.05*h+.03*bruit(5,4,95))[...,None];c=mix(c,C(1.,.97,.92),us*.22);sauve('cuir',c,h,.45,.45+.3*us)
def moquette():
    """moquette de l'hotel : crosses et frondes de fougere, dessin du jeu, 1,6 m"""
    from PIL import ImageDraw
    q=2;I=Image.new('RGB',(N*q,N*q),(46,70,58));d=ImageDraw.Draw(I)
    def spir(cx,cy,r,s,col,w,t0=0):
        P=[]
        for k in range(140): t=k/139;a=t0+s*t*11.;p=r*(1-t)**1.25;P.append((cx+np.cos(a)*p,cy+np.sin(a)*p))
        for ox in(-1,0,1):
            for oy in(-1,0,1):
                for k in range(139): l=max(1,int(w*(1-.6*k/139)));x,y=P[k][0]+ox*N*q,P[k][1]+oy*N*q;d.ellipse((x-l,y-l,x+l,y+l),fill=col);d.line((x,y,P[k+1][0]+ox*N*q,P[k+1][1]+oy*N*q),fill=col,width=2*l)
    def fronde(cx,cy,L,a,col):
        for ox in(-1,0,1):
            for oy in(-1,0,1):
                for k in range(26):
                    t=k/25;x=cx+np.cos(a+.5*t)*L*t+ox*N*q;y=cy+np.sin(a+.5*t)*L*t+oy*N*q;l=L*.34*np.sin(np.pi*(t*.86+.12))
                    for sg in(-1,1):
                        b=a+.5*t+sg*1.05;e=(x+np.cos(b)*l,y+np.sin(b)*l);m=(x+np.cos(b+sg*.35)*l*.5,y+np.sin(b+sg*.35)*l*.5);n_=(x+np.cos(b-sg*.35)*l*.5,y+np.sin(b-sg*.35)*l*.5);d.polygon([(x,y),m,e,n_],fill=col)
                    if k: d.line((px,py,x,y),fill=col,width=9)
                    px,py=x,y
    U=N*q
    for (x,y) in((.25,.25),(.75,.75)): fronde(U*x,U*y+U*.12,U*.36,-1.85,(150,132,84));fronde(U*x,U*y+U*.12,U*.30,-.75,(98,118,84));spir(U*(x-.10),U*(y-.10),U*.095,1,(190,110,62),17)
    for (x,y) in((.75,.25),(.25,.75)): fronde(U*x,U*y+U*.12,U*.36,-1.75,(98,118,84));fronde(U*x,U*y+U*.12,U*.30,-2.75,(150,132,84));spir(U*(x+.11),U*(y-.10),U*.085,-1,(190,110,62),15,3.14)
    c=np.asarray(I.resize((N,N),Image.LANCZOS))/255.;f=bruit(200,2,101,.7);f=np.random.default_rng(102).standard_normal((N,N));f=flou(f,.8);f/=f.std();us=sm(.2,2.2,bruit(2,4,103));c=c*(1+.13*f)[...,None];c=mix(c,C(.42,.39,.33),us*.20);sauve('moquette',c,f*1.4+bruit(8,3,104)*.6,.5,.5+0*f)
def metalpeint():
    """metal peint ecaille, 1,5 m : bleu = rouille"""
    e=bruit(7,6,111,.62)+.5*bruit(2,3,112);m=sm(1.78,1.92,e);ha=sm(1.35,1.80,e)*(1-m);ra=np.zeros((N,N));R=np.random.default_rng(113)
    f=bruit(80,2,114);g=bruit(4,4,115);coul=bruit(6,5,116,.6,ax=4,ay=.5);c=C(.90,.90,.89)*(1+.012*f+.02*g)[...,None];c=mix(c,C(.62,.45,.32),np.clip(ha*.55+sm(1.4,2.6,coul)*.30,0,1));ro=mix(C(.34,.18,.10)*np.ones((N,N,1)),C(.55,.31,.16)*np.ones((N,N,1)),sm(-1,1.2,bruit(18,4,117)))*(1+.10*f)[...,None];c=mix(c,ro,m);h=-m*2.4+f*.25+m*bruit(40,3,118)*.9;sauve('metalpeint',c,h,.6,m)
def fil():
    """bois massif sans joint, fil selon x, 1 m : cernes en flammes, pores, noeuds rares ; clair, se teinte"""
    w=bruit(1,3,121,.5,ax=1,ay=2)*.10+bruit(2,3,122,.5,ax=1,ay=3)*.030;kn=np.zeros((N,N))
    for x,y,r in ((.23,.31,.020),(.71,.78,.014)):
        dx=(xx-x+.5)%1-.5;dy=(yy-y+.5)%1-.5;q=np.exp(-((dx/3.2)**2+dy**2)/(2*(r*1.9)**2));w+=q*.05*np.sign(dy)*(1-np.exp(-(dy/r)**2));kn=np.maximum(kn,sm(1.35,.35,np.hypot(dx/2.2,dy)/(r*.55)))
    ph=(yy*19+w*7.5+.35*bruit(1,4,126,.6,ax=1,ay=11));t=ph%1;ce=np.where(t<.82,t/.82,(1-t)/.18)**1.7;fib=bruit(3,6,123,.70,ax=.8,ay=42);po=sm(1.15,1.9,bruit(6,5,124,.70,ax=1.2,ay=44))*(.35+.65*ce);g=bruit(2,3,125)
    l=1-.115*ce+.032*fib-.15*po+.035*g;c=C(.86,.835,.80)*l[...,None];c=mix(c,c*C(.80,.70,.60),ce*.45);c=mix(c,C(.34,.25,.18)*(1+.1*fib)[...,None],kn*.82);h=-ce*.9+fib*.35-po*2.0-kn*.8;sauve('fil',c,h,.42,np.clip(.5+.16*g-.3*po,0,1))
TOUT=dict(bardage=bardage,fil=fil,enduit=enduit,bardeaux=bardeaux,pave=pave,granito=granito,tissu=tissu,rotin=rotin,cuir=cuir,moquette=moquette,metalpeint=metalpeint)
for n in sys.argv[1:] or TOUT: t=time.time();TOUT[n]();print(n,round(time.time()-t,1),flush=True)
