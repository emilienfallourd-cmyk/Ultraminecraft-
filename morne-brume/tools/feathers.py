"""Plumage : cartes orientees selon le sens de la plume, plus remiges et eventail caudal"""
import numpy as np,math
from PIL import Image
P=dict(utah=dict(n=2600,L=.17,W=.085,wing=.44,fan=.40,down=.55),galli=dict(n=2300,L=.17,W=.09,wing=.36,fan=.0,down=.75),compso=dict(n=1100,L=.020,W=.009,wing=0,fan=0,down=1.))
def wings(sc,names):
    J={b[0]:np.array(b[2]) for b in sc.bones};full=list(names)+[n[:-1]+'R' for n in names if n.endswith('L')];nu,nv=33,9
    lead=np.array([[.20,1.05,.10],[.26,1.085,.30],[.27,1.095,.55],[.27,1.095,.95],[.345,1.092,1.50],[.235,1.085,1.95],[.065,1.07,2.40],[-.155,1.05,2.88],[-.36,1.03,3.25]]);tr=np.array([[-.44,.985,.085],[-.70,.95,.22],[-.55,.98,.60],[-.40,1.0,1.05],[-.33,1.02,1.55],[-.30,1.03,2.05],[-.32,1.035,2.50],[-.36,1.03,2.92],[-.368,1.03,3.255]])
    from scipy.interpolate import PchipInterpolator as PI
    t=np.linspace(0,1,9);u=np.linspace(0,1,nu);A=PI(t,lead)(u);B=PI(t,tr)(u);Vv=[];UV=[];W=[];C=[];T=[]
    kn=[(0,'sp2'),(.13,'hum'),(.30,'fore'),(.44,'hand'),(.60,'fin'),(.86,'fip'),(1.01,'fip')]
    for s in (1,-1):
        i0=len(Vv);S_='L' if s>0 else 'R'
        for i in range(nu):
            for j in range(nv):
                v=j/(nv-1);p=A[i]*(1-v)+B[i]*v;p=p+np.array([0,.05*math.sin(math.pi*v)*(1-u[i])**.5,0]);w=np.zeros(len(full),np.float32)
                k=max(q for q in range(6) if kn[q][0]<=u[i]);f=np.clip((u[i]-kn[k][0])/(kn[k+1][0]-kn[k][0]),0,1);f=f*f*(3-2*f)
                nm=lambda n:n if n=='sp2' else n+S_
                w[full.index(nm(kn[k][1]))]+=1-f*.5 if True else 0;w[full.index(nm(kn[k+1][1]))]+=f*.5
                b=v*v*max(0,1-u[i]/.42);w*=1-b;w[full.index('root')]+=b*max(0,1-u[i]/.12);w[full.index('femur'+S_)]+=b*min(u[i]/.12,1)
                Vv.append(p*[1,1,s]);UV.append((u[i],.02+.96*v));W.append(w/w.sum());C.append((1,1,1,1.));
        for i in range(nu-1):
            for j in range(nv-1): a=i0+i*nv+j;q=[(a,a+1,a+nv),(a+1,a+nv+1,a+nv)];T+=q if s>0 else [x[::-1] for x in q]
    Vv=np.array(Vv);W=np.array(W);ix=np.argsort(-W,1)[:,:4];wg=np.take_along_axis(W,ix,1);wg/=wg.sum(1,keepdims=True);wq=np.round(wg*255).astype(int);wq[:,0]+=255-wq.sum(1);T=np.array(T,np.uint32).ravel()
    N=np.tile([0,127,0],(len(Vv),1)).astype(np.int8)
    return Vv,np.round(np.array(UV)*65535).astype('<u2'),ix.astype(np.uint8),wq.astype(np.uint8),(np.array(C)*255).astype(np.uint8),N,[T,T]
