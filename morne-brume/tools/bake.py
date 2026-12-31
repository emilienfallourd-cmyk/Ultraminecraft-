"""Peau, textures, squelette et niveaux de detail -> data/dino_*.bin + tex/dino_*.jpg"""
import sys,time,json,numpy as np,math,warnings; warnings.filterwarnings('ignore')
from numba import njit,prange
from PIL import Image
import sculpt as S, species as sp
from sculpt import fbm,worley
from species import *
from preview import teeth as teeth_mesh, sphere
import fast_simplification, xatlas, meshoptimizer as mo, scipy.sparse as ss
ss_=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
mix=lambda a,b,t:a*(1-t[:,None])+b*t[:,None]
C=lambda *v:np.array(v,float)
# taille (echelle), ecailles corps/fines, grandes ecailles, plis, couleurs dos/flanc/ventre, triangles
CFG=dict(
 trex=dict(sc=1.0,s1=.030,s2=.013,big=.0,wr=1.0,tri=26000,dors=C(.17,.145,.105),flank=C(.345,.285,.195),belly=C(.56,.49,.37),mark=C(.085,.07,.055),accent=C(.34,.17,.105)),
 tricera=dict(sc=.72,s1=.040,s2=.014,big=.11,wr=1.1,tri=24000,dors=C(.235,.215,.17),flank=C(.40,.35,.27),belly=C(.58,.51,.41),mark=C(.13,.11,.09),accent=C(.42,.21,.12)),
 brachio=dict(sc=1.7,s1=.055,s2=.022,big=.0,wr=1.15,tri=22000,dors=C(.235,.24,.225),flank=C(.40,.385,.335),belly=C(.60,.55,.46),mark=C(.15,.15,.14),accent=C(.46,.32,.21)),
 para=dict(sc=.72,s1=.022,s2=.010,big=.05,wr=.9,tri=22000,dors=C(.22,.205,.115),flank=C(.47,.39,.225),belly=C(.70,.61,.44),mark=C(.12,.095,.06),accent=C(.46,.20,.10)),
 stego=dict(sc=.62,s1=.024,s2=.010,big=.06,wr=1.0,tri=23000,dors=C(.20,.185,.115),flank=C(.385,.32,.20),belly=C(.56,.46,.32),mark=C(.12,.10,.065),accent=C(.44,.225,.12)),
 ankylo=dict(sc=.55,s1=.026,s2=.012,big=.0,wr=.9,tri=25000,dors=C(.245,.19,.135),flank=C(.37,.285,.20),belly=C(.55,.44,.32),mark=C(.16,.11,.075),accent=C(.55,.47,.34)),
 spino=dict(sc=.95,s1=.026,s2=.012,big=.0,wr=.95,tri=25000,dors=C(.115,.135,.115),flank=C(.29,.285,.215),belly=C(.64,.58,.45),mark=C(.06,.065,.055),accent=C(.42,.16,.09)),
 utah=dict(sc=.34,s1=.009,s2=.0045,big=.0,wr=.5,tri=20000,dors=C(.105,.075,.055),flank=C(.29,.17,.095),belly=C(.62,.52,.39),mark=C(.05,.04,.035),accent=C(.25,.33,.36)),
 galli=dict(sc=.36,s1=.010,s2=.005,big=.0,wr=.5,tri=16000,dors=C(.27,.235,.19),flank=C(.47,.42,.34),belly=C(.74,.69,.59),mark=C(.13,.115,.10),accent=C(.55,.36,.27)),
 compso=dict(sc=.055,s1=.0028,s2=.0014,big=.0,wr=.6,tri=9000,dors=C(.17,.20,.09),flank=C(.36,.36,.18),belly=C(.66,.60,.42),mark=C(.08,.085,.045),accent=C(.55,.30,.10)))
CFG['ptera']=dict(sc=.24,s1=.007,s2=.0045,big=.0,wr=.5,tri=12000,dors=C(.30,.29,.28),flank=C(.52,.49,.45),belly=C(.80,.77,.71),mark=C(.09,.085,.08),accent=C(.52,.25,.09))
JAW0=dict(trex=17,tricera=4,brachio=5,para=5,stego=5,ankylo=5,spino=13,utah=12,galli=5,compso=12,ptera=7)   # ouverture de la gueule au repos (degres)
FEATH=('utah','galli','compso','ptera')

@njit(parallel=True,fastmath=True)
def spine_par(q,Q,X):
    n=X.shape[0];U=np.empty(n,np.float32);D=np.empty(n,np.float32)
    for i in prange(n): d,b,u=S.prim(q,Q,X[i,0],X[i,1],abs(X[i,2]));U[i]=u;D[i]=d
    return U,D
