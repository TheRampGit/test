"""Génération du classeur de synthèse (tableau de bord) à partir des données agrégées."""

import re

from openpyxl import Workbook
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from .parser import CHANNELS

HEADER_FILL = PatternFill("solid", fgColor="1F2937")
HEADER_FONT = Font(color="FFFFFF", bold=True)
TOTAL_FONT = Font(bold=True)
INVALID_SHEET_CHARS = re.compile(r"[:\\/?*\[\]]")


def _sanitize_sheet_name(name, used):
    clean = INVALID_SHEET_CHARS.sub("-", name)[:31]
    base = clean
    i = 2
    while clean in used:
        suffix = f" ({i})"
        clean = base[: 31 - len(suffix)] + suffix
        i += 1
    used.add(clean)
    return clean


def _write_header(ws, row, headers):
    for col, text in enumerate(headers, start=1):
        cell = ws.cell(row=row, column=col, value=text)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center")


def _autosize(ws, ncols, min_width=10, max_width=28):
    for col in range(1, ncols + 1):
        letter = get_column_letter(col)
        longest = max(
            (len(str(ws.cell(row=r, column=col).value)) for r in range(1, ws.max_row + 1) if ws.cell(row=r, column=col).value is not None),
            default=min_width,
        )
        ws.column_dimensions[letter].width = max(min_width, min(max_width, longest + 2))


def _apply_color_scale(ws, cell_range, reverse=False):
    colors = ("F8696B", "FFEB84", "63BE7B")
    if reverse:
        colors = colors[::-1]
    rule = ColorScaleRule(
        start_type="min", start_color=colors[0],
        mid_type="percentile", mid_value=50, mid_color=colors[1],
        end_type="max", end_color=colors[2],
    )
    ws.conditional_formatting.add(cell_range, rule)


def _write_summary_sheet(wb, periods):
    ws = wb.active
    ws.title = "Résumé"

    headers = ["Période", "Budget total", "Dépensé", "Restant", "% dépensé"]
    for channel in CHANNELS:
        headers += [f"{channel} - Budget", f"{channel} - Dépensé", f"{channel} - CPA", f"{channel} - CPC", f"{channel} - ROAS"]
    _write_header(ws, 1, headers)

    for r, (label, agg) in enumerate(periods, start=2):
        total = agg["total"]
        ws.cell(row=r, column=1, value=label)
        ws.cell(row=r, column=2, value=round(total["budget"], 2))
        ws.cell(row=r, column=3, value=round(total["spent"], 2))
        ws.cell(row=r, column=4, value=round(total["remaining"], 2))
        ws.cell(row=r, column=5, value=total["spend_rate"]).number_format = "0.0%"

        col = 6
        for channel in CHANNELS:
            stats = agg["by_channel"].get(channel)
            values = (
                round(stats["budget"], 2) if stats else None,
                round(stats["spent"], 2) if stats else None,
                round(stats["cpa"], 2) if stats and stats["cpa"] is not None else None,
                round(stats["cpc"], 2) if stats and stats["cpc"] is not None else None,
                round(stats["roas"], 2) if stats and stats["roas"] is not None else None,
            )
            for offset, value in enumerate(values):
                ws.cell(row=r, column=col + offset, value=value)
            col += 5

    ws.freeze_panes = "B2"
    _autosize(ws, len(headers))
    if len(periods) >= 2:
        _apply_color_scale(ws, f"E2:E{1 + len(periods)}")
    return ws


def _write_channel_sheet(wb, sheet_name, agg, used_names):
    ws = wb.create_sheet(_sanitize_sheet_name(f"{sheet_name} - Canaux", used_names))
    headers = ["Canal", "Budget", "Dépensé", "Restant", "% dépensé", "CPA", "CPC", "ROAS"]
    _write_header(ws, 1, headers)

    r = 2
    for channel in CHANNELS:
        stats = agg["by_channel"].get(channel)
        if not stats:
            continue
        ws.cell(row=r, column=1, value=channel)
        ws.cell(row=r, column=2, value=round(stats["budget"], 2))
        ws.cell(row=r, column=3, value=round(stats["spent"], 2))
        ws.cell(row=r, column=4, value=round(stats["remaining"], 2))
        ws.cell(row=r, column=5, value=stats["spend_rate"]).number_format = "0.0%"
        ws.cell(row=r, column=6, value=round(stats["cpa"], 2) if stats["cpa"] is not None else None)
        ws.cell(row=r, column=7, value=round(stats["cpc"], 2) if stats["cpc"] is not None else None)
        ws.cell(row=r, column=8, value=round(stats["roas"], 2) if stats["roas"] is not None else None)
        r += 1

    total = agg["total"]
    ws.cell(row=r, column=1, value="Total").font = TOTAL_FONT
    ws.cell(row=r, column=2, value=round(total["budget"], 2)).font = TOTAL_FONT
    ws.cell(row=r, column=3, value=round(total["spent"], 2)).font = TOTAL_FONT
    ws.cell(row=r, column=4, value=round(total["remaining"], 2)).font = TOTAL_FONT
    cell = ws.cell(row=r, column=5, value=total["spend_rate"])
    cell.number_format = "0.0%"
    cell.font = TOTAL_FONT

    if r > 2:
        _apply_color_scale(ws, f"E2:E{r - 1}")
        _apply_color_scale(ws, f"F2:F{r - 1}", reverse=True)  # CPA plus bas = mieux
    _autosize(ws, len(headers))
    return ws


def _write_country_sheet(wb, sheet_name, agg, used_names):
    ws = wb.create_sheet(_sanitize_sheet_name(f"{sheet_name} - Pays", used_names))
    headers = ["Pays", "Budget total", "Dépensé", "Restant", "% dépensé"]
    for channel in CHANNELS:
        headers += [f"{channel} - CPA", f"{channel} - CPC", f"{channel} - ROAS"]
    _write_header(ws, 1, headers)

    r = 2
    for country, stats in sorted(agg["by_country"].items()):
        ws.cell(row=r, column=1, value=country)
        ws.cell(row=r, column=2, value=round(stats["budget"], 2))
        ws.cell(row=r, column=3, value=round(stats["spent"], 2))
        ws.cell(row=r, column=4, value=round(stats["remaining"], 2))
        cell = ws.cell(row=r, column=5, value=stats["spend_rate"])
        cell.number_format = "0.0%"

        col = 6
        for channel in CHANNELS:
            metrics = stats["channels"].get(channel)
            ws.cell(row=r, column=col, value=round(metrics.cpa, 2) if metrics and metrics.cpa is not None else None)
            ws.cell(row=r, column=col + 1, value=round(metrics.cpc, 2) if metrics and metrics.cpc is not None else None)
            ws.cell(row=r, column=col + 2, value=round(metrics.roas, 2) if metrics and metrics.roas is not None else None)
            col += 3
        r += 1

    if r > 2:
        _apply_color_scale(ws, f"E2:E{r - 1}")
    _autosize(ws, len(headers))
    ws.freeze_panes = "B2"
    return ws


def build_dashboard_workbook(period_aggregates):
    """period_aggregates: liste de tuples (label_période, agg) dans l'ordre chronologique."""
    wb = Workbook()
    _write_summary_sheet(wb, period_aggregates)

    used_names = {"Résumé"}
    for label, agg in period_aggregates:
        _write_channel_sheet(wb, label, agg, used_names)
        _write_country_sheet(wb, label, agg, used_names)

    return wb
