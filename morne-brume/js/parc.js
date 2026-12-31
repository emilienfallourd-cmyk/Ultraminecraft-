// Le parc de visiteurs : héliport, pavillon d'accueil, hôtel, ponton des Brumes, observatoires, tour du carillon
import * as THREE from 'three';
import { G, Q, ile, haut, clamp, lerp, hash2 } from './base.js';
import { Atelier, M, INT, KIT } from './atelier.js';
import { Monde, TEINTES } from './batiments.js';
export class Parc extends Monde {
  construit() {
    const P = ile.plan.pads, at = (n, ry = 0) => new Atelier(P[n].x, P[n].z, P[n].y, ry); this.P = P; this.pts = {}; for (const n in P) { const [a, b, c, d] = P[n].b; this.exclu.push([P[n].x + (a + c) / 2, P[n].y + (b + d) / 2, (c - a) / 2, (d - b) / 2]); }
    this.garage = new THREE.Vector3(205, 72, -470); this.pts.depart = new THREE.Vector3(165, 72, -565);
    this.port(at('port')); this.phare(at('phare')); this.belvedere(at('belvedere')); this.clotures(); if (new URLSearchParams(location.search).get('kit')) this.vitrine(at('accueil')); this.masque(); void INT; void M; void G; void Q; void haut; void clamp; void lerp; void hash2; void TEINTES;
  }
  /** salle d'essai : toutes les pièces alignées (paramètre kit=1) */
  vitrine(K) { K.b('dalle', 0, -.4, 0, 60, .42, 40, 0xffffff); K.sol(0, 0, 30, 20, .02); K.b('pierre', 0, -.38, -12, 24, .42, 12, 0xffffff); K.b('crepi', 0, 0, -19, 30, 4, .3, 0xe8d9b6); K.b('bardage', -16, 0, -10, .3, 4, 18, 0x2c5a4b); Object.keys(KIT).forEach((n, i) => K.pose(n, -13 + (i % 12) * 2.4, KIT[n].b[1] < -.5 ? .1 - KIT[n].b[1] : .04, 8 - Math.floor(i / 12) * 4.2)); K.finit(this, 900); }
}
