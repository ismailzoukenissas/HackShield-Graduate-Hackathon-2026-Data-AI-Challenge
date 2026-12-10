# Evaluation VeriClaim - split `vehide-test2` (100 dossiers)

Empreinte du code evalue (SHA-256) : `14c0f4b641e41364623fbbd3aaf2fac9fddb919e6bba04f21cc22b7ff83150dc`

## Synthese avec intervalles de confiance a 95 %

Bootstrap percentile (2000 reechantillonnages des dossiers, graine 0). Les intervalles larges refletent la petite taille de l'echantillon.

| Metrique | Valeur | IC 95 % |
| --- | ---: | ---: |
| decision_accuracy | 0.87 | [0.8 ; 0.93] |
| route_accuracy | 0.61 | [0.52 ; 0.71] |
| joint_accuracy | 0.58 | [0.49 ; 0.68] |
| human_review_rate | 0.71 | [0.61 ; 0.8] |
| automatic_precision | 1.0 | [1.0 ; 1.0] |
| fraud_precision | 1.0 | [1.0 ; 1.0] |
| fraud_recall | 0.6 | [0.389 ; 0.81] |
| fraud_f1 | 0.75 | [0.56 ; 0.895] |

Intervalles de Wilson (proportions k/n ; recommandes quand il y a 0 erreur, cas ou le bootstrap donne un intervalle degenere) :

| Metrique | k/n | IC 95 % Wilson |
| --- | ---: | ---: |
| joint_accuracy | 58/100 | [0.482 ; 0.672] |
| automatic_precision | 29/29 | [0.883 ; 1.0] |
| fraud_precision | 12/12 | [0.757 ; 1.0] |
| fraud_recall | 12/20 | [0.387 ; 0.781] |

## Cas officiels imposes (data/synthetic-dataset)

| Dossier | Attendu (decision/route/risque) | Predit | Clauses requises | Conforme |
| --- | --- | --- | --- | :---: |
| CLM-SYN-001 | covered/automatic/low | covered/automatic/low | C-01, C-05 | oui |
| CLM-SYN-002 | undetermined/human_review/unknown | undetermined/human_review/unknown | C-03 | oui |
| CLM-SYN-003 | undetermined/fraud_review/high | undetermined/fraud_review/high | C-01, C-04 | oui |
| CLM-SYN-004 | not_covered/automatic/low | not_covered/automatic/low | C-02 | oui |

## Decision et routage

| Metrique | Valeur |
| --- | ---: |
| Exactitude de la decision | 87.0 % |
| Exactitude du routage | 61.0 % |
| Exactitude conjointe (decision + route) | 58.0 % |
| Taux de revue humaine (predit / attendu) | 71.0 % / 40.0 % |
| Taux d'automatisation | 29.0 % |
| Precision des decisions automatiques | 100.0 % |
| Decisions automatiques erronees (dangereuses) | 0 |
| Renvois prudents a un humain (attendu automatique) | 31 |

Matrice de confusion du routage (lignes = attendu, colonnes = predit) :

| attendu \ predit | automatic | human_review | fraud_review |
| --- | ---: | ---: | ---: |
| automatic | 29 | 31 | 0 |
| human_review | 0 | 20 | 0 |
| fraud_review | 0 | 8 | 12 |

| Route | Precision | Rappel | F1 | Support |
| --- | ---: | ---: | ---: | ---: |
| automatic | 1.000 | 0.483 | 0.652 | 60 |
| human_review | 0.339 | 1.000 | 0.506 | 20 |
| fraud_review | 1.000 | 0.600 | 0.750 | 20 |

## Citations et tracabilite

- Decisions sans citation inexistante : 100.0 %
- Decisions finales avec preuve ET clause valides : 100.0 %
- Clauses requises citees (tous dossiers) : 82.0 %
- Clauses requises citees (route correcte) : 100.0 %
- Montant eligible exact (couverts predits couverts, n=50) : 100.0 %

