# SPEC : Cavepatate (v1 implémentée · v2 « hameaux et églises » à implémenter)

## Vision

De rares et **immenses caves** souterraines envahies par la pomme de terre, générées dans le monde normal entre **Y −5000 et −3000**. On y trouve de la roche-tubercule, des collines de chair de patate, des patates géantes, des arbres-tubercules, une flétrissure verdâtre et des ruines. L'esprit s'inspire de la *Poisonous Potato Update* de Minecraft, mais tout le contenu est original.
**Hors périmètre** : dimension, portail, créatures hostiles, contenu non-patate. Créatures voulues par l'utilisatrice, toutes avec Mobs Redo : la Fun frite (v3), le Germinator (v4) et la Patatastrophe (v5), inoffensives, et le Tuberculon (v6), pacifique, qui ne riposte que si on l'attaque.
L'architecture de génération est calquée sur celle du mod Friandises du même auteur (`~/Documents/Friandises`).

## Génération (src/cave.lua, src/mapgen.lua)

- **Placement** (révisé le 2026-11-25 : « mon monde fait 10 000 blocs de chaque côté, 4 caves doivent s'y générer ») : une cave par cellule de 10 000 nœuds (chance 1), grille alignée sur 0. La carte de −10 000 à 10 000 en X et en Z contient donc **exactement 4 caves, une par quart**. Une cave qui chevaucherait une caverne de Friandises est déplacée dans sa cellule (16 essais) au lieu d'être supprimée. Vérifié sur deux graines (12345 et celle du monde de l'utilisateur), avec Friandises chargé : 4 caves entièrement dans la carte, la plus proche caverne de Friandises à plus de 1 600 nœuds. Au-delà de ±10 000 (le monde va jusqu'à ±31 007), les autres cellules ont aussi leur cave. Le tirage est déterministe : `PcgRandom(graine du monde, cx, cz)`.
- **Forme** : ellipsoïde rx/rz de 120 à 200, ry de 68 à 82 (hauteur libre d'environ 100 à 120 nœuds, relevée de 50 à la demande de l'utilisateur), déformé par un bruit 3D (WARP 0,25). Coque `1 ≤ d < 1,25` (roche-tubercule veinée de patate et de chair), contamination progressive de la pierre jusqu'à `d < 1,6`.
- **Alignement** : le sol de base est placé 14 nœuds au-dessus du bas d'un chunk, pour que les grandes structures tiennent dans un seul chunk.
- **Sol** : `floor_base + bruit × 10` ; cuvettes noyées sous `floor_base − 3`. Pas de piliers naturels (retirés à la demande de l'utilisateur).
- **Sous-biomes** (bruits 2D) : Flétrissure (< −0,45), Râpures (bruit dédié > 0,5), Bosquet (> 0,2), Champs (le reste). Sentiers (|bruit| < 0,035) dans Champs et Bosquet.
- **Structures** (src/structures.lua) : elles n'écrivent jamais hors du chunk et réservent leur zone. Patates géantes, arbres-tubercules, stalagmites et stalactites, patates suspendues, rideaux de racines, silos effondrés (coffre), autels des germes, arène (une par cave : site le plus plat près du centre, construite par le seul chunk qui la contient, 2 coffres riches).
- **Petites décorations** : germes, plants `farming:potato_4`, tapis de pelures, racines et pointes au plafond.
- **Lumière** : cave **naturellement lumineuse**, sans bloc lumineux visible. Lumière invisible `cavepatate:cave_light` (niveau 14 par défaut) en grille serrée : une colonne sur deux en x et en z, un point à 2 nœuds au-dessus du sol (ou de l'eau) puis tous les 4 nœuds, décalé de 2 d'une colonne à l'autre ; la plupart des cases d'air sont au niveau 12 ou 13 (l'ancienne grille en quinconce tous les 8 nœuds donnait 9 à 11, jugé trop sombre). Posée après les structures, là où l'air est resté libre. Pas d'ambre (retiré à la demande de l'utilisateur).
- **Ambiance** (src/ambience.lua, réglage `cavepatate_cavity_ambience`) : dans une cave, ciel uni et brouillard jaune pâle `#e9d89a` commençant à 75 % de la distance de vue, saturation 1,1 ; tout est rendu à la sortie. L'utilisateur a trouvé une brume plus jaune et plus dense trop présente.
- **Butin** : marqueurs `cavepatate:loot` / `loot_rich` remplacés par un `default:chest` garni par un LBM (`run_at_every_load = true`).
- Les nœuds de la cave ont `is_ground_content = false`. Sinon les grottes de MTG creusent la coque à la jointure des chunks : un artefact constaté puis corrigé.
- **Compatibilité caverealms** : caverealms décore aussi les chunks voisins déjà générés (champignons géants, vers luisants, stalactites), et ces décorations flottaient dans la cave. Le générateur passe désormais après caverealms et everness (dépendances optionnelles). Il garde une copie de la zone avant les autres mods, puis remet autour du chunk ce qu'ils y ont changé dans l'emprise des caves (méthode de paleocave). Vérifié par une génération headless (graine 12345, mapgen v7) : 175 nœuds caverealms et 338 de pierre flottaient avant la correction, aucun après.

## Blocs : équivalents originaux de la Poisonous Potato Update

L'utilisateur tient à avoir **tous** les blocs de la dimension. Chacun a un équivalent original : nom, texture et forme sont les nôtres, avec le même rôle.

| Update (référence) | Cavepatate | Fichier |
|---|---|---|
| Potone (+ dalle, escalier, muret) | `tuberstone` (+ moellon, briques, formes) | nodes.lua, shapes.lua |
| Taterstone (+ formes) | `starchstone` (roche d'amidon) | nodes.lua, shapes.lua |
| Minerais de potone | `tuberstone_with_{coal,iron,copper,tin,gold,mese,diamond}` (les minerais MTG de la coque sont convertis) | nodes.lua |
| Minerai de patate empoisonnée (+ deepslate) | `tuberstone_with_blight` → `blighted_potato` | nodes.lua |
| Minerai de résine | `tuberstone_with_sap` → `toxic_sap` | nodes.lua |
| Peelgrass / corrompu | `peel_turf` / `blighted_peel_turf` | nodes.lua |
| Terre de pomme | `tuber_soil` | nodes.lua |
| Poison farmland (+ humide) | `tuber_farmland` / `_wet` (labourable, cultivable) | nodes.lua |
| Poison path | `tuber_path` | nodes.lua |
| Gravtater | `potato_gratings` (tombe, groupe sand) | nodes.lua |
| Potato bud | `tuber_spike` (wallmounted, blesse) | nodes.lua |
| Potato flower | `tuber_flower` (teinture violette) | nodes.lua |
| Weak / strong roots | `hanging_root` (« racine faible ») / `strong_root` | nodes.lua |
| Powerful potato | `mighty_potato` (fait pousser des racines robustes) | nodes.lua |
| Vicious potato | **non repris** : il attaque les joueurs, donc assimilé à un mob (refus de l'utilisateur) | — |
| Potato fruit (lumineux, empoisonne) | `tuber_fruit` | wood.lua |
| Floatato (nuage, posable dans le vide) | **retiré à la demande de l'utilisateur** (pas de nuages) | — |
| Floatater (vole quand activé) | `floatater` (s'élève au clic droit avec sa charge) | machines.lua |
| Ambre (bloc, cristaux, éclats) | **retiré à la demande de l'utilisateur** | — |
| Bloc de pelures corrompues | `blighted_peel_block` (animé, lumineux ; ne fait apparaître aucun mob) | blocks.lua |
| Blocs de pelures (16 couleurs) | `peel_block` + 15 teintes MTG | blocks.lua |
| Bloc de patate empoisonnée (+ 4 compressions) | `blighted_potato_block` + `_compressed/_double/_triple/_quadruple` | blocks.lua |
| Poisonous mashed potato (couches) | `blighted_mash` (leveled, pas de dégâts de chute, pas de saut) | blocks.lua |
| Poisonous potato head | `blighted_head` | blocks.lua |
| Baked / charred / expired potato bricks (+ formes) | `baked_brick` / `charred_brick` / `stale_brick` | blocks.lua, shapes.lua |
| Frying table | `fryer` | machines.lua |
| Poisonous potato cutter | `potato_slicer` | machines.lua |
| Potato refinery | `refinery` | machines.lua |
| Potato battery | `tuber_battery_off/on` | machines.lua |
| Pedestal | `pedestal` (décoratif) | machines.lua |
| Potato wood family (sprouts, stem, planks, leaves, pedicule, door, trapdoor, fence, gate, stairs, slab) | `tuber_sprout`, `tuber_stem`, `tuber_planks`, `tuber_leaves`, `tuber_pedicel`, porte, trappe, barrière, rambarde, portillon, formes | wood.lua |
| Objets : poisonous potato, slices, peels, sticks, hash browns, oils, toxic resin | `blighted_potato`, `blighted_slice`, `potato_peel`, `potato_sticks`, `fries`, `hash_brown`, `potato_oil`, `toxic_oil`, `toxic_sap` | items.lua |

**Non repris, avec la raison :**
- portail : exclu par l'utilisateur ;
- big brain : l'expérience n'existe pas dans MTG ;
- panneaux, boutons, plaques de pression : il n'y a pas d'API MTG pour les panneaux, et les autres demandent mesecons ;
- variante « inversée » de la pile : elle n'a de sens qu'avec un signal redstone/mesecons ;
- affichage d'un objet sur le piédestal ;
- mobs.

**Structures** : colisée → arène ; village → hameaux de chaumières avec église (v2), potagers, silos, autels ; ruined portatol → arche effondrée sans portail ; mineshaft → galerie ; geode → géode ; hash well → puits calciné.

**Biomes** : Fields → Champs, Arboretum → Bosquet, Corruption/Wasteland → Flétrissure, Hash → Râpures.

**More Blocks** : `stairsplus:register_all` pour roche-tubercule, briques de tubercule, roche d'amidon, les 3 briques de patate et les planches. Sans More Blocks, ce sont les escaliers et dalles de MTG.

## v2 : hameaux et églises (choix de l'utilisateur, 2026-11-25)

Des **hameaux** de chaumières en briques de patate, chacun avec son **église**, intacts, meublés et déserts (pas de mobs). Les formes de **More Blocks** (pentes, escaliers, dalles, panneaux, micro-blocs) donnent les toits, les meubles et les détails. Plans et architecture originaux : aucun plan de village ou d'église de Minecraft n'est repris.

Décisions de l'utilisateur : des hameaux (pas de grand village), des églises, des chaumières en briques (pas de patates creusées), intactes et meublées. Le reste est tranché par les valeurs par défaut notées *(défaut)*.

### Placement

- **Toute cave a des hameaux** (précision de l'utilisateur : « une cave contient forcément des hameaux ») : 2 ou 3 par cave, tirage déterministe, maximum réglable de 1 à 3. Pas de maison isolée hors des hameaux. Vérifié sur les 122 caves d'une carte (graine 12345) : 65 en ont 2, 57 en ont 3.
- Chaque hameau tient **entier dans un chunk** et n'est construit que par ce chunk, comme l'arène. Son site est le centre d'un chunk, calculé par une fonction pure `cave.hamlet_sites(cav)` (bruits du sol seulement, mis en cache dans `cav`). Le hameau se construit donc à l'identique, quel que soit l'ordre de génération.
- Conditions du site *(défaut, assouplies à l'implémentation : avec un écart ≤ 8 et « tout au sec », aucune des 4 caves de la graine de test n'avait de site)* :
  - centre et au moins 3 coins sur 4 (à ±26) en Champs ou en Bosquet, ces points à moins de 0,7 en distance normalisée horizontale ;
  - place au moins 3 nœuds au-dessus du lac (les fondations comblent les mares) ;
  - écart de hauteur ≤ 16 sur l'emprise (chaque bâtiment est nivelé, à ±3 de la place) ;
  - tout le hameau dans le chunk en hauteur ;
  - pas dans le chunk de l'arène, ni dans un chunk voisin d'un autre hameau.

  Parmi les sites valides, on garde les plus plats, puis on les tire au sort.
- Emprise ≤ 64×64, centrée dans le chunk (8 nœuds de marge). Le sol de la cave est aligné à 14 nœuds au-dessus du bas d'un chunk, ce qui laisse la hauteur nécessaire au clocher.
- Le hameau est construit juste après l'arène et **réserve** son emprise : les grandes structures du sol l'évitent.

### Composition d'un hameau

```
        ┌───┐   ┌─────┐
        │ M │   │  M  │          M = chaumière (porte vers la place)
        └─┬─┘   └──┬──┘          É = église (clocher côté place)
   ┌──┐   ·········          ⌂ = puits      ¤ = lampadaire
   │M ├···· ¤ ⌂ ¤ ·····┌─────────┐   · = chemin     # = potager clos
   └──┘   ·········  É  ║ (nef)    │
     ###      │       └─────────┘
     ###    ┌─┴─┐
            │ M │
            └───┘
```

- **1 église et 3 chaumières**, une par côté d'une petite place, plus une quatrième chaumière dans un coin une fois sur deux. Au centre, un **bassin d'huile de friture** bordé de briques calcinées, autour d'une **patate monumentale** (5 de haut) coiffée d'un germe lumineux. Il remplace le puits à toit sur poteaux, que la revue jugeait trop proche du puits des villages de Minecraft. Autour, 4 **lampadaires** (poteau de barrière de tubercule surmonté d'un fruit de tubercule lumineux).
- **Chemins** de `tuber_path` de chaque porte jusqu'à la place, sur le relief.
- 1 ou 2 **potagers clos** (terre labourée humide, plants de patates si Farming Redo, barrière de tubercule et portillon) entre les maisons *(défaut)*.
- Les bâtiments des côtés ont leur plancher **au niveau de la place** : leur seuil touche son bord, sans marche. La revue avait relevé des portes perchées ou enterrées de 3 nœuds. Ceux des coins et les potagers suivent le sol naturel, à un nœud au plus de la place. Chacun repose sur une **fondation** : la roche d'amidon comble jusqu'au solide, et l'air est dégagé au-dessus, comme pour l'arène.
- La terre labourée humide des potagers sèche avec le temps, car l'huile n'est pas de l'eau pour Farming Redo. C'est assumé : les plants posés sont déjà mûrs.
- Les portes regardent vers la place. Les dispositions (nombre, places, orientations, variantes) sont tirées par un `PcgRandom` propre au site.

### Chaumière (3 à 4 par hameau)

- Plan rectangulaire, extérieur de 9 ou 11 (façade) sur 7 ou 9, un niveau sous un toit à deux pans dont le faîte court le long de la façade *(défaut)*.
- **Murs** : soubassement de roche d'amidon, murs en briques de patate cuite, poteaux d'angle et sablières en tige de tubercule. Variantes : murs en briques de patate rassise ou en planches de tubercule.
- **Toit** : pentes More Blocks (`slope`) avec un débord d'un nœud, faîtage (bloc plein + dalle), pignons en planches, cheminée en briques calcinées dans le mur du fond, entrait en tige couchée. Matériau tiré parmi briques calcinées, planches de tubercule et briques rassises.
- **Ouvertures** : porte de tubercule (mod `doors`), fenêtres en `default:glass` en façade, au fond et sur les pignons.
- **Meubles** : table (dalle retournée), 2 chaises (escaliers), tapis de pelures 3×3, friteuse (ou trancheuse, 1 fois sur 3) devant l'âtre, garde-manger (bloc de patates et bloc de pelures), fruit de tubercule pendu à l'entrait, **un coffre** (butin commun, marqueur `cavepatate:loot`). Écart : pas de `default:bookshelf`, car posée au VoxelManip, elle n'aurait ni inventaire ni formulaire.
- L'intérieur est éclairé par la lumière invisible de la cave, posée après les structures dans l'air resté libre. Il n'est jamais sombre.

### Église (1 par hameau)

- **Nef** : extérieur 10×15 (intérieur 8×13) en briques de roche-tubercule, 4 contreforts de chaque côté coiffés d'une pente, toit à deux pans en pentes de briques calcinées, vitrail dans le pignon du chevet.
- **Clocher** carré de 6×6 du côté de l'entrée, corniche à 14 à 16 nœuds et flèche au-dessus (environ 20 nœuds au total). Il a une chambre des cloches ouverte sur les 4 faces (arcs en escaliers retournés) et une **patate vigoureuse pendue à une racine** en guise de cloche. La flèche pyramidale alterne anneaux de pentes (angles en `slope_outer`) et assises pleines. Écart : la tour fait 6 de large pour centrer la porte double, donc la flèche se termine par 4 pentes d'angle et n'a pas de germe au sommet.
- **Intérieur** : allée centrale en tapis de pelures, 4 rangées de **bancs** en escaliers de planches de part et d'autre, chœur surélevé d'une marche (escaliers puis briques rassises), **autel** (2 piédestaux surmontés de germes lumineux), 2 germes aux angles du chœur. Fenêtres hautes et étroites en verre, avec appui et linteau en briques calcinées. Double porte de tubercule (battants `_a` et `_b`).
- **Un coffre riche** derrière l'autel (marqueur `cavepatate:loot_rich`).

### Formes et compatibilité

- Une fonction `shape(forme, matériau, orientation)` choisit le nœud : avec **More Blocks**, `cavepatate:<slope|stair|slab|panel|micro>_<matériau>[_variante]`, orienté en facedir. Sans More Blocks, les escaliers et dalles MTG déjà enregistrés par `shapes.lua` (`stairs:stair_cavepatate_<matériau>`), les pentes devenant des escaliers. Sans `stairs`, des blocs pleins (toit en gradins). Les hameaux se génèrent dans tous les cas.
- Sans le mod `doors` : une ouverture de 1×2 à la place de la porte (portillon de potager omis). Sans Farming Redo : potagers sans plants.
- Matériaux de More Blocks utilisés : `tuberstone_brick`, `starchstone`, `baked_brick`, `charred_brick`, `stale_brick`, `tuber_planks` (tous déjà enregistrés par `shapes.lua`).
- **Aucun nouveau bloc** ni texture.
- Code dans un nouveau fichier `src/hamlets.lua`, chargé après `structures.lua`. Il réutilise ses outils (`fits`, `put`, `put_air`, `reserve`, exposés sur `st`). `structures.lua` fait déjà près de 800 lignes.

### Réglage

- `cavepatate_cavity_hamlets` (Hamlets per potato cave) int 3, de 1 à 3 : nombre maximal de hameaux par cave (au moins un).

### Commande

- La commande s'appelle **`/cavepatate`** (et non plus `/patate`), sans paramètre : coordonnées du centre de la cave la plus proche, privilège `teleport`. Pas de sous-commande pour les hameaux : chaque cave en contient (décision de l'utilisateur).

### Critères d'acceptation

1. `lint.sh` et `load_test.sh` passent, avec et sans More Blocks, et sans `doors`. `update_translations.py --check` passe.
2. Dans un nouveau monde, chaque cave contient 2 ou 3 hameaux, avec chacun 1 église et 3 ou 4 chaumières.
3. Aucun bâtiment n'est coupé à une jointure de chunk, ne flotte ou n'est enterré. Aucune autre structure (arbre, patate géante, stalagmite) ne chevauche un hameau.
4. Les portes s'ouvrent, les coffres sont garnis à la première visite et les toits sont continus (pentes bien orientées, coins compris). À l'intérieur, la lumière est d'au moins 12.
5. Sans More Blocks, le hameau se génère avec des escaliers MTG, sans erreur.
6. La génération d'un chunk de hameau coûte au plus 100 ms de plus qu'un chunk de cave ordinaire.

### Résultats (2026-11-25, Luanti 5.14 Windows, mapgen v7, graine 12345)

- Génération headless de la cave (545, −4706, −3211), avec le placement à 4 caves : **2 hameaux** complets. Chacun a son église (clocher, flèche, cloche, bancs, autel, coffre riche) et 4 chaumières meublées (la quatrième dans un coin). On compte aussi les potagers, la place avec son bassin et sa patate monumentale, les 4 lampadaires et les chemins. Vérifié en vue de dessus et en coupes ASCII ; les portes des côtés sont au niveau de la place.
- Sans More Blocks : mêmes hameaux en escaliers et dalles MTG, sans erreur.
- Chunks de hameau : 152 à 184 ms ; moyenne des chunks de cave : 108 ms. Le critère 6 est tenu (au plus +76 ms).
- Deux générations du même monde donnent les mêmes nombres de nœuds (déterminisme).
- `/cavepatate` testée avec un faux joueur, réponse traduite en français.
- `update_translations.py --check` passe (Python 3.10 est disponible sous `python`). `load_test.sh` passe, avec et sans More Blocks.
- **Non vérifié** :
  - lint (ni luacheck ni LuaJIT sur la machine) ; l'agent de revue a contrôlé l'équilibre des blocs et l'absence de globales ;
  - cas « sans `doors` » (mod du jeu, non désactivable ici ; le code retombe sur une ouverture) ;
  - critère 4 en jeu (portes, coffres garnis, lumière ≥ 12, aspect des toits) : à vérifier dans un nouveau monde.

## v2 bis : huile de friture à la place de l'eau (demande de l'utilisateur, 2026-11-25)

- Nouveau liquide `cavepatate:frying_oil_source` / `_flowing` (« Source d'huile de friture », « Huile de friture qui coule »), dans `src/nodes.lua`.
- Textures : eau de Minetest Game teintée dorée (`^[colorize:#e8b032:185`), voile `post_effect_color` doré. Pas de nouvelle texture, faute de Python pour `pixelart.py`.
- Propriétés *(défaut)* : froide (aucun dégât), épaisse (`liquid_viscosity` 4, portée 4), on peut s'y noyer, non renouvelable, `is_ground_content = false`. Elle ne fait pas partie du groupe `water` : elle ne mouille pas les terres labourées et n'éteint rien.
- Seau d'huile de friture (`cavepatate:bucket_frying_oil`) si le mod `bucket` est là (dépendance optionnelle ajoutée).
- Tout ce qui était de l'eau dans les caves devient de l'huile : les lacs (cuvettes sous `water_level`), les rigoles des potagers, les puits calcinés et le puits des hameaux. Dans le code, `c.water` devient `c.oil`.
- **Liquides étrangers** : les grandes grottes inondées du moteur, générées dans un chunk voisin, débordaient d'eau ou de lave dans une cave déjà creusée. On l'a constaté avec 21 nœuds d'eau qui coulaient à une jointure de chunks. Désormais, autour du chunk, tout liquide étranger trouvé dans le creux de la cave devient de l'air, ou de l'huile sous le niveau du lac (`clean_edges` + `in_hollow` dans `mapgen.lua`). Vérifié : plus aucun nœud étranger dans l'air de la cave.

## v3 : la Fun frite (demande de l'utilisatrice, 2026-12-06)

D'après sa fiche « La Frite sauvage » : une petite frite vivante, joyeuse, un peu dérangée et **inoffensive**, qui se déplace en essaim, curieuse et espiègle. Cette demande lève l'exclusion des mobs **pour cette créature inoffensive seulement**.

- **Nom** : Fun frite (en : « Fun Fry »), `cavepatate:fun_fry`, dans src/mobs.lua, seulement avec Mobs Redo.
- **Modèle** `models/cavepatate_fun_fry.b3d`, animé, généré par `.claude/models_src/gen_fun_fry.py`, avec la texture et l'icône d'œuf. Silhouette :
  - un bâtonnet au sommet en gradin, de petits bras cubiques et des jambes avec pied ;
  - un visage en relief : grands blancs d'yeux en saillie dont le bord du haut descend vers l'intérieur, **sans sourcils** (jugés renfrognés par l'utilisatrice), hautes pupilles noires qui louchent au repos, grand sourire en D et langue rose en relief qui gigote ;
  - un corps en mosaïque de voxels jaunes aux arêtes ombrées (la texture mouchetée texel par texel a été jugée trop granuleuse).
  Animations : `stand`, `walk`, `run`, `jump` (sans boucle) et `die` (tombe sur le dos et ferme les yeux).
- **Regard animé** par surcharges d'os absolues (Luanti 5.9+ ; un client plus ancien voit les pupilles au bon endroit). Rien n'est envoyé si aucun joueur n'est à 16 nœuds ou moins.
  - Elle suit des yeux le joueur le plus proche à 8 nœuds ou moins, et jette des coups d'œil au-delà.
  - Elle cligne, et louche souvent ou quand le joueur est sous son nez.
  - Elle ferme les yeux de joie (^ ^) en sautant et les plisse quand on la frappe.
- **Comportement** : `passive`, `runaway`, aucun dégât, 6 à 8 PV.
  - Une frite frappée fuit, et ses voisines à 8 nœuds ou moins fuient aussi.
  - Elle suit la patate et les frites (`view_range` 8).
  - Les frites sautent ensemble à l'approche d'un joueur, et une frite isolée rejoint le groupe.
  - Elle lâche 1 ou 2 `potato_sticks`, et a un œuf en créatif.
- **Apparition** : le marqueur `cavepatate:fun_fry_spawn` (toujours enregistré) est posé derrière la porte de chaque chaumière. `cavepatate.spawn_fun_fries` fait apparaître 2 ou 3 frites, sur des cases distinctes, s'il y en a moins de 2 à 10 nœuds. Elle est appelée par un LBM `run_at_every_load = true` à chaque activation, ou par le générateur si le bloc est déjà actif au moment de la génération. Avec `remove_far_mobs` (défaut de Mobs Redo), le hameau se repeuple à chaque visite.

### Correctifs apportés avec la v3

- **Marqueurs** : `put` note les coffres et les foyers (`ctx.markers`). Après l'écriture du chunk, les coffres sont garnis tout de suite (`cavepatate.fill_loot`) : Luanti ne garantit pas qu'un LBM voie ce que produit le générateur, car un bloc peut être actif avant d'être généré. Le LBM reste en secours.
- **Potagers** :
  - les jeunes plants (`potato_3`) ont leur minuterie démarrée après l'écriture, car le LBM de Farming Redo, à `run_at_every_load = false`, ne tourne jamais sur un bloc neuf ;
  - l'huile n'étant pas de l'eau, une source d'eau cachée sous la rigole garde la terre humide ;
  - une lumière de culture invisible (`cavepatate:field_light`, niveau 14 fixe) au-dessus de la rigole éclaire tous les rangs à 12 au moins, ce que demande Farming Redo.
- `cave_light` vaut 14 par défaut, comme l'annoncent `settingtypes.txt` et cave.lua (il valait 13).
- Mesures sur la graine 4242, à l'identique en 5.18 et 5.15.1 :
  - cave (−1153, −3746, −4414) : 3 hameaux et 11 chaumières, chacune avec un foyer ;
  - 14 coffres garnis dès la génération, aucun marqueur en attente ;
  - 12 jeunes plants sur 12 avec leur minuteur, et 40 cases de terre humide sur 40 éclairées à 12 ou plus ;
  - 25 à 29 frites apparues après chargement des foyers ;
  - aucune erreur.

## v4 : le Germinator (demande de l'utilisatrice, 2026-12-08)

D'après sa planche « Le Germinator, Cave Mob Concept » : une créature-patate de cave, **inoffensive**, qui a l'air inquiétante mais est trouillarde. Elle donne la première source **renouvelable** de sève toxique et de germes luisants.

- **Nom** : Germinator (en : « Germinator »), `cavepatate:germinator`, dans src/germinator.lua, seulement avec Mobs Redo.
- **Modèle** `models/cavepatate_germinator.b3d`, animé, généré par `.claude/models_src/gen_germinator.py` avec ses trois textures superposées. Aperçus : `.claude/models_src/preview.py` (rendu logiciel du B3D, sans PIL). Le look a été repris trois fois sur les remarques de l'utilisatrice (« regarde bien le dessin ») :
  - corps : un pavé de patate aux faces plates et aux arêtes arrondies en escalier (rayon 2, voxelisé au texel), plus long que large ; peau brune semée de petites taches ;
  - visage : la fente des yeux est creusée dans l'avant ; au-dessus l'arcade, au-dessous le museau à bouche sombre et dents carrées ; yeux vert fluo, qui « s'éteignent » quand il fait le mort ;
  - pattes : quatre racines **en arche arrondie**, pas des pattes d'araignée (jugées trop droites puis trop « araignée ») : quatre segments pliés peu à peu, épais près du corps, bout brun ; avant tournées vers l'avant, arrière vers l'arrière ;
  - germes : de **jeunes pousses** (les gros blocs de feuilles faisaient « brocoli ») : tige crème, deux petites feuilles levées en V, chacune sur son os ;
  - affiché à `visual_size` 0,8 : environ 1,3 nœud de haut avec les germes, 1,3 d'envergure ; boîte de collision 0,8 × 0,75.
  - Animations : `stand`, `walk`, `run`, `hide` (se pose au sol, pattes repliées dessous, germes et feuilles affaissés ; sans boucle), `rise`, `die` (sur le dos, pattes recroquevillées).
  - Textures superposées : corps (`cavepatate_germinator.png`), germes (`_sprouts.png`, retirée quand il est tondu), yeux éteints (`_eyes_off.png`).
- **Fait le mort** : un joueur à 5 nœuds ou moins, debout et qui bouge (> 1,5 nœud/s), le fige (animation `hide`, yeux éteints). Il se relève 2 à 4 s après qu'aucun joueur debout n'est à 7 nœuds ou moins. Ne l'effraient pas : un joueur accroupi, qui tient une Patate vigoureuse ou vénéneuse, son propriétaire.
- **Comportement** : `passive`, `runaway`, aucun dégât, 12 à 16 PV. Frappé, il se relève d'un bond et fuit (6 s sans faire le mort). Il suit qui tient une Patate vigoureuse ou vénéneuse.
- **Tonte** (sauvage ou apprivoisé, adulte ; un apprivoisé seulement par son propriétaire) : cisailles de Mobs Redo, usure 650 → 1 à 3 Germes luisants ; repousse en 5 minutes.
- **Digestion** (adulte) : une Patate vénéneuse à la fois → 1 Sève toxique 60 s plus tard (bulles vertes).
- **Apprivoisement et reproduction** (`mobs:feed_tame`, 2 Patates vigoureuses ; à donner debout : accroupi, Mobs Redo affiche ce qu'il mange au lieu de le nourrir). Main vide, son propriétaire le fait suivre ou rester (message). Il le suit en marchant derrière lui (do_custom : pour un animal, Mobs Redo ne suit que qui tient sa nourriture), et Mobs Redo le téléporte au-delà de 16 nœuds. Filet et lasso de Mobs Redo.
- **Butin** (fonction `drops`) : 1 à 3 Pelures ; une fois sur deux 1 à 2 Racines robustes ; 1 à 2 Germes luisants s'il n'est pas tondu ; 1 Sève s'il digérait ; une fois sur deux 1 patate (Farming Redo). Un petit ne lâche rien (Mobs Redo).
- **Apparition** : marqueur invisible `cavepatate:germinator_spawn` (toujours enregistré), même mécanisme que les Fun frites. S'il n'y a aucun Germinator à 12 nœuds, il en fait apparaître 1 (2 une fois sur trois). Marqueurs :
  - devant le piédestal de chaque **autel des germes** (Champs et Bosquet) ;
  - au fond des **terriers** du Bosquet : cuvette de 3 × 3 tapissée de pelures, bordée de germes luisants et de fleurs de tubercule ; dans une pente elle s'ouvre dans le flanc, et son fond repose toujours sur le sol ; pas de petites décorations dans la cuvette (elles prenaient le tapis pour le sol et flottaient). Les terriers ont leur propre passe (4 tentatives par chunk dans le Bosquet), **avant** les grandes structures du sol : tirés parmi elles, ils ne trouvaient plus de place entre les arbres-tubercules.
  Jamais dans les hameaux.
- **Correctif Fun frite** : avec un `on_die` défini, Mobs Redo retire la créature sans jouer l'animation `die`. Le `on_die` des créatures lance lui-même l'animation (`death_anim`, Mobs Redo 1.63 et plus ; avant, le corps est retiré comme avant).
- **Mesures** (graine 4242, cave (−1153, −3746, −4414), en 5.18 et 5.15.1) : 5 terriers et 3 autels ; Germinators apparus au chargement ; tonte, repas, digestion, repousse et butin vérifiés par une sonde jetable (faux joueur).

## v5 : la Patatastrophe (demande de l'utilisatrice, 2026-12-08)

D'après sa planche « La Patatastrophe, Mutated Cave Potato Monster » : une patate mutante de cave, absurde, imprévisible, un peu maudite mais mignonne, **inoffensive** (l'état « Unstable / Charging » de la planche est une charge d'énergie, jamais une charge contre le joueur). Choix de l'utilisatrice : les quatre comportements proposés, **demi-taille** de la planche.

- **Nom** : Patatastrophe, `cavepatate:patatastrophe`, dans src/patatastrophe.lua, seulement avec Mobs Redo.
- **Modèle** `models/cavepatate_patatastrophe.b3d` + `textures/cavepatate_patatastrophe.png`, générés par `.claude/models_src/gen_patatastrophe.py` :
  - corps de patate bosselé (superellipsoïde voxelisé avec un bruit de bosses), brun clair taché, environ 1,2 × 0,75 × 0,95 nœud ; quatre pattes courtes brun foncé ;
  - six yeux dépareillés : des cubes blancs **enchâssés dans la peau** (aplanie dessous), qui ne dépassent que d'un texel (deux pour le gros) ; les premiers dépassaient trop (« exorbités ») ; pupilles violette, bleue, orange, verte (iris vert-jaune), marron, rose, chacune sur son os ;
  - bouche fendue de travers creusée dans le corps, gosier bordeaux, deux dents crème, fissures autour ;
  - sur le dos : trois pousses vertes à deux feuilles, une fleur lilas à cœur jaune, un champignon violet ; quatre racines roses qui sortent des flancs et retombent ;
  - animations : `stand` (chaque pupille saute d'un point à l'autre de son côté), `walk` et `run` (dandinement), `alert` (sursaut, yeux droit devant), `charge` (tremble, étincelles en jeu), `burst` (pop, feuilles qui jaillissent), `confused` (tête penchée, pupilles qui tournent en rond), `die` (tombe sur le flanc).
- **Comportement** : `passive`, `runaway`, aucun dégât, 14 à 18 PV.
  - Erratique : trottine, s'arrête net, fait volte-face, sautille (lubies tirées toutes les 0,25 s).
  - Alerte : un joueur à 8 nœuds ou moins → « ! », elle se tourne vers lui (au plus toutes les 20 à 40 s).
  - Confuse : cognée contre un mur (elle marche sans avancer pendant 1,5 s) ou frappée → « ? », tourne sur elle-même 2,5 s ; frappée, elle fuit ensuite 5 s en zigzag. L'animation de chaque état est réimposée tant qu'il dure (le recul d'un coup, dans Mobs Redo, remet la marche).
  - **Loterie de mutation** : clic droit avec une patate (Farming Redo) → charge 3 s (étincelles violettes) puis un dérivé tiré au hasard : Pelures ou Bâtonnets (banal), Frites, Galette, Germes luisants, patate au four (bon), Patate ou Tranches vénéneuses (mauvais), Patate vigoureuse ou Bloc de patates (gros lot) ; une fois sur 10 elle est confuse et rend la patate. Frappée pendant la charge, elle la rend aussi.
  - **Explosion de germes** : toutes les 4 à 8 minutes, charge 2,5 s puis pop (étincelles dorées, feuilles) : 4 à 7 Germes luisants ou Fleurs de tubercule sur la terre libre à 4 nœuds (groupe `soil`, pas les terres labourées), plants de patate voisins d'un stade de plus (minuterie de Farming Redo relancée). Rien en zone protégée, rien du tout si `mobs_griefing` est désactivé. **Écart** : pas de Pousses de tubercule, proposées au départ : elles deviennent des arbres en 5 à 15 minutes, dans les potagers et les bases.
- **Butin** : 1 à 3 Pelures, 1 à 2 patates (Farming Redo), parfois un Germe luisant ou une Fleur de tubercule.
- **Apparition** : marqueur `cavepatate:patatastrophe_spawn` (toujours enregistré), même mécanisme ; une Patatastrophe s'il n'y en a aucune à 16 nœuds. Marqueurs : dans chaque silo effondré (« réserve oubliée »), sur un coin de champ cultivé (une fois sur deux), dans un potager de hameau derrière le portillon (une fois sur deux ; devant le portillon, les chemins tracés ensuite l'effaçaient).
- Particules : `cavepatate_patatastrophe_alert.png` (« ! »), `_confused.png` (« ? »), `_spark.png` (teintée en jeu), icône d'œuf `_item.png`.
- **Mesures** (même graine et cave, en 5.18 et 5.15.1) : 3 repaires (2 potagers, 1 plancher) ; apparition, loterie, confusion, fuite en zigzag et explosion de germes vérifiées par la sonde.

## v6 : le Tuberculon (demande de l'utilisatrice, 2026-12-08)

D'après sa planche « Le Tuberculon, Giant Subterranean Tuber Beast », inspirée du ver des caves en bonbon d'Alex's Caves (idée seulement : nom, modèle et comportement originaux). Demandes : il traverse les blocs comme le ver de *Dune*, il est pacifique si on ne l'attaque pas, la cave tremble quand il passe près.

- **Nom** : Tuberculon, `cavepatate:tuberculon` (tête, mob Mobs Redo) et `cavepatate:tuberculon_ring` (anneaux, entités simples), dans src/tuberculon.lua, seulement avec Mobs Redo, comme les autres créatures.
- **Modèles** `models/cavepatate_tuberculon_head.b3d`, `_ring.b3d` et leurs textures, générés par `.claude/models_src/gen_tuberculon.py` (`--preview` rend le ver assemblé). Revus avec l'utilisatrice : version fidèle (crocs, palpes) « trop peur », version peluche « trop enfantine », « moins texturé, jaune et verdâtre », tête « trop ovale », boules à pattes « plus chenille que ver ». Retenu :
  - tête en bloc aux arêtes arrondies, devant plat ; yeux ambrés enfoncés dans leurs orbites, qui clignent ; gueule large aux dents émoussées ; trois racines du crâne vers l'arrière, deux courtes racines aux joues ;
  - corps : tronçons de tube de 4 nœuds de diamètre bout à bout, fin sillon vert entre deux, une racine enroulée en biais sur chacun, sans pattes ; un cœur de terre olive comble le coin qui s'ouvre dans les courbes ; les quatre derniers tronçons s'affinent (0,88 à 0,45) ;
  - jaune et jaune-vert en grandes plaques douces ; 7 à 10 anneaux, 20 à 30 nœuds de long ;
  - animations : tête `stand` (clignement), `walk`, `bite`, `angry` (se cabre), `die` ; anneau `stand`, `walk0` à `walk3` (même ondulation décalée d'un quart : une onde court le long du corps), `die`.
- **Corps** : la tête mène ; chaque anneau suit sa trace (points tous les 0,5 nœud) à sa distance, tourné selon la trace (`move_to` continu, `dir_to_rotation`). Les anneaux renvoient les coups à la tête et disparaissent sans elle. Rien n'est sauvegardé (`static_save = false`).
- **Déplacement** : il traverse les blocs sans rien casser (`physical = false`, ni gravité, ni étouffement, ni recul, ni dégâts du milieu ; durée de vie de Mobs Redo neutralisée). Cycle : il rôde à 7 nœuds sous le sol, près du joueur le plus proche (48 nœuds) ; après 4 à 25 s il remonte vers un point du sol à 10 à 22 nœuds du joueur, rampe 18 à 32 nœuds sur un trajet qui passe **à côté** du joueur (dévié de 25 à 40°), en épousant le sol et en ondulant, puis replonge. Virage limité (1,6 rad/s), 3 à 3,5 nœuds/s.
- **Effets** : débris du bloc percé (particules du nœud) quand la tête sort ou replonge, et tant que le corps passe par le trou ; le sol frémit quand il passe juste dessous ; grondement (`default_gravel_dug` grave) ; morsure `default_dig_choppy` grave.
- **Secousses** (réglage `cavepatate_tuberculon_shake`) : à moins de 24 nœuds de la tête ou d'un anneau, décalage aléatoire de la caméra (`set_eye_offset`) jusqu'à 0,16 nœud tout près, poussière qui tombe autour du joueur au-delà de la moitié ; décalage d'origine rendu ensuite ; rien pour un joueur attaché (lit…).
- **Riposte** : frappé par un joueur (tête ou anneau), il se cabre et le poursuit 20 s (relancées à chaque coup) à travers la roche à 5 nœuds/s ; morsure de 4 PV au plus toutes les 2,5 s, puis il recule 1,5 s. Il lâche si le joueur meurt ou s'éloigne à plus de 32 nœuds. Il n'attaque jamais en premier.
- **Vie et butin** : 120 à 150 PV. 2 à 5 Pelures, 1 à 3 Racines robustes, 1 à 3 Germes luisants, 2 à 4 patates (Farming Redo), une Patate vigoureuse une fois sur 3, lâchés **à l'air libre** au-dessus de la tête (Mobs Redo les lâcherait dans la roche).
- **Apparition** (réglage `cavepatate_tuberculon_interval`, 300 s en moyenne, 0 : jamais) : toutes les 20 s, pour chaque joueur dans une cave sans Tuberculon à 160 nœuds, il en vient un dans la roche à 25 à 40 nœuds. Il s'en va après 30 s sans joueur à 96 nœuds. Œuf en créatif (`cavepatate_tuberculon_item.png`).
- **Mesures** (sonde jetable, faux joueur dans une vraie cave, 5.18 et 5.15.1) : sortie à 18 nœuds, reptation à 12-13 nœuds du joueur à environ 2 nœuds du sol, secousses de 0 à 1,8, colère : 5 morsures en 16 s ; mort : anneaux retirés, 4 ou 5 tas de butin, aucun dans la roche. Chargement OK avec et sans Mobs Redo, avec et sans Farming Redo.

## Mesures (Luanti 5.18, mapgen v7, graine de test)

Une cave complète se génère sans erreur. Coût de 100 à 420 ms par chunk de cave (moyenne 170 ms), environ 40 chunks par cave, dans le thread principal.

## Pistes pour la suite

- Passer en environnement mapgen (5.9+) pour ne plus bloquer le serveur pendant la génération.
- Un liquide « jus de patate vénéneuse » dans la Flétrissure.
- Des recettes et usages supplémentaires pour la chair de patate.
