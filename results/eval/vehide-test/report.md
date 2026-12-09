# Evaluation VeriClaim - split `vehide-test` (100 dossiers)

Empreinte du code evalue (SHA-256) : `fa7905af446a7bd6fa9895e8ceffd86262a93c16fa3c0befc551d3ce0424dc7f`

## Synthese avec intervalles de confiance a 95 %

Bootstrap percentile (2000 reechantillonnages des dossiers, graine 0). Les intervalles larges refletent la petite taille de l'echantillon.

| Metrique | Valeur | IC 95 % |
| --- | ---: | ---: |
| decision_accuracy | 0.79 | [0.71 ; 0.87] |
| route_accuracy | 0.57 | [0.48 ; 0.67] |
| joint_accuracy | 0.57 | [0.48 ; 0.67] |
| human_review_rate | 0.67 | [0.57 ; 0.76] |
| automatic_precision | 0.879 | [0.758 ; 0.972] |
| fraud_precision | 1.0 | [1.0 ; 1.0] |
| fraud_recall | 0.6 | [0.381 ; 0.81] |
| fraud_f1 | 0.75 | [0.552 ; 0.895] |

Intervalles de Wilson (proportions k/n ; recommandes quand il y a 0 erreur, cas ou le bootstrap donne un intervalle degenere) :

| Metrique | k/n | IC 95 % Wilson |
| --- | ---: | ---: |
| joint_accuracy | 57/100 | [0.472 ; 0.663] |
| automatic_precision | 29/33 | [0.727 ; 0.952] |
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
| Exactitude de la decision | 79.0 % |
| Exactitude du routage | 57.0 % |
| Exactitude conjointe (decision + route) | 57.0 % |
| Taux de revue humaine (predit / attendu) | 67.0 % / 40.0 % |
| Taux d'automatisation | 33.0 % |
| Precision des decisions automatiques | 87.9 % |
| Decisions automatiques erronees (dangereuses) | 4 |
| Renvois prudents a un humain (attendu automatique) | 31 |

Matrice de confusion du routage (lignes = attendu, colonnes = predit) :

| attendu \ predit | automatic | human_review | fraud_review |
| --- | ---: | ---: | ---: |
| automatic | 29 | 31 | 0 |
| human_review | 4 | 16 | 0 |
| fraud_review | 0 | 8 | 12 |

| Route | Precision | Rappel | F1 | Support |
| --- | ---: | ---: | ---: | ---: |
| automatic | 0.879 | 0.483 | 0.624 | 60 |
| human_review | 0.291 | 0.800 | 0.427 | 20 |
| fraud_review | 1.000 | 0.600 | 0.750 | 20 |

## Citations et tracabilite

- Decisions sans citation inexistante : 100.0 %
- Decisions finales avec preuve ET clause valides : 100.0 %
- Clauses requises citees (tous dossiers) : 71.0 %
- Clauses requises citees (route correcte) : 100.0 %
- Montant eligible exact (couverts predits couverts, n=43) : 100.0 %

## Fraude

Definition : positif = route fraud_review ; label = scenario de fraude injecte.

| TP | FP | FN | TN | Precision | Rappel | F1 | ROC-AUC (score) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 12 | 0 | 8 | 80 | 1.000 | 0.600 | 0.750 | 0.725 |

Score moyen : fraude 0.361 / legitime 0.121.

Balayage du seuil sur le score (analyse seulement, le seuil 0.5 a ete fixe avant le test) :

| Seuil | Precision | Rappel | F1 | Signales |
| ---: | ---: | ---: | ---: | ---: |
| 0.2 | 0.286 | 0.600 | 0.387 | 42 |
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
| image_damaged_photo | 68.0 % | 100 |

## Exploitation

- Latence par dossier : moyenne 214.14 ms, p50 190.35 ms, p95 208.56 ms, max 3178.13 ms
- Cout estime : 2.97e-06 USD / dossier (CPU seul, 0.05 USD/vCPU-h, 0 appel API payant)
- Etats d'erreur emis : {'needs_human_review': 67, 'low_quality': 3}

| Etape | Executions | Taux d'echec | Duree moyenne (ms) |
| --- | ---: | ---: | ---: |
| intake | 100 | 0.0 % | 1.55 |
| form_agent | 100 | 0.0 % | 0.15 |
| policy_agent | 100 | 0.0 % | 0.06 |
| image_agent | 100 | 0.0 % | 200.97 |
| document_agent | 100 | 0.0 % | 6.79 |
| consistency_audit | 100 | 0.0 % | 0.11 |
| fraud_aggregator | 100 | 0.0 % | 0.02 |
| schema_validation | 100 | 0.0 % | 0.0 |
| contract_retrieval | 100 | 0.0 % | 3.58 |
| arbiter | 100 | 0.0 % | 0.07 |
| citation_validation | 100 | 0.0 % | 0.02 |

