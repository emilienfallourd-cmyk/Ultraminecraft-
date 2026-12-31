// L'histoire : une visite d'avant-première, puis la nuit. Récit, personnages et mise en scène originaux
import * as THREE from 'three';
import { G, Q, ile, haut, clamp, lerp, amorti, smooth, angle, lire, ecrire } from './base.js';
import { FICHES } from './ossature.js';
import { Personne } from './gens.js';
import { Helico } from './engins.js';
import { Nav, Pilote } from './chemins.js';
import { Traque } from './traque.js';
import { SCENES } from './scenes.js';
const V = THREE.Vector3, { hypot, atan2, PI, sin, cos, min, max, abs } = Math;
export const EQUIPE = { A: 'Anselme', L: 'Loïc', S: 'Solène, par radio', T: 'Solène', I: 'Inès', Q: 'Armand', Y: 'Odile', B: 'Basile', X: 'Une voix', J: 'Vous', G: 'Audioguide' };
const QUI = { A: 'anselme', L: 'loic', I: 'ines', Q: 'armand', Y: 'odile', B: 'basile', T: 'solene' }, TON = { A: [.85, .98], L: [1, 1.06], S: [1.15, 1.05], T: [1.15, 1.05], I: [1.25, 1.1], Q: [.75, .92], Y: [1.3, .95], B: [.95, 1.12] };
export const NOTES = {
  trex: 'Mâchoires massives, vue excellente. Avance à grands pas lents ; son galop n’existe pas, sa marche rapide suffit. Il répond au carillon, tous les soirs.', tricera: 'Vit en petit groupe. S’il secoue la tête, reculez : la charge vient ensuite.', brachio: 'Broute la cime des araucarias. Dans la brume, on prend ses pattes pour des troncs.', para: 'La crête creuse sert de trombone. Le troupeau se répond d’un bout à l’autre de la plaine.', stego: 'Plaques irriguées de sang : elles rosissent quand il a chaud.', ankylo: 'Un char bas sur pattes. La massue de la queue brise un os d’un seul coup.', spino: 'Pêche au bord du Lac Noir, à demi immergé. Ne jamais suivre la rive.', utah: 'Couverte de plumes, chasse en groupe. Répète les sons qu’elle entend, et choisit lesquels.', galli: 'Le plus rapide de l’île. Tout le troupeau tourne ensemble, comme un vol d’étourneaux.', compso: 'De la taille d’une poule. Curieux, voleur de sandwichs.', ptera: 'Ce n’est pas un dinosaure, mais un reptile volant. Niche près du phare et des crêtes.' };
