// Personnages : maillages sculptés, matières calculées, squelette animé par le code (marche à pieds posés, regard, parole, gestes)
import * as THREE from 'three';
import { G, Q, mat, rem, racine, suivi, paquet, clamp, lerp, amorti, angle, haut } from './base.js';
const V = THREE.Vector3, Qt = THREE.Quaternion, X = new V(1, 0, 0), Z = new V(0, 0, 1), _v = new V(), _w = new V(), _q = new Qt(), _r = new Qt(), _e = new THREE.Euler();
let D = null; const M = {};
const BRUIT = `varying vec3 vR;
float gh(vec3 p){p=fract(p*.3183099+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float gn(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(gh(i),gh(i+vec3(1,0,0)),f.x),mix(gh(i+vec3(0,1,0)),gh(i+vec3(1,1,0)),f.x),f.y),mix(mix(gh(i+vec3(0,0,1)),gh(i+vec3(1,0,1)),f.x),mix(gh(i+vec3(0,1,1)),gh(i+vec3(1,1,1)),f.x),f.y),f.z);}
float gf(vec3 p){return gn(p)*.5+gn(p*2.03+3.1)*.3+gn(p*4.1+7.7)*.2;}
vec3 relie(vec3 n,float h,float k){vec3 a=dFdx(-vViewPosition),b=dFdy(-vViewPosition);vec3 r1=cross(b,n),r2=cross(n,a);float d=dot(a,r1);vec3 g=sign(d)*(dFdx(h)*r1+dFdy(h)*r2);return normalize(abs(d)*n-g*k);}
`;
/** matière : base three + couleur, relief et rugosité calculés dans l'espace du corps au repos */
function matiere(nom, base, coul, relief = '', rug = '', extra = '') {
  const m = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .8, ...base }); m.userData.u = { uCli: { value: 0 }, uMob: { value: 0 } };
  return mat(m, 'gens' + nom, s => {
    s.vertexShader = rem(s.vertexShader, '#include <common>', '#include <common>\nvarying vec3 vR;attribute float ao;varying float vAo;'); s.vertexShader = rem(s.vertexShader, '#include <begin_vertex>', '#include <begin_vertex>\nvR=position*2.7306;vAo=ao;');
    s.fragmentShader = rem(s.fragmentShader, '#include <common>', '#include <common>\nuniform float uCli;varying float vAo;' + BRUIT); s.fragmentShader = rem(s.fragmentShader, '#include <color_fragment>', `#include <color_fragment>\n float gR=roughness;float px=clamp(1.-length(vViewPosition)/7.,0.,1.);{${coul}}\n diffuseColor.rgb*=mix(vec3(1.),vec3(vAo),.55);`);
    s.fragmentShader = rem(s.fragmentShader, '#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>\n roughnessFactor=gR;${rug}`); if (relief) s.fragmentShader = rem(s.fragmentShader, '#include <normal_fragment_maps>', `#include <normal_fragment_maps>\n if(px>.02){${relief}}`);
    s.fragmentShader = rem(s.fragmentShader, '#include <aomap_fragment>', `#include <aomap_fragment>\n reflectedLight.indirectDiffuse*=vAo;reflectedLight.indirectSpecular*=vAo*vAo;reflectedLight.directDiffuse*=mix(1.,vAo,.35);${extra}`);
  });
}
function matieres() {
  if (M.peau) return; const TISSE = 'float w=gf(vR*vec3(38.,30.,38.));vec3 q=vR*820.;float t=sin(q.y)*sin(q.x+q.z);normal=relie(normal,w*.0012+t*.00010*px,1.);';
  M.peau = matiere('peau', { roughness: .5 }, 'float a=gf(vR*70.),b=gn(vR*420.);diffuseColor.rgb*=.90+.16*a+.05*b;diffuseColor.r*=1.+.05*(gn(vR*24.)-.5);gR=.46+.16*a;', 'normal=relie(normal,gn(vR*1100.)*.00007+gn(vR*520.)*.00008,1.);', '', // lumière qui traverse un peu la peau
    'reflectedLight.directDiffuse+=reflectedLight.directDiffuse*vec3(.16,.02,.0);{float f=1.-saturate(dot(normal,normalize(vViewPosition)));reflectedLight.indirectDiffuse*=1.+vec3(.35,.12,.06)*f*f;}');
  M.cheveux = matiere('chev', { roughness: .48 }, 'float s=gn(vec3(vR.x*160.,vR.y*22.,vR.z*160.));float s2=gn(vec3(vR.x*520.,vR.y*40.,vR.z*520.));diffuseColor.rgb*=.55+.75*s*s2+.35*s;gR=.40+.25*s2;', 'float s=gn(vec3(vR.x*170.,vR.y*20.,vR.z*170.))+gn(vec3(vR.x*560.,vR.y*44.,vR.z*560.))*.6;normal=relie(normal,s*.0013,1.);');
  M.tissu = matiere('tissu', { roughness: .92, side: THREE.DoubleSide }, 'float a=gf(vR*vec3(9.,6.,9.)),b=gn(vR*340.);diffuseColor.rgb*=.86+.20*a+.08*b*px;gR=.93;', TISSE);
  M.tissu1 = matiere('tissu1', { roughness: .92, side: THREE.DoubleSide }, 'float a=gf(vR*vec3(9.,6.,9.));float u=abs(vR.z)<.17?vR.z:length(vR.xz);float s=smoothstep(.30,.42,abs(fract(u*34.)-.5));float s2=smoothstep(.44,.47,abs(fract(u*34.+.5)-.5));diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.05,.21,.24),s*.80);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.62,.23,.10),s2*.7);diffuseColor.rgb*=.86+.20*a;', TISSE);
  M.tissu2 = matiere('tissu2', { roughness: .92, side: THREE.DoubleSide }, `float a=gf(vR*vec3(9.,6.,9.));vec2 u=vec2(atan(vR.z,vR.x)*.19+(vR.x>0.?0.:.0),vR.y)*12.;vec2 c=floor(u);vec3 k=diffuseColor.rgb;for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++){vec2 o=c+vec2(i,j);vec2 h=vec2(gh(vec3(o,1.7)),gh(vec3(o,9.2)));vec2 d=u-o-.2-.6*h;float r=length(d),g=atan(d.y,d.x)+h.x*6.;float f=.24+.10*cos(g*5.);vec3 q=h.x<.45?vec3(.56,.11,.05):h.x<.75?vec3(.66,.33,.06):vec3(.05,.26,.25);k=mix(k,q,smoothstep(f,f-.05,r)*(.75+.5*r));k=mix(k,vec3(.78,.50,.12),smoothstep(.08,.05,r));vec2 e=d-vec2(.26,-.26)*(h.y>.5?1.:-1.);float l=length(vec2((e.x+e.y)*.7,(e.x-e.y)*1.9));k=mix(k,vec3(.11,.24,.12),smoothstep(.20,.16,l)*step(f,r));}diffuseColor.rgb=k*(.86+.20*a);`, TISSE);
  M.cuir = matiere('cuir', { roughness: .5, side: THREE.DoubleSide }, 'float a=gf(vR*60.);diffuseColor.rgb*=.72+.5*a;gR=.42+.3*a;', 'normal=relie(normal,gf(vR*230.)*.0007,1.);');
  M.paille = matiere('paille', { roughness: .85, side: THREE.DoubleSide }, 'vec3 p=vR-vec3(-.012,0.,0.);float r=length(p.xz),g=atan(p.z,p.x);float l=(p.y>1.712?p.y*1.:r)*300.;float t=.5+.5*sin(l)*sin(g*90.+floor(l/3.1416)*3.1416);diffuseColor.rgb*=.66+.42*t*px+.2*(1.-px)+.14*gn(vR*40.);', 'vec3 p=vR;float r=length(p.xz),g=atan(p.z,p.x);float l=(p.y>1.712?p.y:r)*300.;normal=relie(normal,sin(l)*sin(g*90.+floor(l/3.1416)*3.1416)*.0006,1.);');
  M.plastique = matiere('plast', { roughness: .42 }, 'diffuseColor.rgb*=.94+.10*gn(vR*90.);'); M.poli = matiere('poli', { roughness: .24, metalness: 1 }, 'diffuseColor.rgb*=.9+.15*gn(vR*160.);gR=.18+.2*gn(vR*70.);');
  M.verreS = matiere('verS', { roughness: .06, metalness: .5, transparent: true, opacity: .90 }, 'diffuseColor.rgb=mix(vec3(.012,.010,.008),vec3(.10,.06,.03),smoothstep(1.655,1.625,vR.y));'); M.verreC = matiere('verC', { roughness: .03, metalness: 0, transparent: true, opacity: .10, depthWrite: false }, '');
  // œil : sclérotique veinée, iris strié, pupille, paupière qui se ferme
  M.oeil = matiere('oeil', { roughness: .08 }, `vec3 e=(vR-vec3(.0790,1.6470,sign(vR.z)*.0315))/.01225;float r=length(e.yz);float g=atan(e.z,e.y);vec3 ir=diffuseColor.rgb*(.75+.8*gn(vec3(g*9.,r*7.,1.)))*mix(1.25,.45,smoothstep(.30,.47,r));vec3 sc=vec3(.56,.53,.49)*(1.-.35*smoothstep(.55,1.,r));sc=mix(sc,vec3(.62,.25,.20),.25*smoothstep(.62,.9,gn(vec3(g*5.,r*2.4,3.)))*smoothstep(.4,.9,r));vec3 k=mix(ir,sc,smoothstep(.455,.50,r));k*=smoothstep(.150,.185,r)*.985+.015;k*=1.-.62*smoothstep(.02,.40,e.y);k*=1.-.30*smoothstep(-.12,-.40,e.y);diffuseColor.rgb=k;gR=.05;`, '', '');
  for (const n of ['verreS', 'verreC']) M[n].userData.vitre = true; M.oeil.envMapIntensity = 1.2;
}
export async function chargeGens() {
  suivi.total++; const r = await fetch(racine + 'data/gens.txt'); if (!r.ok) throw new Error('gens : ' + r.status); const t = atob(await r.text()), o = new Uint8Array(t.length); for (let i = 0; i < o.length; i++) o[i] = t.charCodeAt(i);
  D = paquet(await new Response(new Blob([o]).stream().pipeThrough(new DecompressionStream('deflate'))).arrayBuffer()); D.geo = {}; matieres(); suivi.fait++; suivi.rappel?.();
}
function geos(nom, l) {
  const k = nom + l; if (D.geo[k]) return D.geo[k]; const { b, o, h } = D;
  return D.geo[k] = h.gens[nom].lod[l].map(([m, nv, ni, oct, p]) => {
    const g = new THREE.BufferGeometry(), A = (T, i, n, s, nrm) => g.setAttribute(s, new THREE.BufferAttribute(new T(b, o + p[i], nv * n), n, nrm));
    A(Int16Array, 0, 3, 'position', true); A(Int8Array, 1, 3, 'normal', true); A(Uint8Array, 2, 3, 'color', true); A(Uint8Array, 3, 1, 'ao', true); A(Uint8Array, 4, 4, 'skinIndex', false); A(Uint8Array, 5, 4, 'skinWeight', true);
    // couleurs peintes en sRVB, rendues en linéaire
    const c = new Uint8Array(b, o + p[2], nv * 3), f = new Float32Array(nv * 3); for (let i = 0; i < f.length; i++) f[i] = Math.pow(c[i] / 255, 2.2); g.setAttribute('color', new THREE.BufferAttribute(f, 3));
    g.setIndex(new THREE.BufferAttribute(new (oct === 4 ? Uint32Array : Uint16Array)(b, o + p[6], ni), 1)); g.boundingSphere = new THREE.Sphere(new V(0, .33, 0), .5); return [m, g];
  });
}
const E3 = 32767 / 12000, CORR = .50, CUI = .430, TIB = .405;
export class Personne {
  constructor(nom, scene) {
    this.nom = nom; const f = D.h.gens[nom], os = D.h.os; this.k = f.taille / 1.76; this.pos = new V(); this.cap = 0; this.v = 0; this.ph = Math.random() * 6; this.groupe = new THREE.Group(); this.groupe.scale.setScalar(this.k); this.o = {}; const L = [];
    for (const [n, p, q] of os) { const b = new THREE.Bone(); b.name = n; const pr = p ? os.find(a => a[0] === p)[2] : [0, 0, 0]; b.position.set(q[0] - pr[0], q[1] - pr[1], q[2] - pr[2]); b.userData.p = b.position.clone(); (p ? this.o[p] : this.groupe).add(b); this.o[n] = b; L.push(b); }
    this.groupe.updateMatrixWorld(true); const inv = L.map(b => new THREE.Matrix4().copy(b.matrixWorld).premultiply(new THREE.Matrix4().copy(this.groupe.matrixWorld).invert()).invert()), sq = this.sq = new THREE.Skeleton(L, inv.map(m => m.multiply(new THREE.Matrix4().makeScale(E3, E3, E3)))); this.niv = [];
    for (let l = 0; l < 2; l++) { const g = new THREE.Group(); for (const [m, ge] of geos(nom, l)) { const x = new THREE.SkinnedMesh(ge, m === 'oeil' ? (this.mO ||= Object.assign(clone(M.oeil))) : M[m]); x.bind(sq, new THREE.Matrix4()); x.bindMode = 'detached'; x.bindMatrixInverse.identity(); x.castShadow = !M[m].userData.vitre && m !== 'oeil' && (l === 1 || !Q.tactile); x.receiveShadow = true; x.frustumCulled = false; g.add(x); } g.visible = false; scene.add(g); this.niv.push(g); }
    scene.add(this.groupe); this.etat = 'debout'; this.a = { assis: 0, marche: 0, peur: 0, bras: 0, main: 0, rad: 0, sal: 0, pho: 0, all: 0 }; this.lac = 0; this.tan = 0; this.cl = 2; this.parle = 0; this.vis = null; this.geste_ = null; this.t = Math.random() * 9; this.chemin = null; this.my = 0; this.visible = true; this.gOeil = 0;
  }
  place(x, z, cap = this.cap, y = null) { this.pos.set(x, y ?? haut(x, z), z); this.cap = this.ciblecap = cap; this.v = 0; this.chemin = null; return this; }
  /** suit une liste de points [x, z] ou [x, z, y] ; fin : rappel à l'arrivée */
  va(points, vit = 1.35, fin = null) { this.etat = 'debout'; this.chemin = points.map(p => p.isVector3 ? [p.x, p.z, p.y] : p); this.vit = vit; this.fin = fin; return this; }
  arrete() { this.chemin = null; }
  geste(n, d = 2.4, cible = null) { this.geste_ = { n, d, cible }; return this; }
  /** prend place à bord d'un engin (place n) ; h, d : hauteur et avancée des pieds */
  monte(e, n, h = 0, d = 0) { this.bord = { e, n }; this.hPieds = h; this.sPieds = d; this.a.assis = 1; this.v = 0; return this; }
  descend(x, z, cap, y = null) { this.bord = null; this.etat = 'debout'; this.a.assis = 0; this.hPieds = this.sPieds = 0; this.volant = 0; return this.place(x, z, cap, y); }
  assied(x, y, z, cap) { this.etat = 'assis'; this.pos.set(x, y, z); this.cap = this.ciblecap = cap; this.chemin = null; this.v = 0; }
  tete(v) { return this.o.tete.getWorldPosition(v).add(_w.set(0, .08, 0)); }
  _r(n, x, y, z) { this.o[n].quaternion.setFromEuler(_e.set(x, y, z, 'YZX')); }
  /** membre du bras : rotation exprimée bras ballants, corrige la pose de repos écartée */
  _b(n, s, x, y, z, haut_) { const c = CORR * s; _q.setFromEuler(_e.set(x * s, y * s, z, 'YZX')); _r.setFromAxisAngle(X, c); _q.multiply(_r); if (!haut_) { _r.setFromAxisAngle(X, -c); _q.premultiply(_r); } this.o[n].quaternion.copy(_q); }
  /** jambe : cible de cheville relative à la hanche, dans le plan de marche */
  _j(s, x, y, pied, ecart = 0) { const d = clamp(Math.hypot(x, y), .2, CUI + TIB - .002), a = Math.acos(clamp((CUI * CUI + d * d - TIB * TIB) / (2 * CUI * d), -1, 1)), k = Math.PI - Math.acos(clamp((CUI * CUI + TIB * TIB - d * d) / (2 * CUI * TIB), -1, 1)), th = Math.atan2(x, -y) + a; this._r('cuisse' + s, ecart * (s === 'G' ? -1 : 1), 0, th); this._r('tibia' + s, 0, 0, -k); this._r('pied' + s, 0, 0, pied - th + k); }
  maj(dt, cam, sol = null) {
    const g = this.groupe, A = this.a; if (!this.visible) { this.niv[0].visible = this.niv[1].visible = false; return; } const bo = this.bord; if (bo) { bo.e.siege(bo.n, this.pos); this.etat = 'assis'; this.cap = this.ciblecap = bo.e.cap; this.chemin = null; }
    // déplacement
    let vc = 0; if (this.chemin) { const p = this.chemin[0], dx = p[0] - this.pos.x, dz = p[1] - this.pos.z, d = Math.hypot(dx, dz); if (d < Math.max(.22, this.v * .16)) { this.chemin.shift(); if (!this.chemin.length) { this.chemin = null; const f = this.fin; this.fin = null; f?.(); } } else { this.ciblecap = Math.atan2(-dz, dx); const e = Math.abs(angle(this.ciblecap - this.cap)); vc = this.vit * clamp(1.5 - e * .9, .12, 1) * (this.chemin.length === 1 ? clamp(d / .9, .35, 1) : 1); } }
    this.v = amorti(this.v, vc, 6, dt); const e = angle((this.ciblecap ?? this.cap) - this.cap); this.cap += clamp(e * Math.min(1, dt * 5), -dt * 4, dt * 4); if (this.v > .02) { this.pos.x += Math.cos(this.cap) * this.v * dt; this.pos.z -= Math.sin(this.cap) * this.v * dt; } if (sol && this.etat === 'debout') { const y = sol(this.pos.x, this.pos.z, this.pos.y + .5); this.pos.y = amorti(this.pos.y, y, 14, dt); if (Math.abs(this.pos.y - y) > 1) this.pos.y = y; }
    const dc = cam ? this.pos.distanceTo(cam.position) : 0, loin = Q.tactile ? dc > 5 : dc > 13; if (dc > 160) { this.niv[0].visible = this.niv[1].visible = false; return; } this.niv[0].visible = !loin; this.niv[1].visible = loin;
    this.t += dt; const t = this.t, k = (n, c, v = 7) => A[n] = amorti(A[n], c, v, dt), ge = this.geste_; if (ge && (ge.d -= dt) < 0) this.geste_ = null; const G_ = n => ge?.n === n && ge.d > .35 ? 1 : 0;
    k('assis', this.etat === 'assis' ? 1 : 0, 5); k('marche', clamp(this.v / .5), 8); k('peur', this.peur ? 1 : 0, 3); k('bras', G_('montre')); k('rad', G_('radio')); k('sal', G_('salue')); k('pho', G_('photo')); k('all', G_('parle') || (this.parle > 0 && !ge) ? 1 : 0, 3); k('main', this.volant ? 1 : 0);
    // cycle de marche, pieds posés au sol
    const v = this.v, foul = clamp(.42 + v * .30, .3, 1.5), cad = v / (foul * 2 * .62) * Math.PI * 2 * .62; this.ph += cad * dt; const m = A.marche, court = clamp((v - 2.2) / 1.6), s1 = Math.sin(this.ph), bob = (.018 + .02 * court) * Math.cos(this.ph * 2) * m - .022 * m - .05 * court * m, res = Math.sin(t * 1.25) * .5, as = A.assis, pe = A.peur, H = this.o; g.position.copy(this.pos); if (bo) bo.e.corps.getWorldQuaternion(g.quaternion); else g.rotation.set(0, this.cap, 0);
    const pd = Math.sin(t * .31 + this.k * 9) * (1 - m) * (1 - as); H.bassin.position.copy(H.bassin.userData.p); H.bassin.position.y += bob * 1 - as * .515 - pe * .05 * (1 - as); H.bassin.position.z += pd * .022 + s1 * .012 * m; this._r('bassin', pd * .025 + s1 * .03 * m, -s1 * .09 * m, -as * -.10 - .05 * court - pe * .08);
    this._r('dos', -pd * .03 - s1 * .02 * m, s1 * .06 * m, -.02 + res * .008 - as * .02 - .03 * m); this._r('torse', -pd * .02, s1 * .10 * m + (A.bras * (this.gy || 0) * .25), -.02 + res * .014 - .05 * m * clamp(v / 2) - pe * .22);
    for (const [s, dp] of [['G', 0], ['D', Math.PI]]) {
      const p = ((this.ph + dp) / (Math.PI * 2) % 1 + 1) % 1, st = .60 - .18 * court; let x, y, pi; if (p < st) { const u = p / st; x = lerp(foul * .5, -foul * .5, u) * .96; y = 0; pi = u < .16 ? lerp(.28, 0, u / .16) : u > .66 ? -lerp(0, .75, (u - .66) / .34) : 0; if (u > .66) { y = .075 * ((u - .66) / .34) ** 1.5; x += .02 * (u - .66) / .34; } } else { const u = (p - st) / (1 - st), e2 = u * u * (3 - 2 * u); x = lerp(-foul * .5, foul * .5, e2) * .96; y = Math.sin(u * Math.PI) * (.09 + .22 * court) + .075 * (1 - u) ** 2; pi = lerp(-.75, .28, Math.min(1, u * 1.3)); }
      const hy = -(.92 - .085) + .012 + (-bob) + pe * .05 * (1 - as), z0 = s === 'G' ? 1 : -1; const X0 = -.015 + z0 * .02, Xa = lerp(X0, x, m), Ya = hy + y * m; if (as > .02) { const xs = lerp(Xa, .44 + (this.sPieds || 0) + z0 * .025, as), ys = lerp(Ya, -.413 + (this.hPieds || 0), as); this._j(s, xs, ys, lerp(pi * m, 0, as), .03 + .07 * as); } else this._j(s, Xa, Ya, pi * m, .02 * (1 - m) + pd * .02 * z0);
    }
    // regard
    let ly = Math.sin(t * .23 + this.k * 30) * .25 * (1 - m), lt = Math.sin(t * .17) * .05; if (this.vis) { const c = typeof this.vis === 'function' ? this.vis() : this.vis; if (c) { _v.set(c.x - this.pos.x, c.y - this.pos.y - 1.62 * this.k + as * .5, c.z - this.pos.z); const d = Math.hypot(_v.x, _v.z), y = angle(Math.atan2(-_v.z, _v.x) - this.cap); if (Math.abs(y) < 2.4) { ly = clamp(y, -1.15, 1.15); lt = clamp(Math.atan2(_v.y, d), -.6, .9); } if (!this.chemin && this.etat === 'debout' && Math.abs(y) > .9 && !this.fixe) this.ciblecap = Math.atan2(-_v.z, _v.x); } } if (pe > .5 && !this.vis) ly = Math.sin(t * 1.3) * .8;
    this.lac = amorti(this.lac, ly, 4.5, dt); this.tan = amorti(this.tan, lt, 5, dt); const pa = this.parle > 0 ? 1 : 0; if (pa) this.parle -= dt; const no = pa * Math.sin(t * 2.9) * .05; this._r('cou', 0, this.lac * .35, this.tan * .35 + .04 + pe * .1); this._r('tete', pa * Math.sin(t * 1.7) * .04, this.lac * .55, this.tan * .5 + no - .02);
    this.ge_ = amorti(this.ge_ || 0, pa ? clamp(.35 + .55 * Math.sin(t * 17.3) * Math.sin(t * 6.1 + 1) + .3 * Math.sin(t * 27), 0, 1) : pe * .25, 22, dt); this._r('machoire', 0, 0, -this.ge_ * .17); if ((this.cl -= dt) < 0) this.cl = 1.6 + Math.random() * 3.6; const oy = angle(ly * .9 - this.lac * .9) * .8 + Math.sin(t * .9 + Math.sin(t * 3.1)) * .05, cl = this.cl < .16 ? Math.sin(this.cl / .16 * Math.PI) : 0; for (const s of 'GD') { this._r('oeil' + s, 0, clamp(oy, -.5, .5), 0); this.o['oeil' + s].scale.setScalar(1); } this.cli = cl;
    // bras
    const bal = .42 * m * (1 + court * .8); for (const s of 'GD') {
      const z = s === 'G' ? 1 : -1, sw = -s1 * z * bal, dr = s === 'G'; let bx = -.10 + pd * .02 * z, by = 0, bz = sw + .03, ez = .20 + .18 * m + 1.15 * court * m + Math.max(0, sw) * .35, ex = 0, mx = 0; const mix = (w, a) => { bx = lerp(bx, a[0], w); by = lerp(by, a[1], w); bz = lerp(bz, a[2], w); ez = lerp(ez, a[3], w); ex = lerp(ex, a[4] || 0, w); mx = lerp(mx, a[5] || 0, w); };
      if (as > .02) mix(as * (1 - A.main), [-.10, .10, .42, .95, .15]); if (A.main > .01) mix(A.main, [-.06, .12, .95 + (this.volant || 0) * z * .16, .72, .1]); if (this.tient === s) mix(1 - as * .3, [-.12, .2, .45, 1.45, .3]);
      if (A.all > .01 && (dr || this.k > 1.01) && this.tient !== s) mix(A.all * .85, [-.16, .15, .42 + Math.sin(t * 2.3 + z) * .16, 1.12 + Math.sin(t * 3.7 + z * 2) * .28, .25 + Math.sin(t * 1.9) * .2, Math.sin(t * 4.1) * .2]); if (dr && A.bras > .01) { let y = 0, h = .1; const c = ge?.cible; if (c) { y = angle(Math.atan2(-(c.z - this.pos.z), c.x - this.pos.x) - this.cap); h = Math.atan2(c.y - this.pos.y - 1.4, Math.hypot(c.x - this.pos.x, c.z - this.pos.z)); this.gy = clamp(y, -1, 1); if (Math.abs(y) > .8 && !this.chemin && !this.fixe && this.etat === 'debout') this.ciblecap = this.cap + y; } mix(A.bras, [-.05, clamp(y, -1.3, .9), 1.50 + clamp(h, -.4, .6), .10]); }
      if (!dr && A.rad > .01) mix(A.rad, [-.10, .5, .75, 2.25, .5]); if (dr && A.sal > .01) mix(A.sal, [-1.15, 0, .5, 1.7 + Math.sin(t * 9) * .3, -.4]); if (A.pho > .01) mix(A.pho, [-.12, .55, 1.12, 1.95, .5]); if (pe > .01 && !A.bras) mix(pe * .8 * (1 - m), [-.05, .5, .75, 2.0, .6]);
      this._b('bras' + s, z, bx * -1, by, bz, true); this._b('avant' + s, z, ex, 0, ez); this._b('main' + s, z, mx, 0, .06 + .1 * as);
    }
    g.updateMatrixWorld(true);
  }
  retire() { for (const n of this.niv) n.removeFromParent(); this.groupe.removeFromParent(); }
}
function clone(m) { const c = m.clone(); c.onBeforeCompile = m.onBeforeCompile; c.customProgramCacheKey = m.customProgramCacheKey; c.userData.u = { uCli: { value: 0 }, uMob: { value: 0 } }; return c; }
export const EXISTE = n => !!D?.h.gens[n];
void G; void Z;
