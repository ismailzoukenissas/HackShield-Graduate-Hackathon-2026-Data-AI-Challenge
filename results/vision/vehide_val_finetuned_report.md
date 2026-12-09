# Modele de vision VehiDE - evaluation sur la validation officielle

2322 photos de validation VehiDE, jamais utilisees pour l'apprentissage ni le reglage. Modele gele (SHA-256 `baad559f55403a4f...`).

## Zones endommagees / saines (decoupes)

ROC-AUC **0.9807** ; au seuil 0.5 : precision 0.9268, rappel 0.938, F1 0.9324 (5388 zones endommagees, 4702 zones saines).

## Type de dommage (7 classes)

Exactitude **0.8422** (reference classe majoritaire : 0.3701) ; macro-F1 **0.8356**.

| Classe | F1 |
| --- | ---: |
| scratch | 0.8758 |
| dent | 0.8314 |
| tear | 0.7587 |
| missing_part | 0.8454 |
| broken_lamp | 0.8473 |
| puncture | 0.7682 |
| broken_glass | 0.9223 |

Matrice de confusion (lignes = vrai, colonnes = predit ; ordre : scratch, dent, tear, missing_part, broken_lamp, puncture, broken_glass) :

| vrai \ predit | scratch | dent | tear | missing_part | broken_lamp | puncture | broken_glass |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| scratch | 1806 | 87 | 59 | 4 | 18 | 16 | 4 |
| dent | 130 | 767 | 25 | 10 | 2 | 3 | 5 |
| tear | 117 | 23 | 640 | 28 | 18 | 36 | 3 |
| missing_part | 16 | 7 | 31 | 369 | 7 | 6 | 3 |
| broken_lamp | 32 | 10 | 20 | 7 | 369 | 8 | 2 |
| puncture | 11 | 4 | 40 | 10 | 6 | 237 | 2 |
| broken_glass | 18 | 5 | 7 | 6 | 3 | 1 | 350 |

## Niveau photo

Seuil 0.525 (choisi sur le split tune). Rappel sur les photos endommagees : **0.7782** (1807/2322). Faux positifs sur des zones saines presentees comme des photos : **0.1764** (290/1644). Precision 0.8617, F1 0.8178.

Limite : VehiDE ne contient aucune photo de vehicule intact. Le taux de faux positifs est donc mesure sur des zones saines decoupees, ce qui est une approximation.

## Types presents par photo (multi-etiquettes)

F1 micro **0.612**, macro **0.5629**.

| Classe | F1 |
| --- | ---: |
| scratch | 0.6524 |
| dent | 0.611 |
| tear | 0.487 |
| missing_part | 0.7164 |
| broken_lamp | 0.5829 |
| puncture | 0.0247 |
| broken_glass | 0.8661 |

## Exploitation

Latence CPU par photo : moyenne 415.3 ms, p95 584.9 ms (lecture + 14 zones + classifieurs, 8 threads, sans GPU).
