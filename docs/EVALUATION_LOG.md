# Journal d'evaluation (equipe AIAC24)

Chaque passage et chaque modification du code entre deux passages sont consignes ici.

## Passage dev n°1 - code initial

`decision 75.0 % | route 64.6 % | conjointe 64.6 % | revue humaine 68.8 % | auto dangereuses 0 | fraude F1 0.778`

Erreurs analysees (17) :

| Cause | Dossiers | Nature |
| --- | --- | --- |
| Libelle d'image "Enfoncement de la carrosserie" non reconnu comme dommage | 13 | Lexique image incomplet |
| "Carrosserie en bon etat" non reconnu comme absence de dommage | 2 vues | Lexique image incomplet |
| "feux arriere" detecte comme incendie (`feu` cherche en sous-chaine) | DEV-037 | **Bug** de correspondance |
| "a percute" non reconnu comme collision | DEV-041 | Lexique incident incomplet |
| Declaration tardive : le dossier devient ambigu, donc revue | DEV-025, DEV-028 | Regle plus stricte que le contrat (aucun delai dans C-01..C-05) |
| Photo raster sans modele de vision | DEV-017, DEV-048 | Limite connue (phase 4) |
| Fraude subtile, score 0.42 < 0.5 | DEV-011 | Limite connue |

## Modifications apres le passage n°1

1. `agents/image_agent.py` : ajout de `enfonc` (dommage) et `bon etat` (absence de dommage). Ce sont **uniquement les termes observes sur dev**.
2. `text_utils.py` : mots courts (<= 4 lettres) et `fire`/`vol` recherches en **mot entier** (correction du bug `feux`) ; mots-cles d'incendie `en feu`, `brule` ; ajout des racines `percut`, `embout`.
3. `consistency.py` : la declaration tardive devient un constat **non bloquant**. Elle reste un signal de fraude faible (poids 0.10), conformement au contrat qui ne fixe aucun delai.
4. Tests de non-regression ajoutes (`tests/test_components.py`).

Non modifie volontairement : le seuil de fraude (0.5) et les poids, car un seul exemple (DEV-011) ne justifie pas un reglage ; et les photos raster, traitees en phase 4.

## Passage dev n°2

`decision 93.8 % | route 93.8 % | conjointe 93.8 % | revue humaine 45.8 % | auto dangereuses 0 | fraude F1 0.952`

Erreurs restantes : DEV-011 (fraude subtile), DEV-017 et DEV-048 (photos raster sans modele de vision).

## Gel du code avant le test

Empreinte SHA-256 du code gele : `e941056d421f6f53412777a955f0fc44858ea617db8e0a85c55a4735bcb9a6aa`

## Passage TEST unique (code gele `e941056d...`, empreinte verifiee dans results/eval/test/metrics.json)

`decision 64.6 % | route 53.1 % | conjointe 53.1 % | revue humaine 78.1 % (attendu 46.9 %) | precision des decisions automatiques 90.5 % | auto dangereuses 2 | fraude P 1.00 / R 0.48 / F1 0.649 | ROC-AUC 0.834 | citations valides 100 % | p95 29.6 ms`

Resultats publies tels quels. Ecart dev -> test : 93.8 % -> 53.1 %. Il s'explique par la **separation du vocabulaire** : le systeme a ete corrige sur les formulations de dev, et les formulations de test lui etaient inconnues. C'est la mesure honnete de sa capacite de generalisation.

### Causes des erreurs (analyse apres coup, aucune modification du code)

| Cause | Occurrences | Effet |
| --- | ---: | --- |
| Montant "Net a payer : ..." non reconnu | 29 devis | Montant absent, donc revue humaine |
| Montant "Amount due: ..." non reconnu | 13 devis | idem |
| Date "Emis le 12 aout 2026" (mois en toutes lettres) | 13 devis | Date absente : le controle devis anterieur au sinistre est inactif |
| Image "Dented panel" / "Impact marks" non reconnues comme dommage | 39 images | Pas de photo de dommage, donc revue humaine |
| "... in good condition" non reconnu comme absence de dommage | 4 vues | Vue ignoree |
| Libelles de zone "Elements remplaces", "Repair area" | plusieurs | Zone absente |
| Photos raster sans modele de vision | 5 | Revue humaine (prevu) |
| Fraude subtile | 3 | Score 0.27 a 0.35 < 0.5 |

### Defaut de securite revele (le plus important)

**CLM-TEST-032 et CLM-TEST-049** (fraud_zone_mismatch) ont ete **acceptes automatiquement** alors que le devis porte sur une autre zone que le dommage. La zone du devis n'a pas ete extraite (`extraction_failed`), le controle de coherence des zones n'a donc pas pu s'executer, et l'arbitre a quand meme decide automatiquement. **Une extraction partielle ne doit pas autoriser une decision automatique** : un controle qui ne peut pas s'executer doit etre traite comme une incertitude.

