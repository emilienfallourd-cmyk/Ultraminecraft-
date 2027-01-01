// Ciel HDR : panoramas de nuages calculés à l'avance (tools/ciels.py), teintés et fondus selon l'heure ; atmosphère, éclairage d'ambiance (PMREM), ombres du relief
import * as THREE from 'three';
import { G, Q, TAILLE, DEMI, COMMUN, clamp, smooth, lerp, texture } from './base.js';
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
const NU = { b0: null, b1: null, b2: null, b3: null, o1: null }; // panoramas : R lumière directe diffusée, V lumière du ciel, B opacité
export async function nuages() { await Promise.all(Object.keys(NU).map(async n => { const t = NU[n] = await texture(`tex/ciel_${n}.jpg`, { taille: Q.pano }); t.wrapS = THREE.RepeatWrapping; t.wrapT = THREE.ClampToEdgeWrapping; t.generateMipmaps = false; t.minFilter = t.magFilter = THREE.LinearFilter; t.anisotropy = 1; t.needsUpdate = true; })); }
const HAUT = [2.5, 10, 26, 58].map(v => v * Math.PI / 180);
const HEMI = 'vec3 dirH(vec2 u){float a=(u.x-.5)*6.2831853,e=u.y*u.y*1.5707963;float c=cos(e);return vec3(cos(a)*c,sin(e),sin(a)*c);}\nvec2 uvH(vec3 d){return vec2(atan(d.z,d.x)*.15915494+.5,sqrt(asin(clamp(d.y,0.,1.))*.63661977));}\n';
export class Ciel {
  constructor(rendu, scene) {
    this.r = rendu; this.scene = scene; const W = Q.ciel, Ht = W / 4; this.W = W; this.Ht = Ht;
    const rt = (w, h, o = {}) => new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, format: THREE.RGBAFormat, depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, wrapS: THREE.RepeatWrapping, ...o });
    this.C = [rt(W, Ht), rt(W, Ht), rt(W, Ht)]; this.env = rt(256, 128, { generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter }); this.env.texture.mapping = THREE.EquirectangularReflectionMapping;
    this.ombre = new THREE.WebGLRenderTarget(1024, 1024, { type: THREE.UnsignedByteType, format: THREE.RGBAFormat, depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter }); G.uOmbreMonde.value = this.ombre.texture; G.uEnvEq.value = this.env.texture;
    this.heure = 9; this.jour = 1; this.couvert = .42; this.temps = { cible: .42, pluie: 0 }; this.vitesse = 24 / (60 * 50); // 50 min par jour
    const u = this.u = { uSol: { value: new THREE.Vector3() }, uLune: { value: new THREE.Vector3() }, uE: { value: 20 }, uCouv: { value: .42 }, uN0: { value: NU.b0 }, uN1: { value: NU.b1 }, uNo: { value: NU.o1 }, uMel: { value: new THREE.Vector2() }, uLumNuage: { value: new THREE.Color() }, uNuit: { value: 0 }, uAmb: { value: new THREE.Color() }, uOrage: { value: 0 } };
    this.nuages = new Passe(/* glsl */`precision highp float;varying vec2 vUv;uniform vec3 uSol,uLune,uLumNuage,uAmb;uniform vec2 uMel;uniform float uE,uCouv,uNuit,uOrage;uniform sampler2D uN0,uN1,uNo;${ATM}${HEMI}
      vec3 dec(sampler2D t,vec2 u){vec3 a=texture2D(t,u).rgb;return vec3((exp2(a.r*7.592457)-1.)/24.,a.g*a.g*1.2,a.b);}
      void main(){vec3 d=dirH(vUv);vec3 ciel=atmos(d,uSol,uE)+atmos(d,uLune,uE*.0011*uNuit)+vec3(.0009,.0015,.0034)*uNuit;float gr=dot(ciel,vec3(.25,.5,.25));ciel=max(mix(vec3(gr),ciel,1.16),0.);ciel=mix(ciel,vec3(gr)*vec3(.90,.97,1.03)*.62,uOrage*.85);
        vec3 lu=uSol.y>-.06?uSol:uLune;vec2 u=vec2(fract(vUv.x-atan(lu.z,lu.x)*.15915494),vUv.y);
        vec3 b=mix(dec(uN0,u),dec(uN1,u),uMel.x),o=dec(uNo,u);b.b=clamp(b.b*mix(.75,1.15,smoothstep(.2,.55,uCouv)),0.,1.);vec3 n=mix(b,o,uMel.y);
        float mu=dot(d,lu);vec3 L=uLumNuage*(n.r/(1.+.42*n.r))*.50+(uAmb*.55+ciel*.42)*n.g;
        // les nuages lointains se fondent dans la brume de l'horizon
        float br=smoothstep(0.,.10,d.y);n.b*=mix(.35,1.,br);L*=mix(.35,1.,br);vec3 c=L+ciel*(1.-n.b);gl_FragColor=vec4(min(c,vec3(400.)),1.-n.b);}`, u);
    this.fEnv = new Passe(/* glsl */`precision highp float;varying vec2 vUv;uniform sampler2D uA,uB;uniform float uM;uniform vec3 uSolA,uSolE,uVert;${HEMI}
      void main(){float a=(vUv.x-.5)*6.2831853,e=(vUv.y-.5)*3.14159265,c=cos(e);vec3 d=vec3(cos(a)*c,sin(e),sin(a)*c);vec3 h=d;h.y=max(h.y,.006);vec2 q=uvH(normalize(h));vec3 s=mix(textureLod(uA,q,0.).rgb,textureLod(uB,q,0.).rgb,uM);
        float g=smoothstep(.0,-.12,d.y);gl_FragColor=vec4(mix(s,uVert,g),1.);}`, { uA: { value: null }, uB: { value: null }, uM: { value: 0 }, uSolA: { value: new THREE.Vector3() }, uSolE: { value: new THREE.Color() }, uVert: { value: new THREE.Color() } });
    this.dome = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 32), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, depthTest: true, uniforms: { ...G, uA: this.fEnv.u.uA, uB: this.fEnv.u.uB, uM: this.fEnv.u.uM, uSol: u.uSol, uLune: u.uLune, uNuit: u.uNuit, uDisque: { value: new THREE.Color() }, uRot: { value: new THREE.Matrix3() }, uFl: { value: new THREE.Vector4(0, 1, 0, 0) } },
      vertexShader: 'varying vec3 vD;void main(){vD=position;vec4 p=projectionMatrix*vec4(mat3(viewMatrix)*position,1.);gl_Position=p.xyww;}',
      fragmentShader: /* glsl */`precision highp float;varying vec3 vD;${COMMUN}uniform sampler2D uA,uB;uniform float uM,uNuit;uniform vec3 uSol,uLune,uDisque;uniform mat3 uRot;uniform vec4 uFl;${HEMI}
        float h31(vec3 p){p=fract(p*.1031);p+=dot(p,p.zyx+31.32);return fract((p.x+p.y)*p.z);}
        void main(){vec3 d=normalize(vD),h=d;h.y=max(h.y,.0004);vec2 q=uvH(normalize(h));vec2 dx=dFdx(q),dy=dFdy(q);if(abs(dx.x)>.5)dx=vec2(0.);if(abs(dy.x)>.5)dy=vec2(0.);vec2 px=vec2(1./${W}.,1./${Ht}.)*.85;vec4 s=vec4(0.);for(int i=0;i<4;i++){vec2 o=px*vec2(i<2?-1.:1.,(i==0||i==2)?-1.:1.)*(i==0||i==3?1.:.55);s+=mix(textureGrad(uA,q+o,dx,dy),textureGrad(uB,q+o,dx,dy),uM)*.25;}vec3 c=s.rgb;float T=s.a;
          float m=dot(d,uSol);c+=uDisque*T*T*(smoothstep(.999962,.999972,m)*60.+pow(max(m,0.),1800.)*1.2+pow(max(m,0.),220.)*.05);
          vec3 e=uRot*d;vec3 g=e*170.,i=floor(g);float r=h31(i);vec3 o=vec3(h31(i+7.),h31(i+13.),h31(i+23.))-.5;float st=step(.9925,r)*smoothstep(.30,.0,length(fract(g)-.5-o*.5));float mw=texture2D(uBruit,vec2(e.x*1.3,e.y*1.3+e.z)).r*exp(-pow(dot(e,normalize(vec3(.4,.6,-.7)))*3.2,2.));
          c+=uNuit*T*smoothstep(-.01,.2,d.y)*(st*vec3(.8,.9,1.1)*(.02+.28*pow(fract(r*917.),6.))+vec3(.0022,.0025,.0036)*mw*mw*3.);
          float ml=dot(d,uLune);if(ml>.9999){vec3 t1=normalize(cross(uLune,vec3(0.,1.,.01))),t2=cross(t1,uLune);vec2 k=vec2(dot(d,t1),dot(d,t2))/.0072;float rr=dot(k,k);if(rr<1.){vec3 n=t1*k.x+t2*k.y-uLune*sqrt(1.-rr);float cr=texture2D(uBruit,k*.16+.3).r*.6+texture2D(uBruit,k*.4+.1).g*.4;c+=T*vec3(.42,.42,.40)*(.35+cr)*smoothstep(1.,.93,rr)*(.3+uNuit)*.8;}}
          c+=uNuit*vec3(.02,.023,.028)*pow(max(ml,0.),900.)*T;
          if(uFl.w>0.){float k=max(dot(d,uFl.xyz),0.);c+=vec3(.62,.72,1.)*uFl.w*(.035+.16*pow(k,5.)+.55*pow(k,40.))*(.15+.85*(1.-T))*(.45+1.4*texture2D(uBruit,vec2(atan(d.z,d.x)*.35,d.y*.9)).r);}
          float b=smoothstep(.02,.0,d.y);c=mix(c,cielFlou(d),b*.85);{float q=max(uBrume.x-.00045,0.)*min(95./max(d.y,.004),2600.);if(q>0.)c=mix(textureLod(uEnvEq,eqUV(normalize(vec3(d.x,max(d.y,.05),d.z))),4.4).rgb*.86,c,exp(-q));}gl_FragColor=vec4(c,1.);}` }));
    this.dome.frustumCulled = false; this.dome.renderOrder = 900; scene.add(this.dome);
    this.fOmbre = new Passe(/* glsl */`precision highp float;varying vec2 vUv;${COMMUN}
      void main(){vec2 p=vUv*${TAILLE}.-${DEMI}.;float h=relief(p);vec3 l=uVersSoleil;float el=max(l.y,.02);vec2 dir=l.xz/max(length(l.xz),1e-4);float pe=el/max(length(l.xz),1e-4);float a=1.,b=1.;float t=6.;
        for(int i=0;i<56;i++){vec2 q=p+dir*t;if(abs(q.x)>4090.||abs(q.y)>4090.)break;float r=relief(q);float y=h+pe*t;if(y>720.)break;float k=.035*t+3.;a=min(a,.5+(y+.6-r)/k);b=min(b,.5+(y+13.-r)/k);t*=1.105;t+=1.5;}
        gl_FragColor=vec4(smoothstep(0.,1.,a),smoothstep(0.,1.,b),0.,1.);}`, G);
    this.pm = new THREE.PMREMGenerator(rendu); this.pas = 0; this.t = 0; this.tranches = Q.tactile ? 16 : 24; this.solEnv = new THREE.Vector3(); this.age = 99; this.eclair = 0;
    const rad = 40 * Math.PI / 180; this.pole = new THREE.Vector3(0, Math.sin(22 * Math.PI / 180), -Math.cos(22 * Math.PI / 180));
    this.sun = [0, 1].map(i => { const l = new THREE.DirectionalLight(0xffffff, 1); l.castShadow = true; const R = Q.portee[i]; l.shadow.mapSize.setScalar(i ? Q.ombre : Q.ombre); Object.assign(l.shadow.camera, { left: -R, right: R, top: R, bottom: -R, near: 1, far: 900 }); l.shadow.camera.updateProjectionMatrix(); l.shadow.bias = i ? -.0006 : -.00018; l.shadow.normalBias = i ? .22 : .035; l.shadow.radius = i ? 1.6 : 2.2; l.shadow.intensity = 1; scene.add(l, l.target); return l; }); this.n = 0;
  }
  astres() {
    const a = (this.heure - 12) / 24 * 2 * Math.PI, dec = .16, la = 22 * Math.PI / 180, S = this.u.uSol.value;
    S.set(-Math.cos(dec) * Math.sin(a), Math.sin(la) * Math.sin(dec) + Math.cos(la) * Math.cos(dec) * Math.cos(a), Math.cos(la) * Math.sin(dec) * -1 + Math.sin(la) * Math.cos(dec) * Math.cos(a)).normalize(); // est = +x le matin
    const b = a + Math.PI * .86; this.u.uLune.value.set(-Math.cos(.1) * Math.sin(b), Math.sin(la) * -.1 + Math.cos(la) * Math.cos(b), Math.sin(la) * Math.cos(b) + .1).normalize();
    const c = Math.cos(a), s = Math.sin(a), p = this.pole; this.dome.material.uniforms.uRot.value.setFromMatrix4(new THREE.Matrix4().makeRotationAxis(p, a)); void c; void s;
    const t = transmission(S.y), nuit = smooth(.02, -.16, S.y), k = 1 - .82 * this.u.uOrage.value; this.nuit = nuit; this.u.uNuit.value = nuit;
    const E = this.u.uE.value = 20; const doux = c => { const l = c[0] * .3 + c[1] * .6 + c[2] * .1, q = .46 * smooth(.42, .03, S.y); return c.map(v => v + (l * 1.12 - v) * q); }, td = doux(t); const L = this.lum = new THREE.Color(td[0], td[1], td[2]).multiplyScalar(E * .235); const lune = smooth(-.02, .15, this.u.uLune.value.y) * nuit;
    this.dome.material.uniforms.uDisque.value.setRGB(t[0], t[1], t[2]).multiplyScalar(E * smooth(-.02, .0, S.y) * k);
    this.u.uLumNuage.value.setRGB(...doux(transmission(Math.max(S.y + .035, -.012)))).multiplyScalar(E * 1.05 * k); { const b = smooth(.12, -.03, S.y), n = this.u.uLumNuage.value; n.g *= 1 - .24 * b; n.b += n.r * .34 * b; } if (nuit > .5) this.u.uLumNuage.value.setRGB(.6, .75, 1).multiplyScalar(.022 * lune + .002);
    const j = smooth(-.12, .35, S.y); this.u.uAmb.value.setRGB(.30, .42, .60).multiplyScalar(lerp(.0115, 3.1, j * j) * (1 - .55 * this.u.uOrage.value)); this.u.uAmb.value.r += .30 * smooth(-.1, .03, S.y) * smooth(.3, .05, S.y); this.u.uAmb.value.g += .15 * smooth(-.1, .03, S.y) * smooth(.3, .05, S.y);
    // panoramas encadrant la hauteur de l'astre
    { const y = S.y > -.06 ? S.y : this.u.uLune.value.y, e = Math.asin(clamp(y, 0, 1)); let i = 0; while (i < 2 && e > HAUT[i + 1]) i++; const N = [NU.b0, NU.b1, NU.b2, NU.b3]; this.u.uN0.value = N[i]; this.u.uN1.value = N[i + 1]; this.u.uMel.value.set(clamp((e - HAUT[i]) / (HAUT[i + 1] - HAUT[i])), smooth(.52, .84, this.couvert)); }
    this.dome.material.uniforms.uFl.value.w = this.eclair > 0 ? this.eclair * (.55 + .45 * Math.sin(this.eclair * 34)) : 0;
    // lumière directe : soleil puis lune
    const jour = S.y > -.012; const D = G.uVersSoleil.value.copy(jour ? S : this.u.uLune.value); if (D.y < .035) D.y = .035; D.normalize(); G.uSoleil.value.copy(D);
    const nu = clamp(1 - smooth(.52, .85, this.couvert) * .93); if (jour) G.uCouleurSoleil.value.copy(L).multiplyScalar(nu); else G.uCouleurSoleil.value.setRGB(.55, .72, 1).multiplyScalar(.090 * lune * (.3 + .7 * nu)); G.uJour.value = jour ? 1 : .4; if (this.eclair > .04 && nuit > .3) { const f = this.dome.material.uniforms.uFl.value; D.set(f.x, Math.max(f.y, .35), f.z).normalize(); G.uSoleil.value.copy(D); G.uCouleurSoleil.value.setRGB(.66, .78, 1).multiplyScalar(f.w * .62); } G.uBrume.value.w = clamp(1 - Math.abs(this.couvert - .45) * 2.2, 0, .85) * (jour ? 1 : 0);
  }
  /** un éclair, quelque part au-dessus de l'île */
  foudre(f = 1) { const a = Math.random() * 6.28, e = .15 + Math.random() * .5; this.dome.material.uniforms.uFl.value.set(Math.cos(a) * Math.cos(e), Math.sin(e), Math.sin(a) * Math.cos(e), 0); this.eclair = f; this.quandFoudre && this.quandFoudre(f); }
  /** calcule tout d'un coup (chargement, saut d'heure) */
  immediat() { this.astres(); for (let k = 0; k < 2; k++) { this.nuages.rend(this.r, this.C[k]); } this.fEnv.u.uA.value = this.C[0].texture; this.fEnv.u.uB.value = this.C[1].texture; this.fEnv.u.uM.value = 0; this.cible = 2; this.pas = 0; this.envNow(); this.ombreNow(); }
  envNow() {
    const v = this.fEnv.u.uVert.value, L = G.uCouleurSoleil.value, a = this.u.uAmb.value; const y = Math.max(G.uVersSoleil.value.y, 0); v.setRGB((L.r * y + a.r * .4) * .115, (L.g * y + a.g * .4) * .118, (L.b * y + a.b * .4) * .055);
    this.fEnv.rend(this.r, this.env); const n = this.pm.fromEquirectangular(this.env.texture, this.rtPM); this.rtPM = n; this.scene.environment = n.texture; this.scene.environmentIntensity = lerp(lerp(.56, .86, smooth(.45, .85, this.couvert)), 3.6, this.nuit || 0); this.r.setRenderTarget(null); this.age = 0;
  }
  ombreNow() { this.solOmbre = this.solOmbre || new THREE.Vector3(); this.solOmbre.copy(G.uVersSoleil.value); this.fOmbre.rend(this.r, this.ombre); this.r.setRenderTarget(null); }
  maj(dt, cam) {
    this.heure = (this.heure + dt * this.vitesse * (this.nuit > .8 ? 1.5 : 1)) % 24; this.couvert = lerp(this.couvert, this.temps.cible, 1 - Math.exp(-dt * .03)); const u = this.u; u.uCouv.value = this.couvert; u.uOrage.value = smooth(.6, .92, this.couvert);
    const pl = smooth(.72, .92, this.couvert) * this.temps.pluie; G.uPluie.value = lerp(G.uPluie.value, pl, 1 - Math.exp(-dt * .25)); G.uMouille.value = clamp(G.uMouille.value + (G.uPluie.value > .1 ? dt * .03 : -dt * .006), this.humide ?? .12); this.eclair = Math.max(0, this.eclair - dt * 1.9); G.uEclair.value = this.dome.material.uniforms.uFl.value.w;
    this.astres(); if (this.eclair <= 0 && G.uPluie.value > .55 && this.auto !== false && Math.random() < dt * .055) this.foudre();
    // nuages par tranches, fondu entre deux états
    const r = this.r, w = Math.ceil(this.W / this.tranches), c = this.C[this.cible]; r.setRenderTarget(c); const ac = r.autoClear; r.autoClear = false; c.scissorTest = true; c.scissor.set(this.pas * w, 0, w, this.Ht); this.nuages.rend(r, c); c.scissorTest = false; r.autoClear = ac;
    this.pas++; this.fEnv.u.uM.value = this.pas / this.tranches; this.age += dt;
    if (this.pas >= this.tranches) { this.pas = 0; const b = this.C[this.cible], old = this.C.indexOf(this.C.find(x => x.texture === this.fEnv.u.uA.value)); this.fEnv.u.uA.value = this.fEnv.u.uB.value; this.fEnv.u.uB.value = b.texture; this.fEnv.u.uM.value = 0; this.cible = old; }
    if (this.age > (Q.tactile ? 6 : 2.5) ) this.envNow(); if (this.eclair <= .04) if (!this.solOmbre || this.solOmbre.angleTo(G.uVersSoleil.value) > .006) this.ombreNow();
    r.setRenderTarget(null);
    // cascades calées sur la grille de texels
    const D = G.uVersSoleil.value, col = G.uCouleurSoleil.value; this.n++;
    this.sun.forEach((l, i) => { l.color.copy(col); l.intensity = Math.PI; const R = Q.portee[i], te = 2 * R / l.shadow.mapSize.x, x = new THREE.Vector3(0, 1, 0).cross(D).normalize(), y = D.clone().cross(x), p = cam.position, a = Math.round(p.dot(x) / te) * te, b = Math.round(p.dot(y) / te) * te, d = p.dot(D); l.target.position.copy(x).multiplyScalar(a).addScaledVector(y, b).addScaledVector(D, d); l.position.copy(l.target.position).addScaledVector(D, 450); l.target.updateMatrixWorld(); l.updateMatrixWorld(); if (i) l.shadow.autoUpdate = this.n % (Q.tactile ? 3 : 2) === 0 || this.n < 4; });
  }
}
