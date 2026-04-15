# Jira Release Reporter

Outil d'analyse automatique d'exports Jira pour le pilotage de release.

## Ce que ça fait
- Charge un export Jira au format Excel
- Calcule les KPIs clés : stock ouvert, taux de résolution, héritage de versions
- Génère un rapport HTML visuel avec graphiques et tableaux

## KPIs produits
- Stock d'anomalies ouvertes par priorité (Bloquant / Critique / Important / Mineur)
- Évolution ouvertes vs fermées dans le temps
- Répartition par poste de travail et par priorité
- Héritage versions (release actuelle, N-1, N-2+)
- Taux de résolution par équipe
- Top 10 anomalies bloquantes/critiques les plus anciennes

## Utilisation
```bash
python3 analyse.py
open rapport.html
```

## Stack technique
- Python 3.13
- pandas · matplotlib · openpyxl

## Contexte
Projet développé dans le cadre d'un parcours d'apprentissage du cycle DevOps.