### Lecture des resultats

- **Point fort** : la tracabilite est de 100 % (aucune citation inexistante, chaque decision finale cite une preuve et une clause). La precision des decisions automatiques est de 90.5 %, la precision de la detection de fraude de 100 % (aucun assure honnete envoye en revue fraude, y compris sur les pieges "police recente" et "declaration tardive"), et tous les scenarios de refus et de pieces manquantes sont corrects.
- **Point faible** : l'extraction par expressions regulieres et lexiques ne generalise pas a des formulations nouvelles, ce qui donne trop de revues humaines (78 % contre 47 % attendu). Le rappel de fraude (48 %) est limite par ces extractions manquees, puisque le systeme ne peut pas comparer ce qu'il n'a pas lu.
- **Consequence pour la suite** : toute amelioration faite apres ce passage devra etre mesuree sur un **nouveau** split (`test-v2`), avec une nouvelle graine et un nouveau vocabulaire ecrit avant le passage. Le split `test` actuel est desormais "vu".

## Stabilisation de l'etape 3 (apres le passage test, sans modifier le pipeline)

- **Horodatage public** : le code gele, les jeux dev/test et les resultats du passage test ont ete commites et pousses (commit `09e45f1`) avant toute amelioration du pipeline.
- **Reproductibilite verifiee** : le split test a ete relance avec le meme code gele (empreinte `e941056d...` inchangee). Les 96 predictions sont **identiques** a celles du commit `09e45f1`, latence exceptee. Il en va de meme pour les 48 predictions de dev. Le pipeline est deterministe.
- **Ajouts au rapport, module `evaluation.py` uniquement** (exclu de l'empreinte, sans effet sur les predictions) :
  - intervalles de confiance a 95 % par bootstrap (2000 reechantillonnages, graine 0) ;
  - intervalles de Wilson pour les proportions : le bootstrap donne `[1.0 ; 1.0]` pour la precision de fraude (12/12), ce qui est trompeur ; Wilson donne `[0.757 ; 1.0]` ;
  - section des 4 cas officiels (4/4 conformes).
- Tests du module d'evaluation ajoutes (`tests/test_evaluation.py`) : Wilson, cas officiels, couverture des 17 scenarios, **vocabulaires dev/test disjoints**, stabilite de l'empreinte.

Lecture avec les intervalles (test) : exactitude conjointe 0.531 [0.43 ; 0.63], precision des decisions automatiques 0.905 [0.71 ; 0.97] (Wilson), rappel de fraude 0.48 [0.30 ; 0.67] (Wilson), precision de fraude 1.0 [0.76 ; 1.0] (Wilson).

## Phase 4 - ameliorations (mesurees sur dev ; test v1 = diagnostic "deja vu")

Ordre chronologique, verifiable dans l'historique Git :

1. `fb1fc87` **Correction de securite** : chaque controle croise (chronologie devis, montant, zone devis/image) indique `passed / failed / not_executed / not_applicable`. Un controle essentiel non execute interdit l'acceptation automatique. Effet sur dev : aucun (93.8 %).
2. `f76f021` **Split test-v2 scelle** (graine 4242, 96 dossiers, vocabulaire entierement nouveau et disjoint de dev et de test, verifie par un test), commite **avant** toute modification de l'extraction.
3. **Extraction structurelle** (`agents/document_agent.py`) : detection de toutes les sommes avec devise, puis classement par sens de ligne (TTC/a payer/du > total > autre ; HT, TVA, acompte exclus ; repli sur la plus grande somme avec confiance 0.6) ; dates numeriques et mois en toutes lettres FR/EN avec priorite a la ligne d'emission ; zone par ligne libellee ou repli sur tout le document (confiance 0.7).
4. **Lexiques generaux** (images, types d'incident, gravite) organises par familles FR/EN, negations testees en premier.
5. **Bug de logique des zones** (revele par le diagnostic sur test v1, CLM-TEST-049) : "avant" etait neutralise quand un cote etait precise, mais pas "arriere". "left rear door" donnait {left, rear}, compatible a tort avec un pare-chocs arriere, et une fraude etait acceptee automatiquement. La regle est desormais symetrique.

Mesures avant le passage test-v2 :
- dev : 93.8 % (inchange), extraction 100 % sur tous les champs SVG/texte/PDF, 0 decision automatique dangereuse ;
- test v1 (**deja vu, diagnostic uniquement**, pas une mesure de generalisation) : 53.1 % -> 91.7 %, revue humaine 78.1 % -> 52.1 %, decisions automatiques dangereuses 2 -> 0, rappel de fraude 0.48 -> 0.88.

Biais a declarer : l'auteur des regles a aussi ecrit le vocabulaire de test-v2 (avant d'ecrire les regles). Les regles sont structurelles et generales, mais ce biais n'est pas nul.

Non modifie volontairement : le seuil et les poids de fraude ; les photos raster (aucun modele de vision).

## Gel du code avant test-v2

Empreinte SHA-256 du code gele : `68fdae8cdb76b511ae39dd4d0b747d6f2a305efc24e0a090d864222474f03902`
Ce code est commite et pousse **avant** le passage unique sur test-v2.

## Passage TEST-V2 unique (code gele `68fdae8c...`, commite et pousse AVANT le passage : commit `8ca3c53`)

`decision 85.4 % | route 78.1 % | conjointe 77.1 % [67.7 ; 84.4] | revue humaine 59.4 % (attendu 46.9 %) | precision des decisions automatiques 94.9 % (37/39) [83.1 ; 98.6] | auto dangereuses 2 | fraude P 1.00 (18/18) [82.4 ; 100] / R 0.72 (18/25) [52.4 ; 85.7] | ROC-AUC 0.895 | citations valides 100 % | p95 74 ms`

Progression mesuree sur des dossiers jamais vus : test v1 53.1 % -> test-v2 77.1 % (exactitude conjointe).

### Causes des erreurs (analyse apres coup, code non modifie)

| Cause | Dossiers | Effet |
| --- | --- | --- |
| **Bug sous-chaine** : "panne" detecte dans "**panne**au lateral" | V2-001, V2-079 | Collisions refusees automatiquement (C-02) : **2 decisions automatiques dangereuses** |
| Zones non reconnues : "hayon", "boot lid", "nose of the car", "calandre" | 16 | Controle de zone non execute, donc revue humaine (comportement sur, voulu par la correction de securite) |
| Photos raster sans modele de vision | 5 | Revue humaine (prevu) |
| Fraude subtile : score 0.42 < 0.5 | 3 | Revue humaine simple au lieu de revue fraude |

### Lecture

- **La correction de securite fonctionne** : les 5 fraudes par incoherence de zone dont la zone n'a pas ete extraite partent en revue humaine. Elles etaient acceptees automatiquement avec l'ancien code.
- **L'extraction structurelle generalise** : montant 100 %, date 100 % (PDF compris), image SVG 100 % sur un vocabulaire entierement nouveau.
- **Nouveau defaut revele** : la recherche de mots-cles par sous-chaine reste dangereuse pour les mots de plus de 4 lettres ("panne" dans "panneau"). Correctif : recherche en debut de mot pour tous les mots-cles d'incident.
- Le balayage montre qu'un seuil de fraude de 0.3 donnerait un meilleur F1 (0.89). Ce n'est **pas** applique : le seuil a ete fixe avant le test, et le choisir sur test-v2 serait du sur-ajustement. Il pourra etre reevalue sur dev puis sur un nouveau split.

## Correctif apres test-v2 : recherche des mots-cles en mot entier

Cause racine des 2 decisions automatiques dangereuses de test-v2 : les mots-cles etaient cherches comme **sous-chaines** ("panne" dans "panneau"). La meme famille de defauts existait ailleurs, trouvee en relisant le code et non sur un split : "dent" dans "acci**dent**", "choc" dans "pare-**choc**s", "brise" dans "pare-**brise**", et "electrique" qui classait en panne la collision d'une voiture electrique.

Correctif general (`text_utils.find_keywords`) : recherche en **mot entier** avec terminaisons usuelles (-s, -e, -es, -d, -ed, -ing) ; une racine doit etre declaree explicitement (`percut*`) ; les mots composes (pare-chocs, pare-brise) sont neutralises avant la recherche. Le correctif s'applique aux types d'incident, a la gravite et au lexique image. 9 tests de non-regression ont ete ajoutes (100 tests au total).

Mesures (**aucun split scelle disponible pour ce correctif**) :
- dev : 93.8 % (inchange), 0 decision automatique dangereuse ;
- test v1 (deja vu, diagnostic) : 91.7 %, 0 dangereuse ;
- test-v2 (deja vu, diagnostic) : 77.1 % -> 79.2 %, decisions automatiques dangereuses **2 -> 0**.

**La mesure officielle de generalisation reste celle de test-v2 avant correctif (77.1 %, code `68fdae8c`).** Les chiffres apres correctif sont des diagnostics sur des donnees deja vues.

Empreinte du code apres correctif : `fbb39bdba27ad939308ca407be698a79220ac2510b17db69fcca89bc6e207e2a`

## Modele de vision VehiDE (gele avant l'evaluation sur la validation officielle)

- Donnees : VehiDE (Kaggle, Apache 2.0), telechargees localement et non commitees. Train : 11 621 photos et 30 046 regions ; validation officielle : 2 324 photos et 6 035 regions. Sept classes : rayure, bosse, dechirure, piece manquante, phare casse, perforation, vitre brisee.
- Methode (CPU, sans GPU) : MobileNetV3-Large pre-entraine sur ImageNet et fige, puis deux regressions logistiques (zone endommagee / saine ; type de dommage). Une photo est analysee en 14 zones.
- **Protocole** : seul le split train a ete lu. Il a ete coupe par photo en fit (9 877) et tune (1 744). C et le seuil image (0.64) ont ete choisis sur tune. La validation officielle n'a jamais ete lue avant le gel.
- Mesures sur tune (reglage, donc optimistes) : AUC zone 0.924, macro-F1 type 0.68, photo F1 0.81 (P 0.73 / R 0.90).
- Modele gele : `models/vehide_head.npz` (SHA-256 `5a6c36fd47260149...`), commite et pousse au commit `dc76fa5`, **avant** le passage unique sur la validation officielle.
- Limites connues : negatifs construits a partir de zones saines des memes photos (VehiDE ne contient aucune photo intacte) ; le cote du vehicule n'est pas determinable sur une photo, donc le controle de zone reste non executable et le dossier part en revue humaine.

### Passage unique sur la validation officielle VehiDE (modele gele `dc76fa5`)

2 322 photos evaluees (2 sur 2 324 illisibles). Resultats publies tels quels : [results/vision/vehide_val_report.md](../results/vision/vehide_val_report.md).

| Mesure | tune (reglage) | **validation officielle** |
| --- | ---: | ---: |
| Zone endommagee / saine : ROC-AUC | 0.924 | **0.920** |
| Zone : precision / rappel / F1 (seuil 0.5) | - | **0.863 / 0.830 / 0.846** |
| Type de dommage (7 classes) : exactitude | - | **0.671** (classe majoritaire : 0.370) |
| Type de dommage : macro-F1 | 0.679 | **0.673** |
| Photo : rappel (photos endommagees) | 0.899 | **0.901** |
| Photo : faux positifs sur zones saines | - | **0.493** |
| Types presents par photo : F1 micro / macro | - | **0.589 / 0.559** |
| Latence CPU par photo | - | **96 ms** (p95 115 ms) |

Lecture :
- les mesures de validation sont tres proches de celles de tune (0.920 contre 0.924 en AUC) : il n'y a **pas de sur-apprentissage** visible ;
- les classes visuellement distinctes sont bien reconnues (vitre brisee 0.79, phare casse 0.74). Les confusions portent sur rayure, bosse et dechirure, qui se ressemblent ;
- **point faible principal** : 49 % de faux positifs au niveau photo sur des zones saines. La regle "au moins une des 14 zones depasse le seuil" est sensible, et les negatifs sont des decoupes de fond (pas des vehicules intacts). Dans VeriClaim, ce n'est **jamais** une acceptation automatique : une photo ne donnant pas le cote du vehicule, le dossier part en revue humaine ;
- perforation multi-etiquettes faible (F1 0.15) : classe rare et petite a l'echelle de la photo.

Effet dans le pipeline (dev, diagnostic) : 93.8 % inchange, 0 decision automatique dangereuse. Les "photos" raster du jeu synthetique sont des dessins et sont jugees sans dommage par le modele, ce qui donne une revue humaine.

## Note sur les identifiants de commit (9 decembre 2026)

Les messages de commit de cette branche ont ete reecrits pour retirer une ligne de co-auteur ajoutee automatiquement par l'outil d'assistance. Le contenu des fichiers, l'ordre et les dates des commits sont inchanges (verifie : `git diff` vide entre l'ancienne et la nouvelle tete). Seuls les identifiants ont change ; ils sont mis a jour dans ce journal, le protocole, le README et le rapport. Les empreintes SHA-256 du code gele (`e941056d...`, `68fdae8c...`, `fbb39bdb...`) et du modele vision (`5a6c36fd...`), calculees sur les fichiers, restent valables.

