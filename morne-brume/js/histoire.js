// Histoire originale : la visite d'avant-première de Morne-Brume, 12 juin 1993
import * as THREE from 'three';
import { clamp, lire, ecrire } from './base.js';
import { FICHES } from './ossature.js';
const V = THREE.Vector3;
export const EQUIPE = { A: 'Anselme, guide', L: 'Loïc, pilote', S: 'Solène, chef de réserve', I: 'Inès, photographe', Q: 'Monsieur Quillévéré', Y: 'Madame Quillévéré', B: 'Basile, critique de voyage', G: 'Audioguide', X: '…', J: 'Vous' };
export const NOTES = {
  trex: 'Mâchoires massives, vue excellente. Avance à grands pas lents ; son galop n’existe pas, sa marche rapide suffit.', tricera: 'Vit en petit groupe. S’il secoue la tête, reculez : la charge vient ensuite.', brachio: 'Broute la cime des araucarias. On sent ses pas avant de le voir.', para: 'La crête creuse sert de trombone. Le troupeau se répond d’un bout à l’autre de la plaine.', stego: 'Plaques irriguées de sang : elles rosissent quand il a chaud.', ankylo: 'Un char bas sur pattes. La massue de la queue brise un os d’un seul coup.', spino: 'Pêche au bord du Lac Noir, à demi immergé. Ne jamais suivre la rive.', utah: 'Couvert de plumes, chasse en groupe, craint la flamme des fusées.', galli: 'Le plus rapide de l’île. Tout le troupeau tourne ensemble, comme un vol d’étourneaux.', compso: 'De la taille d’une poule. Curieux, voleur de sandwichs.', ptera: 'Ce n’est pas un dinosaure, mais un reptile volant. Niche près du phare et des crêtes.' };
const VUE = { trex: 200, brachio: 320, ptera: 260 };
export const LIEUX = { accueil: 'Pavillon d’accueil', ponton: 'Ponton des Brumes', combe: 'Passerelle de la Combe', hotel: 'Hôtel des Fougères', roi: 'Observatoire du Roi', carillon: 'Tour du carillon', belvedere: 'Belvédère', port: 'Port-Brume', phare: 'Phare de la Corne' };
export class Histoire {
  constructor(jeu) { this.j = jeu; this.S = this.lis() || { m: 0, e: 0, photos: {}, lieux: ['accueil'], fini: false }; this.f = 0; this.cibles = []; this.balise = null; this.lieux = Object.entries(LIEUX).map(([id, n]) => ({ id, n, x: jeu.monde.P[id].x, z: jeu.monde.P[id].y })); this.M = []; }
  lis() { try { const s = JSON.parse(lire('mb-visite') || 'null'); return s && typeof s.m === 'number' && s.photos ? s : null; } catch { return null; } }
  garde() { const { joueur: J, ciel } = this.j; Object.assign(this.S, { p: [J.pos.x, J.pos.z, J.cap], h: ciel.heure }); ecrire('mb-visite', JSON.stringify(this.S)); }
  get id() { return this.M[this.S.m]?.id; }
  debut() { }
  evt() { }
  maj() { }
  /** juge une prise de vue ; renvoie la fiche */
  photo(v, img) { const b = v?.b; if (!b) return null; const n = clamp(Math.round((clamp(v.taille * 1.5) * 45 + clamp((v.c - .9) * 10) * 30 + (b.etat === 'chasse' || b.corps.gueule > .5 ? 25 : b.etat === 'marche' || b.etat === 'fuite' ? 18 : b.etat === 'dort' ? 6 : 13))), 5, 100), a = this.S.photos[b.id], neuf = !a; if (neuf || n > a.n) { this.S.photos[b.id] = { n, i: img }; this.garde(); } const r = { id: b.id, n, neuf, nom: FICHES[b.id].nom }; if (neuf) this.evt('photo'); return r; }
}
export const PORTEE_PHOTO = id => VUE[id] || 130;
void V;