def wingtex(path):
    from sculpt import fbm
    W,H=1024,512;y,x=np.mgrid[0:H,0:W];u=x/W;v=y/H;P=np.stack([u.ravel()*8,v.ravel()*3,np.zeros(W*H)],1);n=fbm(P,1.2,5,3).reshape(H,W);fib=fbm(np.stack([u.ravel()*150+n.ravel()*3,v.ravel()*7,np.zeros(W*H)],1),1.,3,4).reshape(H,W);ve=1-np.clip(np.abs(fbm(np.stack([u.ravel()*9+n.ravel(),v.ravel()*5+n.ravel(),np.zeros(W*H)],1),1.3,3,8).reshape(H,W))*7,0,1)
    st=lambda a,b,t:(lambda q:q*q*(3-2*q))(np.clip((t-a)/(b-a),0,1)); c0=np.array([.62,.55,.47]);c1=np.array([.20,.17,.16]);c2=np.array([.52,.30,.19]); d=st(.55,1.02,v+n*.25+u*.12)[...,None]; c=c0*(1-d)+c1*d; e=(st(.62,.95,u+n*.18)*.75)[...,None];c=c*(1-e)+c1*e; b=(st(.0,.35,1-np.abs(v-.28-n*.1)*5)*(1-u)*.45)[...,None];c=c*(1-b)+c2*b; c=c*(1+fib*.35+n*.25)[...,None];c=c*(1-ve*.30)[...,None]
    a=np.ones((H,W));a[v>.985-.012*np.sin(u*90)]=0;Image.fromarray((np.clip(np.dstack([c,a]),0,1)*255).astype(np.uint8),'RGBA').save(path)
