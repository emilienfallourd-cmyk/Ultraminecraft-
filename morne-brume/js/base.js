// Socle commun : qualité, uniformes partagés, relief, matériaux
import * as THREE from 'three';
import { CLAIRIERES, PLATEAUX, TERRASSES, VISITE } from './zones.js';
export const TAILLE = 8192, DEMI = 4096, N = 2048, PAS = 4;
export const clamp = (x, a = 0, b = 1) => x < a ? a : x > b ? b : x;
export const lerp = (a, b, t) => a + (b - a) * t;
export const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
export const amorti = (a, b, k, dt) => lerp(a, b, 1 - Math.exp(-k * dt));
export const angle = a => Math.atan2(Math.sin(a), Math.cos(a));
export function alea(s) { let a = s >>> 0; return () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
export const hash2 = (x, y, s = 0) => { let h = Math.imul(x | 0, 374761393) + Math.imul(y | 0, 668265263) + Math.imul(s | 0, 2147483647 ^ 0x5bd1e995) | 0; h = Math.imul(h ^ h >>> 13, 1274126177); h = Math.imul(h ^ h >>> 15, 0x5bd1e995); return ((h ^ h >>> 14) >>> 0) / 4294967296; };

// ---------- qualité
const tactile = matchMedia('(pointer:coarse)').matches || navigator.maxTouchPoints > 1 && !matchMedia('(pointer:fine)').matches;
const NIVEAUX = {
  bas: { nom: 'Économe', echelle: .7, dprMax: 1.1, ombre: 1024, portee: [22, 85], tex: 512, dinoTex: 1, ciel: 1024, pano: 1024, msaa: 0, ao: false, vol: 0, rayons: false, ssr: false, herbe: [72, .62], herbeLoin: 0, arbres: [26, 85, 900], dens: .55, plantes: 42, grille: 16, lod: 1.9, traine: 90 },
  moyen: { nom: 'Équilibré', echelle: .85, dprMax: 1.5, ombre: 1536, portee: [28, 150], tex: 1024, dinoTex: 1, ciel: 1536, pano: 2048, msaa: 0, ao: true, vol: 6, rayons: true, ssr: false, herbe: [96, .56], herbeLoin: 60, arbres: [34, 120, 1600], dens: .8, plantes: 60, grille: 24, lod: 2.2, traine: 130 },
  haut: { nom: 'Élevé', echelle: 1, dprMax: 1.5, ombre: 2048, portee: [34, 240], tex: 1024, dinoTex: 2, ciel: 2560, pano: 4096, msaa: 4, ao: true, vol: 14, rayons: true, ssr: true, brins: 96, herbe: [150, .48], herbeLoin: 110, arbres: [48, 170, 2600], dens: 1, plantes: 90, grille: 32, lod: 2.4, traine: 180 },
  ultra: { nom: 'Cinéma', echelle: 1, dprMax: 2, ombre: 4096, portee: [40, 320], tex: 1024, dinoTex: 2, ciel: 4096, pano: 4096, msaa: 4, ao: true, vol: 22, rayons: true, ssr: true, brins: 130, herbe: [200, .44], herbeLoin: 150, arbres: [65, 230, 3600], dens: 1, plantes: 120, grille: 32, lod: 3.2, traine: 260 },
};
/** zone des bâtiments couverte par le masque des sols construits : x0, z0, côté */
export const ZONE = [-420, -960, 1536];
export const lire = k => { try { return localStorage.getItem(k); } catch { return null; } };
export const ecrire = (k, v) => { try { localStorage.setItem(k, v); } catch { /* stockage indisponible */ } };
const demande = new URLSearchParams(location.search).get('q') || lire('mb-qualite');
export const Q = { id: NIVEAUX[demande] ? demande : tactile ? 'moyen' : 'haut', tactile, NIVEAUX };
Object.assign(Q, NIVEAUX[Q.id]);
export const sauve = lire;

// ---------- uniformes partagés par tous les matériaux
export const G = {
  uTemps: { value: 0 }, uSoleil: { value: new THREE.Vector3(.4, .7, .3) }, uCouleurSoleil: { value: new THREE.Color(1, 1, 1) }, uVersSoleil: { value: new THREE.Vector3(.4, .7, .3) },
  uHaut: { value: null }, uNorm: { value: null }, uBio: { value: null }, uOmbreMonde: { value: null }, uBruit: { value: null }, uEnvEq: { value: null },
  uVent: { value: new THREE.Vector3(.8, .6, .5) }, uCam: { value: new THREE.Vector3() }, uBrume: { value: new THREE.Vector4(.00011, .0007, .012, 0) }, uPluie: { value: 0 }, uMouille: { value: 0 }, uJour: { value: 1 },
  uPortee: { value: new THREE.Vector2(...Q.portee) }, uJoueur: { value: new THREE.Vector3() }, uForet: { value: 0 }, uEclair: { value: 0 }, uMasque: { value: null }, uLumCarte: { value: null }, uLumNuit: { value: 0 },
};
// ---------- morceaux de shader globaux
const C = THREE.ShaderChunk;
export const COMMUN = /* glsl */`
#ifndef MB_COMMUN
#define MB_COMMUN
uniform float uTemps,uPluie,uMouille,uJour,uForet,uEclair; uniform vec3 uSoleil,uCouleurSoleil,uVersSoleil,uVent,uCam,uJoueur; uniform vec4 uBrume; uniform vec2 uPortee; uniform sampler2D uLumCarte; uniform float uLumNuit;
uniform highp sampler2D uHaut; uniform sampler2D uNorm,uBio,uOmbreMonde,uBruit,uEnvEq;
float h21(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
vec2 h22(vec2 p){vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));q+=dot(q,q.yzx+33.33);return fract((q.xx+q.yz)*q.zy);}
float relief(vec2 p){vec2 g=clamp((p+${DEMI}.)/${PAS}.,vec2(0.),vec2(${N - 2}.99));ivec2 i=ivec2(g);vec2 f=g-vec2(i);
 float a=texelFetch(uHaut,i,0).r,b=texelFetch(uHaut,i+ivec2(1,0),0).r,c=texelFetch(uHaut,i+ivec2(0,1),0).r,d=texelFetch(uHaut,i+ivec2(1,1),0).r;return mix(mix(a,b,f.x),mix(c,d,f.x),f.y);}
vec2 uvMonde(vec2 p){return (p+${DEMI}.+${PAS / 2}.)/${TAILLE}.;}
vec4 bio(vec2 p){return texture2D(uBio,(p+${DEMI}.)/${TAILLE}.);}
vec2 eqUV(vec3 d){return vec2(atan(d.z,d.x)*.15915494+.5,asin(clamp(d.y,-1.,1.))*.31830989+.5);}
vec3 cielFlou(vec3 d){d.y=max(d.y,.035);return textureLod(uEnvEq,eqUV(normalize(d)),1.).rgb;}
float ombreMonde(vec3 p){vec2 s=texture2D(uOmbreMonde,(p.xz+${DEMI}.)/${TAILLE}.).rg;float y=clamp((p.y-relief(p.xz))/16.,0.,1.);
 float n=texture2D(uBruit,(p.xz+uVersSoleil.xz/max(uVersSoleil.y,.15)*600.)*.00016+uTemps*.0006).r;return mix(s.r,s.g,y)*mix(1.,.74+.26*smoothstep(.34,.60,n),uBrume.w);}
// brume : extinction homogène + nappe basse, teintée par le ciel réel
vec3 brumeAir(vec3 c,vec3 p){vec3 v=p-uCam;float d=length(v);vec3 r=v/max(d,.001);float b=uBrume.z;float k=abs(r.y)<1e-3?1.:(1.-exp(-b*r.y*d))/(b*r.y*d);
 float od=d*uBrume.x+uBrume.y*exp(-b*max(uCam.y,0.))*d*k*(1.-exp(-d*.006));float t=exp(-od);float mu=max(dot(r,uVersSoleil),0.);
 vec3 f=textureLod(uEnvEq,eqUV(normalize(vec3(r.x,max(r.y,.05),r.z))),mix(4.4,1.,smoothstep(2500.,9000.,d))).rgb*.86+uCouleurSoleil*(.012*pow(mu,6.)+.03*pow(mu,48.))*uJour;f*=mix(1.,.16+.84*(1.-exp(-d*.007)),uForet);return mix(f,c,vec3(pow(t,.92),t,pow(t,1.10)));}
// flaques : l'eau se retire vers les creux ; x = eau libre, y = auréole mouillée
vec2 flaque(vec2 p,float creux,float w){float a=texture2D(uBruit,p*.043).r*.55+texture2D(uBruit,p*.137+.37).r*.33+texture2D(uBruit,p*.61+.7).g*.12+creux;float s=mix(.93,.475,sqrt(clamp(w,0.,1.)));return vec2(smoothstep(s,s+.022,a),smoothstep(s-.13,s+.01,a));}
vec2 rides(vec2 p,float d){vec2 g=vec2(texture2D(uBruit,p*.9+uTemps*.03).r-.5,texture2D(uBruit,p*.9-uTemps*.027+.5).r-.5)*.012;if(uPluie>.03&&d<34.)for(int k=0;k<2;k++){vec2 c=p*(3.1+float(k)*1.7),i=floor(c),o=h22(i+float(k)*37.);float a=fract(uTemps*(1.1+o.y*.5)+o.x);vec2 r=fract(c)-.5-(o-.5)*.45;float l=length(r);g+=normalize(r+1e-4)*sin((l-a*.45)*46.)*exp(-abs(l-a*.45)*26.)*(1.-a)*.16*uPluie*smoothstep(34.,14.,d);}return g;}
vec3 ventDepl(vec3 p,float w,float ph){float g=texture2D(uBruit,p.xz*.0065-uVent.xy*uTemps*.022).g;float a=(g-.35)*2.2*uVent.z;float s=sin(uTemps*(1.7+ph*1.6)+ph*40.+dot(p.xz,vec2(.21,.17)));
 float f=sin(uTemps*(6.+ph*5.)+ph*91.)*.18;return vec3(uVent.x,0.,uVent.y)*(a*.8+s*.22*(.35+a)+f*.25*(.3+a))*w+vec3(0.,-1.,0.)*(abs(a)*.18+f*.4*(.2+a))*w;}
#endif
`;
C.fog_pars_vertex = '#ifdef USE_FOG\n varying vec3 vMonde;\n#endif';
C.fog_vertex = '#ifdef USE_FOG\n vec4 mbP=vec4(transformed,1.);\n#ifdef USE_INSTANCING\n mbP=instanceMatrix*mbP;\n#endif\n vMonde=(modelMatrix*mbP).xyz;\n#endif';
C.fog_pars_fragment = '#ifdef USE_FOG\n varying vec3 vMonde;\n uniform vec3 fogColor;\n' + '#endif';
C.fog_fragment = '#ifdef USE_FOG\n gl_FragColor.rgb=brumeAir(gl_FragColor.rgb,vMonde);\n#ifdef MB_REFLET\n gl_FragColor.a=1.-clamp(mbRef,0.,1.)*.92;\n#endif\n#endif';
// lumière directionnelle : 1 seul soleil, 2 cascades + ombre du relief
{
  const s = C.lights_fragment_begin, a = s.indexOf('#if ( NUM_DIR_LIGHTS > 0 ) && defined( RE_Direct )'), b = s.indexOf('#pragma unroll_loop_end', a), e = s.indexOf('#endif', b) + 6;
  if (a < 0) throw new Error('version de three inattendue');
  C.lights_fragment_begin = s.slice(0, a).replaceAll('RE_Direct( directLight,', 'if ( directLight.color.r + directLight.color.g > 1e-4 ) RE_Direct( directLight,') + /* glsl */`
#if ( NUM_DIR_LIGHTS > 0 ) && defined( RE_Direct )
 getDirectionalLightInfo( directionalLights[0], directLight );
 float mbOmbre=1.;
 #ifdef USE_FOG
  float mbM=ombreMonde(vMonde);
  #if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 1
   float mbD=length(vMonde.xz-uCam.xz);
   if(receiveShadow&&mbM>.01){
    float o1=1.,o2=1.;float k1=smoothstep(uPortee.x*.72,uPortee.x*.92,mbD),k2=smoothstep(uPortee.y*.72,uPortee.y*.94,mbD);
    if(k1<1.) o1=getShadow(directionalShadowMap[0],directionalLightShadows[0].shadowMapSize,1.,directionalLightShadows[0].shadowBias,directionalLightShadows[0].shadowRadius,vDirectionalShadowCoord[0]);
    if(k1>0.&&k2<1.) o2=getShadow(directionalShadowMap[1],directionalLightShadows[1].shadowMapSize,1.,directionalLightShadows[1].shadowBias,directionalLightShadows[1].shadowRadius,vDirectionalShadowCoord[1]);
    #ifndef MB_OMBRE_LOIN
    #define MB_OMBRE_LOIN 1.
    #endif
    mbOmbre=mix(o1,mix(o2,MB_OMBRE_LOIN,k2),k1);
   }
  #endif
  mbOmbre*=mbM;
 #endif
 directLight.color*=mbOmbre;
 RE_Direct( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
 #ifdef MB_LUM
  // lampes du parc : éclairement précalculé au sol, atténué en hauteur
  if(uLumNuit>.02){vec2 ul=(vMonde.xz-vec2(${ZONE[0].toFixed(1)},${ZONE[1].toFixed(1)}))/${ZONE[2].toFixed(1)};if(ul.x>0.&&ul.y>0.&&ul.x<1.&&ul.y<1.){vec3 lm=texture2D(uLumCarte,ul).rgb;lm*=lm*5.;float hl=max(vMonde.y-relief(vMonde.xz)-3.2,0.);vec3 nl=inverseTransformDirection(geometryNormal,viewMatrix);reflectedLight.directDiffuse+=material.diffuseColor*lm*uLumNuit*exp(-hl*.42)*(.34+.66*max(nl.y,0.))*.318;}}
 #endif
 #ifdef MB_TRANSLUCIDE
  { float tr=pow(max(dot(geometryViewDir,-directLight.direction),0.),3.)*.9+max(-dot(geometryNormal,directLight.direction),0.)*.55; reflectedLight.directDiffuse+=directLight.color*material.diffuseColor*vec3(1.20,1.22,.42)*tr*.318*MB_TRANSLUCIDE; }
 #endif
#endif` + s.slice(e);
}
/** Adapte un matériau three : uniformes partagés, brume, et modifications ciblées */
export function mat(m, cle = '', modif = null, defs = null) {
  if (m.alphaToCoverage) { m.blending = THREE.CustomBlending; m.blendSrc = THREE.OneFactor; m.blendDst = THREE.ZeroFactor; m.blendSrcAlpha = m.blendDstAlpha = THREE.OneFactor; } // l'alpha de l'image sert aux flaques : les bords de feuilles ne doivent pas le baisser
  m.fog = true;
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, G); if (m.userData.u) Object.assign(s.uniforms, m.userData.u);
    if (defs) s.defines = Object.assign(s.defines || {}, defs);
    if (modif) modif(s); const co = t => t.replace('#include <common>', () => '#include <common>\n' + COMMUN); s.vertexShader = co(s.vertexShader); s.fragmentShader = co(s.fragmentShader);
  };
  m.customProgramCacheKey = () => 'mb' + cle; return m;
}
export const rem = (s, a, b) => { if (!s.includes(a)) throw new Error('shader : ' + a.slice(0, 60)); return s.replace(a, () => b); };

