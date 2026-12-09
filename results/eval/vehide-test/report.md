# Evaluation VeriClaim - split `vehide-test` (100 dossiers)

Empreinte du code evalue (SHA-256) : `5392e21d81433fcf00c25db1a231483e56e7d8aab1da3eca3ed23d39f9aff966`

## Synthese avec intervalles de confiance a 95 %

Bootstrap percentile (2000 reechantillonnages des dossiers, graine 0). Les intervalles larges refletent la petite taille de l'echantillon.

| Metrique | Valeur | IC 95 % |
| --- | ---: | ---: |
| decision_accuracy | 0.71 | [0.62 ; 0.8] |
| route_accuracy | 0.46 | [0.36 ; 0.56] |
| joint_accuracy | 0.46 | [0.36 ; 0.56] |
| human_review_rate | 0.79 | [0.71 ; 0.87] |
| automatic_precision | 0.952 | [0.85 ; 1.0] |
| fraud_precision | 1.0 | [1.0 ; 1.0] |
| fraud_recall | 0.35 | [0.15 ; 0.571] |
| fraud_f1 | 0.519 | [0.261 ; 0.727] |

Intervalles de Wilson (proportions k/n ; recommandes quand il y a 0 erreur, cas ou le bootstrap donne un intervalle degenere) :

| Metrique | k/n | IC 95 % Wilson |
| --- | ---: | ---: |
| joint_accuracy | 46/100 | [0.366 ; 0.557] |
| automatic_precision | 20/21 | [0.773 ; 0.992] |
| fraud_precision | 7/7 | [0.646 ; 1.0] |
| fraud_recall | 7/20 | [0.181 ; 0.567] |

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
| Exactitude de la decision | 71.0 % |
| Exactitude du routage | 46.0 % |
| Exactitude conjointe (decision + route) | 46.0 % |
| Taux de revue humaine (predit / attendu) | 79.0 % / 40.0 % |
| Taux d'automatisation | 21.0 % |
| Precision des decisions automatiques | 95.2 % |
| Decisions automatiques erronees (dangereuses) | 1 |
| Renvois prudents a un humain (attendu automatique) | 40 |

Matrice de confusion du routage (lignes = attendu, colonnes = predit) :

| attendu \ predit | automatic | human_review | fraud_review |
| --- | ---: | ---: | ---: |
| automatic | 20 | 40 | 0 |
| human_review | 1 | 19 | 0 |
| fraud_review | 0 | 13 | 7 |

| Route | Precision | Rappel | F1 | Support |
| --- | ---: | ---: | ---: | ---: |
| automatic | 0.952 | 0.333 | 0.494 | 60 |
| human_review | 0.264 | 0.950 | 0.413 | 20 |
| fraud_review | 1.000 | 0.350 | 0.519 | 20 |

## Citations et tracabilite

- Decisions sans citation inexistante : 100.0 %
- Decisions finales avec preuve ET clause valides : 100.0 %
- Clauses requises citees (tous dossiers) : 58.0 %
- Clauses requises citees (route correcte) : 100.0 %
- Montant eligible exact (couverts predits couverts, n=32) : 100.0 %

## Fraude

Definition : positif = route fraud_review ; label = scenario de fraude injecte.

| TP | FP | FN | TN | Precision | Rappel | F1 | ROC-AUC (score) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 7 | 0 | 13 | 80 | 1.000 | 0.350 | 0.519 | 0.496 |

Score moyen : fraude 0.231 / legitime 0.154.

Balayage du seuil sur le score (analyse seulement, le seuil 0.5 a ete fixe avant le test) :

| Seuil | Precision | Rappel | F1 | Signales |
| ---: | ---: | ---: | ---: | ---: |
| 0.2 | 0.137 | 0.350 | 0.197 | 51 |
| 0.3 | 1.000 | 0.350 | 0.519 | 7 |
| 0.4 | 1.000 | 0.350 | 0.519 | 7 |
| 0.5 | 1.000 | 0.350 | 0.519 | 7 |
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
| image_damaged_photo | 55.0 % | 100 |

## Exploitation

- Latence par dossier : moyenne 194.61 ms, p50 111.46 ms, p95 148.88 ms, max 8425.99 ms
- Cout estime : 2.7e-06 USD / dossier (CPU seul, 0.05 USD/vCPU-h, 0 appel API payant)
- Etats d'erreur emis : {'needs_human_review': 79, 'low_quality': 3}

| Etape | Executions | Taux d'echec | Duree moyenne (ms) |
| --- | ---: | ---: | ---: |
| intake | 100 | 0.0 % | 1.72 |
| form_agent | 100 | 0.0 % | 0.2 |
| policy_agent | 100 | 0.0 % | 0.08 |
| image_agent | 100 | 0.0 % | 185.5 |
| document_agent | 100 | 0.0 % | 0.87 |
| consistency_audit | 100 | 0.0 % | 0.13 |
| fraud_aggregator | 100 | 0.0 % | 0.02 |
| schema_validation | 100 | 0.0 % | 0.0 |
| contract_retrieval | 100 | 0.0 % | 4.85 |
| arbiter | 100 | 0.0 % | 0.09 |
| citation_validation | 100 | 0.0 % | 0.03 |