def build(name,sc,c,V,F,N,Wv,uv,alb,TS,names):
    if name=='ptera': return wings(sc,names)
    q=P[name];r=np.random.default_rng(12);k=c['sc'];J={b[0]:np.array(b[2]) for b in sc.bones}
    a,b,d=V[F[:,0]],V[F[:,1]],V[F[:,2]];ar=np.linalg.norm(np.cross(b-a,d-a),axis=1)
    fi=r.choice(len(F),q['n']*2,p=ar/ar.sum());u=r.random((len(fi),2));m=u.sum(1)>1;u[m]=1-u[m];w=np.stack([1-u.sum(1),u[:,0],u[:,1]],1)
    pos=(V[F[fi]]*w[...,None]).sum(1);nn=(N[F[fi]]*w[...,None]).sum(1);nn/=np.linalg.norm(nn,axis=1,keepdims=True);vi=F[fi,0]
    dom=Wv[vi].argmax(1); nb=[n for n in names]; nm=np.array([nb[i] if i<len(nb) else nb[0] for i in dom]) if False else None
    # noms des os, cotes droits compris
    full=list(names)+[n[:-1]+'R' for n in names if n.endswith('L')]; bn=np.array([full[i][:-1] if full[i][-1] in 'LR' else full[i] for i in dom])
    keep=~np.isin(bn,['toe','meta','hand','jaw']); s=np.ones(len(pos))
    hd=np.linalg.norm(pos-sc.hc*[1,1,1],axis=1)/sc.hr; hx=((pos[:,0]-sc.H.o[0])*sc.H.c+(pos[:,1]-sc.H.o[1])*sc.H.s)/sc.H.k
    face=(bn=='head'); lim={'utah':.06,'galli':.0,'compso':.05}[name]*(1 if name!='compso' else 1); keep&=~(face&(hx>lim)); s[face]=.32; s[np.char.startswith(bn.astype(str),'nk')]=.62 if name!='galli' else .40
    tb=bn=='tib'; y=(pos[:,1]-J['metaL'][1])/(J['tibL'][1]-J['metaL'][1]); keep&=~(tb&(y<(.45 if name=='utah' else 1.1))); s[tb]=.55; s[bn=='fem']=.85
    if name=='galli': keep&=~((bn=='fem' )&(pos[:,1]<J['tibL'][1]+.12))
    s[np.isin(bn,['hum','fore'])]=.6; t=np.char.startswith(bn.astype(str),'t')&~tb; s[t]=np.clip(1-(J['t1'][0]-pos[t,0])/3.2/k*.36,.35,1)
    if name=='compso': keep&=nn[:,1]>-.35
    I=np.flatnonzero(keep)[:q['n']]
    Vv=[];UV=[];W=[];Cc=[];Nn=[];cards=[]
    def card(p,dr,no,L,wd,cell,wv,col,ao,bend=.25,tilt=.25,seg=2):
        dr=dr/np.linalg.norm(dr);sd=np.cross(dr,no);sd/=np.linalg.norm(sd)+1e-9;up=np.cross(sd,dr);i0=len(Vv)
        for i in range(seg+1):
            t=i/seg;cc=p+dr*L*t*(1-.1*t)+up*L*(tilt*t-bend*t*t)
            for e in (-1,1):
                Vv.append(cc+sd*wd*.5*e);UV.append(((cell+ (.03 if e<0 else .97))/4,1-(.01+.98*t)));W.append(wv);Cc.append((*col,ao*(.62+.38*t)));Nn.append(no*.8+up*.2)
        cards.append([(i0+2*i,i0+2*i+1,i0+2*i+2) for i in range(seg)]+[(i0+2*i+1,i0+2*i+3,i0+2*i+2) for i in range(seg)])
    def tint(vv): u,v=uv[vv];return alb[min(int(v*TS),TS-1),min(int(u*TS),TS-1)]
    for i in I:
        fl=np.array([-1,-.28,0.]) if bn[i] not in('hum','fore','fem','tib') else np.array([-.75,-.75,0.])
        if bn[i].startswith('nk'): a_=J['nk1']-J['nk3'];fl=a_/np.linalg.norm(a_)+[-.25,0,0]
        n=nn[i];dr=fl-n*(fl@n)+r.normal(0,.10,3); 
        if np.linalg.norm(dr)<.2: continue
        dr-=n*(dr@n)*.6; L=q['L']*s[i]*r.uniform(.75,1.2); col=np.clip(tint(vi[i])*r.uniform(.88,1.35),0,1)
        card(pos[i]-n*L*.05,dr,n,L,q['W']*s[i]**.7*r.uniform(.85,1.2),0 if r.random()>q['down'] else (1 if r.random()<.5 else 3),Wv[vi[i]],col,.95,tilt=r.uniform(.10,.26),bend=r.uniform(.08,.2))
    nbod=len(cards)
    def onehot(n):
        w=np.zeros(Wv.shape[1],np.float32);w[full.index(n)]=1;return w
    dk=c['mark']*1.25
    if q['wing']:
        for sd in (1,-1):
            m=np.array([1,1,sd]);A,B,H=J['humL']*m,J['foreL']*m,J['handL']*m;S_='L' if sd>0 else 'R'
            for j in range(20):
                t=j/19;p=B+(H-B)*t*1.12; out=np.array([-.95+.35*t,-.42+.05*t,sd*(.22+.30*t)]);L=q['wing']*(.62+.55*math.sin(math.pi*min(t*.62+.22,1)));wn=('fore' if t<.8 else 'hand')+S_
                nor=np.array([.1,.45,sd*.85]);nor/=np.linalg.norm(nor);nor-=out*(nor@out)/(out@out);nor/=np.linalg.norm(nor); band=c['flank'] if j%2 else dk*1.1; card(p+nor*.004*j/20,out,nor,L,.075*k/.34*(1 if name=='utah' else .85),2,onehot(wn),np.clip(dk*(1.1+.25*(j%3)) if name=='utah' else band*.8,0,1),1.,tilt=.02,bend=.10,seg=3)
            for j in range(12):
                t=j/11;p=A+(B-A)*t;out=np.array([-1,-.28,sd*.20]);nor=np.array([0,.4,sd*.9]);nor/=np.linalg.norm(nor);nor-=out*(nor@out)/(out@out);nor/=np.linalg.norm(nor);card(p+nor*.03,out,nor,q['wing']*.55,.085*k/.34,2 if j%2 else 0,onehot('hum'+S_),np.clip(c['flank']*r.uniform(.6,1.1),0,1),1.,tilt=.03,bend=.1)
    if q['fan']:
        X=np.array([J['t%d'%i] for i in range(1,6)])
        for sd in (1,-1):
            for j in range(20):
                t=j/19;f=1.6+t*2.6;i=min(int(f),3);p=X[i]+(X[min(i+1,4)]-X[i])*(f-i) if i<4 else X[4]+np.array([-.4,.02,0])*(f-4); 
                if f>4: p=X[4]+np.array([-.62*(f-4)/.25*.8,.03,0])
                out=np.array([-1,.02,sd*(.62-.28*t)]);nor=np.array([0,1.,0]);nor-=out*(nor@out)/(out@out);nor/=np.linalg.norm(nor);card(p+[0,.012,sd*.012],out,nor,q['fan']*(.55+.5*t),.10,2,onehot('t%d'%min(int(f)+1,5)),np.clip(dk*(1.0+.5*(j%2)),0,1),1.,tilt=.03,bend=.06,seg=3)
    # ordre : grandes plumes d'abord, puis le corps en ordre aleatoire
    od=cards[nbod:]+[cards[i] for i in r.permutation(nbod)];big=len(cards)-nbod
    flat=lambda L:np.array([t for c_ in L for t in c_],np.uint32).ravel()
    Vv=np.array(Vv);W=np.array(W);ix=np.argsort(-W,1)[:,:4];wg=np.take_along_axis(W,ix,1);wg/=wg.sum(1,keepdims=True);wq=np.round(wg*255).astype(int);wq[:,0]+=255-wq.sum(1);Nn=np.array(Nn);Nn/=np.linalg.norm(Nn,axis=1,keepdims=True)
    print('  plumes',len(cards))
    return Vv,np.round(np.clip(np.array(UV),0,1)*65535).astype('<u2'),ix.astype(np.uint8),wq.astype(np.uint8),np.round(np.clip(np.array(Cc),0,1)*255).astype(np.uint8),np.round(Nn*127).astype(np.int8),[flat(od),flat(od[:big+nbod//3])]
def atlas(path,S=256):
    """4 plumes : contour, duvet A, remige, duvet B (luminance + alpha)"""
    r=np.random.default_rng(5);ss=3;H,W=S*2*ss,S*ss;out=[]
    for kind in range(4):
        A=np.zeros((H,W),np.float32);Lm=np.zeros((H,W),np.float32)
        def line(p0,p1,p2,w0,w1,l):
            n=int(np.hypot(*(np.array(p2)-p0))*1.3)+2;t=np.linspace(0,1,n)[:,None];q=(1-t)**2*np.array(p0)+2*t*(1-t)*np.array(p1)+t*t*np.array(p2)
            for (x,y),tt in zip(q,t[:,0]):
                w=w0*(1-tt)+w1*tt;x0,x1=int(x-w),int(x+w)+1;y0,y1=int(y-w),int(y+w)+1
                if x0<0 or y0<0 or x1>=W or y1>=H: continue
                A[y0:y1,x0:x1]=1;Lm[y0:y1,x0:x1]=l*(.75+.35*tt)
        cx=W/2;top=H*.03;bot=H*.99
        if kind in(0,2):
            n=260
            for i in range(n):
                t=i/n;y=bot+(top-bot)*t; hw=W*(.44*math.sin(min(t*1.9+.12,1)*math.pi/2)*(1-max(t-.72,0)**1.6*4.2) if kind==0 else .36*min(t*5+.15,1)*(1-max(t-.80,0)**1.5*9.)); hw=max(hw,2)
                for s in (-1,1):
                    if r.random()<(.10 if kind==0 else .03): continue
                    h=hw*r.uniform(.88,1.0)*(1 if s>0 else (.62 if kind==2 else 1)); ln=(H*.10 if kind==0 else H*.055); line((cx,y),(cx+s*h*.55,y-ln*.35),(cx+s*h,max(y-ln,3)),1.8*ss/2,.55*ss,r.uniform(.62,.95)*(1-.25*(math.sin(t*38)>.35)*(kind==2)))
            line((cx,bot),(cx,(top+bot)/2),(cx,top+H*.06),2.4*ss/2,.7*ss,1.15)
        else:
            for i in range(230 if kind==1 else 150):
                x=cx+r.normal(0,W*.10);y=bot-abs(r.normal(0,H*.10));a=r.normal(0,.24);L=H*r.uniform(.45,.92);x2=np.clip(x+math.sin(a)*L*.55,4,W-5);line((x,y),(x+math.sin(a)*L*.15,y-L*.5),(x2,max(y-L,4)),1.3*ss/2,.40*ss,r.uniform(.55,1.05))
        a=A.reshape(S*2,ss,S,ss).mean((1,3));l=(Lm*A).reshape(S*2,ss,S,ss).mean((1,3))/np.maximum(a,1e-3); f=np.clip(l,0,1.2)/1.2; m=a>.02; from_=__import__('scipy.ndimage',fromlist=['x']).distance_transform_edt(~m,return_distances=False,return_indices=True);f=f[from_[0],from_[1]]; out.append(np.stack([f,f,f,np.clip(a*1.35,0,1)],-1))
    Image.fromarray((np.hstack(out)*255).astype(np.uint8),'RGBA').save(path)
if __name__=='__main__': atlas('../tex/plumes.png'); wingtex('../tex/aile.png')
