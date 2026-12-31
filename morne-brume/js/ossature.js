// Dinosaures : chargement, matériau de peau et animation procédurale (marche au sol réel, ressorts, regard, respiration)
import * as THREE from 'three';
import { G, Q, mat, rem, binaire, paquet, texture, haut, normale, clamp, lerp, smooth, angle, amorti } from './base.js';
const V = THREE.Vector3, QT = THREE.Quaternion, D2R = Math.PI / 180;
// allure : foulée (m), vitesse de marche/course, balancement, posture au repos du cou (degrés), regard max
export const FICHES = {
  trex: { nom: 'Tyrannosaurus rex', long: '12,3 m', haut: '4,8 m', poids: '≈ 8 t', regime: 'Carnivore', pas: 3.3, marche: 1.9, course: 7.2, leve: .62, roulis: 3.2, queue: 1, masse: 1, duty: .64, prof: .16 },
  tricera: { nom: 'Triceratops horridus', long: '8,4 m', haut: '3,3 m', poids: '≈ 6 t', regime: 'Herbivore', pas: 1.9, marche: 1.05, course: 6, leve: .28, roulis: 2.2, queue: .6, masse: .9, duty: .70, prof: .10, quad: 1 },
  brachio: { nom: 'Giraffatitan brancai', long: '18 à 23 m', haut: '12,6 m', poids: '≈ 30 t', regime: 'Herbivore', pas: 3.5, marche: 1.35, course: 2.6, leve: .55, roulis: 1.6, queue: .8, masse: 1.6, duty: .74, prof: .20, quad: 1 },
  para: { nom: 'Parasaurolophus walkeri', long: '9,6 m', haut: '4,1 m', poids: '≈ 2,7 t', regime: 'Herbivore', pas: 2.3, marche: 1.25, course: 8.5, leve: .36, roulis: 2.2, queue: .7, masse: .7, duty: .66, prof: .08, quad: 1 },
  stego: { nom: 'Stegosaurus stenops', long: '7 m', haut: '3,4 m', poids: '≈ 5 t', regime: 'Herbivore', pas: 1.6, marche: .85, course: 3.8, leve: .22, roulis: 2.6, queue: .9, masse: .85, duty: .72, prof: .08, quad: 1 },
  ankylo: { nom: 'Ankylosaurus magniventris', long: '8,1 m', haut: '1,9 m', poids: '≈ 6 t', regime: 'Herbivore', pas: 1.35, marche: .8, course: 3, leve: .16, roulis: 2.4, queue: 1.1, masse: .9, duty: .73, prof: .07, quad: 1 },
  spino: { nom: 'Spinosaurus aegyptiacus', long: '14,1 m', haut: '4,4 m', poids: '≈ 7 t', regime: 'Piscivore', pas: 2.5, marche: 1.35, course: 5, leve: .42, roulis: 3, queue: 1.2, masse: 1, duty: .67, prof: .14 },
  utah: { nom: 'Utahraptor ostrommaysi', long: '5,6 m', haut: '2,3 m', poids: '≈ 450 kg', regime: 'Carnivore', pas: 1.9, marche: 1.7, course: 11, leve: .34, roulis: 1.6, queue: .5, masse: .45, duty: .60, prof: .04 },
  galli: { nom: 'Gallimimus bullatus', long: '5,3 m', haut: '3,1 m', poids: '≈ 440 kg', regime: 'Omnivore', pas: 1.9, marche: 1.4, course: 14, leve: .36, roulis: 1.4, queue: .5, masse: .4, duty: .60, prof: .03 },
  compso: { nom: 'Compsognathus longipes', long: '1 m', haut: '43 cm', poids: '≈ 3 kg', regime: 'Carnivore', pas: .26, marche: .7, course: 4.8, leve: .055, roulis: 1.5, queue: .6, masse: .12, duty: .55, prof: 0 },
  ptera: { nom: 'Pteranodon longiceps', long: 'envergure 6,5 m', haut: '1,8 m', poids: '≈ 35 kg', regime: 'Piscivore', pas: .5, marche: .6, course: 1, leve: .1, roulis: 0, queue: .3, masse: .3, duty: .6, prof: 0, vol: 1 },
};
let detail = null;
function texDetail() { // bosses de peau microscopiques, en espace tangent
  const n = 256, h = new Float32Array(n * n), P = []; for (let i = 0; i < 26 * 26; i++) P.push([(i % 26 + Math.random() * .9) / 26, ((i / 26 | 0) + Math.random() * .9) / 26]);
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const u = x / n, v = y / n, cx = u * 26 | 0, cy = v * 26 | 0; let a = 9, b = 9; for (let j = -1; j < 2; j++) for (let i = -1; i < 2; i++) { const p = P[((cy + j + 26) % 26) * 26 + (cx + i + 26) % 26]; let dx = Math.abs(p[0] - u), dy = Math.abs(p[1] - v); dx = Math.min(dx, 1 - dx); dy = Math.min(dy, 1 - dy); const d = Math.hypot(dx, dy) * 26; if (d < a) { b = a; a = d; } else if (d < b) b = d; } h[y * n + x] = smooth(0, .32, b - a) * (1 - .5 * a * a); }
  const d = new Uint8Array(n * n * 4); for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const i = (y * n + x) * 4, k = 2.4, dx = (h[y * n + (x + 1) % n] - h[y * n + (x + n - 1) % n]) * k, dy = (h[(y + 1) % n * n + x] - h[(y + n - 1) % n * n + x]) * k; d[i] = clamp(-dx * .5 + .5) * 255; d[i + 1] = clamp(-dy * .5 + .5) * 255; d[i + 2] = h[y * n + x] * 255; d[i + 3] = 255; }
  const t = new THREE.DataTexture(d, n, n); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = 4; t.needsUpdate = true; return t;
}
const SKV = s => { s.vertexShader = rem(s.vertexShader, '#include <common>', '#include <common>\nattribute vec2 aAG;uniform float uCli;uniform vec3 uOeil;varying vec3 vRep,vS0,vS1,vS2,vNr;varying vec2 vAG;'); s.vertexShader = rem(s.vertexShader, '#include <skinnormal_vertex>', '#include <skinnormal_vertex>\n vS0=skinMatrix[0].xyz;vS1=skinMatrix[1].xyz;vS2=skinMatrix[2].xyz;vRep=position;vNr=normal;vAG=aAG;'); };
export class Espece {
  constructor(id) { this.id = id; this.f = FICHES[id]; }
  async charge() {
    const s = Q.dinoTex === 1 ? '1' : '', id = this.id, [b, c, n] = await Promise.all([binaire(`data/dino_${id}.txt`), texture(`tex/dino_${id}_c${s}.jpg`, { srgb: true, rep: false }), texture(`tex/dino_${id}_n${s}.jpg`, { rep: false })]);
    detail ||= texDetail(); const { h, o } = paquet(b), A = (T, i, k, m = h.verts) => new T(b.slice(o + h.off[i], o + h.off[i] + m * k * T.BYTES_PER_ELEMENT)); this.h = h;
    const p16 = A(Uint16Array, 0, 3), P = new Float32Array(h.verts * 3); for (let i = 0; i < h.verts * 3; i++) P[i] = h.lo[i % 3] + p16[i] / 65535 * (h.hi[i % 3] - h.lo[i % 3]);
    const at = { position: new THREE.BufferAttribute(P, 3), uv: new THREE.BufferAttribute(A(Uint16Array, 1, 2), 2, true), skinIndex: new THREE.BufferAttribute(A(Uint8Array, 2, 4), 4), skinWeight: new THREE.BufferAttribute(A(Uint8Array, 3, 4), 4, true), aAG: new THREE.BufferAttribute(A(Uint8Array, 4, 2), 2, true), normal: new THREE.BufferAttribute(A(Int8Array, 5, 3), 3, true) };
    const geo = (at, i, k) => { const g = new THREE.BufferGeometry(); for (const q in at) g.setAttribute(q, at[q]); g.setIndex(new THREE.BufferAttribute(new Uint32Array(b.slice(o + h.off[i], o + h.off[i] + k * 4)), 1)); g.boundingSphere = new THREE.Sphere(new V(0, h.hip, 0), Math.max(h.hi[0], -h.lo[0], h.hi[1]) * 1.25); return g; };
    this.lod = h.lods.map((k, i) => geo(at, 6 + i, k)); this.pied = h.lo[1];
    const E = h.eye; this.oeil = new V(...E);
    this.mat = () => { const u = { uCli: { value: 0 }, uOeil: { value: this.oeil }, uDet: { value: detail }, uS: { value: new THREE.Vector2(1 / (h.s1 * 26) * 2.2, 1 / (h.s2 * 26) * 1.6) }, uSale: { value: Math.random() } }; const m = new THREE.MeshPhysicalMaterial({ map: c, normalMap: n, normalMapType: THREE.ObjectSpaceNormalMap, roughness: .62, metalness: 0, sheen: 0, specularIntensity: .75 }); m.userData.u = u;
      return mat(m, 'peau', s => { SKV(s); let f = s.fragmentShader; f = rem(f, '#include <common>', '#include <common>\nuniform sampler2D uDet;uniform vec2 uS;uniform float uCli,uSale;uniform vec3 uOeil;varying vec3 vRep,vS0,vS1,vS2,vNr;varying vec2 vAG;\nvec3 det3(vec3 p,vec3 n,float s,out float h){vec3 a=abs(n);a=pow(a,vec3(4.));a/=a.x+a.y+a.z;vec3 x=texture2D(uDet,p.zy*s).xyz,y=texture2D(uDet,p.xz*s).xyz,z=texture2D(uDet,p.xy*s).xyz;h=x.z*a.x+y.z*a.y+z.z*a.z;x.xy=x.xy*2.-1.;y.xy=y.xy*2.-1.;z.xy=z.xy*2.-1.;return vec3(0.,x.y,x.x)*a.x+vec3(y.x,0.,y.y)*a.y+vec3(z.x,z.y,0.)*a.z;}');
        f = rem(f, '#include <map_fragment>', `#include <map_fragment>
          float oeil=step(.97,vAG.y),dent=step(.58,vAG.y)*(1.-step(.7,vAG.y))*step(.9375,vMapUv.y);float d_=length(vMonde-uCam);float kd=smoothstep(26.,5.,d_)*(1.-oeil)*(1.-dent);float hd=.6;vec3 dn=vec3(0.);if(kd>.01){float h1,h2;dn=det3(vRep,vNr,uS.x,h1)*.55+det3(vRep,vNr,uS.y,h2)*.45;hd=h1*.5+h2*.5;}
          diffuseColor.rgb*=mix(1.,.70+.44*hd,kd*(1.-vAG.y));float mo=max(uMouille*.8,vAG.y*(1.-oeil));diffuseColor.rgb*=1.-.35*uMouille*(1.-oeil);if(oeil>.5){float pa=(vRep.y-uOeil.y)/(length(vRep-vec3(uOeil.xy,sign(vRep.z)*uOeil.z))+1e-4);float bl=step(1.02-uCli*2.1,pa);diffuseColor.rgb=mix(mix(diffuseColor.rgb*vec3(.50,.46,.40),vec3(.018,.014,.010),smoothstep(5.,20.,d_)*.85),vec3(.075,.060,.045),bl);}`);
        f = rem(f, '#include <roughnessmap_fragment>', 'float roughnessFactor=mix(.70-.16*hd*kd,.17,mo*(1.-.4*dent));roughnessFactor=mix(roughnessFactor,.05,oeil*step(uCli,.5));');
        f = rem(f, '#include <normal_fragment_maps>', 'vec3 no=texture2D(normalMap,vNormalMapUv).xyz*2.-1.;if(oeil+dent>.5)no=vNr;no=normalize(normalize(no)+dn*kd*.75*(1.-vAG.y));normal=normalize((viewMatrix*vec4(mat3(modelMatrix)*(mat3(vS0,vS1,vS2)*no),0.)).xyz);'.replace('mat3(modelMatrix)', 'uMod'));
        f = f.replace('uniform sampler2D uDet;', 'uniform sampler2D uDet;varying mat3 uMod;'); s.vertexShader = s.vertexShader.replace('varying vec2 vAG;', 'varying vec2 vAG;varying mat3 uMod;').replace('vAG=aAG;', 'vAG=aAG;uMod=mat3(modelMatrix);');
        f = rem(f, '#include <aomap_fragment>', 'float ao=vAG.x*(.72+.28*vAG.x);float fo=texture2D(uBio,(vMonde.xz+4096.)/8192.).r;ao*=mix(1.,.45,smoothstep(.2,.7,fo));reflectedLight.indirectDiffuse*=ao;reflectedLight.indirectSpecular*=ao;reflectedLight.directDiffuse*=.55+.45*vAG.x;reflectedLight.directSpecular*=mix(.35+.65*vAG.x,1.,oeil);\n{float ra=pow(1.-max(dot(normal,geometryViewDir),0.),3.);reflectedLight.indirectDiffuse+=diffuseColor.rgb*ra*ao*.12*textureLod(uEnvEq,vec2(.2,.85),3.).rgb;}'); s.fragmentShader = f; }); };
    if (h.feat) { const F = h.feat, i = 6 + h.lods.length, q = A(Uint16Array, i, 3, F.verts), p = new Float32Array(F.verts * 3); for (let k = 0; k < p.length; k++) p[k] = h.lo[k % 3] - 1 + q[k] / 65535 * (h.hi[k % 3] - h.lo[k % 3] + 2);
      const af = { position: new THREE.BufferAttribute(p, 3), uv: new THREE.BufferAttribute(A(Uint16Array, i + 1, 2, F.verts), 2, true), skinIndex: new THREE.BufferAttribute(A(Uint8Array, i + 2, 4, F.verts), 4), skinWeight: new THREE.BufferAttribute(A(Uint8Array, i + 3, 4, F.verts), 4, true), color: new THREE.BufferAttribute(A(Uint8Array, i + 4, 4, F.verts), 4, true), normal: new THREE.BufferAttribute(A(Int8Array, i + 5, 3, F.verts), 3, true) };
      this.plumes = F.lods.map((k, j) => geo(af, i + 6 + j, k)); const t = await texture(`tex/${F.tex}.png`, { srgb: true, rep: false }); const aile = F.tex === 'aile';
      const m = this.mP = mat(new THREE.MeshStandardMaterial({ map: t, vertexColors: true, side: THREE.DoubleSide, alphaTest: aile ? .5 : .38, roughness: aile ? .55 : .72, alphaToCoverage: Q.msaa > 0 }), 'plume' + aile, s => { s.vertexShader = rem(s.vertexShader, '#include <common>', '#include <common>\nvarying float vA_;'); s.vertexShader = rem(s.vertexShader, '#include <color_vertex>', 'vColor=vec4(color.rgb,1.);vA_=color.a;'); s.fragmentShader = rem(s.fragmentShader, '#include <common>', '#include <common>\nvarying float vA_;'); s.fragmentShader = rem(s.fragmentShader, '#include <aomap_fragment>', 'reflectedLight.indirectDiffuse*=vA_;reflectedLight.directDiffuse*=.5+.5*vA_;reflectedLight.indirectSpecular*=vA_*.6;'); if (!aile) s.fragmentShader = rem(s.fragmentShader, '#include <normal_fragment_begin>', 'float faceDirection=1.;vec3 normal=normalize(vNormal);vec3 nonPerturbedNormal=normal;'); }, { MB_TRANSLUCIDE: aile ? '1.6' : '.35' }); m.vertexColors = true; }
    // squelette
    const B = this.os = h.bones.map((q, i) => ({ n: q.n, i, p: q.p ? h.bones.findIndex(z => z.n === q.p) : -1, x: new V(...q.x) })); this.ix = Object.fromEntries(B.map(q => [q.n, q.i])); const I = n => this.ix[n]; for (const q of B) q.l = q.p < 0 ? q.x.clone() : q.x.clone().sub(B[q.p].x);
    this.cou = B.filter(q => /^nk/.test(q.n)).map(q => q.i); this.queue = B.filter(q => /^t\d/.test(q.n)).map(q => q.i); this.dos = B.filter(q => /^sp/.test(q.n)).map(q => q.i);
    const bout = (d, a) => { const p = new V(...h.bones[I(a)].x); return p; }; void bout;
    this.pattes = []; for (const c of ['L', 'R']) { const j = { a: I('femur' + c), b: I('tib' + c), c: I('meta' + c), d: I('toe' + c), av: false, cote: c === 'L' ? 1 : -1 }; if (j.a !== undefined && !this.f.vol) this.pattes.push(j); }
    if (this.f.quad) for (const c of ['L', 'R']) this.pattes.push({ a: I('hum' + c), b: I('fore' + c), c: I('hand' + c), d: undefined, av: true, cote: c === 'L' ? 1 : -1 });
    // point d'appui (sous le dernier os) à la pose de repos
    for (const p of this.pattes) { const e = B[p.c ?? p.b].x, fin = p.d !== undefined ? B[p.d].x : new V(e.x + (p.av ? .02 : .06) * h.hip, this.pied, e.z); p.sol = new V(fin.x, this.pied, fin.z); p.chev = p.c !== undefined ? B[p.c].x.clone() : new V(B[p.b].x.x, this.pied + h.hip * .16, B[p.b].x.z); p.L1 = B[p.a].x.distanceTo(B[p.b].x); p.L2 = B[p.b].x.distanceTo(p.chev); p.dc = p.chev.clone().sub(p.sol); p.dm = p.d !== undefined ? B[p.d].x.clone().sub(p.sol) : null; const hk = p.chev.clone().sub(B[p.a].x), k = B[p.b].x.clone().sub(B[p.a].x); p.sens = Math.sign(hk.x * k.y - hk.y * k.x) || 1; }
    this.avX = this.f.quad ? B[I('humL')].x.x : 1; this.arX = this.f.vol ? 0 : B[I('femurL')].x.x; return this;
  }
}
const _q = new QT(), _q2 = new QT(), _a = new V(), _b = new V(), _c = new V(), _d = new V(), _m = new THREE.Matrix4(), X = new V(1, 0, 0), Y = new V(0, 1, 0), Z = new V(0, 0, 1);
const eul = (q, rx, ry, rz) => { const e = eul.e ||= new THREE.Euler(0, 0, 0, 'YZX'); e.set(rx, ry, rz); return q.setFromEuler(e); };
/** Un animal visible : squelette, pas, ressorts. Avant = +x dans le modèle. */
export class Corps {
  constructor(esp, ech = 1) {
    const E = this.E = esp, n = E.os.length; this.ech = ech; this.g = new THREE.Group(); this.g.rotation.order = 'YXZ'; const bones = E.os.map(() => new THREE.Bone()); this.sk = new THREE.Skeleton(bones, bones.map(() => new THREE.Matrix4())); this.sk.update = () => { }; this.sk.computeBoneTexture(); this.m = E.mat(); this.u = this.m.userData.u;
    this.mesh = E.lod.map((g, i) => { const m = new THREE.SkinnedMesh(g, this.m); m.bindMode = THREE.DetachedBindMode; m.bind(this.sk, new THREE.Matrix4()); m.castShadow = true; m.receiveShadow = true; m.visible = !i; m.frustumCulled = false; this.g.add(m); return m; });
    if (E.plumes) this.pl = E.plumes.map(g => { const m = new THREE.SkinnedMesh(g, E.mP); m.bindMode = THREE.DetachedBindMode; m.bind(this.sk, new THREE.Matrix4()); m.castShadow = true; m.receiveShadow = true; m.frustumCulled = false; this.g.add(m); return m; });
    this.R = E.os.map(() => new QT()); this.P = E.os.map(q => q.x.clone()); this.Lq = E.os.map(() => new QT());
    this.pos = new V(); this.cap = 0; this.v = 0; this.phase = Math.random(); this.tang = 0; this.roulis = 0; this.t = Math.random() * 100; this.gueule = 0; this.gCible = 0; this.cli = 3 * Math.random(); this.tour = 0; this.lacet = E.queue.map(() => 0); this.regard = null; this.rY = 0; this.rZ = 0; this.tete = 0; this.teteC = 0; this.accroupi = 0; this.accC = 0; this.secoue = 0; this.vol = 0; this.pied = E.pattes.map(() => ({ y: 0, x: new V(), init: false })); this.capP = 0; this.pose(0);
  }
  /** dt, vitesse v (m/s) et cap déjà mis à jour par l'IA ; niv = finesse */
  anime(dt, niv = 0) {
    const f = this.E.f, E = this.E; this.t += dt; const om = angle(this.cap - this.capP) / Math.max(dt, .001); this.capP = this.cap; this.tour = amorti(this.tour, clamp(om, -2.5, 2.5), 5, dt);
    const co = clamp((this.v - f.marche * 1.4) / Math.max(f.course - f.marche * 1.4, .1)); this.co = amorti(this.co || 0, co, 4, dt); const foul = f.pas * this.ech * lerp(1, 2.1, this.co) * clamp(.55 + this.v / f.marche * .45, .55, 1.15); this.foulee = foul; const av = this.v / foul; const anc = this.phase; this.phase = (this.phase + av * dt) % 1; this.act = amorti(this.act || 0, this.v > .06 || Math.abs(this.tour) > .12 ? 1 : 0, 5, dt); if (this.v < .06 && Math.abs(this.tour) > .12) this.phase = (this.phase + dt * Math.min(Math.abs(this.tour) * .55, .7)) % 1;
    this.pose_ = null; if (Math.floor(anc * 2) !== Math.floor(this.phase * 2) && this.v > .1) this.appui = true;
    this.gueule = amorti(this.gueule, this.gCible, 7, dt); this.tete = amorti(this.tete, this.teteC, 1.8, dt); this.accroupi = amorti(this.accroupi, this.accC, 1.2, dt); this.secoue = Math.max(0, this.secoue - dt * .7);
    this.cli -= dt; if (this.cli < 0) this.cli = 1.8 + Math.random() * 5; this.u.uCli.value = this.dort ? 1 : this.cli < .16 ? Math.sin(this.cli / .16 * Math.PI) : 0;
    // regard
    let ry = 0, rz = 0; if (this.regard && !this.dort) { const o = _a.copy(this.regard).sub(this.g.position), k = this.ech; const h = this.P[E.ix.head]; const c = Math.cos(this.cap), s = Math.sin(this.cap), lx = o.x * c - o.z * s, lz = o.x * s + o.z * c, dy = o.y - h.y * k; ry = -Math.atan2(lz, lx); if (Math.abs(ry) > 2.3) ry = 0; ry = clamp(ry, -1.15, 1.15); rz = clamp(Math.atan2(dy, Math.hypot(lx, lz)), -.8, .7); }
    else { ry = Math.sin(this.t * .23) * Math.sin(this.t * .11 + 2) * .45 * (1 - this.tete * .6); rz = 0; } this.rY = amorti(this.rY, ry, 2.2, dt); this.rZ = amorti(this.rZ, rz, 2.2, dt);
    // fouet de la queue : chaque segment suit le précédent
    let c = -this.tour * .16; for (let i = 0; i < this.lacet.length; i++) { this.lacet[i] = amorti(this.lacet[i], c, 5.5 - i * .5, dt); c = this.lacet[i] * 1.06; }
    this.pose(dt, niv);
  }
  pose(dt = 0, niv = 0) {
    const E = this.E, f = E.f, B = E.os, ix = E.ix, L = this.Lq, k = this.ech, ph = this.phase * 2 * Math.PI, act = this.act || 0, co = this.co || 0, t = this.t, h = E.h.hip; for (const q of L) q.identity();
    const resp = Math.sin(t * (1.15 / f.masse ** .35) * (1 + co)), dort = this.dort ? 1 : 0; this.som = amorti(this.som || 0, dort, 1, dt);
    if (f.vol) return this.poseVol(dt, resp);
    const acc = Math.max(this.accroupi, this.som * .92); let bob = Math.cos(ph * 2 + .6) * f.pas * .012 * act * (1 + co * 1.8), rl = Math.sin(ph) * f.roulis * D2R * act, ya = Math.cos(ph) * 2.6 * D2R * act * (f.quad ? .6 : 1);
    const rootY = bob * 1 - acc * h * (f.quad ? .50 : .56) + resp * .004 * h; const R0 = L[0]; eul(R0, rl, ya, (co * -3 + Math.sin(ph * 2) * .9 * act) * D2R - (f.quad ? 0 : acc * -4 * D2R)); this.dy = rootY;
    // dos, cou, tête
    E.dos.forEach((i, n) => eul(L[i], -rl * .5, -ya * .7 + this.tour * .05, resp * .5 * D2R)); const nc = E.cou.length, tb = this.tete * (1 - this.som) + this.som * .55, cn = (nk => nk)(nc);
    const bas = { trex: 58, spino: 60, utah: 62, galli: 118, compso: 95, para: 62, brachio: 105, stego: 16, tricera: 22, ankylo: 12 }[E.id] || 40; const ampl = E.id === 'brachio' ? 1.0 : 1;
    E.cou.forEach((i, n) => { const w = 1 / cn; eul(L[i], -rl * .3 * w, this.rY * .62 * w + Math.sin(t * .31 + n * .6) * .02 * ampl - ya * .4 * w, (-tb * bas * D2R * w * (E.id === 'galli' || E.id === 'brachio' ? (n ? 1 : 1.2) : 1)) + this.rZ * .55 * w + Math.sin(ph * 2 + 1.2 - n * .35) * act * (.012 + .02 * (E.id === 'galli')) + Math.sin(t * .5 + n) * .008 - co * .10 * w * (f.quad ? -.2 : 1)); });
    const hoche = Math.sin(t * 5.5) * this.secoue; eul(L[ix.head], hoche * .16, this.rY * .38 + hoche * .22, tb * bas * D2R * (E.id === 'brachio' ? .45 : .42) + this.rZ * .4 - Math.sin(ph * 2 + 1) * .012 * act + this.gueule * .10); const j0 = E.h.jaw0 * D2R, ouv = this.gueule; if (ix.jaw !== undefined) eul(L[ix.jaw], 0, hoche * .04, j0 * .93 - ouv * (j0 + (f.regime === 'Herbivore' ? .22 : .30)) + (this.mache || 0) * (Math.sin(t * 5) * .5 + .5) * -.10);
    E.queue.forEach((i, n) => { const m = E.queue.length, w = f.queue; eul(L[i], 0, this.lacet[n] * .9 + Math.sin(ph - n * .55 + 1.8) * .035 * act * w * (1 + n * .25) + Math.sin(t * .42 - n * .5) * .022 * w * (1 + n * .2) - ya * (n ? 0 : .8), Math.sin(ph * 2 - n * .5) * .010 * act + Math.sin(t * .33 - n * .4) * .008 + acc * .05 * (n < 3 ? 1 : -.4) + co * .01 + (n < 2 ? resp * .002 : 0) + (1 - n / m) * (this.tang * .0)); });
    // bras des bipèdes
    if (!f.quad && ix.humL !== undefined) for (const c of ['L', 'R']) { const s = c === 'L' ? 1 : -1, o = c === 'L' ? 0 : Math.PI; eul(L[ix['hum' + c]], 0, s * .04, Math.sin(ph + o) * .10 * act + resp * .02 - co * .3 - (this.attaque || 0) * -.6); if (ix['fore' + c] !== undefined) eul(L[ix['fore' + c]], 0, 0, Math.sin(ph + o + .8) * .08 * act + co * .35 + (this.attaque || 0) * .5); }
    // cinématique directe
    const FK = i => { const q = B[i]; if (q.p < 0) { this.R[i].copy(L[i]); this.P[i].copy(q.x); this.P[i].y += rootY; } else { this.R[i].multiplyQuaternions(this.R[q.p], L[i]); this.P[i].copy(q.l).applyQuaternion(this.R[q.p]).add(this.P[q.p]); } }; for (let i = 0; i < B.length; i++) FK(i);
    if (niv < 2) this.jambes(dt, acc, act, co); else this.jambes(dt, acc, act, co, true);
    this.matrices();
  }
  jambes(dt, acc, act, co, loin) {
    const E = this.E, f = E.f, B = E.os, k = this.ech, g = this.g, mI = _m.copy(g.matrixWorld).invert(), h = E.h.hip; const duty = lerp(f.duty, f.quad ? .46 : .36, co), foul = (this.foulee || f.pas * k) / k;
    E.pattes.forEach((p, n) => {
      const J = this.pied[n]; let of = p.cote > 0 ? 0 : .5; if (p.av) of += lerp(.30, .12, co); const u = (this.phase + of) % 1; let x, lev = 0, tour = 0; const D = foul * duty;
      if (u < duty) x = D * (.5 - u / duty); else { const s = (u - duty) / (1 - duty), e = s * s * (3 - 2 * s); x = D * (-.5 + e); lev = Math.sin(Math.PI * Math.min(s * 1.08, 1)) ** .9; tour = Math.sin(Math.PI * 2 * Math.min(s * 1.02, 1)); }
      x *= act * clamp(this.v / (f.marche * .5) + .0); const tr = (this.v < .06 ? act : 0); const leve = lev * f.leve * act * (1 + co * .9) * (p.av ? .85 : 1);
      // appui au sol réel
      _a.set(p.sol.x + x + (p.av ? 1 : 0) * acc * h * .10, 0, p.sol.z * (1 + acc * .10)); let y = 0; if (!loin) { _b.copy(_a).applyMatrix4(g.matrixWorld); const hs = (this.sol ? this.sol(_b.x, _b.z) : haut(_b.x, _b.z)); _b.y = hs; _b.applyMatrix4(mI); const c = clamp(_b.y, -h * .45, h * .45); J.y = J.init ? amorti(J.y, c, 14, dt) : c; J.init = dt > 0; y = J.y; }
      const sol = _c.set(_a.x, y + E.pied * 0 + leve + 0, _a.z); // point d'appui voulu (y=0 : sol)
      const roule = act * (u < duty ? smooth(.62, 1, u / duty) * -.55 : -.55 * (1 - smooth(0, .75, (u - duty) / (1 - duty))) + smooth(.6, 1, (u - duty) / (1 - duty)) * .12) * (p.av || f.quad ? .75 : 1) * clamp(this.v / f.marche, .3, 1.3); void tour; void tr;
      const ca = Math.cos(roule), sa = Math.sin(roule); const dcx = p.dc.x * ca - p.dc.y * sa, dcy = p.dc.x * sa + p.dc.y * ca; const ch = _d.set(sol.x + dcx - (acc * h * (p.av ? .02 : -.02)), sol.y + dcy * (1 - acc * .30) , sol.z + p.dc.z);
      // deux os : hanche -> genou -> cheville
      const H = this.P[p.a]; const dx = ch.x - H.x, dy = ch.y - H.y, dz = ch.z - H.z; let d = Math.hypot(dx, dy, dz); const mx = (p.L1 + p.L2) * .995; if (d > mx) { const s = mx / d; ch.set(H.x + dx * s, H.y + dy * s, H.z + dz * s); d = mx; } d = Math.max(d, Math.abs(p.L1 - p.L2) * 1.05 + .01); const a = Math.acos(clamp((p.L1 * p.L1 + d * d - p.L2 * p.L2) / (2 * p.L1 * d), -1, 1));
      const dir = _a.subVectors(ch, H).normalize(), axe = _b.set(0, 0, 1).addScaledVector(dir, -dir.z).normalize(); const gd = dir.clone().applyAxisAngle(axe, a * p.sens); const Kx = H.x + gd.x * p.L1, Ky = H.y + gd.y * p.L1, Kz = H.z + gd.z * p.L1;
      const ori = (i, vx, vy, vz, rx, ry, rz) => { const r = _q.setFromUnitVectors(_a.set(rx, ry, rz).normalize(), _b.set(vx, vy, vz).normalize()); this.R[i].copy(r); };
      const r1 = B[p.b].x, r0 = B[p.a].x; ori(p.a, Kx - H.x, Ky - H.y, Kz - H.z, r1.x - r0.x, r1.y - r0.y, r1.z - r0.z); ori(p.b, ch.x - Kx, ch.y - Ky, ch.z - Kz, p.chev.x - r1.x, p.chev.y - r1.y, p.chev.z - r1.z); this.P[p.b].set(Kx, Ky, Kz);
      if (p.c !== undefined) { this.P[p.c].copy(ch); if (p.d !== undefined) { const tx = sol.x, ty = sol.y + p.dm.y * (1 - acc * .2) + (lev ? 0 : 0), rd = B[p.d].x, rc = B[p.c].x; this.P[p.d].set(tx + p.dm.x, ty, sol.z + p.dm.z); ori(p.c, tx + p.dm.x - ch.x, ty - ch.y, sol.z + p.dm.z - ch.z, rd.x - rc.x, rd.y - rc.y, rd.z - rc.z); this.R[p.d].setFromAxisAngle(Z, roule * (lev > 0 ? 1.3 * (1 - lev * .3) : .0) - lev * act * .35); } else this.R[p.c].setFromAxisAngle(Z, roule * .9); }
    });
  }
  poseVol(dt, resp) { // battements et plané
    const E = this.E, ix = E.ix, L = this.Lq, bat = this.bat = amorti(this.bat || 0, this.batC ?? .4, 1.5, dt); this.phv = (this.phv || Math.random() * 6) + dt * (5.2 + bat * 1.5) * (bat > .05 ? 1 : .2); const p = this.phv, a = bat; if (this.pose_ === 'pose') { }
    eul(L[0], 0, 0, Math.sin(p + 1.4) * .05 * a); for (const c of ['L', 'R']) { const s = c === 'L' ? 1 : -1, S = Math.sin(p), S1 = Math.sin(p - .7), S2 = Math.sin(p - 1.25); const pl = this.plie || 0; eul(L[ix['hum' + c]], -s * (S * .62 * a + .10 + Math.sin(this.t * .7) * .03 - pl * .2), s * pl * .9, 0); eul(L[ix['fore' + c]], -s * (S1 * .24 * a - .03), -s * pl * 1.6, 0); eul(L[ix['hand' + c]], -s * S1 * .10 * a, -s * pl * .3, 0); eul(L[ix['fin' + c]], -s * (S2 * .32 * a - .05), s * pl * 2.2 + Math.max(-S, 0) * .18 * a * s, 0); eul(L[ix['fip' + c]], -s * (S2 * .22 * a - .04), 0, 0); eul(L[ix['femur' + c]], 0, 0, -.05); }
    eul(L[ix.nk1], 0, this.rY * .3, .1 + this.rZ * .3); eul(L[ix.nk2], 0, this.rY * .3, .1); eul(L[ix.head], 0, this.rY * .4, -.18 - Math.sin(p + 1.4) * .05 * a); eul(L[ix.jaw], 0, 0, E.h.jaw0 * D2R * .9 - this.gueule * .3);
    const B = E.os; for (let i = 0; i < B.length; i++) { const q = B[i]; if (q.p < 0) { this.R[i].copy(L[i]); this.P[i].copy(q.x); } else { this.R[i].multiplyQuaternions(this.R[q.p], L[i]); this.P[i].copy(q.l).applyQuaternion(this.R[q.p]).add(this.P[q.p]); } } this.matrices();
  }
  matrices() { const A = this.sk.boneMatrices, B = this.E.os, u = _c.set(1, 1, 1), br = this.som || 0; void br; for (let i = 0; i < B.length; i++) { _m.compose(this.P[i], this.R[i], u); const e = _m.elements, x = B[i].x; e[12] -= e[0] * x.x + e[4] * x.y + e[8] * x.z; e[13] -= e[1] * x.x + e[5] * x.y + e[9] * x.z; e[14] -= e[2] * x.x + e[6] * x.y + e[10] * x.z; A.set(e, i * 16); } this.sk.boneTexture.needsUpdate = true; }
  /** pose l'animal dans le monde ; incline selon la pente pour les quadrupèdes */
  place(x, y, z, cap, pente = null) { this.g.position.set(x, y, z); this.g.rotation.set(0, cap, 0); if (pente) { this.g.rotation.z = pente.z; this.g.rotation.x = pente.x; } this.g.scale.setScalar(this.ech); this.g.updateMatrixWorld(true); }
  lod(d, vis) { const h = this.E.h.hi[1] * this.ech, r = d / Math.max(h, .4); const n = r < 7 * (Q.tactile ? .7 : 1) ? 0 : r < 26 ? 1 : 2; this.mesh.forEach((m, i) => { m.visible = vis && i === n; m.castShadow = d < Q.portee[1] * 1.1; }); if (this.pl) this.pl.forEach((m, i) => { m.visible = vis && (this.pl.length === 1 ? 1 : i === (n ? 1 : 0)) && r < 160; m.castShadow = d < 40; }); return n; }
  tetePos(o = new V()) { return o.copy(this.P[this.E.ix.head]).applyMatrix4(this.g.matrixWorld); }
  libere() { this.m.dispose(); this.sk.dispose(); }
}