## Phase 5 - ameliorations de la vision (10 decembre 2026, ecrit AVANT toute nouvelle mesure)

Objectifs, fixes avant de mesurer :
1. **Vue de photo declaree** (prise de vue guidee) : chaque photo peut porter une vue declaree par l'assure (`"view": "front_left"`...). Le controle "zone photo / devis" devient executable. La zone n'etant pas verifiee visuellement, la confiance de la preuve est plafonnee a 0.75. Une vue incompatible avec le devis est une contradiction materielle (revue fraude). Une vue ne transforme jamais une photo sans dommage en photo endommagee.
2. **Modele de vision v2** : constat fait sur le split tune (train VehiDE) uniquement, avant toute nouvelle evaluation. Changer seulement la regle d'agregation ne fait que deplacer le compromis (AUC photo entre 0.82 et 0.85 pour toutes les regles ; a 15 % de fausses alertes, rappel ~0.63 pour toutes). Cause identifiee : le modele apprend sur des decoupes de la taille d'un dommage, mais juge des zones de grille bien plus grandes. v2 ajoute les zones de grille des photos fit a l'apprentissage. Choix sur tune uniquement : C, regle d'agregation et seuil. **Objectif fixe d'avance : au plus 15 % de fausses alertes sur les pseudo-photos saines de tune**, en maximisant le rappel. Raison : avec la vue declaree, une fausse alerte peut maintenant soutenir une acceptation automatique.
3. **Dossiers construits a partir de vraies photos VehiDE** (`scripts/generate_vehide_claims.py`) : 4 scenarios (couvert avec vue, couvert sans vue, vue incompatible, photo sans dommage). Les labels sont derives du scenario. Les photos restent locales (non commitees).
   - dev : 40 dossiers, photos de la partie tune du split train VehiDE, graine 11 ;
   - test : 100 dossiers, photos de la validation officielle VehiDE, graine 2027.
   **Jeu test scelle avant toute execution du pipeline dessus** : 203 fichiers, empreinte SHA-256 `58edc00b4ef692381d5ceaec62a2feda89ec5e494fb7c6b5b1d7bb03038269d6` (dev : `f667ce45...`).