const VUE = { trex: 200, brachio: 320, ptera: 260 };
export const PORTEE_PHOTO = id => VUE[id] || 130;
export const LIEUX = { accueil: 'Pavillon d’accueil', ponton: 'Ponton des Brumes', combe: 'Passerelle de la Combe', hotel: 'Hôtel des Fougères', roi: 'Observatoire du Roi', carillon: 'Tour du carillon', belvedere: 'Belvédère', port: 'Port-Brume', phare: 'Phare de la Corne' };
export const capP = (ax, az, bx, bz) => atan2(-(bz - az), bx - ax), capJ = (ax, az, bx, bz) => atan2(-(bx - ax), -(bz - az));
export class Histoire {
  constructor(jeu) {
    this.j = jeu; this.S = this.lis() || this.neuf(); this.cibles = []; this.balise = null; this.lieux = Object.entries(LIEUX).map(([id, n]) => ({ id, n, x: jeu.monde.P[id].x, z: jeu.monde.P[id].y })); this.fils = []; this.A = []; this.gens = {}; this.voix = 0; this.obj = null; this.cort = null; this.navs = {}; this.h = null; this.pilote = new Pilote(jeu.mule); this.traque = new Traque(jeu);
    for (const n of Object.values(QUI)) { const p = this.gens[n] = new Personne(n, jeu.scene); p.visible = false; } this.helico = new Helico(jeu.scene); this.helico.visible = false; this.helico.murs = null; jeu.traque = this.traque;
    this.traque.surVoix = t => { const c = this.sc?.voix; if (!c) return; const v = c[Math.random() * c.length | 0], d = t.b.pos.distanceTo(jeu.joueur.pos); jeu.son.joue(v[0], { p: t.b.pos.clone().setY(t.b.pos.y + 1.6), v: 1, ref: 9 }); if (t.b.corps) { t.b.corps.gCible = .7; t.b.corps.gueule = .7; } if (d < 60 && this.voix <= 0) jeu.ui.dit('X', v[1], 3); };
  }
  neuf() { return { v: 2, m: 0, photos: {}, lieux: ['accueil'], fini: false, sons: [] }; }
  lis() { try { const s = JSON.parse(lire('mb-visite') || 'null'); return s && s.v === 2 && typeof s.m === 'number' && s.photos ? s : null; } catch { return null; } }
  garde() { const { joueur: J, ciel } = this.j; if (this.S.fini && this.id === 'libre' && !J.siege && this.S.d) Object.assign(this.S, { p: [J.pos.x, J.pos.z, J.cap], h: ciel.heure }); this.S.d = 1; ecrire('mb-visite', JSON.stringify(this.S)); }
  get id() { return this.sc?.id; }
  /** lance ou reprend l'histoire à la scène enregistrée */
  debut() { this.nettoie(); this.S.m = clamp(this.S.m, 0, SCENES.length - 1); this.lance(this.deroule(false)); this.maj(.001); }
  reprend() { this.debut(); }
  *deroule(suite) { while (this.S.m < SCENES.length) { this.sc = SCENES[this.S.m]; this.garde(); if (this.sc.titre && !suite) this.j.ui.titre(this.sc.titre); yield* this.sc.jeu.call(this, suite); suite = true; this.fils = this.fils.filter(f => f === this.actuel || f.parle); this.balai(); this.S.m++; } this.S.m = SCENES.length - 1; }
  /** rugissement, volant : seulement quand l'histoire les donne */
  get sait() { return ['route', 'king', 'aube', 'libre'].includes(this.id); }
  nettoieScene() { const f = this.actuel; this.nettoie(); if (f) this.fils.push(f); }
  nettoie() { const { joueur: J, monde, son, faune } = this.j; this.fils.length = 0; this.j.cVoile = 0; J.torche = false; J.leurres = 0; this.court = this.menace = false; this.barre = this.brumeC = null; J.vehicule = false; this.j.mule.phares = false; if (this.borneK) this.borneK.visible = false; this.balai(); this.traque.vide(); this.traque.nav = null; this.traque.sursis = 0; this.cort = null; this.voix = 0; this.pilote.fini = true; this.pilote.P = null; J.siege = null; J.pv = 100; J.rug = 0; J.fige = false; for (const f of J.vols || []) f.g.removeFromParent(); J.vols = []; this.j.ui.tait(); this.rotor?.arrete(.2); this.rotor = null; son.musique(null); this.j.brume = null; this.h = null; for (const n in this.gens) { const p = this.gens[n]; p.visible = false; p.bord = null; p.vis = null; p.peur = 0; p.etat = 'debout'; p.a.assis = 0; p.hPieds = p.sPieds = 0; p.volant = 0; p.tient = null; p.fixe = false; p.parle = 0; } this.helico.visible = false; if (this.helico.murs) this.helico.murs.off = true; for (const b of faune.B) if (b.scene && !b.libre) { b.scene = null; if (b.logis) { b.o = b.logis.o; b.pos.copy(b.logis.p); b.logis = null; } } for (const id in monde.portails) { monde.portails[id].cible = 0; monde.portails[id].auto = 0; } for (const p of monde.portesI) { p.libre = false; p.cible = p.id?.startsWith('sdb7') ? 1 : 0; } }
  balai() { const L = this.j.monde.actions; for (const a of this.A) { const i = L.indexOf(a); if (i >= 0) L.splice(i, 1); } this.A.length = 0; this.cibles = []; this.obj = null; }
  // ---------- fils d'exécution : yield 3 attend trois secondes, yield () => … attend une condition
  lance(g) { const f = { g, w: 0, fini: false }; this.fils.push(f); return f; }
  avance(dt) { for (const f of [...this.fils]) { if (typeof f.w === 'number') f.w -= dt; let n = 0; while (n++ < 60 && this.fils.includes(f)) { if (typeof f.w === 'function' ? !f.w() : f.w > 0) break; this.actuel = f; const r = f.g.next(); if (r.done) { f.fini = true; this.fils.splice(this.fils.indexOf(f), 1); break; } f.w = r.value ?? .001; } } }
  // ---------- paroles
  dit(c, t, { d = 1.5 + t.length * .056, radio = c === 'S' } = {}) { this.voix = d; this.j.ui.dit(c, t, d); if (radio) this.j.son.effet('radio'); const p = this.gens[QUI[c]]; if (p?.visible) p.parle = d * .9; if (this.j.reglages.voix && TON[c] && window.speechSynthesis) try { speechSynthesis.cancel(); const u = new SpeechSynthesisUtterance(t); u.lang = 'fr-FR'; [u.pitch, u.rate] = TON[c]; u.volume = this.j.reglages.vol; speechSynthesis.speak(u); } catch { /* voix indisponible */ } }
  *dis(...L) { for (const [c, t, o] of L) { yield () => this.voix <= 0; if (typeof o === 'function') o(); this.dit(c, t, typeof o === 'object' ? o : {}); yield () => this.voix <= 0; yield .16; } }
  bavarde(...L) { const f = this.lance(this.dis(...L)); f.parle = true; return f; }
  // ---------- objectifs et actions
  but(b, cible = null, a = this.sc?.titre || '') { this.obj = b ? { a, b } : null; this.cibles = cible ? [cible] : []; }
  /** ajoute une action au monde, retirée à la fin de la scène */
  agir(p, r, texte, f, o = {}) { const a = Object.assign(this.j.monde.action(p, r, texte, f, o.si), o); this.A.push(a); return a; }
  ote(a) { const L = this.j.monde.actions, i = L.indexOf(a); if (i >= 0) L.splice(i, 1); const k = this.A.indexOf(a); if (k >= 0) this.A.splice(k, 1); }
  /** propose une action et attend qu'elle soit faite */
  *fait(p, r, texte, o = {}) { let ok = false; const f = () => { ok = true; }, a = this.agir(p, r, texte, f, o.d ? { ...o, tenir: { d: o.d, f } } : o); yield () => ok; this.ote(a); }
  *vers(x, z, r = 4) { yield () => { const p = this.j.joueur.pos; return hypot(p.x - x, p.z - z) < r; }; }
  d(p) { const q = this.j.joueur.pos; return hypot((p.x ?? p[0]) - q.x, (p.z ?? p[1]) - q.z); }
  souvenir(id, nom) { if (!this.S.sons.includes(id)) { this.S.sons.push(id); this.garde(); this.j.ui.info(`Souvenir sonore enregistré : ${nom}`); this.j.son.effet('ok'); } }
  // ---------- décor
  temps({ h, c, pluie = 0, mouille, brume, noir = false }) { const { ciel, monde, post } = this.j; if (h !== undefined) { ciel.heure = h; } if (c !== undefined) { ciel.couvert = c; ciel.temps = { cible: c, pluie }; if (!pluie) G.uPluie.value = 0; else G.uPluie.value = pluie; } if (mouille !== undefined) { G.uMouille.value = mouille; } ciel.humide = mouille ?? .12; if (h !== undefined) { this.h = h; this.vh = .02; } this.j.brume = brume || null; if (brume) { G.uBrume.value.x = brume[0]; G.uBrume.value.y = brume[1]; } else { G.uBrume.value.x = .00011; G.uBrume.value.y = .0007; } monde.panne(noir); ciel.immediat(); post.saut = true; }
  /** place les personnages : { nom: [x, z, cap, y] } */
  place(L) { for (const n in L) { const [x, z, c = 0, y = null] = L[n], p = this.gens[n], m = this.j.monde; p.visible = true; p.descend(x, z, c, m.sol(x, z, y === null ? 1e9 : y + .6)); p.vis = null; p.fixe = false; } }
  pose(x, z, cap) { this.j.mule.pose(x, z, cap); this.pilote.fini = true; this.j.joueur.vehicule = false; }
  bord(L) { for (const n in L) { const p = this.gens[n]; p.visible = true; p.monte(this.j.mule, L[n]); p.vis = null; p.volant = L[n] === 'pilote' ? .001 : 0; } }
  siege(n) { const { mule, joueur: J } = this.j, [x, , z] = mule.places[n]; J.assoit({ oeil: v => v.set(x + .06, 2.0, z).applyMatrix4(mule.corps.matrixWorld), corps: mule.corps, lim: 2.7 }); }
  /** courbe d'une route, dans un sens ou l'autre, entre deux indices */
  route(n, a = 0, b = 1e9) { const P = ile.plan.roads.find(r => r.n === n).p, m = P.length - 1; a = min(a, m); b = min(b, m); const L = []; if (a <= b) for (let i = a; i <= b; i++) L.push(P[i]); else for (let i = a; i >= b; i--) L.push(P[i]); return L.map(p => [p[0], p[1]]); }
  nav(n) { const N = { accueil: [96, -625, 236, -464], hotel: [282, 198, 505, 332] }[n]; return this.navs[n] ||= new Nav(this.j.monde, this.j.veg, ...N, { pas: n === 'hotel' ? .7 : .75, y: n === 'hotel' ? 92.7 : 72.6 }); }
  // ---------- figurants
  chemin(n, x, z, vit = 1.4, nav = null) { const p = this.gens[n], r = nav ? nav.route(p.pos.x, p.pos.z, x, z) : null; p.va(r || [[x, z]], vit); return p; }
  /** le guide marche et attend le visiteur */
  *mene(n, L, { vit = 1.5, r = 10, rappel = ['A', 'Par ici, restez groupés.'] } = {}) { const p = this.gens[n], J = this.j.joueur; p.va(L, vit); let t = 0, t0 = 0; const f = L.at(-1), devant = () => hypot(J.pos.x - f[0], J.pos.z - f[1]) < hypot(p.pos.x - f[0], p.pos.z - f[1]); while (p.chemin) { if (this.d(p.pos) > r && !devant()) { const sv = p.chemin; p.arrete(); p.vis = () => J.oeil; t0 = 8; while (this.d(p.pos) > r * .62 && !devant()) { t0 += .2; if (t0 > 14 && this.voix <= 0) { t0 = 0; if (rappel) this.dit(...rappel); p.geste('salue', 1.6); } yield .2; } p.vis = null; p.va(sv, vit); } t += .15; yield .15; } }
  suivent(chef, noms, { e = 1.25, d0 = 1.7 } = {}) { this.cort = chef ? { chef: chef === 'J' ? () => this.j.joueur.pos : () => this.gens[chef].pos, L: noms, tr: [], e, d0 } : null; if (!chef) for (const n of noms || []) this.gens[n].arrete(); }
  cortege() {
    const C = this.cort; if (!C) return; const c = C.chef(), T = C.tr, u = T[T.length - 1]; if (!u || hypot(c.x - u[0], c.z - u[1]) > .45) { T.push([c.x, c.z, c.y]); if (T.length > 70) T.shift(); }
    C.L.forEach((n, i) => { const p = this.gens[n]; if (p.bord) return; let d = C.d0 + i * C.e, k = T.length - 1; while (k > 0 && d > 0) { d -= hypot(T[k][0] - T[k - 1][0], T[k][1] - T[k - 1][1]); k--; } if (d > 0) return; const a = T[k], b = T[min(k + 1, T.length - 1)], q = hypot(b[0] - a[0], b[1] - a[1]) || 1, s = (i % 2 ? 1 : -1) * .42, x = a[0] - (b[1] - a[1]) / q * s, z = a[1] + (b[0] - a[0]) / q * s, e = hypot(x - p.pos.x, z - p.pos.z); if (e > 22) { p.pos.set(x, a[2], z); return; } if (e > .8) p.va([[x, z]], clamp(.75 + e * .55, 1, 5.4)); else if (e < .4 && p.chemin) p.arrete(); });
  }
  /** répartit des figurants autour d'un point, tournés vers une cible */
  autour(L, vis, vit = 1.3, nav = null) { for (const n in L) { const [x, z] = L[n], p = this.gens[n]; p.vis = typeof vis === 'function' ? vis : vis ? () => vis : null; const r = nav ? nav.route(p.pos.x, p.pos.z, x, z) : null; p.va(r || [[x, z]], vit); } }
  // ---------- animaux mis en scène
  betes(id) { return this.j.faune.B.filter(b => b.id === id && !b.libre); }
  dirige(b, x, z, cap, o = {}) { b.logis ||= { o: b.o, p: b.pos.clone() }; if (x !== null) { b.pos.set(x, haut(x, z), z); b.cap = cap; if (b.corps) { b.corps.capP = b.corps.cap = cap; } } b.v = 0; b.dir = { vit: 0, cap: null, tc: 0, gu: 0, reg: null, dort: false, vir: .5, ...o }; const F = this.j.faune; b.scene = (_, dt) => { const D = b.dir, C = b.corps; b.peur = b.alerte = 0; b.etat = D.vit ? 'marche' : 'repos'; let cap = D.cap ?? b.cap, vit = D.vit; if (D.ch) { const q = D.ch[0], d = hypot(q[0] - b.pos.x, q[1] - b.pos.z); if (d < 2 + b.r) { D.ch.shift(); if (!D.ch.length) { D.ch = null; D.vit = 0; D.fin?.(); } } else cap = atan2(-(q[1] - b.pos.z), q[0] - b.pos.x); } F.bouge(b, dt, vit, cap, D.vir, true); if (C) { C.regard = typeof D.reg === 'function' ? D.reg() : D.reg; C.teteC = D.tc; C.gCible = D.gu; C.dort = D.dort; C.accC = D.dort ? 1 : 0; C.mache = D.mache ? 1 : 0; C.attaque = 0; } if (D.gu > 0 && D.gd !== undefined && (D.gd -= dt) < 0) D.gu = 0; }; return b; }
  lache(b) { b.scene = null; if (b.logis) { b.o = b.logis.o; if (b.o && !this.j.faune.dedans(b.o, b.pos.x, b.pos.z)) b.pos.copy(b.logis.p); b.logis = null; } b.t = 4; b.etat = 'repos'; }
  crie(b, son, v = 1) { this.j.son.cri(b.id, b.pos, b.ech, v, son); if (b.dir) { b.dir.gu = 1; b.dir.gd = 2.2; } }
  /** le carillon de la tour, entendu de partout */
  carillon(n = 'carillon', v = 1) { const c = this.j.monde.cloche; this.j.son.joue(n, { p: new V(c.x, c.y, c.z), v, ref: 130 }); }
  // ---------- hélicoptère
  poseHelico(x, y, z, cap, regime = 0) { const H = this.helico; H.visible = true; H.vitesse = regime; H.pose(x, y, z, cap); H.regime = regime; if (!H.murs) H.murs = this.j.monde.mur({ x, z, hx: 2.6, hz: 1.1, ry: cap, y0: y, y1: y + 2.6 }); H.murs.off = regime > .1; }
  /** fait suivre une courbe à l'hélicoptère ; renvoie vrai à l'arrivée */
  *vole(P, { v0 = 46, fin = true, alt = 30, depart = 0 } = {}) { const H = this.helico, C = new THREE.CatmullRomCurve3(P, false, 'centripetal'), L = C.getLength(); C.arcLengthDivisions = 600; C.updateArcLengths(); let s = 0, v = depart || v0, t = performance.now(), cp = null; H.g.visible = true; if (H.murs) H.murs.off = true; void t; while (s < L - .3) { const dt = this.dt, r = L - s; v = amorti(v, fin ? min(v0, Math.sqrt(2 * 2.4 * r) + .6) : v0, 1.4, dt); s = min(L, s + v * dt); const p = C.getPointAt(s / L), q = C.getPointAt(min(1, (s + 6) / L)); const sol = max(haut(p.x, p.z), haut(q.x, q.z), 0) + (fin ? alt * smooth(20, 190, r) : alt); H.yv = H.yv === undefined ? p.y : amorti(H.yv, max(p.y, sol), 1.6, dt); H.pos.set(p.x, H.yv, p.z); if (r > 7) { const c = capP(p.x, p.z, q.x, q.z), e = angle(c - H.cap); H.cap += e * (1 - Math.exp(-1.6 * dt)); H.roul = amorti(H.roul, clamp(-e * 1.1, -.36, .36), 1.6, dt); H.tang = amorti(H.tang, v > v0 * .85 ? -.055 : fin ? .085 * smooth(4, 26, v) : 0, 1.1, dt); } this.u = s / L; yield .0001; } H.yv = undefined; }
  // ---------- chaque image
  /** engins : avant le joueur, pour que la vue suive sans retard */
  avant(dt) { const { mule, joueur: J } = this.j; this.dt = dt; if (!J.vehicule) mule.maj(dt, this.pilote.commande(dt)); if (this.helico.visible) { const H = this.helico; H.g.position.copy(H.pos); H.maj(dt); if (this.rotor) { this.rotor.vol(H.vitesse * (J.siege?.helico ? .42 : .9), .2); this.rotor.taux(.35 + .65 * H.vitesse); this.rotor.ou(H.pos); } if (H.vitesse > .5) this.poussiere(dt); } }
  poussiere(dt) { const H = this.helico, y = haut(H.pos.x, H.pos.z), d = H.pos.y - y; if (d < 16 && Math.random() < dt * 60) { const a = Math.random() * 6.283, r = 3 + Math.random() * 5; this.j.part.emet({ x: H.pos.x + cos(a) * r, y: y + .3, z: H.pos.z + sin(a) * r }, [cos(a) * 9, .7, sin(a) * 9], { d: 1.6, r0: .5, r1: 3, c: [.74, .68, .55], a: .20 * (1 - d / 16), f: .8 }); } }
  maj(dt) {
    const { joueur: J, monde, mule, ui, ciel, cam } = this.j; this.dt = dt; this.voix = max(0, this.voix - dt); this.avance(dt); this.cortege(); this.traque.maj(dt); if (this.sc?.fil) this.sc.fil.call(this, dt);
    if (this.h !== null && this.h !== undefined) { const e = this.h - ciel.heure; if (abs(e) > .004) ciel.heure += clamp(e, -dt * (this.vh || .02), dt * (this.vh || .02)); }
    for (const n in this.gens) this.gens[n].maj(dt, cam, (x, z, y) => monde.sol(x, z, y));
    // portails : ils s'ouvrent au carillon quand une navette approche
    const w = J.vehicule || !this.pilote.fini; for (const id in monde.portails) { const p = monde.portails[id], d = hypot(p.p.x - mule.pos.x, p.p.z - mule.pos.z); if (w && d < 48 && !p.cible && !monde.noir && !this.sc?.nuit) { p.cible = 1; this.j.son.joue('carillon', { p: p.borne, v: .5, ref: 9 }); } if (p.cible && !p.tenu && d > 60 && this.d(p.p) > 26) p.cible = 0; }
    if (this.obj) { const c = this.cibles[0]; ui.objectif(this.obj.a, this.obj.b, c ? this.d(c) > 12 ? this.d(c) : 0 : 0); } else ui.objectif();
    for (const l of this.lieux) if (!this.S.lieux.includes(l.id) && this.d(l) < 45) { this.S.lieux.push(l.id); if (this.S.fini) ui.titre(l.n); }
  }
  /** juge une prise de vue ; renvoie la fiche */
  photo(v, img) { const b = v?.b; if (!b) return null; const n = clamp(Math.round((clamp(v.taille * 1.5) * 45 + clamp((v.c - .9) * 10) * 30 + (b.etat === 'chasse' || b.corps.gueule > .5 ? 25 : b.etat === 'marche' || b.etat === 'fuite' ? 18 : b.etat === 'dort' ? 6 : 13))), 5, 100), a = this.S.photos[b.id], neuf = !a; if (neuf || n > a.n) { this.S.photos[b.id] = { n, i: img }; this.garde(); } this.cliche = b.id; return { id: b.id, n, neuf, nom: FICHES[b.id].nom }; }
}
void lerp; void Q; void PI;
