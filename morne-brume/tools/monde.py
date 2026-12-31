"""Exporte l'ile : relief, biomes, plan, carte papier, textures de sol, bruit de nuages"""
import numpy as np,json,zlib,pickle,sys
from scipy import ndimage as ni
from PIL import Image,ImageDraw,ImageFont
W0='/tmp/claude-0/s/489448161829/scratchpad/w/';OUT='../'
Z=np.load(W0+'isl/final.npz');h=Z['h'].astype(np.float64);road=Z['road'];fence=Z['fence'];enc=Z['enc'];L=pickle.load(open(W0+'isl/layout.pkl','rb'));N=2048;m=4.;W=8192.
yy,xx=np.mgrid[0:N,0:N];X=(xx-N/2)*m;Y=(yy-N/2)*m;sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def noise(sc,o,s):
    r=np.random.default_rng(s);z=np.zeros((N,N));a=1
    for k in range(o): n=max(int(W/sc*2**k),2)+3;z+=a*ni.zoom(r.standard_normal((n,n)),N/(n-3),order=1 if k>3 else 3)[:N,:N];a*=.55
    return z/z.std()
lake=np.zeros((N,N),bool);lv=np.full((N,N),-99.)
for l in L['lakes']:
    M=(np.hypot(X-l['x'],Y-l['y'])<l['r']+40)&ni.binary_dilation(L['keep'],iterations=3);lv[M]=l['level'];lake|=M&(h<l['level'])
gy,gx=np.gradient(h,m);sl=np.hypot(gx,gy);dl=ni.distance_transform_edt(~lake)*m;ds=ni.distance_transform_edt(h>0)*m
n1=noise(500,5,1);n2=noise(140,4,2);n3=noise(1400,3,3)
F=.90+.20*n1+.14*n2+.12*n3;F=np.where(h>380,F*.85,F)
# emprise reelle des batiments : la jungle s'arrete juste derriere
EMP=dict(hotel=(-88,-92,92,96),accueil=(-92,-86,96,92),ponton=(-20,-26,20,18),roi=(-16,-16,20,16),combe=(-10,-10,12,10),carillon=(-10,-10,10,10),port=(-66,-45,66,38),phare=(-9,-12,26,15),belvedere=(-14,-14,19,14))
def drect(p,b): return np.hypot(np.maximum(np.maximum(p['x']+b[0]-X,X-p['x']-b[2]),0),np.maximum(np.maximum(p['y']+b[1]-Y,Y-p['y']-b[3]),0))
val=dict(cornes=.34,lac=.52,vents=.20,plaques=.24,roi=.62,combe=1.05,geants=.60)
for k,e in enumerate(L['enc']):
    M=enc==k+1;v=val[e['id']];g=np.clip(v*1.25+.55*(n2*.6+n1*.5)-.10,0,1.);F=np.where(M,g,F)
F*=1-sm(.85,1.35,sl);F*=sm(3.5,8.5,road);F*=sm(1.5,5,fence);F*=sm(2.5,9,h);F*=sm(2,14,dl);F[lake]=0
sav=np.exp(-(((X+2100)/1500)**2+((Y-1650)/1350)**2)**2);F*=1-.12*sav
for n,p in L['pads'].items(): F*=sm(1.5,9,drect(p,EMP[n]))
F=np.clip(F,0,1)
G=np.clip(.75+.25*n2,0,1)*(1-sm(.7,1.1,sl))*sm(3.4,6,road)*sm(2.2,6,h)*(1-F*.92);G[lake]=0
for n,p in L['pads'].items(): G*=.12+.88*sm(0,6,drect(p,EMP[n]))
wet=np.maximum(np.exp(-dl/16),np.exp(-np.maximum(ds,0)/14)*(h<8));acc=ni.zoom(np.load(W0+'isl/flow.npz')['acc'],2,order=1)[:N,:N];wet=np.maximum(wet,ni.gaussian_filter(sm(500,3000,acc),1.2)*.95*(h>1))
P=np.exp(-np.maximum(ds-10,0)/60)*(h>2.2)*(h<26)*(sl<.6)*sm(8,14,road)*np.clip(.35+.5*n2,0,1);P=np.maximum(P,np.exp(-dl/30)*np.clip(.1+.4*n1,0,1)*~lake*(sl<.5)*sm(8,14,road))
dry=np.clip(sav*.9+.25*n3*.5+(L and .0),0,1)
u8=lambda a:np.round(np.clip(a,0,1)*255).astype(np.uint8)
half=lambda a:a.reshape(1024,2,1024,2).mean((1,3))
q=np.round((h+80)/800*65535).astype(np.int64);d=q.copy();d[:,1:]-=q[:,:-1];d[1:,0]-=q[:-1,0];d=(d&0xffff).astype(np.uint16);raw=(d>>8).astype(np.uint8).tobytes()+(d&255).astype(np.uint8).tobytes()
open(OUT+'data/relief.bin','wb').write(zlib.compress(raw,9))
bio=np.stack([u8(half(F)),u8(half(G)),u8(half(wet)),u8(half(P)),u8(half(dry))]);
def filt(a): b=a.astype(np.int16).copy();b[...,1:]-=a[...,:-1].astype(np.int16);return (b&255).astype(np.uint8)
open(OUT+'data/biomes.bin','wb').write(zlib.compress(filt(bio).tobytes()+filt(u8(road/32)[None])[0].tobytes(),9))
r1=lambda a:[round(float(v),1) for v in a]
for n,p in L['pads'].items(): p['b']=list(EMP[n])
lay=dict(roads=[dict(n=n,p=[r1((*p,z)) for p,z in zip(r,rz)]) for r,rz,n in zip(L['roads'],L['rz'],L['noms'])],enc=[dict(id=e['id'],n=e['n'],x=e['x'],y=e['y'],gate=int(e['gate']),gates=[int(g) for g in e['gates']],vide=e['vide'],pts=[r1(p) for p in e['pts']]) for e in L['enc']],lakes=L['lakes'],pads=L['pads'])
# contours des lacs : grille d'eau 8 m
LW=[]
for l in L['lakes']:
    M=ni.binary_dilation(L['keep']&(h<l['level']+.0)&(np.hypot(X-l['x'],Y-l['y'])<l['r']),iterations=4)[::4,::4];p=np.argwhere(M);LW.append([[int(a),int(b)] for a,b in p])
    # lignes compactes [ligne,debut,longueur]
    rows=[]
    for i in np.unique(p[:,0]):
        c=np.sort(p[p[:,0]==i][:,1]);s=np.split(c,np.flatnonzero(np.diff(c)>1)+1);rows+=[[int(i),int(k[0]),len(k)] for k in s]
    l['cells']=rows