def disp(X,sc,c,P,Q,full=False):
    """relief de la peau, en metres"""
    k=c['sc'];AX=np.abs(X)*[0,0,1]+X*[1,1,0]; U,DL=spine_par(P[0],Q,X)
    limb=ss_(.02*k,.16*k,DL); hc=np.array(sc.hc); hd=np.linalg.norm(AX-hc,axis=1)/sc.hr; head=1-ss_(.75,1.25,hd)
    fine=np.clip(head*.9+limb*(X[:,1]>sc.hip*.55)*.25,0,1)
    a,b,cr=worley(X,1/c['s1'],3); t1=ss_(.03,.30,b)*(1-.55*a*a)*(.72+.5*cr)
    a2,b2,c2=worley(X+.37,1/c['s2'],9); t2=ss_(.02,.30,b2)*(1-.5*a2*a2)*(.75+.4*c2)
    d=.155*c['s1']*t1*(1-fine)+.15*c['s2']*t2*(.35+.65*fine)
    if sc.fth:
        fm=(1-ss_(.3,.8,head))*ss_(sc.fth-.12*k,sc.fth+.12*k,X[:,1]); sk=fbm(np.stack([X[:,0]*7/k,X[:,1]*30/k,X[:,2]*30/k],1)+fbm(X,5/k,2,77)[:,None]*1.2,1.,2,78); d=d*(1-fm)+fm*.012*k*sk
    if c['big']:
        a3,b3,c3=worley(X*[1,1,1]+.11,1/c['big'],21); g=ss_(.52,.75,c3)*ss_(.03,.22,b3)*(1-.75*a3); d+=.17*c['big']*g*(1-head)*(1-limb*.6)
    # plis de peau : en travers du corps, en travers des membres
    w=.020*k*c['wr']; T=np.stack([U*5.2/k,X[:,1]*1.1/k,X[:,2]*1.1/k],1)+fbm(X,1.3/k,2,41)[:,None]*.55
    L=np.stack([X[:,0]*1.3/k,X[:,1]*6.5/k,X[:,2]*1.3/k],1)+fbm(X,1.6/k,2,43)[:,None]*.6
    f=lambda n:ss_(.70,1.0,1-np.abs(n)*2.1)
    ct=f(fbm(T,1.,2,51))+.5*f(fbm(T*2.1,1.,2,52)); cl=f(fbm(L,1.,2,53))+.55*f(fbm(L*2.3,1.,2,54))
    nk=ss_(sc.sh,sc.sh+.25*k,X[:,0])
    jt=np.zeros(len(X))
    for j,r in sc.joints: jt=np.maximum(jt,1-ss_(r*.5,r*1.6,np.linalg.norm(AX-j,axis=1)))
    cre=(ct*(1-limb)*(.35+.75*nk+.25*ss_(.1,-.5,(X[:,1]-sc.hip)/k)))*(1-head*.75)+cl*limb*(.32+.9*jt)*(1-head)
    # rides fines du visage
    hf=f(fbm(X*[1.6,2.6,1.6],3.4/sc.hr*.5,3,61))*head*.32
    d-=w*(cre+hf*.55)
    # cotes, vertebres, masses
    rib=(np.sin(U*2*np.pi/(.30*k)+fbm(X,1.2/k,1,71)*1.5)*.5+.5)*(1-limb)*(1-ss_(sc.sh-.55*k,sc.sh-.1*k,X[:,0]))*ss_(sc.hx+.1*k,sc.hx+.6*k,X[:,0])*ss_(-.7*k,.3*k,X[:,1]-sc.hip)
    ver=(np.sin(U*2*np.pi/(.17*k))*.5+.5)*np.exp(-(X[:,2]/(.06*k))**2)*(1-limb)*ss_(sc.hip*.8,sc.hip,X[:,1])
    d+=.014*k*rib+.011*k*ver+.020*k*fbm(X,2.6/k,3,81)
    if not full: return d
    return d,dict(edge=ss_(.0,.22,b),cell=cr,edge2=ss_(0,.2,b2),cell2=c2,cre=np.clip(cre+hf,0,1.5),limb=limb,head=head,U=U,jt=jt,fine=fine,big=g if c['big'] else np.zeros(len(X)))