## Fraude

Definition : positif = route fraud_review ; label = scenario de fraude injecte.

| TP | FP | FN | TN | Precision | Rappel | F1 | ROC-AUC (score) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 12 | 0 | 8 | 80 | 1.000 | 0.600 | 0.750 | 0.733 |

Score moyen : fraude 0.361 / legitime 0.114.

Balayage du seuil sur le score (analyse seulement, le seuil 0.5 a ete fixe avant le test) :

| Seuil | Precision | Rappel | F1 | Signales |
| ---: | ---: | ---: | ---: | ---: |
| 0.2 | 0.308 | 0.600 | 0.407 | 39 |
| 0.3 | 1.000 | 0.600 | 0.750 | 12 |
| 0.4 | 1.000 | 0.600 | 0.750 | 12 |
| 0.5 | 1.000 | 0.600 | 0.750 | 12 |
| 0.6 | 0.000 | 0.000 | 0.000 | 0 |
| 0.7 | 0.000 | 0.000 | 0.000 | 0 |

## Extraction par champ

| Champ | Exactitude | n |
| --- | ---: | ---: |
| estimate_amount | 100.0 % | 100 |
| estimate_date | 100.0 % | 100 |
| estimate_amount_pdf | n/a | 0 |
| incident_type_all | 100.0 % | 100 |
| incident_type_inferred | n/a | 0 |
| image_damaged_svg | n/a | 0 |
| image_damaged_photo | 79.0 % | 100 |

## Exploitation

- Latence par dossier : moyenne 653.29 ms, p50 502.16 ms, p95 737.28 ms, max 12867.65 ms
- Cout estime : 9.07e-06 USD / dossier (CPU seul, 0.05 USD/vCPU-h, 0 appel API payant)
- Etats d'erreur emis : {'needs_human_review': 71}

| Etape | Executions | Taux d'echec | Duree moyenne (ms) |
| --- | ---: | ---: | ---: |
| intake | 100 | 0.0 % | 4.89 |
| form_agent | 100 | 0.0 % | 0.41 |
| policy_agent | 100 | 0.0 % | 0.18 |
| image_agent | 100 | 0.0 % | 632.58 |
| document_agent | 100 | 0.0 % | 1.47 |
| consistency_audit | 100 | 0.0 % | 0.22 |
| fraud_aggregator | 100 | 0.0 % | 0.04 |
| schema_validation | 100 | 0.0 % | 0.0 |
| contract_retrieval | 100 | 0.0 % | 11.07 |
| arbiter | 100 | 0.0 % | 0.18 |
| citation_validation | 100 | 0.0 % | 0.06 |

## Resultats par scenario

| Scenario | n | Route correcte | Decision + route correctes |
| --- | ---: | ---: | ---: |
| covered_no_view | 20 | 0/20 | 0/20 |
| covered_view | 40 | 29/40 | 29/40 |
| fraud_zone_mismatch | 20 | 12/20 | 12/20 |
| photo_no_damage | 20 | 20/20 | 17/20 |

## Erreurs (toutes)

