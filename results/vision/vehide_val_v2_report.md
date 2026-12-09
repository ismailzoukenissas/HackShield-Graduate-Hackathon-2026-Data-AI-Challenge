# Modele de vision VehiDE - evaluation sur la validation officielle

2322 photos de validation VehiDE, jamais utilisees pour l'apprentissage ni le reglage. Modele gele (SHA-256 npz `5a6c36fd47260149...`).

## Zones endommagees / saines (decoupes)

ROC-AUC **0.9202** ; au seuil 0.5 : precision 0.8632, rappel 0.83, F1 0.8462 (5388 zones endommagees, 4702 zones saines).

## Type de dommage (7 classes)

Exactitude **0.6713** (reference classe majoritaire : 0.3701) ; macro-F1 **0.6731**.

| Classe | F1 |
| --- | ---: |
| scratch | 0.7231 |
| dent | 0.619 |
| tear | 0.5406 |
| missing_part | 0.7209 |
| broken_lamp | 0.7419 |
| puncture | 0.5789 |
| broken_glass | 0.7872 |

Matrice de confusion (lignes = vrai, colonnes = predit ; ordre : scratch, dent, tear, missing_part, broken_lamp, puncture, broken_glass) :

| vrai \ predit | scratch | dent | tear | missing_part | broken_lamp | puncture | broken_glass |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| scratch | 1290 | 261 | 183 | 30 | 68 | 114 | 48 |
| dent | 133 | 611 | 89 | 43 | 19 | 20 | 27 |
| tear | 103 | 103 | 456 | 56 | 42 | 90 | 15 |
| missing_part | 8 | 14 | 28 | 341 | 12 | 19 | 17 |
| broken_lamp | 11 | 14 | 30 | 18 | 355 | 9 | 11 |
| puncture | 13 | 13 | 28 | 13 | 7 | 231 | 5 |
| broken_glass | 16 | 16 | 8 | 6 | 6 | 5 | 333 |

## Niveau photo

Seuil 0.91 (choisi sur le split tune). Rappel sur les photos endommagees : **0.6357** (1476/2322). Faux positifs sur des zones saines presentees comme des photos : **0.1387** (228/1644). Precision 0.8662, F1 0.7332.

Limite : VehiDE ne contient aucune photo de vehicule intact. Le taux de faux positifs est donc mesure sur des zones saines decoupees, ce qui est une approximation.

## Types presents par photo (multi-etiquettes)

F1 micro **0.4936**, macro **0.4855**.

| Classe | F1 |
| --- | ---: |
| scratch | 0.469 |
| dent | 0.4508 |
| tear | 0.4625 |
| missing_part | 0.6276 |
| broken_lamp | 0.5016 |
| puncture | 0.179 |
| broken_glass | 0.7083 |

## Exploitation

Latence CPU par photo : moyenne 153.9 ms, p95 175.7 ms (lecture + 14 zones + classifieurs, 8 threads, sans GPU).