def paint(name,sc,c,X,n,G,m):
    k=c['sc'];N=len(X);nz=lambda f,o,s:fbm(X,f/k,o,s); a=nz(1.1,4,5);b=nz(3.2,4,6);e=nz(.55,3,7)
    h=np.clip((X[:,1]-sc.ylo)/(sc.yhi-sc.ylo),0,1); up=n[:,1]*.62+(h-.55)*.9+a*.35
    lm=ss_(.35,1.,m['limb'])*(1-m['head']); up=up*(1-lm)+lm*(n[:,1]*.35+(X[:,1]/sc.hip-1.0)*.42+a*.35)
    col=mix(np.tile(c['belly'],(N,1)),np.tile(c['flank'],(N,1)),ss_(-.62,-.12,up)); col=mix(col,np.tile(c['dors'],(N,1)),ss_(-.02,.62,up+b*.12))
    U=m['U'];st=np.sin(U*2*np.pi/(.62*k)+a*3.2+b*1.2); dm=ss_(-.35,.25,up)
    if name in('trex','para','spino','compso'): s=ss_(.18,.62,st+b*.55)*dm*(1-m['head'])*(1-.75*m['limb']); col=mix(col,np.tile(c['mark'],(N,1)),s*(.62 if name!='spino' else .5))
    if name in('brachio','stego','ankylo','tricera'): s=ss_(.12,.42,b+e*.6)*dm; col=mix(col,np.tile(c['mark'],(N,1)),s*.38); s=ss_(.15,.5,nz(1.9,3,17))*(1-dm*.4); col=mix(col,np.tile(c['belly'],(N,1)),s*.20)
    if name=='para': s=ss_(.55,.85,np.sin(U*2*np.pi/(.62*k)+a*3.2+b*1.2+2.7))*ss_(-.5,-.1,up)*(1-ss_(.3,.6,up))*(1-m['head']); col=mix(col,np.tile(C(.78,.70,.52),(N,1)),s*.45)
    # visage
    H=sc.H;q=X[:,:2]-H.o;q=np.stack([H.c*q[:,0]+H.s*q[:,1],-H.s*q[:,0]+H.c*q[:,1]],1)/H.k; az=np.abs(X[:,2])/H.k; r=sc.hr/H.k; hd=m['head']
    e0=np.array(sc.eyes[0][0]);ed=np.linalg.norm(X*[1,1,0]+np.abs(X)*[0,0,1]-e0,axis=1)/sc.eyes[0][1]
    col=mix(col,col*.55,hd*np.exp(-(np.maximum(ed-1.1,0)/1.5)**2)*.85)
    acc=np.tile(c['accent'],(N,1))
    if name=='trex': s=ss_(.33,.42,q[:,1]+b*.06)*hd*ss_(-.1,.2,q[:,0]); col=mix(col,acc*(.8+.5*b[:,None]),s*.42); s=ss_(.10,-.06,q[:,1]+a*.05)*hd; col=mix(col,np.tile(C(.60,.52,.41),(N,1)),s*.55)
    if name in('utah','galli'): s=hd*ss_(-.10*r,.35*r,q[:,0]); col=mix(col,acc,s*.75); col=mix(col,np.tile(C(.70,.62,.52),(N,1)),s*ss_(.02,-.06,q[:,1])*.6)
    if name=='compso': col=mix(col,acc,hd*ss_(.3,.0,q[:,1])*.45)
    if name=='brachio': col=mix(col,acc*.8,hd*ss_(.25,.36,q[:,1])*.55); 
    if name=='spino': col=mix(col,np.tile(C(.66,.60,.48),(N,1)),hd*ss_(.05,-.05,q[:,1])*.7)
    if name=='tricera':
        F=H; fr=ss_(-.12,-.34,q[:,0])*hd*ss_(.25,.5,q[:,1]); rr=np.hypot((q[:,0]+.75)/.62,(az-.40)/.36); ring=ss_(.55,.75,rr+b*.18)*(1-ss_(.98,1.2,rr+b*.18)); face=n[:,0]*H.c+n[:,1]*H.s>-.1
        col=mix(col,acc,fr*ring*face*.62); col=mix(col,np.tile(C(.72,.60,.42),(N,1)),fr*(1-ss_(.45,.62,rr+b*.18))*face*.8); col=mix(col,np.tile(c['mark'],(N,1)),fr*ss_(1.15,1.3,rr+b*.18)*face*.55)
        col=mix(col,acc*.8,hd*(1-fr)*ss_(.50,.75,b+a*.4)*ss_(-.05,.15,q[:,0])*ss_(.15,.35,q[:,1])*.22)
    if name=='trex':
        sg=[((4.35,4.62,.34),(4.62,4.42,.27),.011),((4.42,4.66,.33),(4.70,4.47,.25),.009),((1.0,3.55,.86),(.45,3.25,.93),.020),((.92,3.38,.90),(.42,3.08,.93),.016),((.85,3.22,.93),(.50,2.95,.93),.013),((-1.9,3.3,.4),(-2.4,3.0,.36),.014)]
        for p0,p1,w_ in sg:
            p0=np.array(p0);p1=np.array(p1);d=p1-p0;t=np.clip(((X-p0)@d)/(d@d),0,1);r_=np.linalg.norm(X-p0-t[:,None]*d,axis=1)*np.array(1.); r_=np.hypot((X-p0-t[:,None]*d)[:,0],(X-p0-t[:,None]*d)[:,1])+(X[:,2]<0)*9; s=1-ss_(w_*.4,w_*1.6,r_+b*w_*.8); col=mix(col,np.tile(C(.47,.33,.27),(N,1)),s*.8)
    # cellules et creux
    ce=m['cell']*(1-m['fine'])+m['cell2']*m['fine']; ed_=m['edge']*(1-m['fine'])+m['edge2']*m['fine']
    col=col*(1+(ce-.5)*.30+b*.16+nz(9,3,23)*.14)[:,None]; col=col*(.62+.38*ed_)[:,None]; col=col*(1-.42*np.clip(m['cre'],0,1))[:,None]
    col=mix(col,np.minimum(col*1.35+.03,1),m['big']*.45)
    g=col.mean(1,keepdims=True); col=np.clip(g+(col-g)*(1+.35*nz(2.2,2,31)[:,None]),.01,1)
    # boue et poussiere
    mud=ss_(.42,.0,X[:,1]/sc.hip+b*.22)*(m['limb']>.3); col=mix(col,np.tile(C(.30,.215,.14),(N,1)),mud*(.35+.35*ss_(-.1,.4,nz(4,3,37)))); du=ss_(.35,.95,n[:,1])*ss_(.0,.5,nz(1.7,4,39)); col=mix(col,np.tile(C(.52,.44,.33),(N,1)),du*.20)
    # matieres
    gl=np.zeros(N); T=G
    f1=fbm(X*[1,1,1],26/k,3,91)
    k_=T==CLAW; col[k_]=(C(.105,.088,.072)*(1+.55*f1[k_,None])+.05*np.clip(1-m['edge2'][k_],0,1)[:,None]); 
    k_=T==HORN
    if k_.any():
        tip=ss_(0,1,np.clip((np.linalg.norm(X-sc.hc,axis=1)-sc.hr*.5)/(sc.hr*1.0),0,1))[k_]; col[k_]=mix(np.tile(C(.47,.38,.27),(k_.sum(),1)),np.tile(C(.12,.095,.075),(k_.sum(),1)),tip)*(1+.55*fbm(X[k_]*[1,3.,3.],14/k,3,93)[:,None])
    k_=T==MOUTH; col[k_]=C(.34,.155,.135)*(1+.5*f1[k_,None]); k_=T==TONGUE; col[k_]=C(.42,.215,.19)*(1+.35*f1[k_,None]); k_=T==NOSE; col[k_]*=.28
    k_=T==OST
    if k_.any() and name!='tricera': col[k_]=C(.50,.41,.29)*(1+.5*b[k_,None]+.35*f1[k_,None])*(.75+.25*m['edge'][k_,None])
    k_=T==PLATE
    if k_.any():
        x=X[k_];v=fbm(x*[3.2,1.,1.],7/k,4,95);w=fbm(x,2.2/k,3,97)
        if name=='stego': t=ss_(.0,.75,x[:,1]-np.interp(x[:,0],sc.top[0],sc.top[1])+w*.12); pc=mix(np.tile(C(.40,.32,.20),(len(x),1)),np.tile(c['accent'],(len(x),1)),ss_(.1,.5,t)); pc=mix(pc,np.tile(C(.13,.075,.05),(len(x),1)),ss_(.62,1.,t+w*.3)); pc*=(1-.40*ss_(.55,1.,1-np.abs(v)*2.2))[:,None]
        elif name=='spino': y=(x[:,1]-2.8)/1.3; b_=np.sin(x[:,0]*5.2+w*2.2); pc=mix(np.tile(c['dors']*1.4,(len(x),1)),np.tile(c['accent'],(len(x),1)),ss_(.05,.55,y+w*.3)); pc=mix(pc,np.tile(C(.70,.45,.20),(len(x),1)),ss_(.45,.9,b_)*ss_(.05,.35,y)*.55); pc=mix(pc,np.tile(C(.05,.05,.045),(len(x),1)),ss_(.72,1.0,y+w*.25)*.85); tl=x[:,0]<-1.4; pc[tl]=mix(np.tile(c['dors'],(tl.sum(),1)),np.tile(c['accent']*.75,(tl.sum(),1)),ss_(.2,.7,b_[tl])*.6); pc*=(1+.35*v)[:,None]
        else: t=np.linalg.norm(x-np.array(sc.hc),axis=1); pc=mix(np.tile(c['accent'],(len(x),1)),np.tile(C(.06,.06,.055),(len(x),1)),ss_(.35,.6,np.sin(t*9+w*1.5)*.5+.5)*.8); pc*=(1+.35*v)[:,None]
        col[k_]=pc
    return np.clip(col,.012,.95)