Biais declares : la validation officielle VehiDE a deja ete vue une fois (au niveau des metriques agregees, avec le modele v1). Le nouveau modele est choisi sur tune uniquement ; un nouveau passage sur cette validation sera donc presente comme un **second passage**. La vue des photos VehiDE est attribuee par le generateur, puisque VehiDE ne fournit pas le point de vue reel.

### Selection du modele de vision sur tune (critere fixe d'avance : FPR <= 15 %, rappel maximal)

| Tetes | Regle | Seuil | Rappel tune | FPR tune | AUC photo tune |
| --- | --- | ---: | ---: | ---: | ---: |
| **v1 (decoupes)** | **max** | **0.91** | **0.635** | **0.142** | **0.842** |
| v1 (decoupes) | overlap | 0.746 | 0.623 | 0.147 | 0.845 |
| v2 (decoupes + zones de grille) | max | 0.890 | 0.580 | 0.141 | 0.802 |
| v2 | overlap | 0.744 | 0.583 | 0.149 | 0.798 |

**Resultat negatif publie** : l'ajout des zones de grille a l'apprentissage (v2) **degrade** la discrimination photo sur tune (AUC 0.80 contre 0.84). Il n'est pas retenu. Le critere retient les poids v1 (inchanges, SHA-256 `5a6c36fd...`) avec un **seuil photo releve de 0.64 a 0.91**. Sur tune, les fausses alertes passent de 46 % a 14 %, et le rappel de 0.90 a 0.64. Une photo endommagee non reconnue part en revue humaine (erreur prudente) ; une photo saine reconnue a tort peut, avec une vue declaree, mener a une acceptation automatique (erreur dangereuse). Le compromis est donc assume.

