# Morne-Brume

Jeu original en monde ouvert, à la première personne. Juin 1993 : vous êtes l'un des visiteurs invités à l'avant-première d'une réserve de dinosaures, sur une île volcanique. L'île, son plan, l'histoire, les personnages, les bâtiments, les véhicules, les couleurs, la musique et les créatures ont été imaginés pour ce jeu, qui n'est lié à aucun film ni à aucune marque.

## Jouer

Le jeu se compose de fichiers statiques. Depuis ce dossier :

    python3 -m http.server 8000

puis ouvrir `http://localhost:8000`. WebGL 2 est nécessaire. Sur téléphone, les commandes tactiles apparaissent d'elles-mêmes ; le mode paysage est conseillé.

| Action | Clavier et souris |
| --- | --- |
| Se déplacer, conduire | Z Q S D ou flèches |
| Agir, monter, ouvrir | E |
| Courir, s'accroupir | Maj, Ctrl |
| Appareil photo, déclencher | C, puis clic |
| Jumelles, lampe, leurre | J ou clic droit, F, G |
| Carte, carnet, pause | M, N, Échap |

La qualité d'image se choisit dans les réglages (Économe, Équilibré, Élevé, Cinéma) ou par l'adresse : `?q=bas`, `moyen`, `haut`, `ultra`.

## Contenu

- île de 8 km de côté à l'échelle 1:1, 7 enclos, une boucle de visite et ses haltes ;
- 11 espèces, 67 animaux ;
- une histoire en 16 scènes : arrivée en hélicoptère, visite guidée en navette, hôtel, nuit d'orage, aube ; puis exploration libre ;
- 7 personnages sculptés et animés ;
- jour, crépuscule, nuit, pluie et orage, flaques à reflets.

## Dossiers

- `js/` moteur, monde et règles ; `css/`, `index.html` interface ;
- `data/`, `tex/`, `son/` données produites par `tools/` ;
- `js/parc.js`, `js/batiments.js`, `js/decor.js` construisent le parc : béton, acier galvanisé, zinc à joints debout, pierre de lave ; le bois reste à l'intérieur de l'hôtel.
- `js/ville.js` bâtit la ville des visiteurs (galeries, muséum, planétarium, serre, résidences, lagon, parkings, services au bord de la boucle) et la voirie : bordures, marquage, éclairage, glissières.
- `js/zones.js` est le plan d'aménagement : clairières, terrasses nivelées et routes ouvertes aux visiteurs ; `js/base.js` l'applique au relief et à la végétation au chargement.
- `js/atelier.js` assemble les pièces et calcule les matières ; `Atelier.fer` convertit une structure de bois en acier.
- `js/scenes.js`, `js/histoire.js` racontent l'histoire ; `js/gens.js` anime les personnages ; `js/traque.js` règle les poursuites de nuit.
- `js/vegetation.js` sème la jungle : 11 essences d'arbres, 11 plantes de sous-bois et un couvre-sol, avec une lisière serrée le long des routes et des massifs autour des bâtiments.
- `js/post.js` calcule les rayons de lumière à travers les vraies ombres du feuillage, puis l'exposition et la courbe de film.
- `tools/` scripts Python qui fabriquent le relief, les textures, les plantes, les animaux et les sons (terminer par `python texte.py`, qui met les données en texte ; `MB_CACHE=atlas.npz python plantes.py geo` refait les plantes sans redessiner les feuilles).

## Crédits et licences

- Textures : toutes calculées par `tools/`, aucune image téléchargée.
- Relief : recomposé à partir de données d'altitude publiques de Kauaʻi (Terrain Tiles sur AWS, USGS).
- Cris et ambiances : sons du jeu libre 0 A.D. (Wildfire Games), CC BY-SA 3.0, retravaillés ; les fichiers de `son/` restent sous cette licence.
- three.js : licence MIT. Police Barlow : licence OFL (`polices/OFL-Barlow.txt`).