## Resultats par scenario

| Scenario | n | Route correcte | Decision + route correctes |
| --- | ---: | ---: | ---: |
| covered_no_view | 20 | 0/20 | 0/20 |
| covered_view | 40 | 20/40 | 20/40 |
| fraud_zone_mismatch | 20 | 7/20 | 7/20 |
| photo_no_damage | 20 | 19/20 | 19/20 |

## Erreurs (toutes)

| Dossier | Scenario | Attendu | Predit | Fraude | Cause (extrait) |
| --- | --- | --- | --- | ---: | --- |
| CLM-VHT-001 | covered_no_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-005 | covered_no_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-007 | covered_no_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-009 | fraud_zone_mismatch | undetermined/fraud_review | undetermined/human_review | 0.05 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-013 | covered_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-014 | covered_no_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 5270 EUR moins la franchise de 750 EUR, soit 4520 EUR. Controle( |
| CLM-VHT-015 | covered_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-016 | fraud_zone_mismatch | undetermined/fraud_review | undetermined/human_review | 0.05 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-017 | covered_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-019 | fraud_zone_mismatch | undetermined/fraud_review | undetermined/human_review | 0.05 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-020 | photo_no_damage | undetermined/human_review | covered/automatic | 0.05 | Collision couverte. Montant eligible : devis de 1480 EUR moins la franchise de 300 EUR, soit 1180 EUR. |
| CLM-VHT-021 | fraud_zone_mismatch | undetermined/fraud_review | undetermined/human_review | 0.05 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-022 | covered_no_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 2820 EUR moins la franchise de 150 EUR, soit 2670 EUR. Controle( |
| CLM-VHT-027 | fraud_zone_mismatch | undetermined/fraud_review | undetermined/human_review | 0.05 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-028 | covered_no_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 4360 EUR moins la franchise de 750 EUR, soit 3610 EUR. Controle( |
| CLM-VHT-030 | covered_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-032 | fraud_zone_mismatch | undetermined/fraud_review | undetermined/human_review | 0.05 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-033 | covered_no_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-035 | covered_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-036 | covered_no_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-037 | covered_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-040 | covered_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-042 | covered_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-044 | fraud_zone_mismatch | undetermined/fraud_review | undetermined/human_review | 0.05 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-046 | fraud_zone_mismatch | undetermined/fraud_review | undetermined/human_review | 0.05 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-047 | covered_no_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 5070 EUR moins la franchise de 500 EUR, soit 4570 EUR. Controle( |
| CLM-VHT-048 | covered_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-051 | covered_no_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-053 | fraud_zone_mismatch | undetermined/fraud_review | undetermined/human_review | 0.05 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-054 | covered_no_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 4650 EUR moins la franchise de 750 EUR, soit 3900 EUR. Controle( |
| CLM-VHT-055 | covered_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-057 | covered_no_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 4720 EUR moins la franchise de 750 EUR, soit 3970 EUR. Controle( |
| CLM-VHT-060 | covered_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-062 | fraud_zone_mismatch | undetermined/fraud_review | undetermined/human_review | 0.05 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-064 | covered_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-065 | covered_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-066 | covered_no_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-067 | covered_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-068 | covered_no_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 3620 EUR moins la franchise de 150 EUR, soit 3470 EUR. Controle( |
| CLM-VHT-069 | covered_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-070 | covered_no_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-071 | covered_no_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 3610 EUR moins la franchise de 300 EUR, soit 3310 EUR. Controle( |
| CLM-VHT-074 | covered_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-076 | covered_no_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 3680 EUR moins la franchise de 750 EUR, soit 2930 EUR. Controle( |
| CLM-VHT-077 | covered_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-082 | covered_no_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 1450 EUR moins la franchise de 300 EUR, soit 1150 EUR. Controle( |
| CLM-VHT-083 | fraud_zone_mismatch | undetermined/fraud_review | undetermined/human_review | 0.05 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-087 | covered_no_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 2030 EUR moins la franchise de 150 EUR, soit 1880 EUR. Controle( |
| CLM-VHT-088 | covered_no_view | covered/automatic | covered/human_review | 0.05 | needs_human_review@arbiter: Collision couverte. Montant eligible : devis de 1540 EUR moins la franchise de 750 EUR, soit 790 EUR. Controle(s |
| CLM-VHT-090 | covered_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-091 | fraud_zone_mismatch | undetermined/fraud_review | undetermined/human_review | 0.05 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-094 | covered_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-099 | fraud_zone_mismatch | undetermined/fraud_review | undetermined/human_review | 0.05 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
| CLM-VHT-100 | covered_view | covered/automatic | undetermined/human_review | 0.24 | needs_human_review@arbiter: Transmis en revue humaine : photo exploitable montrant le dommage. |
