# Outil de synthèse de reporting média

Lit un fichier Excel de reporting budgétaire multi-canaux (type reporting Kinepolis :
budget, dépense, CPA, CPC, ROAS par pays et par canal Search / Meta / TikTok) et génère
un classeur de synthèse avec les KPIs consolidés par canal, par pays et par période.

## Pourquoi

Ces fichiers sont remplis à la main semaine après semaine et la structure varie
légèrement d'un tableau à l'autre (colonnes "Restant" parfois absentes, plusieurs
tableaux empilés dans une même feuille, canaux manquants pour certains pays). Le
parseur détecte la structure à partir des en-têtes de colonnes plutôt que de positions
fixes, et calcule des moyennes de CPA/CPC/ROAS **pondérées par la dépense** (une simple
moyenne entre pays serait trompeuse : un petit pays au CPA élevé ne doit pas peser
autant qu'un gros pays qui consomme l'essentiel du budget).

## Installation

```bash
pip install -r requirements.txt
```

## Utilisation

```bash
python optimize_report.py rapport.xlsx
# -> génère rapport_dashboard.xlsx à côté du fichier source

python optimize_report.py rapport.xlsx -o mon_dashboard.xlsx
```

## Ce que contient le tableau de bord généré

- **Résumé** : une ligne par période détectée (une période = un tableau "Pays" trouvé
  dans le fichier source), avec budget total, dépensé, restant, % dépensé, et le
  détail par canal.
- **`<période> - Canaux`** : budget, dépense, % dépensé, CPA/CPC/ROAS pondérés pour
  chaque canal, avec un total.
- **`<période> - Pays`** : les mêmes KPIs détaillés par pays.

Une mise en forme conditionnelle (dégradé rouge → vert) est appliquée sur le % dépensé
et le CPA pour repérer rapidement les écarts.

## Tests

```bash
pip install pytest
pytest tests/
```
