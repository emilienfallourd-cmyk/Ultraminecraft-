// Image finale : occlusion ambiante, eau, rayons, halo, étalonnage « pellicule »
import * as THREE from 'three';
import { G, Q, COMMUN, TAILLE, DEMI, clamp } from './base.js';
import { Passe } from './ciel.js';
const RECON = /* glsl */`uniform highp sampler2D uProf;uniform mat4 uInvP,uInvV;uniform vec2 uPF;
float lin(float z){return uPF.x*uPF.y/(uPF.y-z*(uPF.y-uPF.x));}
vec3 posVue(vec2 u,float z){vec4 p=uInvP*vec4(u*2.-1.,z*2.-1.,1.);return p.xyz/p.w;}`;
export class Post {
  constructor(r, cam) {
    this.r = r; this.cam = cam; const cu = this.cu = { uProf: { value: null }, uInvP: { value: cam.projectionMatrixInverse }, uInvV: { value: cam.matrixWorld }, uP: { value: cam.projectionMatrix }, uV: { value: cam.matrixWorldInverse }, uPF: { value: new THREE.Vector2(cam.near, cam.far) }, uTaille: { value: new THREE.Vector2() } };
    this.ao = new Passe(/* glsl */`precision highp float;varying vec2 vUv;uniform vec2 uTaille;uniform mat4 uP;${RECON}
      void main(){float z=textureLod(uProf,vUv,0.).r;if(z>=1.){gl_FragColor=vec4(1.);return;}vec3 p=posVue(vUv,z);if(-p.z>260.){gl_FragColor=vec4(1.);return;}vec2 e=1./uTaille;vec3 a=posVue(vUv+vec2(e.x,0.),textureLod(uProf,vUv+vec2(e.x,0.),0.).r)-p,b=p-posVue(vUv-vec2(e.x,0.),textureLod(uProf,vUv-vec2(e.x,0.),0.).r),c=posVue(vUv+vec2(0.,e.y),textureLod(uProf,vUv+vec2(0.,e.y),0.).r)-p,d=p-posVue(vUv-vec2(0.,e.y),textureLod(uProf,vUv-vec2(0.,e.y),0.).r);
        vec3 n=normalize(cross(abs(a.z)<abs(b.z)?a:b,abs(c.z)<abs(d.z)?c:d));float R=clamp(-p.z*.045,.35,2.6);float rp=min(R*uP[1][1]*.5/-p.z,.16);float j=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));float s=0.;const int N=10;
        for(int i=0;i<N;i++){float t=(float(i)+.5)/float(N),an=(float(i)+j)*2.399963;vec2 u=vUv+vec2(cos(an)*uTaille.y/uTaille.x,sin(an))*rp*(t*t*.9+.06);vec3 q=posVue(u,textureLod(uProf,u,0.).r)-p;float l=length(q);s+=max(dot(q/l,n)-.10,0.)*smoothstep(R*1.6,R*.35,l);}
        gl_FragColor=vec4(clamp(1.-s*2.1/float(N),0.,1.),0.,0.,1.);}`, cu);
    this.eau = new Passe(/* glsl */`precision highp float;varying vec2 vUv;${COMMUN}uniform sampler2D uImg,uAO;uniform highp sampler2D uLacs;uniform vec2 uTaille;uniform mat4 uP,uV;uniform float uAct;${RECON}
      vec3 vagues(vec2 p,float d,float mer){vec2 g=vec2(0.);float am=mix(.042,.34,mer)*(1.+uPluie*.5),f=mix(.055,.021,mer);vec2 dr=normalize(uVent.xy);float t=uTemps;
        for(int i=0;i<4;i++){float s=float(i);vec2 w=mat2(cos(s*1.1),sin(s*1.1),-sin(s*1.1),cos(s*1.1))*dr;vec2 u=p*f+w*t*f*(1.1+s*.45);vec2 h=texture2D(uBruit,u).xy-texture2D(uBruit,u+vec2(.0043,0.)).xy;vec2 k=vec2(texture2D(uBruit,u).x-texture2D(uBruit,u+vec2(.0045,0.)).x,texture2D(uBruit,u).x-texture2D(uBruit,u+vec2(0.,.0045)).x);g+=k*am*22.*smoothstep(2600.*exp2(-s*1.4),180.*exp2(-s*1.2),d);f*=2.35;am*=.62;}
        if(uPluie>.02&&d<40.){vec2 c=p*2.2,i=floor(c);vec2 o=h22(i);float a=fract(t*1.3+o.x);vec2 r=fract(c)-.5-(o-.5)*.4;float l=length(r);g+=normalize(r+1e-4)*sin((l-a*.5)*40.)*exp(-abs(l-a*.5)*22.)*(1.-a)*.35*uPluie;}
        return normalize(vec3(g.x,1.,g.y));}
      float D_(float n,float a){float d=n*n*(a*a-1.)+1.;return a*a/(3.14159*d*d);}
      void main(){vec4 im=texture2D(uImg,vUv);vec3 c=im.rgb;float z=textureLod(uProf,vUv,0.).r;vec3 pv=posVue(vUv,z);${Q.ao ? 'if(z<1.){vec2 e=1.5/uTaille*2.;float zz=lin(z),s=0.,w=0.;for(int y=-1;y<2;y++)for(int x=-1;x<2;x++){vec2 u=vUv+vec2(x,y)*e;float k=exp(-abs(lin(textureLod(uProf,u,0.).r)-zz)/zz*40.);s+=texture2D(uAO,u).r*k;w+=k;}s/=max(w,.001);c*=mix(1.,s,smoothstep(260.,120.,zz)*.85);}' : ''}
        vec3 w=(uInvV*vec4(pv,1.)).xyz,o=uCam,v=w-o;float dS=z>=1.?1e6:length(v);v=normalize(v);
        float best=1e6,niv=0.;if(uAct>.5&&v.y<-1e-4){float t=-o.y/v.y;if(o.y>0.&&t<dS&&t<16000.){vec2 q=o.xz+v.xz*t;best=t;}
          float NV[3];NV[0]=23.72;NV[1]=30.89;NV[2]=72.35;for(int i=0;i<3;i++){float tl=(NV[i]-o.y)/v.y;if(o.y>NV[i]&&tl<dS&&tl<best){vec2 q=o.xz+v.xz*tl;vec2 u=(q+${DEMI}.)/${TAILLE}.;if(u.x>0.&&u.y>0.&&u.x<1.&&u.y<1.&&abs(textureLod(uLacs,u,0.).r-NV[i])<.1){best=tl;niv=NV[i];}}}}
        if(best<1e5){vec3 p=o+v*best;float mer=niv<1.?1.:0.;float d=best;vec3 n=vagues(p.xz,d,mer);float fo=dS-d;float ep=z>=1.?60.:min(fo,p.y-w.y>0.?(p.y-w.y)*6.:fo);float pr=mer>.5?max(-relief(p.xz),0.):max(p.y-relief(p.xz),0.);
          // réfraction
          vec2 ru=vUv+(uV*vec4(n.x,0.,n.z,0.)).xy*min(ep*.09,.35)/max(d*.22,1.)*vec2(uTaille.y/uTaille.x,1.);float zr=textureLod(uProf,ru,0.).r;vec3 wr=(uInvV*vec4(posVue(ru,zr),1.)).xyz;if(wr.y>p.y-.02){ru=vUv;wr=w;}float e2=max(dot(wr-o,v)-d,0.);if(z>=1.)e2=80.;
          vec3 fd=texture2D(uImg,ru).rgb;vec3 abso=mer>.5?vec3(.36,.075,.052):vec3(.55,.24,.34);vec3 tr=exp(-abso*(e2+max(p.y-wr.y,0.)*.8));vec3 amb=textureLod(uEnvEq,vec2(.25,.93),3.).rgb*.9;float om=ombreMonde(p);vec3 Lt=uCouleurSoleil*max(uVersSoleil.y,0.)*om;
          vec3 dif=(mer>.5?vec3(.012,.075,.085):vec3(.028,.042,.022))*(amb*1.4+Lt*1.1);float cau=0.;if(d<120.){vec2 q=wr.xz*.35;float a=texture2D(uBruit,q*.5+uTemps*.021).r,b=texture2D(uBruit,q*.5-uTemps*.017+.4).r;cau=pow(1.-abs(a-b)*3.2,6.)*exp(-(p.y-wr.y)*.5)*om;}
          vec3 sous=fd*(1.+cau*1.1)*tr+dif*(1.-tr);
          vec3 r=reflect(v,n);r.y=abs(r.y);r=normalize(r);float nv=max(dot(-v,n),.02);float fr=.02+.98*pow(1.-nv,5.)/(1.+.8*smoothstep(200.,3000.,d));vec3 re=textureLod(uEnvEq,eqUV(normalize(vec3(r.x,max(r.y,.02),r.z))),smoothstep(100.,3000.,d)*1.5).rgb;
          ${Q.ssr ? /* glsl */`{vec3 a=(uV*vec4(p,1.)).xyz,b=normalize((uV*vec4(r,0.)).xyz);float st=max(d*.02,.25),t=st;float j=.6+.8*h21(gl_FragCoord.xy);t*=j;vec2 hit=vec2(-1.);for(int i=0;i<34;i++){vec3 q=a+b*t;vec4 k=uP*vec4(q,1.);vec2 u=k.xy/k.w*.5+.5;if(k.w<=0.||u.x<0.||u.x>1.||u.y<0.||u.y>1.)break;float zs=textureLod(uProf,u,0.).r;float dz=-q.z-lin(zs);if(dz>0.&&zs<1.){if(dz<st*2.5+t*.12){hit=u;}break;}st*=1.13;t+=st;}
            if(hit.x>=0.){float f=smoothstep(0.,.08,hit.x)*smoothstep(1.,.92,hit.x)*smoothstep(1.,.9,hit.y);re=mix(re,texture2D(uImg,hit).rgb,f);}}` : ''}
          vec3 h=normalize(uVersSoleil-v);float ro=mix(.035,.16,smoothstep(50.,3500.,d));float sp=D_(max(dot(n,h),0.),ro)*.25/max(nv,.1);vec3 so=uCouleurSoleil*min(sp,180.)*(.02+.98*pow(1.-max(dot(h,-v),0.),5.))*om*max(uVersSoleil.y+.05,0.)*3.14;
          vec3 e=mix(sous,re,fr)+so;
          // écume : rivage + moutons
          float br=texture2D(uBruit,p.xz*.045+uTemps*.012).g,br2=texture2D(uBruit,p.xz*.17-uTemps*.02).b;float riv=0.;if(mer>.5){float ph=sin(pr*2.4+uTemps*.85+br*5.)*.5+.5;riv=smoothstep(2.1,.05,pr)*smoothstep(.42,.75,br2*.6+ph*.55)+smoothstep(.35,.0,pr)*.7;float mo=texture2D(uBruit,p.xz*.0042+uVent.xy*uTemps*.004).g;riv+=smoothstep(.66,.80,mo)*smoothstep(.55,.75,br2)*.5*(.4+uVent.z);}else riv=smoothstep(.22,.0,pr)*.35*smoothstep(.4,.7,br2);
          riv=clamp(riv,0.,1.)*smoothstep(1800.,300.,d);e=mix(e,vec3(.72)*(Lt*.32+amb*.55),riv*.85);e=mix(c,e,smoothstep(0.,.10,e2+.0+max(d-30.,0.)*.02));c=brumeAir(e,p);}
        if(uCam.y<uAct*0.-.02){float d=min(dS,60.);vec3 tr=exp(-vec3(.30,.07,.05)*d);c=c*tr+vec3(.01,.06,.075)*uCouleurSoleil*(1.-tr);}
        gl_FragColor=vec4(max(c,vec3(0.)),z>=1.&&best>1e5?1.:0.);}`, { ...G, ...cu, uLacs: G.uLacs, uImg: { value: null }, uAO: { value: null }, uAct: { value: 1 } });
    this.brillant = new Passe(`precision highp float;varying vec2 vUv;uniform sampler2D uImg;uniform vec2 uPx;uniform float uS;void main(){vec3 s=vec3(0.);float w=0.;for(int y=0;y<2;y++)for(int x=0;x<2;x++){vec3 c=min(texture2D(uImg,vUv+(vec2(x,y)-.5)*uPx).rgb,vec3(60.));float k=1./(1.+dot(c,vec3(.3,.6,.1)));s+=c*k;w+=k;}s/=w;float l=max(s.r,max(s.g,s.b));gl_FragColor=vec4(s*smoothstep(uS*.5,uS*2.2,l),1.);}`, { uImg: { value: null }, uPx: { value: new THREE.Vector2() }, uS: { value: 1 } });
    this.bas = new Passe(`precision highp float;varying vec2 vUv;uniform sampler2D uImg;uniform vec2 uPx;void main(){vec4 s=texture2D(uImg,vUv)*4.;s+=texture2D(uImg,vUv+uPx)+texture2D(uImg,vUv-uPx)+texture2D(uImg,vUv+vec2(uPx.x,-uPx.y))+texture2D(uImg,vUv+vec2(-uPx.x,uPx.y));gl_FragColor=s/8.;}`, { uImg: { value: null }, uPx: { value: new THREE.Vector2() } });
    this.haut = new Passe(`precision highp float;varying vec2 vUv;uniform sampler2D uImg;uniform vec2 uPx;void main(){vec4 s=vec4(0.);s+=texture2D(uImg,vUv+vec2(-2.,0.)*uPx)+texture2D(uImg,vUv+vec2(2.,0.)*uPx)+texture2D(uImg,vUv+vec2(0.,2.)*uPx)+texture2D(uImg,vUv+vec2(0.,-2.)*uPx);s+=2.*(texture2D(uImg,vUv+vec2(-1.,1.)*uPx)+texture2D(uImg,vUv+vec2(1.,1.)*uPx)+texture2D(uImg,vUv+vec2(-1.,-1.)*uPx)+texture2D(uImg,vUv+vec2(1.,-1.)*uPx));gl_FragColor=vec4(s.rgb/12.,1.);}`, { uImg: { value: null }, uPx: { value: new THREE.Vector2() } }, { blending: THREE.AdditiveBlending, transparent: true });
    this.rayons = new Passe(/* glsl */`precision highp float;varying vec2 vUv;uniform sampler2D uImg;uniform vec3 uSE;uniform vec2 uTaille;void main(){vec2 d=(uSE.xy-vUv);float L=length(d*vec2(uTaille.x/uTaille.y,1.));d*=min(1.,.75/max(L,.001));float j=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));vec3 s=vec3(0.);for(int i=0;i<20;i++){float t=(float(i)+j)/20.;vec4 c=texture2D(uImg,vUv+d*t);s+=min(c.rgb,vec3(14.))*c.a*(1.-t*.55);}gl_FragColor=vec4(s/20.*exp(-L*1.9)*uSE.z,1.);}`, { uImg: { value: null }, uSE: { value: new THREE.Vector3() }, uTaille: cu.uTaille });
    this.fin = new Passe(/* glsl */`precision highp float;varying vec2 vUv;uniform sampler2D uImg,uBl,uRa;uniform vec2 uPx;uniform float uExp,uT,uGrain,uBlK,uVig,uDanger,uJum,uGoutte;uniform vec4 uFondu;
      vec3 agx(vec3 v){const mat3 A=mat3(.842479062253094,.0423282422610123,.0423756549057051,.0784335999999992,.878468636469772,.0784336,.0792237451477643,.0791661274605434,.879142973793104);v=A*v;v=clamp(log2(max(v,1e-10)),-12.47393,4.026069);v=(v+12.47393)/16.5;vec3 x=v,x2=x*x,x4=x2*x2;return 15.5*x4*x2-40.14*x4*x+31.96*x4-6.868*x2*x+.4298*x2+.1191*x-.00232;}
      vec3 agxE(vec3 v){const mat3 I=mat3(1.19687900512017,-.0528968517574562,-.0529716355144438,-.0980208811401368,1.15190312990417,-.0980434501171241,-.0990297440797205,-.0989611768448433,1.15107367264116);v=I*v;return v;}
      vec3 ech(vec2 u){return texture2D(uImg,u).rgb;}
      vec3 lisse(vec2 u){vec3 m=ech(u);vec3 a=ech(u+vec2(-1.,-1.)*uPx),b=ech(u+vec2(1.,-1.)*uPx),c=ech(u+vec2(-1.,1.)*uPx),d=ech(u+vec2(1.,1.)*uPx);const vec3 L=vec3(.3,.59,.11);
        #define TL(x) (dot(x,L)/(1.+dot(x,L)))
        float la=TL(a),lb=TL(b),lc=TL(c),ld=TL(d),lm=TL(m);float mi=min(lm,min(min(la,lb),min(lc,ld))),ma=max(lm,max(max(la,lb),max(lc,ld)));if(ma-mi<max(.03,ma*.09))return m;vec2 g=vec2(-((la+lb)-(lc+ld)),((la+lc)-(lb+ld)));float r=max((la+lb+lc+ld)*.03125,.0078);g=clamp(g/(min(abs(g.x),abs(g.y))+r),-8.,8.)*uPx;vec3 A=.5*(ech(u+g*-.1667)+ech(u+g*.1667));vec3 B=A*.5+.25*(ech(u-g*.5)+ech(u+g*.5));float lB=TL(B);return lB<mi||lB>ma?A:B;}
      void main(){vec2 u=vUv;if(uGoutte>.01){vec2 g=u*vec2(uPx.y/uPx.x,1.)*9.;vec2 i=floor(g);vec2 h=fract(sin(vec2(dot(i,vec2(127.1,311.7)),dot(i,vec2(269.5,183.3))))*43758.5);float a=fract(uT*.22+h.x);vec2 f=fract(g)-.25-h*.5;float l=length(f*vec2(1.,.8));u+=f*smoothstep(.11*h.y,.0,l)*(1.-a)*.35*step(.55,h.x)*uGoutte;}
        vec3 c=lisse(u);vec2 q=vUv-.5;float r2=dot(q,q);if(uJum<.5){c.r=mix(c.r,ech(u+q*r2*.006).r,.8);c.b=mix(c.b,ech(u-q*r2*.006).b,.8);}
        c+=texture2D(uBl,u).rgb*uBlK+texture2D(uRa,u).rgb;c*=uExp;
        // étalonnage chaud, noirs légèrement verts, comme une pellicule de 1993
        c=agx(c);float l=dot(c,vec3(.2126,.7152,.0722));c=l+(c-l)*1.20;c=pow(max(c,0.),vec3(1.22))*vec3(1.06,1.045,1.02);c+=vec3(.000,.0035,.002)*(1.-l);c=mix(c,c*vec3(1.03,1.,.95),smoothstep(.3,.9,l));c=clamp(agxE(c),0.,1.);
        float v=1.-uVig*smoothstep(.12,.75,r2*1.5);c*=v;c=mix(c,vec3(.35,.02,.01)*l*2.,uDanger*smoothstep(.10,.6,r2*1.6));
        if(uJum>.5){vec2 p=q*vec2(uPx.y/uPx.x,1.);float a=min(length(p-vec2(.23,0.)),length(p+vec2(.23,0.)));c*=smoothstep(.47,.43,a);}
        float n=fract(sin(dot(gl_FragCoord.xy+fract(uT)*61.,vec2(12.9898,78.233)))*43758.5453)-.5;c+=n*(uGrain*(1.-l*.6)+.004);c=mix(c,uFondu.rgb,uFondu.a);gl_FragColor=vec4(c,1.);}`, { uImg: { value: null }, uBl: { value: null }, uRa: { value: null }, uPx: { value: new THREE.Vector2() }, uExp: { value: 1 }, uT: { value: 0 }, uGrain: { value: .035 }, uBlK: { value: .10 }, uVig: { value: .32 }, uDanger: { value: 0 }, uJum: { value: 0 }, uGoutte: { value: 0 }, uFondu: { value: new THREE.Vector4(0, 0, 0, 0) } });
    this.expo = 1; this.cible = 1; this.borne = 1;
    this.mesure = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, depthBuffer: false }); this.lum = new Passe(`precision highp float;varying vec2 vUv;uniform sampler2D uImg;void main(){float s=0.;for(int y=0;y<6;y++)for(int x=0;x<6;x++){vec3 c=textureLod(uImg,vUv+(vec2(x,y)/6.-.417)*.25,0.).rgb;s+=log2(max(dot(c,vec3(.25,.6,.15)),1e-4));}gl_FragColor=vec4(s/36.,0.,0.,1.);}`, { uImg: { value: null } });
    this.tampon = new Float32Array(64); this.n = 0; this.lecture = false; this.taille(innerWidth, innerHeight);
  }
  taille(w, h, k = 1) {
    this.lib(); const p = Math.min(devicePixelRatio || 1, Q.dprMax) * Q.echelle * k, W = Math.max(2, w * p | 0), H = Math.max(2, h * p | 0), h2 = (a, b, o) => new THREE.WebGLRenderTarget(Math.max(1, a | 0), Math.max(1, b | 0), { type: THREE.HalfFloatType, depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, ...o });
    const d = new THREE.DepthTexture(W, H, THREE.UnsignedIntType); d.format = THREE.DepthFormat; this.scene = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, samples: Q.msaa, depthTexture: d, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter }); this.W = W; this.H = H;
    this.rEau = h2(W, H); if (Q.ao) this.rAO = h2(W / 2, H / 2, { type: THREE.UnsignedByteType }); this.rBl = []; let a = W / 2, b = H / 2; for (let i = 0; i < 6 && b > 6; i++) { this.rBl.push(h2(a, b)); a /= 2; b /= 2; } this.rRa = h2(Q.rayons ? W / 4 : 2, Q.rayons ? H / 4 : 2);
    this.cu.uProf.value = d; this.cu.uTaille.value.set(W, H); this.fin.u.uPx.value.set(1 / W, 1 / H); this.r.setPixelRatio(1); this.r.setSize(W, H, false);
  }
  lib() { for (const t of [this.scene, this.rEau, this.rAO, this.rRa, ...this.rBl || []]) t?.dispose(); }
  rend(scene, dt) {
    const r = this.r, c = this.cam, f = this.fin.u; this.cu.uPF.value.set(c.near, c.far); r.setRenderTarget(this.scene); r.render(scene, c);
    if (Q.ao) { this.ao.rend(r, this.rAO); this.eau.u.uAO.value = this.rAO.texture; } this.eau.u.uImg.value = this.scene.texture; this.eau.rend(r, this.rEau);
    let src = this.rEau.texture, w = this.W, h = this.H; const ex = this.expo; this.brillant.u.uS.value = 1.6 / ex; this.rBl.forEach((t, i) => { const p = i ? this.bas : this.brillant; p.u.uImg.value = src; p.u.uPx.value.set((i ? .75 : 1) / w, (i ? .75 : 1) / h); p.rend(r, t); src = t.texture; w = t.width; h = t.height; });
    const ac = r.autoClear; r.autoClear = false; for (let i = this.rBl.length - 1; i > 0; i--) { const t = this.rBl[i]; this.haut.u.uImg.value = t.texture; this.haut.u.uPx.value.set(1 / t.width, 1 / t.height); this.haut.rend(r, this.rBl[i - 1]); } r.autoClear = ac;
    if (Q.rayons) { const s = G.uVersSoleil.value.clone().multiplyScalar(5000).add(c.position).project(c), dv = c.getWorldDirection(new THREE.Vector3()).dot(G.uVersSoleil.value); this.rayons.u.uSE.value.set(s.x * .5 + .5, s.y * .5 + .5, dv > .15 ? clamp((dv - .15) * 1.6) * .055 * G.uJour.value : 0); this.rayons.u.uImg.value = this.rBl[0] ? this.rEau.texture : null; this.rayons.rend(r, this.rRa); }
    // exposition automatique, douce
    if (++this.n % 12 === 1 && !this.lecture) { this.lum.u.uImg.value = this.rEau.texture; this.lum.rend(r, this.mesure); this.lecture = true; const b = new Uint16Array(64); r.readRenderTargetPixelsAsync(this.mesure, 0, 0, 4, 4, b).then(() => { let s = 0, w = 0; for (let i = 0; i < 16; i++) { const k = (i % 4 % 3 ? 2 : 1) * ((i >> 2) % 3 ? 2 : 1); s += THREE.DataUtils.fromHalfFloat(b[i * 4]) * k; w += k; } const L = 2 ** (s / w); this.moy = L; this.cible = clamp(.235 / Math.max(L, .0004) ** .80, .05, G.uJour.value > .9 ? .62 + 1.1 * this.borne : 15); this.lecture = false; if (this.saut) { this.expo = this.cible; this.saut = false; } }).catch(() => { this.lecture = false; }); }
    this.expo += (this.cible - this.expo) * (1 - Math.exp(-dt * (this.cible < this.expo ? 2.2 : 1.1)));
    f.uImg.value = this.rEau.texture; f.uBl.value = this.rBl[0].texture; f.uRa.value = this.rRa.texture; f.uExp.value = this.expo; f.uT.value = G.uTemps.value % 100; r.setRenderTarget(null); this.fin.rend(r, null);
  }
}