def warp(p,c,r,m):
    d=np.linalg.norm(p-c,axis=1);return c+(p-c)*(1+(m-1)*np.exp(-(d/r)**2))[:,None]
def unwarp(p,c,r,m):
    d=np.linalg.norm(p-c,axis=1);t=np.linspace(0,d.max()+r,20000);return c+(p-c)*(np.interp(d,t*(1+(m-1)*np.exp(-(t/r)**2)),t)/np.maximum(d,1e-9))[:,None]
@njit(fastmath=True)
def rast_uv(uv,F,A,W,out,cov):
    for t in range(F.shape[0]):
        a=uv[F[t,0]]*W;b=uv[F[t,1]]*W;c=uv[F[t,2]]*W;ar=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        if abs(ar)<1e-9: continue
        x0=max(int(min(a[0],b[0],c[0])-2),0);x1=min(int(max(a[0],b[0],c[0])+2),W-1);y0=max(int(min(a[1],b[1],c[1])-2),0);y1=min(int(max(a[1],b[1],c[1])+2),W-1); tol=1.6/abs(ar)**.5*.9
        for y in range(y0,y1+1):
            for x in range(x0,x1+1):
                px=x+.5;py=y+.5;w0=((b[0]-px)*(c[1]-py)-(b[1]-py)*(c[0]-px))/ar;w1=((c[0]-px)*(a[1]-py)-(c[1]-py)*(a[0]-px))/ar;w2=1-w0-w1;m=min(w0,w1,w2)
                if m<-tol: continue
                s=1. if m>=-1e-6 else 1.+m/tol*.9
                if s>cov[y,x]:
                    cov[y,x]=s
                    for k in range(A.shape[1]): out[y,x,k]=w0*A[F[t,0],k]+w1*A[F[t,1],k]+w2*A[F[t,2],k]