// ---------- chargement
export const racine = new URL('..', import.meta.url).href;
export const suivi = { total: 0, fait: 0, texte: '', rappel: null };
const pas = () => { suivi.fait++; suivi.rappel?.(); };
export async function binaire(f) {
  suivi.total++; const r = await fetch(racine + f); if (!r.ok) throw new Error(f + ' : ' + r.status);
  const t = atob(await r.text()), o = new Uint8Array(t.length); for (let i = 0; i < o.length; i++) o[i] = t.charCodeAt(i);
  const b = await new Response(new Blob([o]).stream().pipeThrough(new DecompressionStream('deflate'))).arrayBuffer(); pas(); return b;
}
export async function json(f) { suivi.total++; const r = await fetch(racine + f); if (!r.ok) throw new Error(f); const j = await r.json(); pas(); return j; }
export async function image(f, opt) { suivi.total++; const r = await fetch(racine + f); if (!r.ok) throw new Error(f + ' : ' + r.status); const b = await createImageBitmap(await r.blob(), { colorSpaceConversion: 'none', premultiplyAlpha: 'none', ...opt }); pas(); return b; }
export async function texture(f, { srgb = false, rep = true, aniso = 8, flip = false, taille = 0 } = {}) {
  const im = await image(f, { ...(flip ? { imageOrientation: 'flipY' } : {}), ...(taille ? { resizeWidth: taille, resizeHeight: taille, resizeQuality: 'high' } : {}) });
  const t = new THREE.Texture(im); t.flipY = false; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; if (rep) t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = aniso; t.needsUpdate = true; return t;
}
export async function tableau(fichiers, taille, srgb) {
  const L = await Promise.all(fichiers.map(f => image(f, { resizeWidth: taille, resizeHeight: taille, resizeQuality: 'high' })));
  const c = new OffscreenCanvas(taille, taille), x = c.getContext('2d', { willReadFrequently: true }), d = new Uint8Array(taille * taille * 4 * L.length);
  L.forEach((im, i) => { x.drawImage(im, 0, 0); d.set(x.getImageData(0, 0, taille, taille).data, i * taille * taille * 4); im.close(); });
  const t = new THREE.DataArrayTexture(d, taille, taille, L.length); t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true; t.anisotropy = Q.tactile ? 4 : 8; t.needsUpdate = true; return t;
}
/** format maison : uint32 longueur JSON, JSON, données */
export function paquet(b) { const n = new Uint32Array(b, 0, 1)[0], h = JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, n))); return { h, b, o: 4 + n }; }

