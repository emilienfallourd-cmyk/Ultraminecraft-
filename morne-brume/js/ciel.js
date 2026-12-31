// Ciel HDR calculé en continu : diffusion atmosphérique, nuages volumétriques, éclairage d'ambiance (PMREM), ombres du relief
import * as THREE from 'three';
import { G, Q, TAILLE, DEMI, COMMUN, clamp, smooth, lerp, alea } from './base.js';
const VS = 'varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position.xy,0.,1.);}';
const tri = new THREE.BufferGeometry(); tri.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3)); tri.setAttribute('uv', new THREE.Float32BufferAttribute([0, 0, 2, 0, 0, 2], 2));
export class Passe { // triangle plein écran
  constructor(fs, u = {}, o = {}) { this.m = new THREE.ShaderMaterial({ vertexShader: VS, fragmentShader: fs, uniforms: u, depthTest: false, depthWrite: false, ...o }); this.s = new THREE.Scene(); const q = new THREE.Mesh(tri, this.m); q.frustumCulled = false; this.s.add(q); this.u = this.m.uniforms; }
  rend(r, cible) { r.setRenderTarget(cible); r.render(this.s, Passe.cam); }
}
Passe.cam = new THREE.Camera();
// atmosphère : intégration simple, partagée entre JS (couleur du soleil) et GLSL
const ATM = /* glsl */`
const float RT=6371.,RA=6451.; const vec3 BR=vec3(5.8e-3,13.5e-3,33.1e-3); const float BM=5.5e-3; const vec3 BO=vec3(.65e-3,1.88e-3,.085e-3);
float bord(vec3 o,vec3 d,float R){float b=dot(o,d);return -b+sqrt(max(b*b-dot(o,o)+R*R,0.));}
vec3 prof(vec3 p,vec3 d){float L=bord(p,d,RA),r=length(p),mu=dot(p,d)/r;float h=0.;vec3 s=vec3(0.);const int n=6;for(int i=0;i<n;i++){float t=(float(i)+.5)/float(n);t*=t;vec3 q=p+d*L*t;float dt=L*2.*sqrt(t)/float(n);float a=max(length(q)-RT,0.);s+=(BR*exp(-a/8.)+BM*1.1*exp(-a/1.2)+BO*max(1.-abs(a-25.)/15.,0.))*dt;}
 float ter=mu<0.&&r*r*(1.-mu*mu)<RT*RT?smoothstep(0.,-.08,mu+sqrt(max(1.-RT*RT/(r*r),0.))):0.;return s+ter*8.;}
vec3 atmos(vec3 d,vec3 sol,float E){vec3 o=vec3(0.,RT+.12,0.);float L=bord(o,d,RA);if(d.y<0.)L=min(L,60.);vec3 so=vec3(0.),r=vec3(0.),m=vec3(0.);const int n=14;float pt=0.;
 for(int i=0;i<n;i++){float t=pow((float(i)+1.)/float(n),2.2)*L;float dt=t-pt;vec3 p=o+d*(pt+dt*.5);pt=t;float a=max(length(p)-RT,0.);float dr=exp(-a/8.)*dt,dm=exp(-a/1.2)*dt;so+=BR*dr*.5+BM*1.1*dm*.5+BO*max(1.-abs(a-25.)/15.,0.)*dt*.5;vec3 tr=exp(-so-prof(p,sol));so+=BR*dr*.5+BM*1.1*dm*.5+BO*max(1.-abs(a-25.)/15.,0.)*dt*.5;r+=tr*dr;m+=tr*dm;}
 float mu=dot(d,sol),g=.78;float pr=.0596831*(1.+mu*mu),pm=.1193662*(1.-g*g)*(1.+mu*mu)/((2.+g*g)*pow(1.+g*g-2.*g*mu,1.5));
 vec3 mult=(r*BR+m*BM)*.030*(1.+so*.25);return E*(r*BR*pr+m*BM*pm+mult);}
`;
export function transmission(y) { // couleur du soleil pour un sinus d'élévation y
  const RT = 6371, RA = 6451, BR = [5.8e-3, 13.5e-3, 33.1e-3], BO = [.65e-3, 1.88e-3, .085e-3], o = RT + .12, L = -o * y + Math.sqrt(Math.max(o * o * y * y - o * o + RA * RA, 0)), s = [0, 0, 0], n = 24;
  for (let i = 0; i < n; i++) { let t = (i + .5) / n; t *= t; const dt = L * 2 * Math.sqrt(t) / n, l = L * t, a = Math.max(Math.sqrt(o * o + l * l + 2 * o * l * y) - RT, 0); for (let c = 0; c < 3; c++) s[c] += (BR[c] * Math.exp(-a / 8) + 5.5e-3 * 1.1 * Math.exp(-a / 1.2) + BO[c] * Math.max(1 - Math.abs(a - 25) / 15, 0)) * dt; }
  const h = smooth(-.012, .012, y); return s.map(v => Math.exp(-v) * h);
}
const bruit3D = () => { // Perlin-Worley périodique 64³
  const n = 64, d = new Uint8Array(n ** 3), r = alea(11), G_ = [4, 8, 16].map(k => { const P = new Float32Array(k ** 3 * 3); for (let i = 0; i < P.length; i++) P[i] = r(); return [k, P]; }), V = [4, 8, 16].map(k => { const P = new Float32Array(k ** 3); for (let i = 0; i < P.length; i++) P[i] = r(); return [k, P]; });
  for (let z = 0, i = 0; z < n; z++) for (let y = 0; y < n; y++) for (let x = 0; x < n; x++, i++) {
    let w = 0, aw = .625, p = 0, ap = .5;
    for (const [k, P] of G_) { const fx = x / n * k, fy = y / n * k, fz = z / n * k, ix = fx | 0, iy = fy | 0, iz = fz | 0; let m = 9; for (let c = -1; c < 2; c++) for (let b = -1; b < 2; b++) for (let a = -1; a < 2; a++) { const q = (((iz + c + k) % k * k + (iy + b + k) % k) * k + (ix + a + k) % k) * 3, dx = ix + a + P[q] - fx, dy = iy + b + P[q + 1] - fy, dz = iz + c + P[q + 2] - fz, e = dx * dx + dy * dy + dz * dz; if (e < m) m = e; } w += aw * (1 - Math.min(Math.sqrt(m), 1)); aw *= .4; }
    for (const [k, P] of V) { const fx = x / n * k, fy = y / n * k, fz = z / n * k, ix = fx | 0, iy = fy | 0, iz = fz | 0, s = t => t * t * (3 - 2 * t), u = s(fx - ix), v = s(fy - iy), t = s(fz - iz), g = (a, b, c) => P[((iz + c) % k * k + (iy + b) % k) * k + (ix + a) % k]; p += ap * lerp(lerp(lerp(g(0, 0, 0), g(1, 0, 0), u), lerp(g(0, 1, 0), g(1, 1, 0), u), v), lerp(lerp(g(0, 0, 1), g(1, 0, 1), u), lerp(g(0, 1, 1), g(1, 1, 1), u), v), t); ap *= .5; }
    d[i] = clamp((p * 1.14 * .55 + w * .75) - .12) * 255;
  }
  const t = new THREE.Data3DTexture(d, n, n, n); t.format = THREE.RedFormat; t.minFilter = THREE.LinearFilter; t.magFilter = THREE.LinearFilter; t.wrapS = t.wrapT = t.wrapR = THREE.RepeatWrapping; t.unpackAlignment = 1; t.needsUpdate = true; return t;
};
const HEMI = 'vec3 dirH(vec2 u){float a=(u.x-.5)*6.2831853,e=u.y*u.y*1.5707963;float c=cos(e);return vec3(cos(a)*c,sin(e),sin(a)*c);}\nvec2 uvH(vec3 d){return vec2(atan(d.z,d.x)*.15915494+.5,sqrt(asin(clamp(d.y,0.,1.))*.63661977));}\n';
export class Ciel {
  constructor(rendu, scene) {
    this.r = rendu; this.scene = scene; const W = Q.ciel, Ht = W / 4; this.W = W; this.Ht = Ht;
    const rt = (w, h, o = {}) => new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, format: THREE.RGBAFormat, depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, wrapS: THREE.RepeatWrapping, ...o });
    this.C = [rt(W, Ht), rt(W, Ht), rt(W, Ht)]; this.env = rt(256, 128, { generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter }); this.env.texture.mapping = THREE.EquirectangularReflectionMapping;
    this.ombre = new THREE.WebGLRenderTarget(1024, 1024, { type: THREE.UnsignedByteType, format: THREE.RGBAFormat, depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter }); G.uOmbreMonde.value = this.ombre.texture; G.uEnvEq.value = this.env.texture;
    this.heure = 9; this.jour = 1; this.couvert = .42; this.temps = { cible: .42, pluie: 0 }; this.vitesse = 24 / (60 * 50); // 50 min par jour
    const u = this.u = { uSol: { value: new THREE.Vector3() }, uLune: { value: new THREE.Vector3() }, uE: { value: 20 }, uCouv: { value: .42 }, uDec: { value: new THREE.Vector3() }, uB3: { value: bruit3D() }, uLumNuage: { value: new THREE.Color() }, uNuit: { value: 0 }, uAmb: { value: new THREE.Color() }, uOrage: { value: 0 } };
    this.nuages = new Passe(/* glsl */`precision highp float;precision highp sampler3D;varying vec2 vUv;uniform vec3 uSol,uLune,uDec,uLumNuage,uAmb;uniform float uE,uCouv,uNuit,uOrage;uniform sampler3D uB3;${ATM}${HEMI}
      const float B0=900.,B1=2900.; float hg(float m,float g){return .0795775*(1.-g*g)/pow(1.+g*g-2.*g*m,1.5);}
      float dens(vec3 p,bool fin){float h=(p.y-B0)/(B1-B0);if(h<0.||h>1.)return 0.;vec3 q=p+uDec;float base=texture(uB3,q*vec3(.000155,.00021,.000155)).r*.72+texture(uB3,q*vec3(.00031,.00036,.00031)+.31).r*.28;float cov=texture(uB3,vec3(q.xz*.000021,.37).xzy).r;
        float type=smoothstep(.35,.75,cov);float g=smoothstep(0.,.10,h)*smoothstep(mix(.42,1.,type),mix(.12,.45,type),h);float c=uCouv+(cov-.5)*.9;float d=clamp((base*g-(1.-c)*.78)/max(c*.9,.08),0.,1.);
        if(d>0.&&fin){float e=texture(uB3,q*.00083).r*.6+texture(uB3,q*.0027).r*.4;d=clamp(d-(1.-e)*.62*(1.-d*.6),0.,1.);}return d*mix(.6,1.,h);}
      void main(){vec3 d=dirH(vUv);vec3 ciel=atmos(d,uSol,uE)+atmos(d,uLune,uE*.0011*uNuit)+vec3(.0011,.0016,.0032)*uNuit;ciel=mix(ciel,vec3(dot(ciel,vec3(.25,.5,.25)))*vec3(.92,.97,1.),uOrage*.75);
        vec3 lu=uSol.y>-.04?uSol:uLune;float t0=B0/max(d.y,.015),t1=B1/max(d.y,.015);t1=min(t1,t0+7500.);float n=float(${Q.pas}),dt=(t1-t0)/n;float j=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));
        float T=1.;vec3 L=vec3(0.);float mu=dot(d,lu);float ph=mix(hg(mu,.62),hg(mu,-.22),.38)+.9*pow(max(mu,0.),60.)*.12;float dm=0.,dw=0.;
        for(int i=0;i<${Q.pas};i++){float t=t0+(float(i)+j)*dt;vec3 p=d*t;float x=dens(p,true);if(x>.002){float s=0.,q=70.;vec3 l=p;for(int k=0;k<5;k++){l+=lu*q;s+=dens(l,k<2)*q;q*=1.85;}
            float h=clamp((p.y-B0)/(B1-B0),0.,1.);float od=s*.0065;float b=exp(-od)*.72+exp(-od*.24)*.34;float po=1.-.75*exp(-x*dt*.02-od*1.4);vec3 c=uLumNuage*(ph*b*po*7.4)+uAmb*(.42+.75*h);
            float a=1.-exp(-x*.0085*dt);L+=T*a*c;dm+=T*a*t;dw+=T*a;T*=1.-a;if(T<.02)break;}}
        T=mix(T,1.,.0);float di=dw>0.?dm/dw:0.;float br=exp(-di*.000042*(1.+uOrage*2.));vec3 c=mix(ciel,L+ciel*T,1.);c=mix(ciel,c,mix(1.,br,1.-T));
        // cirrus
        vec3 ci=d*(7200./max(d.y,.06));float f=texture(uB3,vec3(ci.x*.000011+uDec.x*.00001,ci.z*.00005,.1)).r*texture(uB3,vec3(ci.x*.00004,ci.z*.00013+.3,.6)).r;f=smoothstep(.22,.55,f)*smoothstep(.03,.25,d.y)*.22*(1.-uOrage);c+=uLumNuage*f*T*(.10+.55*hg(mu,.6));
        gl_FragColor=vec4(min(c,vec3(400.)),T);}`, u);
    this.fEnv = new Passe(/* glsl */`precision highp float;varying vec2 vUv;uniform sampler2D uA,uB;uniform float uM;uniform vec3 uSolA,uSolE,uVert;${HEMI}
      void main(){float a=(vUv.x-.5)*6.2831853,e=(vUv.y-.5)*3.14159265,c=cos(e);vec3 d=vec3(cos(a)*c,sin(e),sin(a)*c);vec3 h=d;h.y=max(h.y,.006);vec2 q=uvH(normalize(h));vec3 s=mix(textureLod(uA,q,0.).rgb,textureLod(uB,q,0.).rgb,uM);
        float g=smoothstep(.0,-.12,d.y);gl_FragColor=vec4(mix(s,uVert,g),1.);}`, { uA: { value: null }, uB: { value: null }, uM: { value: 0 }, uSolA: { value: new THREE.Vector3() }, uSolE: { value: new THREE.Color() }, uVert: { value: new THREE.Color() } });
    this.dome = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 32), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, depthTest: true, uniforms: { ...G, uA: this.fEnv.u.uA, uB: this.fEnv.u.uB, uM: this.fEnv.u.uM, uSol: u.uSol, uLune: u.uLune, uNuit: u.uNuit, uDisque: { value: new THREE.Color() }, uRot: { value: new THREE.Matrix3() } },
      vertexShader: 'varying vec3 vD;void main(){vD=position;vec4 p=projectionMatrix*vec4(mat3(viewMatrix)*position,1.);gl_Position=p.xyww;}',
      fragmentShader: /* glsl */`precision highp float;varying vec3 vD;${COMMUN}uniform sampler2D uA,uB;uniform float uM,uNuit;uniform vec3 uSol,uLune,uDisque;uniform mat3 uRot;${HEMI}
        float h31(vec3 p){p=fract(p*.1031);p+=dot(p,p.zyx+31.32);return fract((p.x+p.y)*p.z);}
        void main(){vec3 d=normalize(vD),h=d;h.y=max(h.y,.0004);vec2 q=uvH(normalize(h));vec2 dx=dFdx(q),dy=dFdy(q);if(abs(dx.x)>.5)dx=vec2(0.);if(abs(dy.x)>.5)dy=vec2(0.);vec2 px=vec2(1./${W}.,1./${Ht}.)*.85;vec4 s=vec4(0.);for(int i=0;i<4;i++){vec2 o=px*vec2(i<2?-1.:1.,(i==0||i==2)?-1.:1.)*(i==0||i==3?1.:.55);s+=mix(textureGrad(uA,q+o,dx,dy),textureGrad(uB,q+o,dx,dy),uM)*.25;}vec3 c=s.rgb;float T=s.a;
          float m=dot(d,uSol);c+=uDisque*T*T*(smoothstep(.999962,.999972,m)*60.+pow(max(m,0.),1800.)*1.2+pow(max(m,0.),220.)*.05);
          vec3 e=uRot*d;vec3 g=e*170.,i=floor(g);float r=h31(i);vec3 o=vec3(h31(i+7.),h31(i+13.),h31(i+23.))-.5;float st=step(.9925,r)*smoothstep(.30,.0,length(fract(g)-.5-o*.5));float mw=texture2D(uBruit,vec2(e.x*1.3,e.y*1.3+e.z)).r*exp(-pow(dot(e,normalize(vec3(.4,.6,-.7)))*3.2,2.));
          c+=uNuit*T*smoothstep(-.01,.2,d.y)*(st*vec3(.8,.9,1.1)*(.02+.28*pow(fract(r*917.),6.))+vec3(.0022,.0025,.0036)*mw*mw*3.);
          float ml=dot(d,uLune);if(ml>.9999){vec3 t1=normalize(cross(uLune,vec3(0.,1.,.01))),t2=cross(t1,uLune);vec2 k=vec2(dot(d,t1),dot(d,t2))/.0072;float rr=dot(k,k);if(rr<1.){vec3 n=t1*k.x+t2*k.y-uLune*sqrt(1.-rr);float cr=texture2D(uBruit,k*.16+.3).r*.6+texture2D(uBruit,k*.4+.1).g*.4;c+=T*vec3(.42,.42,.40)*(.35+cr)*smoothstep(1.,.93,rr)*(.3+uNuit)*.8;}}
          c+=uNuit*vec3(.02,.023,.028)*pow(max(ml,0.),900.)*T;
          float b=smoothstep(.02,.0,d.y);gl_FragColor=vec4(mix(c,cielFlou(d),b*.85),1.);}` }));
    this.dome.frustumCulled = false; this.dome.renderOrder = 900; scene.add(this.dome);
    this.fOmbre = new Passe(/* glsl */`precision highp float;varying vec2 vUv;${COMMUN}
      void main(){vec2 p=vUv*${TAILLE}.-${DEMI}.;float h=relief(p);vec3 l=uVersSoleil;float el=max(l.y,.02);vec2 dir=l.xz/max(length(l.xz),1e-4);float pe=el/max(length(l.xz),1e-4);float a=1.,b=1.;float t=6.;
        for(int i=0;i<56;i++){vec2 q=p+dir*t;if(abs(q.x)>4090.||abs(q.y)>4090.)break;float r=relief(q);float y=h+pe*t;if(y>720.)break;float k=.035*t+3.;a=min(a,.5+(y+.6-r)/k);b=min(b,.5+(y+13.-r)/k);t*=1.105;t+=1.5;}
        gl_FragColor=vec4(smoothstep(0.,1.,a),smoothstep(0.,1.,b),0.,1.);}`, G);
    this.pm = new THREE.PMREMGenerator(rendu); this.pas = 0; this.t = 0; this.tranches = Q.tactile ? 24 : 16; this.solEnv = new THREE.Vector3(); this.age = 99; this.eclair = 0;
    const rad = 40 * Math.PI / 180; this.pole = new THREE.Vector3(0, Math.sin(22 * Math.PI / 180), -Math.cos(22 * Math.PI / 180));
    this.sun = [0, 1].map(i => { const l = new THREE.DirectionalLight(0xffffff, 1); l.castShadow = true; const R = Q.portee[i]; l.shadow.mapSize.setScalar(i ? Q.ombre : Q.ombre); Object.assign(l.shadow.camera, { left: -R, right: R, top: R, bottom: -R, near: 1, far: 900 }); l.shadow.camera.updateProjectionMatrix(); l.shadow.bias = i ? -.0006 : -.00018; l.shadow.normalBias = i ? .22 : .035; l.shadow.radius = i ? 1.6 : 2.2; l.shadow.intensity = 1; scene.add(l, l.target); return l; }); this.n = 0;
  }
  astres() {
    const a = (this.heure - 12) / 24 * 2 * Math.PI, dec = .16, la = 22 * Math.PI / 180, S = this.u.uSol.value;
    S.set(-Math.cos(dec) * Math.sin(a), Math.sin(la) * Math.sin(dec) + Math.cos(la) * Math.cos(dec) * Math.cos(a), Math.cos(la) * Math.sin(dec) * -1 + Math.sin(la) * Math.cos(dec) * Math.cos(a)).normalize(); // est = +x le matin
    const b = a + Math.PI * .86; this.u.uLune.value.set(-Math.cos(.1) * Math.sin(b), Math.sin(la) * -.1 + Math.cos(la) * Math.cos(b), Math.sin(la) * Math.cos(b) + .1).normalize();
    const c = Math.cos(a), s = Math.sin(a), p = this.pole; this.dome.material.uniforms.uRot.value.setFromMatrix4(new THREE.Matrix4().makeRotationAxis(p, a)); void c; void s;
    const t = transmission(S.y), nuit = smooth(.02, -.16, S.y), k = 1 - .82 * this.u.uOrage.value; this.nuit = nuit; this.u.uNuit.value = nuit;
    const E = this.u.uE.value = 20; const L = this.lum = new THREE.Color(t[0], t[1], t[2]).multiplyScalar(E * .235); const lune = smooth(-.02, .15, this.u.uLune.value.y) * nuit;
    this.dome.material.uniforms.uDisque.value.setRGB(t[0], t[1], t[2]).multiplyScalar(E * smooth(-.02, .0, S.y) * k);
    this.u.uLumNuage.value.setRGB(...transmission(Math.max(S.y + .035, -.012))).multiplyScalar(E * 1.05 * k); if (nuit > .5) this.u.uLumNuage.value.setRGB(.6, .75, 1).multiplyScalar(.022 * lune + .002);
    const j = smooth(-.12, .35, S.y); this.u.uAmb.value.setRGB(.30, .42, .60).multiplyScalar(lerp(.0065, 3.1, j * j) * (1 - .55 * this.u.uOrage.value)); this.u.uAmb.value.r += .55 * smooth(-.1, .03, S.y) * smooth(.3, .05, S.y); this.u.uAmb.value.g += .22 * smooth(-.1, .03, S.y) * smooth(.3, .05, S.y);
    if (this.eclair > 0) this.u.uAmb.value.addScalar(this.eclair * 1.5);
    // lumière directe : soleil puis lune
    const jour = S.y > -.012; const D = G.uVersSoleil.value.copy(jour ? S : this.u.uLune.value); if (D.y < .035) D.y = .035; D.normalize(); G.uSoleil.value.copy(D);
    const nu = clamp(1 - smooth(.52, .85, this.couvert) * .93); if (jour) G.uCouleurSoleil.value.copy(L).multiplyScalar(nu); else G.uCouleurSoleil.value.setRGB(.55, .72, 1).multiplyScalar(.055 * lune * (.3 + .7 * nu)); G.uJour.value = jour ? 1 : .4; G.uBrume.value.w = clamp(1 - Math.abs(this.couvert - .45) * 2.2, 0, .85) * (jour ? 1 : 0);
  }
  /** calcule tout d'un coup (chargement, saut d'heure) */
  immediat() { this.astres(); for (let k = 0; k < 2; k++) { this.nuages.rend(this.r, this.C[k]); } this.fEnv.u.uA.value = this.C[0].texture; this.fEnv.u.uB.value = this.C[1].texture; this.fEnv.u.uM.value = 0; this.cible = 2; this.pas = 0; this.envNow(); this.ombreNow(); }
  envNow() {
    const v = this.fEnv.u.uVert.value, L = G.uCouleurSoleil.value, a = this.u.uAmb.value; const y = Math.max(G.uVersSoleil.value.y, 0); v.setRGB((L.r * y + a.r * .4) * .115, (L.g * y + a.g * .4) * .118, (L.b * y + a.b * .4) * .055);
    this.fEnv.rend(this.r, this.env); const n = this.pm.fromEquirectangular(this.env.texture, this.rtPM); this.rtPM = n; this.scene.environment = n.texture; this.scene.environmentIntensity = 1 + 2.6 * (this.nuit || 0); this.r.setRenderTarget(null); this.age = 0;
  }
  ombreNow() { this.solOmbre = this.solOmbre || new THREE.Vector3(); this.solOmbre.copy(G.uVersSoleil.value); this.fOmbre.rend(this.r, this.ombre); this.r.setRenderTarget(null); }
  maj(dt, cam) {
    this.heure = (this.heure + dt * this.vitesse * (this.nuit > .8 ? 1.5 : 1)) % 24; this.couvert = lerp(this.couvert, this.temps.cible, 1 - Math.exp(-dt * .03)); const u = this.u; u.uCouv.value = this.couvert; u.uOrage.value = smooth(.6, .92, this.couvert);
    const pl = smooth(.72, .92, this.couvert) * this.temps.pluie; G.uPluie.value = lerp(G.uPluie.value, pl, 1 - Math.exp(-dt * .25)); G.uMouille.value = clamp(G.uMouille.value + (G.uPluie.value > .1 ? dt * .03 : -dt * .006)); this.eclair = Math.max(0, this.eclair - dt * 5);
    u.uDec.value.x += dt * 9; u.uDec.value.z += dt * 5; this.astres();
    // nuages par tranches, fondu entre deux états
    const r = this.r, w = Math.ceil(this.W / this.tranches), c = this.C[this.cible]; r.setRenderTarget(c); const ac = r.autoClear; r.autoClear = false; c.scissorTest = true; c.scissor.set(this.pas * w, 0, w, this.Ht); this.nuages.rend(r, c); c.scissorTest = false; r.autoClear = ac;
    this.pas++; this.fEnv.u.uM.value = this.pas / this.tranches; this.age += dt;
    if (this.pas >= this.tranches) { this.pas = 0; const b = this.C[this.cible], old = this.C.indexOf(this.C.find(x => x.texture === this.fEnv.u.uA.value)); this.fEnv.u.uA.value = this.fEnv.u.uB.value; this.fEnv.u.uB.value = b.texture; this.fEnv.u.uM.value = 0; this.cible = old; }
    if (this.age > (Q.tactile ? 6 : 2.5) || this.eclair > .5) this.envNow(); if (!this.solOmbre || this.solOmbre.angleTo(G.uVersSoleil.value) > .006) this.ombreNow();
    r.setRenderTarget(null);
    // cascades calées sur la grille de texels
    const D = G.uVersSoleil.value, col = G.uCouleurSoleil.value; this.n++;
    this.sun.forEach((l, i) => { l.color.copy(col); l.intensity = Math.PI; const R = Q.portee[i], te = 2 * R / l.shadow.mapSize.x, x = new THREE.Vector3(0, 1, 0).cross(D).normalize(), y = D.clone().cross(x), p = cam.position, a = Math.round(p.dot(x) / te) * te, b = Math.round(p.dot(y) / te) * te, d = p.dot(D); l.target.position.copy(x).multiplyScalar(a).addScaledVector(y, b).addScaledVector(D, d); l.position.copy(l.target.position).addScaledVector(D, 450); l.target.updateMatrixWorld(); l.updateMatrixWorld(); if (i) l.shadow.autoUpdate = this.n % (Q.tactile ? 3 : 2) === 0 || this.n < 4; });
  }
}