def dilate(img,mask,it):
    from scipy import ndimage as ni
    i=ni.distance_transform_edt(~mask,return_distances=False,return_indices=True); return img[i[0],i[1]]

def bake(name,TS=2048,out='..'):
    t0=time.time();sc=getattr(sp,name)();c=CFG[name];k=c['sc'];P,Q=sc.arr()
    sc.P0=P[0]; sc.fth={'utah':.78,'galli':1.42,'compso':.20}.get(name,0); J=dict((b[0],np.array(b[2])) for b in sc.bones); sc.hip=J['femurL'][1];sc.hx=J['femurL'][0]; e=np.array(sc.eyes[0][0]); hl={'trex':.95,'tricera':1.15,'brachio':.65,'para':.72,'stego':.30,'ankylo':.48,'spino':1.05,'utah':.36,'galli':.24,'compso':.062,'ptera':.42}[name]; sc.hr=hl
    tip=np.array([*sc.H({'tricera':.35}.get(name,.42 if name not in('stego','galli') else .15),.1)[:2],0]); sc.hc=tip; sc.sh=(J.get('humL')[0]) ; Z=Q[int(P[0][9]):int(P[0][9]+P[0][10])]; body=Z[(Z[:,0]<sc.sh)&(Z[:,0]>sc.hx-.5*k)]; sc.ylo=(body[:,1]-body[:,8]).min();sc.yhi=(body[:,1]+body[:,7]).max()
    sc.joints=[(J[b],r*k) for b,r in (('tibL',.30),('metaL',.22),('foreL',.24 if 'handL' in J else .2),('humL',.4)) if b in J]; o=np.argsort(Z[:,0]);sc.top=(Z[o,0],(Z[:,1]+Z[:,7])[o])
    v,f,P,Q=S.mesh(sc,sc.h); M={'brachio':3.0,'stego':3.0}.get(name,2.6); MU={'brachio':3.0,'stego':3.0,'para':2.2,'galli':2.4,'ankylo':2.0}.get(name,1.9); vw=warp(v,sc.hc,sc.hr,M); 
    # mains et pieds un peu favorises
    vs,fs=fast_simplification.simplify(vw.astype(np.float32),f.astype(np.int32),target_count=c['tri'],agg=3)
    vs=unwarp(vs.astype(float),sc.hc,sc.hr,M); d=S.fieldv(P,Q,vs)[0]; g=S.grad(P,Q,vs,.004*k).astype(float); vs-=g*np.clip(d,-.02*k,.02*k)[:,None]*.7
    print(name,'haute',len(f),'-> ',len(fs),round(time.time()-t0,1),'s',flush=True)
    # poids de peau
    names=[b[0] for b in sc.bones]; bones=list(sc.bones); LR={}
    for n,p,q in sc.bones:
        if n.endswith('L'): R=n[:-1]+'R';LR[n]=len(bones);bones.append((R,p[:-1]+'R' if p.endswith('L') and p in names and p!='L' else p,(q[0],q[1],-q[2])))
    bi=S.fieldv(P,Q,vs)[1].astype(int); neg=vs[:,2]<0
    for n,j in LR.items(): bi[neg&(bi==names.index(n))]=j
    nb=len(bones);Wt=np.zeros((len(vs),nb),np.float32);Wt[np.arange(len(vs)),bi]=1
    E_=np.vstack([fs[:,[0,1]],fs[:,[1,2]],fs[:,[2,0]]]);E_=np.vstack([E_,E_[:,::-1]]);A=ss.csr_matrix((np.ones(len(E_)),(E_[:,0],E_[:,1])),shape=(len(vs),)*2);A.data[:]=1;A=ss.diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A
    hd=1-ss_(.6,1.2,np.linalg.norm(vs-sc.hc,axis=1)/sc.hr); lam=(.62-.30*hd)[:,None]
    for i in range(16): Wt=Wt*(1-lam)+(A@Wt)*lam
    # uv
    at=xatlas.Atlas(); at.add_mesh(warp(vs,sc.hc,sc.hr,MU).astype(np.float32),fs.astype(np.uint32)); po=xatlas.PackOptions();po.padding=5;po.resolution=TS;po.bruteForce=False; co=xatlas.ChartOptions();co.max_cost=3.0; at.generate(co,po); vm,F,uv=at[0]; F=F.astype(np.int64)
    uv=uv*np.array([1,.9375]); print('  atlas',at.chart_count,'ilots, taux',round(at.utilization,2),round(time.time()-t0,1),'s',flush=True)
    V=vs[vm];Wv=Wt[vm]; n0=S.grad(P,Q,V,.004*k).astype(float)
    # cuisson
    B=np.zeros((TS,TS,3));cov=np.zeros((TS,TS)); rast_uv(uv,F,V,TS,B,cov); ms=cov>0; X=B[ms]
    tx=math.sqrt(sum(np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1))/2/max(ms.sum(),1)); alb=np.zeros((TS,TS,3));nor=np.zeros((TS,TS,3)); La=[];Ln=[]
    ofs=np.array([[1,-1,-1],[-1,-1,1],[-1,1,-1],[1,1,1]],float)
    for i in range(0,len(X),500000):
        x=X[i:i+500000].copy()
        for _ in range(2): d=S.fieldv(P,Q,x)[0];g=S.grad(P,Q,x,.002*k).astype(float);x-=g*np.clip(d,-.05*k,.05*k)[:,None]
        d,_,G,_=S.fieldv(P,Q,x); n=S.grad(P,Q,x,max(sc.h*.35,.0006)).astype(float); hdm=(1+(MU-1)*np.exp(-(np.linalg.norm(x-sc.hc,axis=1)/sc.hr)**2))[:,None]; ep=tx*.75/hdm
        gd=sum(o*disp(x+o*ep,sc,c,P,Q)[:,None] for o in ofs)/(4*ep); soft=np.isin(G,[MOUTH,TONGUE,NOSE]); hard=np.isin(G,[CLAW,HORN]); gd[soft]*=.25; gd[hard]=0; pl=G==PLATE; gd[pl]*=.45
        if hard.any(): xx=x[hard];ee=ep[hard]*1.5; gd[hard]=sum(o*(fbm((xx+o*ee)*[1,2.5,2.5],22/k,3,93)*.004*k)[:,None] for o in ofs)/(4*ee)
        gd-=n*(gd*n).sum(1,keepdims=True); L=np.linalg.norm(gd,axis=1,keepdims=True); gd*=np.minimum(1,1.35/np.maximum(L,1e-6)); nn=n-gd; nn/=np.linalg.norm(nn,axis=1,keepdims=True)
        _,m=disp(x,sc,c,P,Q,True); La.append(paint(name,sc,c,x,n,G,m)); Ln.append(nn)
    alb[ms]=np.vstack(La);nor[ms]=np.vstack(Ln); alb=dilate(alb,ms,0);nor=dilate(nor,ms,0); print('  peau',len(X),'texels de',round(tx*1000,1),'mm',round(time.time()-t0,1),'s',flush=True)
    # occlusion par sommet
    ao=S.occl(P,Q,V,n0.astype(np.float32),.32*k)*.55+S.occl(P,Q,V,n0.astype(np.float32),.10*k)*.45
    G=S.fieldv(P,Q,V)[2]; gloss=np.zeros(len(V)); 
    for tg,val in ((CLAW,.55),(MOUTH,.85),(TONGUE,.9),(HORN,.38),(NOSE,.7),(OST,.12)): gloss[G==tg]=val
    # yeux et dents dans la bande reservee
    y0=int(TS*.9375);es=TS-y0; draw_eye(alb,nor,y0,es,sc.eyec); 
    adds=[]
    tv,tf,tn=teeth_mesh(sc,6,3)
    if len(tv):
        tt=np.tile(np.repeat(np.arange(4)/3,6),len(sc.teeth)*2); tu=np.stack([np.full(len(tv),(es*2.5)/TS),(y0+es*(.08+.84*tt))/TS],1); tb=np.repeat([names.index(b) for a,_,_,b in sc.teeth for _ in (0,1)],24); adds.append((tv,tf,tn,tu,tb,.62,.85-.35*(1-tt)))
    for (ec,er,b,dr) in sc.eyes:
        for s in (1,-1):
            ev,ef,en=sphere(np.zeros(3),1.,8); dd=np.array(dr)*[1,1,s];dd/=np.linalg.norm(dd); t1=np.cross([0,1,0],dd);t1/=np.linalg.norm(t1);t2=np.cross(dd,t1); a=np.arccos(np.clip(en@dd,-1,1))/np.pi*1.55; th=np.arctan2(en@t2,en@t1); a=np.minimum(a,1); eu=np.stack([(es*.5+es*.48*a*np.cos(th))/TS,(y0+es*.5-es*.48*a*np.sin(th))/TS],1); adds.append((ev*er+np.array(ec)*[1,1,s],ef,en,eu,np.full(len(ev),names.index(b)),1.,np.ones(len(ev))))
    nskin=len(V)
    g=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]])  # faces tournees vers l'exterieur, sinon on voit l'interieur du corps
    if (g*n0[F].mean(1)).sum()<0: F=F[:,[0,2,1]]
    for (av,af,an,au,ab,ag,aa) in adds:
        F=np.vstack([F,af+len(V)]);V=np.vstack([V,av]);n0=np.vstack([n0,an]);uv=np.vstack([uv,au]);w=np.zeros((len(av),nb),np.float32);w[np.arange(len(av)),ab]=1;Wv=np.vstack([Wv,w]);gloss=np.r_[gloss,np.full(len(av),ag)];ao=np.r_[ao,aa]
    ix=np.argsort(-Wv,1)[:,:4];wg=np.take_along_axis(Wv,ix,1);wg/=wg.sum(1,keepdims=True);wq=np.round(wg*255).astype(int);wq[:,0]+=255-wq.sum(1)
    # niveaux de detail : memes sommets, autres index
    F=F.astype(np.uint32); lods=[mo_opt(F,len(V))]
    vw=warp(V,sc.hc,sc.hr,1.8).astype(np.float32); attr=np.hstack([n0*.35,uv*2]).astype(np.float32)
    skinF=F[(F<nskin).all(1)]
    for tri,base in ((c['tri']*.30,F),(c['tri']*.07,skinF)):
        dst=np.zeros(base.size,np.uint32); r=np.zeros(1,np.float32); 
        cnt=mo.simplify(dst,base.ravel().copy(),vw.copy(),target_index_count=int(tri)*3,target_error=.08); q=dst[:cnt].reshape(-1,3)
        if len(q)>tri*1.4: cnt=mo.simplify_sloppy(dst,base.ravel().copy(),vw.copy(),target_index_count=int(tri)*3,target_error=.5); q=dst[:cnt].reshape(-1,3)
        lods.append(mo_opt(q,len(V)))
    lo=V.min(0);hi=V.max(0); H=dict(name=name,verts=len(V),lods=[int(l.size) for l in lods],lo=lo.tolist(),hi=hi.tolist(),bones=[dict(n=n,p=p,x=[round(a,4) for a in q]) for n,p,q in bones],hip=float(sc.hip),eye=[*map(float,sc.eyes[0][0])],h=float(hi[1]),s2=c['s2'],s1=c['s1'],jaw0=JAW0.get(name,5),hc=[*map(float,sc.hc)],hr=sc.hr)
    buf=[(np.round((V-lo)/(hi-lo)*65535)).astype('<u2'),np.round(np.clip(uv,0,1)*65535).astype('<u2'),ix.astype(np.uint8),wq.astype(np.uint8),np.stack([np.round(np.clip(ao,0,1)*255),np.round(gloss*255)],1).astype(np.uint8),np.round(n0*127).astype(np.int8)]+[l.astype('<u4').ravel() for l in lods]
    fe=None
    if name in FEATH:
        import feathers; fe=feathers.build(name,sc,c,V[:nskin],F[(F<nskin).all(1)],n0[:nskin],Wv[:nskin],uv[:nskin],alb,TS,names); H['feat']=dict(tex='plumes' if name!='ptera' else 'aile',verts=int(len(fe[0])),lods=[int(x.size) for x in fe[-1]]); fl=fe[0]; buf+= [np.round((np.clip(fl,lo-1,hi+1)-(lo-1))/(hi-lo+2)*65535).astype('<u2')]+list(fe[1:-1])+[x.astype('<u4').ravel() for x in fe[-1]]
    blob=b'';off=[]
    for b in buf:
        blob+=b'\0'*(-len(blob)%4); off.append(len(blob)); blob+=b.tobytes()
    H['off']=off; hj=json.dumps(H).encode(); hj+=b' '*(-len(hj)%4); open(f'{out}/data/dino_{name}.bin','wb').write(np.uint32(len(hj)).tobytes()+hj+blob)
    A8=Image.fromarray(np.round(np.clip(alb,0,1)*255).astype(np.uint8)); N8=Image.fromarray(np.round((nor*.5+.5)*255).astype(np.uint8))
    A8.save(f'{out}/tex/dino_{name}_c.jpg',quality=88,subsampling=0);N8.save(f'{out}/tex/dino_{name}_n.jpg',quality=90,subsampling=0)
    A8.resize((TS//2,)*2,Image.BOX).save(f'{out}/tex/dino_{name}_c1.jpg',quality=84);N8.resize((TS//2,)*2,Image.BOX).save(f'{out}/tex/dino_{name}_n1.jpg',quality=86,subsampling=0)
    print('  ok',len(V),'sommets',[l.size//3 for l in lods],len(bones),'os',round(time.time()-t0,1),'s',flush=True)
    return V,F,uv,n0,ao,gloss,alb,nor,fe,sc
def mo_opt(F,n):
    q=np.ascontiguousarray(F.ravel().astype(np.uint32)); d=np.zeros_like(q); mo.optimize_vertex_cache(d,q,len(q),n); return d
def draw_eye(alb,nor,y0,es,kind):
    g=(np.arange(es*4)+.5)/es; yy,xx=np.meshgrid(g[:es],g[:es],indexing='ij'); r=np.hypot(xx-.5,yy-.5)/.48; th=np.arctan2(yy-.5,xx-.5)
    P=np.stack([np.cos(th).ravel()*6,np.sin(th).ravel()*6,r.ravel()*1.5],1); st=fbm(P,2.2,4,5).reshape(es,es); iris=dict(amber=(C(.78,.46,.09),C(.30,.10,.02)),brown=(C(.24,.155,.085),C(.075,.045,.028)),gold=(C(.85,.66,.18),C(.42,.22,.05)))[kind]
    col=np.zeros((es,es,3)); t=ss_(.10,.42,r); col[:]=iris[0]*(1-t[...,None])+iris[1]*t[...,None]; col*=(1+.9*st)[...,None]
    pup=ss_(.0,.05,np.hypot((xx-.5)/(.22 if kind!='brown' else 1.35),(yy-.5)/(1.05 if kind!='brown' else 1.1))/.48-.13-.02*(kind=='brown')); col*=pup[...,None]*.98+.02
    lim=ss_(.40,.50,r); col=col*(1-lim[...,None])+C(.05,.03,.025)*lim[...,None]; sc=ss_(.50,.60,r); col=col*(1-sc[...,None])+C(.24,.13,.10)*(1+.5*st[...,None])*sc[...,None]
    alb[y0:,:es]=np.clip(col,0,1); nor[y0:]=[0,1,0]
    t=np.clip((np.arange(es)/es-.08)/.84,0,1)[:,None,None]; tc=C(.62,.50,.33)*(1-ss_(0,.5,t))+C(.86,.81,.68)*ss_(0,.5,t); alb[y0:,es*2:es*3]=tc*(1+.10*np.random.default_rng(1).standard_normal((es,es,1)))
if __name__=='__main__':
    n=sys.argv[1]; TS=int(sys.argv[2]) if len(sys.argv)>2 else 2048
    r=bake(n,TS)
    import renderpv; renderpv.pv(n,r)
