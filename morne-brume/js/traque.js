// La nuit : sens, ruses et déplacements des chasseuses échappées de la Combe
import * as THREE from 'three';
import { G, clamp, amorti, angle } from './base.js';
const V = THREE.Vector3, { hypot, atan2, min, max, abs } = Math, R = Math.random;
export class Traque {
  constructor(jeu) { this.j = jeu; this.L = []; this.leurres = []; this.nav = null; this.sursis = 0; this.musique = 0; this.dVoix = 9; this.crainte = 0; }
  /** libère une chasseuse ; ronde : points [x, z] qu'elle parcourt */
  ajoute(x, z, { cap = 0, ronde = null, y = null, ech = 1, dort = false, voix = true, degats = 34, vue = 1 } = {}) {
    const { faune: F, monde } = this.j, b = F.bete('utah', new V(x, 0, z), null, null, ech); b.pos.y = monde.sol(x, z, y === null ? 1e9 : y + .6); b.cap = cap; b.libre = true; F.B.push(b); const t = { b, ronde, i: 0, etat: dort ? 'fige' : 'ronde', t: 1, al: 0, ch: null, tc: 0, mord: 0, voix, degats, vue, vu: null }; b.scene = (_, dt) => this.pense(t, dt); this.L.push(t); return t;
  }
  retire(t) { const F = this.j.faune, i = F.B.indexOf(t.b); if (i >= 0) F.B.splice(i, 1); if (t.b.corps) { this.j.scene.remove(t.b.corps.g); t.b.corps.libere(); t.b.corps = null; } this.L.splice(this.L.indexOf(t), 1); }
  vide() { while (this.L.length) this.retire(this.L[0]); this.leurres.length = 0; this.j.faune.danger = 0; }
  leurre(p, d = 13) { this.leurres.push({ p: p.clone(), t: d }); }
  /** le rugissement enregistré : toutes s'enfuient */
  rugit(p, r = 45) { let n = 0; for (const t of this.L) if (t.b.pos.distanceTo(p) < r && t.etat !== 'fige') { t.etat = 'fuite'; t.t = 7 + R() * 3; t.fuit = p.clone(); t.al = 0; t.ch = null; n++; } return n; }
  /** regard dégagé entre deux points */
  voit(a, b) { const d = a.distanceTo(b), n = Math.ceil(d / .55), q = { x: 0, y: 0, z: 0 }, m = this.j.monde; for (let i = 1; i < n; i++) { const t = i / n; q.x = a.x + (b.x - a.x) * t; q.z = a.z + (b.z - a.z) * t; q.y = a.y + (b.y - a.y) * t - .45; if (m.pousse(q, .06, .5)) return false; } return true; }
  maj(dt) {
    for (let i = this.leurres.length - 1; i >= 0; i--) if ((this.leurres[i].t -= dt) <= 0) this.leurres.splice(i, 1); this.sursis = max(0, this.sursis - dt); if (!this.L.length) { this.alerte = 0; return; }
    let a = 0; const J = this.j.joueur; for (const t of this.L) { const d = t.b.pos.distanceTo(J.pos); a = max(a, t.etat === 'chasse' ? 1 : t.al * .6 * clamp(2 - d / 25)); } this.alerte = amorti(this.alerte || 0, a, a > (this.alerte || 0) ? 4 : .6, dt); this.j.faune.danger = this.alerte > .75 ? .6 : 0;
    // voix empruntées, de loin en loin
    if ((this.dVoix -= dt) < 0) { this.dVoix = 13 + R() * 14; const L = this.L.filter(t => t.voix && t.etat !== 'chasse' && t.etat !== 'fuite' && t.etat !== 'fige' && t.b.pos.distanceTo(J.pos) > 9); const t = L[R() * L.length | 0]; if (t && this.surVoix) this.surVoix(t); }
  }
  chemin(t, x, z) { if (t.ch && t.bx !== undefined && hypot(t.bx - x, t.bz - z) < 1.2 && t.tc > 0) return; t.tc = .7 + R() * .3; t.bx = x; t.bz = z; const p = t.b.pos, N = this.nav; t.ch = N && N.dans(p.x, p.z) && N.dans(x, z) ? N.route(p.x, p.z, x, z) || (t.perdu = 1, [[p.x, p.z]]) : [[x, z]]; }
  /** avance vers un but ; renvoie la distance restante */
  va(t, x, z, vit, dt, vir = 2.6) {
    const b = t.b, p = b.pos, F = this.j.faune; t.tc -= dt; this.chemin(t, x, z); while (t.ch.length > 1 && hypot(t.ch[0][0] - p.x, t.ch[0][1] - p.z) < .9 + b.v * .12) t.ch.shift(); const [cx, cz] = t.ch[0], cap = atan2(-(cz - p.z), cx - p.x), d = hypot(x - p.x, z - p.z), e = abs(angle(cap - b.cap)); F.bouge(b, dt, vit * clamp(1.35 - e * .7, .18, 1) * (d < 1.2 ? .4 : 1), cap, vir, true); this.pose(b); return d;
  }
  pose(b) { const m = this.j.monde, p = b.pos; m.pousse(p, .42, 1.3); p.y = m.sol(p.x, p.z, p.y + .6); }
  reste(t, dt, cap = null) { const b = t.b; this.j.faune.bouge(b, dt, 0, cap ?? b.cap, 2.2, true); this.pose(b); }
  pense(t, dt) {
    const b = t.b, C = b.corps, p = b.pos, J = this.j.joueur, S = this.j.son, dx = J.pos.x - p.x, dz = J.pos.z - p.z, d = hypot(dx, dz), dy = abs(J.pos.y - p.y), N = Math.max(0, 1); void N; b.t = 1; b.etat = t.etat === 'chasse' ? 'chasse' : 'repos'; if (C) { C.regard = null; C.gCible = 0; C.teteC = 0; C.accC = 0; C.mache = 0; C.dort = false; C.attaque = amorti(C.attaque || 0, 0, 4, dt); } t.mord -= dt; t.t -= dt;
    if (t.etat === 'fige') { if (C && t.regarde) C.regard = J.oeil; return this.reste(t, dt); }
    if (t.script) return t.script(t, dt);
    // sens : vue par devant, ouïe tout autour
    const actif = J.pv > 0 && !J.siege && this.sursis <= 0 && !J.invincible && dy < 3; let vu = false; if (actif && d < 34) { const a = abs(angle(atan2(-dz, dx) - b.cap)), po = (J.discret ? 6.5 : J.torche ? 25 : 14) * t.vue * (G.uEclair.value > .2 ? 1.5 : 1); if (d < po && (a < 1.25 || d < 2.6)) { t.tv = (t.tv || 0) - dt; if (t.tv <= 0) { t.tv = .16; t.net = this.voit(_a.copy(p).setY(p.y + 1.5), _b.copy(J.pos).setY(J.pos.y + (J.discret ? .95 : 1.5))); } vu = t.net; } const o = J.discret ? 1.3 : (J.allure || 0) > 4 ? 17 : (J.allure || 0) > 1 ? 6 : 2; if (d < o && t.etat !== 'leurre') { t.bruit = [J.pos.x, J.pos.z]; t.al = min(1, t.al + dt * (J.allure > 4 ? 1.1 : .45)); } if (vu) t.al = min(1.4, t.al + dt * clamp(2.6 - d / po * 1.9, .5, 3)); } if (!vu) t.al = max(0, t.al - dt * .10); if (vu) t.vu = [J.pos.x, J.pos.z];
    if (t.etat === 'fuite') { const a = atan2(p.x - t.fuit.x, p.z - t.fuit.z); if (C) C.gCible = .3; this.va(t, p.x + Math.sin(a) * 14, p.z + Math.cos(a) * 14, 7.4, dt, 3.2); if (t.t < 0) { t.etat = 'ronde'; t.al = 0; } return; }
    // appât : la voix du guide l'emporte sur tout, sauf à deux pas
    let le = null; for (const l of this.leurres) if (l.p.distanceTo(p) < 48 && (!le || l.t > le.t)) le = l; if (le && !(t.etat === 'chasse' && d < 4)) { t.etat = 'leurre'; t.al = min(t.al, .5); if (C) C.regard = le.p; const e = hypot(le.p.x - p.x, le.p.z - p.z); if (e > 1.9) this.va(t, le.p.x, le.p.z, 4.6, dt); else { if (C) C.teteC = .9; this.reste(t, dt, atan2(-(le.p.z - p.z), le.p.x - p.x)); if (!t.crie_) { t.crie_ = 1; S.cri('utah', p, 1, .7, 'utah_gr'); } } return; } else if (t.etat === 'leurre') { t.etat = 'cherche'; t.t = 4; t.crie_ = 0; t.bruit = null; }
    if (actif && t.al >= 1 && t.vu && t.etat !== 'chasse') { t.etat = 'chasse'; t.t = .55; S.cri('utah', p, 1, 1, R() < .5 ? 'utah1' : 'utah2'); }
    if (t.etat === 'chasse') {
      if (!actif) { t.etat = 'ronde'; t.al = 0; return this.reste(t, dt); } if (C) { C.regard = J.oeil; C.gCible = d < 9 ? .85 : .3; } if (t.t > 0 && d > 5) return this.reste(t, dt, atan2(-dz, dx)); if (t.recul > 0) { t.recul -= dt; const a = atan2(-dx, -dz) + .7; this.va(t, p.x + Math.sin(a) * 8, p.z + Math.cos(a) * 8, 4.6, dt, 3); return; }
      if (d < 2.5 && dy < 1.6) { this.reste(t, dt, atan2(-dz, dx)); if (t.mord < 0 && abs(angle(atan2(-dz, dx) - b.cap)) < 1) { t.mord = 1.6; if (C) { C.gCible = 1; C.attaque = 1; } S.cri('utah', p, 1, .9); J.blesse(t.degats, b); t.recul = 2 + R(); } return; }
      const q = vu ? [J.pos.x, J.pos.z] : t.vu; if (this.va(t, q[0], q[1], 6.3, dt, 3) < 1.6 && !vu) { t.etat = 'cherche'; t.t = 5 + R() * 4; t.al = .6; } if (t.al < .25 && !vu) { t.etat = 'cherche'; t.t = 4; } return;
    }
    if (t.bruit && t.al > .32) { if (C) C.regard = _b.set(t.bruit[0], p.y + 1.2, t.bruit[1]).clone(); if (this.va(t, t.bruit[0], t.bruit[1], 2.5, dt) < 1.6) { t.bruit = null; t.etat = 'cherche'; t.t = 3 + R() * 3; } return; }
    if (t.etat === 'cherche') { if (C) { C.regard = null; C.teteC = .25 * Math.sin(G.uTemps.value * 1.6 + b.k * 9); } this.reste(t, dt, b.cap + Math.sin(G.uTemps.value * .9 + b.k * 7) * .8); if (t.t < 0) { t.etat = 'ronde'; t.al = min(t.al, .3); } return; }
    if (!t.ronde) return this.reste(t, dt); if (t.pause > 0) { t.pause -= dt; if (C && t.tc < 0 && R() < .01) C.gCible = .4; return this.reste(t, dt); } const [x, z, w = 0] = t.ronde[t.i]; t.dur = (t.dur || 0) + dt; if (this.va(t, x, z, 1.7, dt, 1.9) < 1.3 || t.dur > 24) { t.dur = 0; t.i = (t.i + 1) % t.ronde.length; t.pause = w || (R() < .4 ? 1.5 + R() * 2.5 : 0); }
  }
}
const _a = new V(), _b = new V();