Diagnostics sur dev (aucune modification du pipeline apres ces mesures) :
- vraies photos (vehide-dev, 40 dossiers) : avec l'ancien seuil 0.64, 67.5 % et **3 acceptations automatiques dangereuses** (photos sans dommage + vue coherente) ; avec le seuil 0.91, 62.5 %, **0 decision automatique dangereuse**, precision des decisions automatiques 100 %. Les 7 erreurs restantes sont toutes des photos endommagees non reconnues, envoyees en revue humaine ;
- dev synthetique : 93.8 %, inchange.

## Gel avant les passages uniques de la phase 5

- Empreinte du code (`vericlaim/`, hors evaluation.py) : `5392e21d81433fcf00c25db1a231483e56e7d8aab1da3eca3ed23d39f9aff966`
- Modele : `models/vehide_head.npz` `5a6c36fd...` (poids v1), `models/vehide_head.json` `f79d2cd6...` (regle max, seuil 0.91)
- Passages prevus, une seule fois chacun, apres commit et push : `vehide-test` (100 dossiers, jeu scelle `58edc00b...`) ; second passage sur la validation officielle VehiDE (`--tag v2`).

## Passage unique VEHIDE-TEST (100 dossiers a vraies photos, code gele `5392e21d...`, commit `8e45cf5` pousse avant le passage)

`decision 71.0 % | route 46.0 % | conjointe 46.0 % [36.6 ; 55.7] | revue humaine 79 % | precision des decisions automatiques 95.2 % (20/21) [77.3 ; 99.2] | auto dangereuses 1 | fraude P 1.00 (7/7) / R 0.35 (7/20) | citations valides 100 %`

Resultats publies tels quels. Lecture par etape :

