#!/usr/bin/env python3
"""Lit un rapport de budget média multi-canaux et génère un tableau de bord de synthèse.

Usage:
    python optimize_report.py rapport.xlsx
    python optimize_report.py rapport.xlsx -o dashboard.xlsx
"""

from report_dashboard.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
