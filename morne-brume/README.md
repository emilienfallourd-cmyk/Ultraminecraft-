# Morne-Brume

Jeu original en monde ouvert, à la première personne : vous prenez votre service, en juin 1993, comme garde d'une réserve de dinosaures sur une île volcanique. L'île, son plan, l'histoire, les personnages, les bâtiments, le véhicule et les créatures ont été imaginés pour ce jeu, qui n'est lié à aucun film ni à aucune marque.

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
| Jumelles, lampe, fusée | clic droit, F, G |
| Carte, carnet, pause | M, N, Échap |

La qualité d'image se choisit dans les réglages (Économe, Équilibré, Élevé, Cinéma) ou par l'adresse : `?q=bas`, `moyen`, `haut`, `ultra`.

## Contenu

- île de 8 km de côté à l'échelle 1:1, 13 routes, 7 enclos, 8 lieux ;
- 11 espèces, 67 animaux, aux proportions des fossiles ;
- 7 missions, puis exploration libre ;
- jour, nuit, pluie et orage.

## Dossiers

- `js/` moteur, monde et règles ; `css/`, `index.html` interface ;
- `data/`, `tex/`, `son/` données produites par `tools/` ;
- `js/batiments.js` construit le parc, dessiné comme un lodge tropical de 1991 : toits de chaume et de bardeaux, pierre de lave, poteaux et balcons de bois, enduit ocre, volets à lames.
- `js/vegetation.js` sème la jungle : 11 essences d'arbres, 11 plantes de sous-bois et un couvre-sol, avec une lisière serrée le long des routes et des massifs autour des bâtiments.
- `js/post.js` calcule les rayons de lumière à travers les vraies ombres du feuillage, puis l'exposition et la courbe de film.
- `tools/` scripts Python qui fabriquent le relief, les textures, les plantes, les animaux et les sons (terminer par `python texte.py`, qui met les données en texte ; `MB_CACHE=atlas.npz python plantes.py geo` refait les plantes sans redessiner les feuilles).

## Crédits et licences

- Textures : toutes calculées par `tools/`, aucune image téléchargée.
- Relief : recomposé à partir de données d'altitude publiques de Kauaʻi (Terrain Tiles sur AWS, USGS).
- Cris et ambiances : sons du jeu libre 0 A.D. (Wildfire Games), CC BY-SA 3.0, retravaillés ; les fichiers de `son/` restent sous cette licence.
- three.js : licence MIT. Police Barlow : licence OFL (`polices/OFL-Barlow.txt`).