| Mesure | Resultat |
| --- | --- |
| Photos endommagees reconnues par la vision (80 dossiers) | **48.8 %** (rappel tune : 63.5 %) |
| Photos saines jugees endommagees | 1 sur 17 lisibles (3 decoupes rejetees comme trop floues) |
| Couvert + vue coherente, dommage reconnu -> acceptation automatique correcte | **20 / 20** |
| Vue incompatible, dommage reconnu -> revue fraude | **7 / 7** |
| Couvert sans vue declaree -> automatique | 0 / 20 (controle de zone non executable, par construction) |

Conclusions :
- **La vue declaree fonctionne exactement comme prevu** : quand le dommage est reconnu, 100 % des dossiers coherents sont acceptes automatiquement et 100 % des vues incompatibles partent en revue fraude. Sans vue, aucun dossier ne peut etre automatise.
- **Le goulot d'etranglement est la vision** : seulement 49 % des photos endommagees de la validation sont reconnues au seuil prudent 0.91. C'est le prix du choix "au plus 15 % de fausses alertes" ; les photos manquees partent en revue humaine (erreur prudente).
- **1 decision automatique dangereuse** (CLM-VHT-020) : une decoupe saine jugee endommagee, avec une vue coherente, a ete acceptee. C'est le risque residuel identifie d'avance ; il reste rare (1 sur 17).
- Taux de revue humaine eleve (79 %) : le systeme reste prudent sur de vraies photos.

## Second passage sur la validation officielle VehiDE (modele gele `8e45cf5` : poids v1, regle max, seuil 0.91)

La validation a deja ete vue une fois (passage v1). Le nouveau point de fonctionnement a ete choisi sur tune uniquement, avant ce passage. Resultats : [results/vision/vehide_val_v2_report.md](../results/vision/vehide_val_v2_report.md).

| Niveau photo (2 322 photos endommagees, 1 644 pseudo-photos saines) | v1 (seuil 0.64) | **phase 5 (seuil 0.91)** | prevu sur tune |
| --- | ---: | ---: | ---: |
| Fausses alertes sur zones saines | 0.493 | **0.139** | 0.142 |
| Rappel (photos endommagees) | 0.901 | **0.636** | 0.635 |
| Precision | 0.721 | **0.866** | - |
| F1 | 0.801 | 0.733 | - |

Les valeurs mesurees correspondent a celles prevues sur tune : le choix du seuil generalise. Les metriques par zone et par type sont identiques au premier passage (memes poids). Ecart a noter : sur les 80 photos endommagees du jeu vehide-test, le rappel est de 0.49 (petit echantillon, photos recompressees en JPEG par le generateur).

## Phase 6 - modele de vision re-entraine sur GPU (Google Colab, 9-10 decembre 2026)

Notebook : `notebooks/vehide_finetune_colab.ipynb`. EfficientNet-B0 (ImageNet) re-entraine de bout en bout sur un Tesla T4, 6 epoques, avec deux tetes (dommage, type). Protocole identique aux phases precedentes :
- split train VehiDE uniquement, meme coupe fit / tune (9 877 / 1 744 images ; 11 607 lisibles, comme en local) ; **la validation n'a pas ete lue dans le notebook** ;
- epoque, regle d'agregation et seuil choisis sur tune avec le critere fixe d'avance (FPR <= 15 %, rappel maximal) ;
- adoption seulement si le modele bat le modele en place sur tune.

| Mesure sur tune | Modele en place (lineaire, seuil 0.91) | **Re-entraine (epoque 5, regle overlap, seuil 0.525)** |
| --- | ---: | ---: |
| Photos endommagees detectees | 0.635 | **0.771** |
| Fausses alertes sur pseudo-photos saines | 0.142 | 0.148 |
| AUC photo | 0.842 | **0.904** |
| AUC zones endommagees / saines | 0.924 | **0.982** |
| Type de dommage, macro-F1 | 0.679 | **0.829** |

Evolution par epoque (rappel photo sur tune a FPR <= 15 %) : 0.604, 0.640, 0.721, 0.728, **0.771**, 0.736. L'epoque 6 recule (debut de sur-apprentissage) ; l'epoque 5 est retenue.

Fichiers rapatries de Colab, empreintes verifiees identiques a celles affichees par le notebook :
- `models/vehide_finetuned.pt` (8 Mo, float16) : `baad559f55403a4f5c5f7195b5b22f994c8668c0d00a0673fbadc5554ee168e9`
- `models/vehide_finetuned.json` : `84e1ecfd4c285d12b003a77a1389f8c41310eb9811c8e4e3efdcbe6ac4741175`

Diagnostics sur dev (aucune modification apres ces mesures) : vraies photos (vehide-dev) 62.5 % -> **70.0 %**, dommage reconnu 75 % -> 82.5 %, 0 decision automatique dangereuse ; dev synthetique 93.8 % (inchange).