json.dump(lay,open(OUT+'data/plan.json','w'),separators=(',',':'))
# riviere du cirque -> gorge : chemin d'ecoulement
rec=np.load(W0+'isl/flow.npz')['rec'];hs=h.reshape(1024,2,1024,2).min((1,3))
def riv(x,y,n=600):
    c=int((y+W/2)/8)*1024+int((x+W/2)/8);p=[]
    for _ in range(n):
        p.append((c%1024*8-W/2+4,c//1024*8-W/2+4));c=rec[c]
        if c<0 or h[(c//1024)*2,(c%1024)*2]<.4: break
    p=np.array(p,float);p=ni.gaussian_filter1d(p,2.,axis=0,mode='nearest');z=ni.map_coordinates(ni.gaussian_filter(h,1),[(p[:,1]+W/2)/m,(p[:,0]+W/2)/m],order=1);z=np.minimum.accumulate(z);return [r1((*a,b)) for a,b in zip(p,z)]
lay['rivers']=[riv(1760,800),riv(1900,-1050,140),riv(-300,-300,170),riv(-520,-1950,200)]
json.dump(lay,open(OUT+'data/plan.json','w'),separators=(',',':'))
print('foret',(F>.4).sum()*16/1e6,'km2',[len(r) for r in lay['rivers']],[r[-1][2] for r in lay['rivers']],[r[0][2] for r in lay['rivers']])
# carte du visiteur (style papier)
s=np.clip(.72+(-gx-gy)*.32,.35,1.15);c=np.zeros((N,N,3));c[:]=[.80,.76,.60];g=np.array([.52,.62,.40]);c=c*(1-F[...,None]*.85)+g*F[...,None]*.85;t=sm(.8,1.5,sl)[...,None];c=c*(1-t)+np.array([.66,.58,.48])*t;c*=s[...,None]
ct=np.abs(((ni.gaussian_filter(h,2)/50)%1)-.5)>.5-np.clip(sl*m/50*.9,.01,.12);c[ct&(h>5)]*=.86;w=(h<0)|lake;dsea=ni.distance_transform_edt(h<0)*m;c[w]=[.52,.68,.70];c[h<0]=np.stack([.45+.12*np.exp(-dsea/220)[h<0],.62+.10*np.exp(-dsea/220)[h<0],.68+.05*np.exp(-dsea/220)[h<0]],-1);e=ni.binary_dilation(w)&~w;c[e]=[.25,.30,.28];c*=(1+.03*n2)[...,None]
im=Image.fromarray(u8(c));dr=ImageDraw.Draw(im);Q=lambda q:((q[0]+W/2)/m,(q[1]+W/2)/m)
for r in L['roads']: dr.line([Q(p) for p in r],fill=(120,70,45),width=7,joint='curve')
for r in L['roads']: dr.line([Q(p) for p in r],fill=(245,232,200),width=4,joint='curve')
for e in L['enc']: p=[Q(a) for a in e['pts']];dr.line(p+p[:2],fill=(150,35,25),width=4)
im.save(OUT+'tex/carte.jpg',quality=86)
