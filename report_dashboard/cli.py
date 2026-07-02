"""Point d'entrée en ligne de commande.

Usage:
    python optimize_report.py rapport.xlsx
    python optimize_report.py rapport.xlsx -o dashboard.xlsx
"""

import argparse
import sys
from pathlib import Path

from openpyxl import load_workbook

from .aggregate import aggregate_period, group_by_table
from .parser import parse_workbook
from .writer import build_dashboard_workbook


def build_parser():
    parser = argparse.ArgumentParser(
        description="Lit un rapport de budget média multi-canaux (Search/Meta/TikTok par pays) "
        "et génère un tableau de bord de synthèse (par canal, par pays, par période)."
    )
    parser.add_argument("input", type=Path, help="Fichier Excel source (.xlsx)")
    parser.add_argument(
        "-o", "--output", type=Path, default=None,
        help="Fichier Excel de sortie (par défaut: <input>_dashboard.xlsx)",
    )
    return parser


def run(input_path: Path, output_path: Path | None = None) -> Path:
    if not input_path.exists():
        raise FileNotFoundError(f"Fichier introuvable : {input_path}")

    wb = load_workbook(input_path, data_only=True)
    rows = parse_workbook(wb)
    if not rows:
        raise ValueError(
            "Aucune ligne pays exploitable trouvée. Le fichier doit contenir une colonne "
            "'Pays' et des colonnes 'Budget <Canal>' par canal."
        )

    grouped = group_by_table(rows)
    period_aggregates = [(label, aggregate_period(country_rows)) for label, country_rows in grouped.items()]

    out_wb = build_dashboard_workbook(period_aggregates)

    if output_path is None:
        output_path = input_path.with_name(f"{input_path.stem}_dashboard.xlsx")
    out_wb.save(output_path)
    return output_path


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        output_path = run(args.input, args.output)
    except (FileNotFoundError, ValueError) as exc:
        print(f"Erreur : {exc}", file=sys.stderr)
        return 1

    print(f"Tableau de bord généré : {output_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