**Adopte comme modele par defaut** (`vision.DEFAULT_MODEL`). Le modele lineaire reste disponible (`VERICLAIM_VISION_MODEL=models/vehide_head`).

## Gel avant les passages uniques de la phase 6

- Empreinte du code (`vericlaim/`, hors evaluation.py) : `fa7905af446a7bd6fa9895e8ceffd86262a93c16fa3c0befc551d3ce0424dc7f`
- Passages prevus, une seule fois chacun, apres commit et push : `vehide-test` (jeu scelle `58edc00b...`, **deja passe une fois** avec le modele lineaire) et validation officielle VehiDE (**troisieme passage** ; le modele n'a jamais ete regle dessus).

## Passages uniques de la phase 6 (modele re-entraine, code gele `fa7905af...`, poids `baad559f...`)

Poids versionnes avant les passages (commit `37365a6` : le `.pt` etait exclu par `.gitignore`, une exception a ete ajoutee pour ce seul fichier ; empreinte inchangee). Chaque passage a ete lance une seule fois ; aucun reglage apres.

### vehide-test (100 dossiers avec vraies photos, deuxieme passage sur ce jeu scelle)

Resultats de la phase 5 conserves dans `results/eval/vehide-test-phase5/`. Rapport : [results/eval/vehide-test/report.md](../results/eval/vehide-test/report.md).

| Mesure | Phase 5 (lineaire, seuil 0.91) | **Phase 6 (re-entraine)** |
| --- | ---: | ---: |
| Decision et route correctes | 46 % | **57 %** [47.2 ; 66.3] |
| Taux de revue humaine (attendu 40 %) | 79 % | 67 % |
| Precision des decisions automatiques | 95.2 % (20/21) | 87.9 % (29/33) |
| Decisions automatiques dangereuses | 1 | **4** |
| Fraude : precision / rappel | 100 % / 35 % | 100 % / **60 %** |
| Vue declaree coherente (covered_view, n=40) | 50 % | **72.5 %** |
| Vue contradictoire detectee (n=20) | 35 % | **60 %** |
| Photo sans dommage renvoyee a un humain (n=20) | 95 % | 80 % |
| Latence p95 par dossier | - | 209 ms |

Lecture : le modele re-entraine reconnait beaucoup plus souvent le dommage, ce qui debloque le controle de zone (plus d'automatisation correcte et plus de fraudes detectees). Contrepartie : **4 decisions automatiques dangereuses** (CLM-VHT-008, 020, 089, 093), toutes du scenario `photo_no_damage` : une decoupe saine jugee endommagee, avec une vue coherente, a ete acceptee. 4/20 = 20 %, au-dessus des 14.8 % prevus sur tune (Wilson 95 % : [8 % ; 42 %], petit echantillon). Le scenario `covered_no_view` reste a 0 % : sans vue declaree, une photo ne permet pas l'automatisation, par conception.

### Validation officielle VehiDE (troisieme passage, 2 322 photos)

Rapport : [results/vision/vehide_val_finetuned_report.md](../results/vision/vehide_val_finetuned_report.md).

| Mesure | Lineaire, seuil 0.91 (2e passage) | **Re-entraine (3e passage)** | Prevu sur tune |
| --- | ---: | ---: | ---: |
| Photos endommagees detectees (rappel) | 0.636 | **0.778** | 0.771 |
| Fausses alertes sur pseudo-photos saines | 0.139 | 0.176 | 0.148 |
| Precision photo | 0.866 | 0.862 | - |
| AUC zones endommagees / saines | 0.920 | **0.981** | 0.982 |
| Zone : F1 au seuil 0.5 | 0.846 | **0.932** | - |
| Type de dommage : exactitude / macro-F1 | 0.671 / 0.673 | **0.842 / 0.836** | - / 0.829 |
| Latence CPU par photo | 154 ms | 415 ms | - |

Le rappel et les metriques par zone et par type generalisent (ecart < 0.01 avec tune). Les fausses alertes depassent la cible de 15 % fixee sur tune (0.176) : **le critere n'est pas tenu sur la validation**, ce qui est coherent avec les 4 cas dangereux de vehide-test. Le seuil n'est pas modifie apres coup ; un recalage du seuil sur un tune plus grand est une amelioration future.

## Phase 7 - plan, ecrit et pousse AVANT toute mesure (10 decembre 2026)

Motif : les 4 acceptations automatiques a tort de vehide-test (phase 6). Ce sont des photos saines jugees endommagees, avec une vue declaree coherente.

Changement prevu (garde-fou, pas de re-entrainement) :
- le seuil de detection (0.525) continue de decrire la photo (dommage oui / non, type, gravite) ;
- un **second seuil, plus strict**, est exige pour qu'une photo fonde une **acceptation automatique**. En dessous, le dossier part en revue humaine. La detection des contradictions (revue fraude) n'est pas modifiee.

Critere fixe d'avance : **au plus 5 % de fausses alertes sur les pseudo-photos saines du split tune**, seuil le plus bas qui le respecte (`scripts/select_auto_gate.py`, sortie `models/vision_auto_gate.json`). La validation officielle VehiDE et les dossiers vehide-test ne sont pas utilises pour ce choix.

Mesure prevue :
- **nouveau jeu scelle `vehide-test2`** : 100 dossiers, graine 3141, photos de la validation officielle VehiDE, **aucune photo commune avec vehide-test** (verifie : 0). Genere avant toute execution du pipeline dessus. Sceau SHA-256 (chemins + contenus de tous les fichiers) : `fbecee35ff1beb7ab4547b022e97472d32535013cbaba496d6d5aa00466e1d90` ;
- passage unique apres gel et push du code ;
- vehide-dev sert de diagnostic seulement (ses photos viennent de tune, ou le seuil est choisi).

Point non traite volontairement : la sur-revue humaine de test-v2 vient de mots de zone absents de dev ("hayon", "boot lid"). Les ajouter apres avoir vu test-v2 serait un reglage sur le test ; ce point reste une limite declaree.

## Phase 7 - seuil choisi sur tune, puis gel avant le passage unique

Resultat de `scripts/select_auto_gate.py` (tune : 1 740 photos endommagees, 1 242 pseudo-photos saines) :

| Seuil sur tune | Photos endommagees au-dessus | Fausses alertes |
| --- | ---: | ---: |
| Detection (0.525, inchange) | 0.776 | 0.149 |
| **Acceptation automatique (0.871, nouveau)** | 0.574 | **0.049** |

Controle de coherence : au seuil de detection, ce tune local recoupe les valeurs du notebook Colab (0.771 / 0.148).

Code : `DamagePrediction.score`, attribut `auto_eligible` de la preuve image, regle de l'arbitre (si toutes les photos endommagees sont sous le seuil strict, une acceptation devient une proposition soumise a un humain ; la revue fraude n'est pas modifiee). 3 tests ajoutes, 112 tests passent.

Diagnostics sur dev (aucun reglage apres ces mesures) : dev synthetique 93.8 % (inchange) ; vehide-dev 70.0 % -> 65.0 % de decision + route correctes, 0 decision automatique dangereuse (inchange), revue humaine 72.5 %.

Gel :
- empreinte du code (`vericlaim/`, hors evaluation.py) : `14c0f4b641e41364623fbbd3aaf2fac9fddb919e6bba04f21cc22b7ff83150dc`
- `models/vision_auto_gate.json` : `9a39ed05ab306d0acf5f7cad35931f56b74e1387c2ad9f70cd8fcbd4dc0fdb8a` ; poids inchanges (`baad559f...`)
- passage prevu, une seule fois, apres commit et push : `vehide-test2` (sceau `fbecee35...`).

## Passage unique VEHIDE-TEST2 (phase 7, code gele `14c0f4b6...`, commit `3c74290` pousse avant le passage)

Sceau verifie avant le passage (`fbecee35...`). Rapport : [results/eval/vehide-test2/report.md](../results/eval/vehide-test2/report.md).

| Mesure | vehide-test, phase 6 (sans garde-fou) | **vehide-test2, phase 7 (garde-fou)** |
| --- | ---: | ---: |
| Decision + route correctes | 57 % | **58 %** [48.2 ; 67.2] |
| Decision correcte | 79 % | 87 % |
| **Acceptations automatiques a tort** | 4 | **0** |
| Precision des decisions automatiques | 87.9 % (29/33) | **100 %** (29/29, Wilson [88.3 ; 100]) |
| Taux de revue humaine (attendu 40 %) | 67 % | 71 % |
| Fraude : precision / rappel | 100 % / 60 % | 100 % / 60 % |
| Photo sans dommage renvoyee a un humain (n=20) | 80 % | **100 %** |
| Vue coherente, acceptation attendue (n=40) | 72.5 % | 72.5 % |
| Latence p95 par dossier | 209 ms | 737 ms |

Lecture :
- le garde-fou a arrete 10 dossiers : **3 photos saines jugees endommagees** (CLM-VH2-053, 057, 060), qui auraient ete acceptees a tort, et 7 vrais sinistres renvoyes a un humain par prudence ;
- **aucune acceptation automatique a tort** sur 100 dossiers neufs ;
- les deux jeux sont differents (photos disjointes) : la comparaison avec la phase 6 est indicative, pas un test apparie ;
- la latence p95 plus elevee n'est pas expliquee par le calcul (meme modele, memes 14 zones ; le garde-fou ne fait qu'une comparaison) : probablement la charge de la machine, le dev synthetique etant passe de 254 a 397 ms le meme jour sans changement de calcul. Non optimise.
