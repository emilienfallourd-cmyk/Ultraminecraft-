import sys,time,numpy as np,importlib
import sculpt as S, species as sp
from PIL import Image
def quick(name,h=None,views=((0,4),(38,12),(90,3)),zoom=None,W=1000,H=520,out=None,tagcol=True):
    t=time.time();sc=getattr(sp,name)();P,Q=sc.arr()
    lo=hi=None
    if zoom: c,r=zoom; lo=np.array([c[0]-r,c[1]-r*.8,0]);hi=np.array([c[0]+r,c[1]+r*.8,r*.7])
    v,f,P,Q=S.mesh(sc,h or sc.h*2,lo,hi); n=S.grad(P,Q,v,.006).astype(float); D,B,G,U=S.fieldv(P,Q,v)
    vv=v.copy();size=np.ptp(v[:,0]); ao=S.occl(P,Q,v,n.astype(np.float32),.05*size if not zoom else .12*r)
    col=np.full((len(v),3),(.50,.46,.38)); T={1:(.13,.11,.10),2:(.55,.25,.24),3:(.45,.38,.30),4:(.62,.33,.32),5:(.1,.08,.07),8:(.45,.3,.2),9:(.5,.42,.3)}
    for k,c in T.items(): col[G==k]=c
    tv,tf,tn=teeth(sc); m=len(v)
    if len(tv): v=np.vstack([v,tv]);f=np.vstack([f,tf+m]);n=np.vstack([n,tn]);col=np.vstack([col,np.full((len(tv),3),(.85,.80,.66))]);ao=np.r_[ao,np.full(len(tv),.8)]
    for (e,r,b,d) in sc.eyes:
        ev,ef,en=sphere(np.array(e),r); 
        for s in (1,-1):
            m=len(v);v=np.vstack([v,ev*[1,1,s]]);f=np.vstack([f,ef+m]);n=np.vstack([n,en*[1,1,s]]);dd=np.array(d)*[1,1,s];dd/=np.linalg.norm(dd);q=(en*[1,1,s])@dd;col=np.vstack([col,np.where((q>.94)[:,None],(.02,.02,.02),np.where((q>.72)[:,None],(.75,.45,.1),(.15,.1,.08)))]);ao=np.r_[ao,np.ones(len(ev))]
    ims=[]
    c=(v.max(0)+v.min(0))/2 if not zoom else np.array([zoom[0][0],zoom[0][1],0]); sz=(size*1.06 if not zoom else 2*zoom[1])
    for vw in views: ims.append(S.shade(v,f,n,col,ao,vw,W,H,c,sz))
    Image.fromarray(np.vstack(ims)).save(out or f'/tmp/claude-0/s/489448161829/scratchpad/w/{name}.png'); print(name,'dims',np.round(vv.max(0)-vv.min(0),2),'min y',round(vv[:,1].min(),3),len(f),'tri',round(time.time()-t,1),'s')
def cone_mesh(a,b,r,seg=8,rings=4,bend=None):
    d=b-a;L=np.linalg.norm(d);d/=L;u=np.cross(d,[0,0,1.]);u/=np.linalg.norm(u)+1e-9;w=np.cross(d,u);V=[];N=[]
    for i in range(rings+1):
        t=i/rings;c=a+d*L*t-np.array([1,0,0])*0; R=r*(1-t**1.6)*.96+r*.04
        for k in range(seg): q=2*np.pi*k/seg;n=u*np.cos(q)+w*np.sin(q);V.append(c+n*R);N.append(n)
    F=[(i*seg+k,i*seg+(k+1)%seg,(i+1)*seg+k) for i in range(rings) for k in range(seg)]+[(i*seg+(k+1)%seg,(i+1)*seg+(k+1)%seg,(i+1)*seg+k) for i in range(rings) for k in range(seg)]
    return np.array(V),np.array(F),np.array(N)
def teeth(sc,seg=8,rings=4):
    V=[];F=[];N=[];m=0
    for a,b,r,bone in sc.teeth:
        for s in (1,-1):
            q=np.array([1,1,s]);v,f,n=cone_mesh(a*q,b*q,r,seg,rings);V.append(v);F.append(f+m);N.append(n);m+=len(v)
    return (np.vstack(V),np.vstack(F),np.vstack(N)) if V else (np.zeros((0,3)),np.zeros((0,3),int),np.zeros((0,3)))
def sphere(c,r,n=16):
    V=[];F=[]
    for i in range(n+1):
        for j in range(2*n+1): a=np.pi*i/n;b=np.pi*j/n;V.append((np.sin(a)*np.cos(b),np.cos(a),np.sin(a)*np.sin(b)))
    for i in range(n):
        for j in range(2*n): p=i*(2*n+1)+j;F+=[(p,p+1,p+2*n+1),(p+1,p+2*n+2,p+2*n+1)]
    V=np.array(V);return c+V*r,np.array(F),V
if __name__=='__main__':
    n=sys.argv[1]
    if len(sys.argv)>2: x,y,r=map(float,sys.argv[2:5]); quick(n,h=r/130,zoom=((x,y),r),views=((0,2),(50,10)),W=900,H=620,out=f'/tmp/claude-0/s/489448161829/scratchpad/w/{n}_z.png')
    else: quick(n)