## Resultats par scenario

| Scenario | n | Route correcte | Decision + route correctes |
| --- | ---: | ---: | ---: |
| covered_no_view | 20 | 0/20 | 0/20 |
| covered_view | 40 | 29/40 | 29/40 |
| fraud_zone_mismatch | 20 | 12/20 | 12/20 |
| photo_no_damage | 20 | 16/20 | 16/20 |

## Erreurs (toutes)

| Dossier | Scenario | Attendu | Predit | Fraude | Cause (extrait) |
| --- | --- | --- | --- | ---: | --- |
| CLM-VHT-001 | covered_no_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-005 | covered_no_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-007 | covered_no_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 5810 EUR moins la franchise de 150 EUR, soit 5660 EUR. Controle( |
| CLM-VHT-008 | photo_no_damage | undetermined/human_review | covered/automatic | 0.05 | Collision couverte. Montant eligible : devis de 5140 EUR moins la franchise de 150 EUR, soit 4990 EUR. |
| CLM-VHT-013 | covered_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-014 | covered_no_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 5270 EUR moins la franchise de 750 EUR, soit 4520 EUR. Controle( |
| CLM-VHT-015 | covered_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-019 | fraud_zone_mismatch | undetermined/fraud_review | undetermined/human_review | 0.05 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-020 | photo_no_damage | undetermined/human_review | covered/automatic | 0.05 | Collision couverte. Montant eligible : devis de 1480 EUR moins la franchise de 300 EUR, soit 1180 EUR. |
| CLM-VHT-021 | fraud_zone_mismatch | undetermined/fraud_review | undetermined/human_review | 0.05 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-022 | covered_no_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 2820 EUR moins la franchise de 150 EUR, soit 2670 EUR. Controle( |
| CLM-VHT-023 | covered_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-027 | fraud_zone_mismatch | undetermined/fraud_review | undetermined/human_review | 0.05 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-028 | covered_no_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 4360 EUR moins la franchise de 750 EUR, soit 3610 EUR. Controle( |
| CLM-VHT-032 | fraud_zone_mismatch | undetermined/fraud_review | undetermined/human_review | 0.05 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-033 | covered_no_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 2430 EUR moins la franchise de 500 EUR, soit 1930 EUR. Controle( |
| CLM-VHT-036 | covered_no_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-037 | covered_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-040 | covered_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-042 | covered_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-044 | fraud_zone_mismatch | undetermined/fraud_review | undetermined/human_review | 0.05 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-047 | covered_no_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 5070 EUR moins la franchise de 500 EUR, soit 4570 EUR. Controle( |
| CLM-VHT-050 | fraud_zone_mismatch | undetermined/fraud_review | undetermined/human_review | 0.05 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-051 | covered_no_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 5660 EUR moins la franchise de 150 EUR, soit 5510 EUR. Controle( |
| CLM-VHT-053 | fraud_zone_mismatch | undetermined/fraud_review | undetermined/human_review | 0.05 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-054 | covered_no_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-055 | covered_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-057 | covered_no_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 4720 EUR moins la franchise de 750 EUR, soit 3970 EUR. Controle( |
| CLM-VHT-060 | covered_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-065 | covered_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-066 | covered_no_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-067 | covered_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-068 | covered_no_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 3620 EUR moins la franchise de 150 EUR, soit 3470 EUR. Controle( |
| CLM-VHT-070 | covered_no_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-071 | covered_no_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 3610 EUR moins la franchise de 300 EUR, soit 3310 EUR. Controle( |
| CLM-VHT-076 | covered_no_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 3680 EUR moins la franchise de 750 EUR, soit 2930 EUR. Controle( |
| CLM-VHT-077 | covered_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-082 | covered_no_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 1450 EUR moins la franchise de 300 EUR, soit 1150 EUR. Controle( |
| CLM-VHT-083 | fraud_zone_mismatch | undetermined/fraud_review | undetermined/human_review | 0.05 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-087 | covered_no_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 2030 EUR moins la franchise de 150 EUR, soit 1880 EUR. Controle( |
| CLM-VHT-088 | covered_no_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 1540 EUR moins la franchise de 750 EUR, soit 790 EUR. Controle(s |
| CLM-VHT-089 | photo_no_damage | undetermined/human_review | covered/automatic | 0.05 | Collision couverte. Montant eligible : devis de 2420 EUR moins la franchise de 750 EUR, soit 1670 EUR. |
| CLM-VHT-093 | photo_no_damage | undetermined/human_review | covered/automatic | 0.05 | Collision couverte. Montant eligible : devis de 2350 EUR moins la franchise de 750 EUR, soit 1600 EUR. |