| Dossier | Scenario | Attendu | Predit | Fraude | Cause (extrait) |
| --- | --- | --- | --- | ---: | --- |
| CLM-VH2-003 | covered_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 4990 EUR moins la franchise de 150 EUR, soit 4840 EUR. Certitude |
| CLM-VH2-010 | covered_no_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 5610 EUR moins la franchise de 150 EUR, soit 5460 EUR. Controle( |
| CLM-VH2-011 | covered_no_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VH2-012 | covered_no_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 3600 EUR moins la franchise de 300 EUR, soit 3300 EUR. Controle( |
| CLM-VH2-013 | fraud_zone_mismatch | undetermined/fraud_review | undetermined/human_review | 0.05 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VH2-020 | covered_no_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VH2-022 | covered_no_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VH2-024 | fraud_zone_mismatch | undetermined/fraud_review | undetermined/human_review | 0.05 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VH2-026 | covered_no_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 3730 EUR moins la franchise de 500 EUR, soit 3230 EUR. Controle( |
| CLM-VH2-030 | covered_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 3900 EUR moins la franchise de 150 EUR, soit 3750 EUR. Certitude |
| CLM-VH2-032 | fraud_zone_mismatch | undetermined/fraud_review | undetermined/human_review | 0.05 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VH2-033 | fraud_zone_mismatch | undetermined/fraud_review | undetermined/human_review | 0.05 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VH2-036 | covered_no_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 5710 EUR moins la franchise de 300 EUR, soit 5410 EUR. Controle( |
| CLM-VH2-038 | fraud_zone_mismatch | undetermined/fraud_review | undetermined/human_review | 0.05 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VH2-043 | covered_no_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 2750 EUR moins la franchise de 150 EUR, soit 2600 EUR. Controle( |
| CLM-VH2-045 | covered_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VH2-047 | covered_no_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 5510 EUR moins la franchise de 500 EUR, soit 5010 EUR. Controle( |
| CLM-VH2-049 | covered_no_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 5530 EUR moins la franchise de 750 EUR, soit 4780 EUR. Controle( |
| CLM-VH2-050 | fraud_zone_mismatch | undetermined/fraud_review | undetermined/human_review | 0.05 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VH2-052 | covered_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VH2-053 | photo_no_damage | undetermined/human_review | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 1500 EUR moins la franchise de 750 EUR, soit 750 EUR. Certitude  |
| CLM-VH2-054 | covered_no_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VH2-057 | photo_no_damage | undetermined/human_review | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 2270 EUR moins la franchise de 750 EUR, soit 1520 EUR. Certitude |
| CLM-VH2-058 | covered_no_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VH2-059 | covered_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VH2-060 | photo_no_damage | undetermined/human_review | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 980 EUR moins la franchise de 150 EUR, soit 830 EUR. Certitude v |
| CLM-VH2-064 | covered_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 4030 EUR moins la franchise de 750 EUR, soit 3280 EUR. Certitude |
| CLM-VH2-065 | covered_no_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 5010 EUR moins la franchise de 300 EUR, soit 4710 EUR. Controle( |
| CLM-VH2-068 | covered_no_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 2030 EUR moins la franchise de 500 EUR, soit 1530 EUR. Controle( |
| CLM-VH2-069 | covered_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 3210 EUR moins la franchise de 150 EUR, soit 3060 EUR. Certitude |
| CLM-VH2-073 | covered_no_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 5400 EUR moins la franchise de 300 EUR, soit 5100 EUR. Controle( |
| CLM-VH2-075 | covered_no_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 5930 EUR moins la franchise de 300 EUR, soit 5630 EUR. Controle( |
| CLM-VH2-076 | covered_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 4690 EUR moins la franchise de 750 EUR, soit 3940 EUR. Certitude |
| CLM-VH2-078 | covered_no_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VH2-083 | covered_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 1850 EUR moins la franchise de 500 EUR, soit 1350 EUR. Certitude |
| CLM-VH2-085 | covered_no_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 3690 EUR moins la franchise de 150 EUR, soit 3540 EUR. Controle( |
| CLM-VH2-086 | fraud_zone_mismatch | undetermined/fraud_review | undetermined/human_review | 0.05 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VH2-088 | covered_no_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 2650 EUR moins la franchise de 150 EUR, soit 2500 EUR. Controle( |
| CLM-VH2-090 | fraud_zone_mismatch | undetermined/fraud_review | undetermined/human_review | 0.05 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VH2-092 | covered_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 1270 EUR moins la franchise de 500 EUR, soit 770 EUR. Certitude  |
| CLM-VH2-094 | covered_no_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 2010 EUR moins la franchise de 750 EUR, soit 1260 EUR. Controle( |
| CLM-VH2-096 | covered_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
