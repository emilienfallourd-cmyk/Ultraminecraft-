// Plan d'aménagement de Morne-Brume : clairières, terrasses et emprises des quartiers (coordonnées du monde, en mètres)
/** grandes pelouses ouvertes : centre, demi-côtés */
export const CLAIRIERES = [
  { x: 172, z: -552, hx: 118, hz: 116 }, // quartier d'accueil
  { x: 466, z: 268, hx: 146, hz: 176 }, // quartier de l'hôtel
  { x: 262, z: -822, hx: 46, hz: 40 }, // ponton
  { x: 612, z: 456, hx: 34, hz: 34 }, // observatoire
  { x: 222, z: -150, hx: 24, hz: 22 }, // passerelle
  { x: 290, z: 236, hx: 26, hz: 24 }, // carillon
];
/** plateaux des deux quartiers, ramenés au niveau de leur bâtiment central (rx, rz) */
export const PLATEAUX = [
  { x: 165, z: -552, hx: 106, hz: 104, rx: 165, rz: -565 },
  { x: 466, z: 268, hx: 134, hz: 124, rx: 450, rz: 270 },
];
/** terrasses aplanies au bord de la boucle : id, centre, demi-côtés, cap */
export const TERRASSES = [
  { id: 'relais', x: -27, z: -521, hx: 20, hz: 13, ry: 2.39 }, // restaurant panoramique, avant la Grande Prairie
  { id: 'clinique', x: 114, z: 18, hx: 24, hz: 15, ry: 3.71 }, // soins aux animaux
  { id: 'centrale', x: 87, z: -168, hx: 24, hz: 17, ry: 1.48 }, // production électrique des clôtures
  { id: 'residence', x: 216, z: -395, hx: 24, hz: 17, ry: -1.9 }, // logements du personnel
  { id: 'poste', x: 323, z: -585, hx: 18, hz: 10, ry: 4.66 }, // surveillance et transmissions
  { id: 'reservoirs', x: 267, z: 134, hx: 18, hz: 12, ry: 2.3 }, // eau et pompes
];
/** routes ouvertes aux visiteurs : bas-côtés dégagés, bordures, marquage, éclairage */
export const VISITE = ['etang', 'versprairie', 'prairie', 'verscombe', 'verscarillon', 'hotel', 'montee'];