// ---------- l'île
export const ile = { H: null, F: null, plan: null, route: null, lacs: null };
export async function chargeIle() {
  const [r, b, p] = await Promise.all([binaire('data/relief.txt'), binaire('data/biomes.txt'), json('data/plan.json')]);
  const u = new Uint8Array(r), H = ile.H = new Float32Array(N * N), q = new Uint16Array(N * N), n2 = N * N; ile.plan = p; p.lakes[2].level = 72.35;
  for (let y = 0, i = 0; y < N; y++) for (let x = 0; x < N; x++, i++) { const d = u[i] << 8 | u[n2 + i]; q[i] = x ? q[i - 1] + d : (y ? q[i - N] + d : d); H[i] = q[i] / 65535 * 800 - 80; }
  const B = new Uint8Array(b), m = 1024, m2 = m * m, bio = new Uint8Array(m2 * 4), sec = new Uint8Array(m2);
  for (let c = 0; c < 5; c++) for (let y = 0; y < m; y++) { let v = 0; for (let x = 0; x < m; x++) { const i = y * m + x; v = v + B[c * m2 + i] & 255; if (c < 4) bio[i * 4 + c] = v; else sec[i] = v; } }
  const R = ile.route = new Uint8Array(n2); for (let y = 0, o = 5 * m2; y < N; y++) { let v = 0; for (let x = 0; x < N; x++) { v = v + B[o + y * N + x] & 255; R[y * N + x] = v; } }
  ile.bio = bio;
  ile.bio = bio; amenage();
  const nm = new Uint8Array(n2 * 4); for (let y = 0, i = 0; y < N; y++) for (let x = 0; x < N; x++, i++) {
    const dx = H[x < N - 1 ? i + 1 : i] - H[x ? i - 1 : i], dy = H[y < N - 1 ? i + N : i] - H[y ? i - N : i], l = 1 / Math.hypot(dx, dy, 8); nm[i * 4] = (-dx * l * .5 + .5) * 255; nm[i * 4 + 1] = (-dy * l * .5 + .5) * 255; nm[i * 4 + 2] = sec[(y >> 1) * m + (x >> 1)]; nm[i * 4 + 3] = R[i]; }
  ile.nm = nm;
  const tex = (d, w, f, ty, mip) => { const t = new THREE.DataTexture(d, w, w, f, ty); t.minFilter = mip ? THREE.LinearMipmapLinearFilter : THREE.NearestFilter; t.magFilter = mip ? THREE.LinearFilter : THREE.NearestFilter; t.generateMipmaps = !!mip; t.anisotropy = mip ? 4 : 1; t.needsUpdate = true; return t; };
  G.uHaut.value = tex(H, N, THREE.RedFormat, THREE.FloatType); G.uNorm.value = tex(nm, N, THREE.RGBAFormat, THREE.UnsignedByteType, true); G.uBio.value = tex(bio, m, THREE.RGBAFormat, THREE.UnsignedByteType, true);
  // plans d'eau : niveau par cellule de 16 m
  const L = ile.lacs = new Float32Array(512 * 512).fill(-99); for (const l of p.lakes) for (const [y, x, k] of l.cells) for (let i = 0; i < k; i++) L[y * 512 + x + i] = l.level;
  G.uLacs = { value: tex(L, 512, THREE.RedFormat, THREE.FloatType) };
  // bruit périodique 256² (4 canaux)
  const nb = 256, D = new Uint8Array(nb * nb * 4), rnd = alea(7), P = []; for (let c = 0; c < 4; c++) for (let o = 0; o < 6; o++) { const k = [4, 8, 12, 24][c] << o; if (k <= 256) { const g = new Float32Array(k * k); for (let i = 0; i < k * k; i++) g[i] = rnd(); P.push([c, k, g, .5 ** o]); } }
  const A = new Float32Array(nb * nb * 4), S = [0, 0, 0, 0]; for (const [c, k, g, w] of P) { S[c] += w; for (let y = 0; y < nb; y++) for (let x = 0; x < nb; x++) { const fx = x / nb * k, fy = y / nb * k, ix = fx | 0, iy = fy | 0; let u = fx - ix, v = fy - iy; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v); const jx = (ix + 1) % k, jy = (iy + 1) % k; A[(y * nb + x) * 4 + c] += w * lerp(lerp(g[iy * k + ix], g[iy * k + jx], u), lerp(g[jy * k + ix], g[jy * k + jx], u), v); } }
  for (let i = 0; i < A.length; i++) D[i] = clamp((A[i] / S[i & 3] - .5) * 1.5 + .5) * 255;
  const t = tex(D, nb, THREE.RGBAFormat, THREE.UnsignedByteType, true); t.wrapS = t.wrapT = THREE.RepeatWrapping; G.uBruit.value = t;
}
/** aménagement : terrasses nivelées, clairières et bas-côtés ouverts autour des lieux de visite, des routes et des clôtures */
function amenage() {
  const H = ile.H, R = ile.route, B = ile.bio, p = ile.plan, S = (a, b, v) => { v = Math.min(1, Math.max(0, (v - a) / (b - a))); return v * v * (3 - 2 * v); };
  for (const t of PLATEAUX) { const m = 26, y = haut(t.rx, t.rz); for (let j = Math.floor((t.z - t.hz - m + DEMI) / PAS); j <= (t.z + t.hz + m + DEMI) / PAS; j++) for (let i = Math.floor((t.x - t.hx - m + DEMI) / PAS); i <= (t.x + t.hx + m + DEMI) / PAS; i++) { const u = Math.abs(i * PAS - DEMI - t.x) - t.hx, v = Math.abs(j * PAS - DEMI - t.z) - t.hz, d = Math.hypot(Math.max(u, 0), Math.max(v, 0)), k = j * N + i, e = y - .04 - H[k]; H[k] += e * (1 - S(0, m, d)) * S(5, 13, R[k] / 255 * 32) * (1 - S(4.5, 9, Math.abs(e))); } }
  for (const t of TERRASSES) { // nivellement : le talus se raccorde sur une quinzaine de mètres, sans toucher la chaussée
    const m = 15, r = Math.hypot(t.hx, t.hz) + m, c = Math.cos(t.ry || 0), s = Math.sin(t.ry || 0), i0 = Math.floor((t.x - r + DEMI) / PAS), i1 = Math.ceil((t.x + r + DEMI) / PAS), j0 = Math.floor((t.z - r + DEMI) / PAS), j1 = Math.ceil((t.z + r + DEMI) / PAS); let q = 0, n = 0;
    for (const u of [-.8, 0, .8]) for (const v of [-.8, 0, .8]) { q += haut(t.x + u * t.hx * c + v * t.hz * s, t.z - u * t.hx * s + v * t.hz * c); n++; } t.y = q / n;
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) { const dx = i * PAS - DEMI - t.x, dz = j * PAS - DEMI - t.z, u = Math.abs(dx * c - dz * s) - t.hx, v = Math.abs(dx * s + dz * c) - t.hz, d = Math.hypot(Math.max(u, 0), Math.max(v, 0)), k = j * N + i, w = (1 - S(2, m, d)) * S(5, 11, R[k] / 255 * 32); H[k] += (t.y - H[k]) * w; }
  }
  const m = 1024, pas = TAILLE / m, W = new Float32Array(m * m), met = (i, j, w) => { if (i >= 0 && j >= 0 && i < m && j < m && w > W[j * m + i]) W[j * m + i] = w; }, bord = (x, z) => 7 * Math.sin(x * .071 + z * .043) + 5 * Math.sin(z * .113 - x * .037);
  const rect = (x, z, hx, hz, ry, f) => { const r = Math.hypot(hx, hz) + 30, c = Math.cos(ry), s = Math.sin(ry); for (let j = Math.floor((z - r + DEMI) / pas); j <= (z + r + DEMI) / pas; j++) for (let i = Math.floor((x - r + DEMI) / pas); i <= (x + r + DEMI) / pas; i++) { const X = (i + .5) * pas - DEMI, Z = (j + .5) * pas - DEMI, dx = X - x, dz = Z - z, u = Math.abs(dx * c - dz * s) - hx, v = Math.abs(dx * s + dz * c) - hz, d = u < 0 && v < 0 ? Math.max(u, v) : Math.hypot(Math.max(u, 0), Math.max(v, 0)); met(i, j, 1 - S(-4, f, d + bord(X, Z))); } };
  for (const o of CLAIRIERES) rect(o.x, o.z, o.hx, o.hz, 0, 12); for (const t of TERRASSES) rect(t.x, t.z, t.hx + 9, t.hz + 9, t.ry || 0, 12);
  // bas-côtés des routes de visite et couloir de surveillance le long des clôtures
  for (const r of p.roads) if (VISITE.includes(r.n)) for (const q of r.p) { const ci = (q[0] + DEMI) / pas, cj = (q[1] + DEMI) / pas; for (let j = Math.floor(cj - 4); j <= cj + 4; j++) for (let i = Math.floor(ci - 4); i <= ci + 4; i++) { const X = (i + .5) * pas - DEMI, Z = (j + .5) * pas - DEMI; met(i, j, 1 - S(13, 25, Math.hypot(X - q[0], Z - q[1]) + bord(X, Z) * .5)); } }
  for (const e of p.enc) { const P = e.pts; for (let k = 0; k < P.length; k++) { const a = P[k], b = P[(k + 1) % P.length], L = Math.hypot(b[0] - a[0], b[1] - a[1]), n = Math.ceil(L / 6); for (let t = 0; t < n; t++) { const x = a[0] + (b[0] - a[0]) * t / n, z = a[1] + (b[1] - a[1]) * t / n, ci = (x + DEMI) / pas, cj = (z + DEMI) / pas; for (let j = Math.floor(cj - 3); j <= cj + 3; j++) for (let i = Math.floor(ci - 3); i <= ci + 3; i++) met(i, j, .96 * (1 - S(9, 17, Math.hypot((i + .5) * pas - DEMI - x, (j + .5) * pas - DEMI - z)))); } } }
  for (let k = 0; k < W.length; k++) { const w = W[k]; if (!w) continue; B[k * 4] *= 1 - w; B[k * 4 + 3] *= 1 - w; B[k * 4 + 2] *= 1 - w * .9; B[k * 4 + 1] = Math.max(B[k * 4 + 1], w * 225); }
}
export function haut(x, z) { let gx = clamp((x + DEMI) / PAS, 0, N - 1.01), gz = clamp((z + DEMI) / PAS, 0, N - 1.01); const i = gx | 0, j = gz | 0, H = ile.H, k = j * N + i; gx -= i; gz -= j; return (H[k] * (1 - gx) + H[k + 1] * gx) * (1 - gz) + (H[k + N] * (1 - gx) + H[k + N + 1] * gx) * gz; }
export function normale(x, z, o = new THREE.Vector3(), e = 2) { return o.set(haut(x - e, z) - haut(x + e, z), 2 * e, haut(x, z - e) - haut(x, z + e)).normalize(); }
const bl = (d, w, c, s, x, z) => { let gx = clamp((x + DEMI) / TAILLE * w - (w === 1024 ? .5 : 0), 0, w - 1.01), gz = clamp((z + DEMI) / TAILLE * w - (w === 1024 ? .5 : 0), 0, w - 1.01); const i = gx | 0, j = gz | 0, k = j * w + i; gx -= i; gz -= j; return ((d[k * s + c] * (1 - gx) + d[(k + 1) * s + c] * gx) * (1 - gz) + (d[(k + w) * s + c] * (1 - gx) + d[(k + w + 1) * s + c] * gx) * gz) / 255; };
export const biome = (x, z, c) => bl(ile.bio, 1024, c, 4, x, z); // 0 forêt, 1 herbe, 2 humide, 3 palmes
export const route = (x, z) => bl(ile.route, N, 0, 1, x, z) * 32;
export function eau(x, z) { const i = clamp((x + DEMI) / 16, 0, 511) | 0, j = clamp((z + DEMI) / 16, 0, 511) | 0, l = ile.lacs[j * 512 + i]; return l > -50 ? l : 0; }
