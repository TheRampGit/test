import openpyxl
import pytest

from report_dashboard.parser import parse_sheet


def _make_sheet(rows):
    wb = openpyxl.Workbook()
    ws = wb.active
    for row in rows:
        ws.append(row)
    return ws


def test_parses_single_table_with_remaining_columns():
    headers = [
        "Pays", "Budget total", "Budget Search", "Budget dépensé", "Restant", "CPA", "CPC",
        "Budget Meta", "Budget Meta", "Restant", "CPA", "CPC (Link)", "ROAS",
    ]
    ws = _make_sheet([
        headers,
        ["fr", None, 947, 811.1, None, 4, 0.29, 1421, 1149.88, None, 0.71, 0.37, 18.02],
    ])
    rows = parse_sheet(ws, "MK2")
    assert len(rows) == 1
    row = rows[0]
    assert row.country == "fr"
    assert row.channels["Search"].budget == 947
    assert row.channels["Search"].spent == 811.1
    assert row.channels["Meta"].budget == 1421
    assert row.channels["Meta"].spent == 1149.88
    assert row.channels["Meta"].roas == 18.02


def test_parses_table_without_remaining_column():
    headers = [
        "Pays", "Budget total", "Budget Search", "Budget dépensé", "CPA", "CPC",
        "Budget Meta", "Budget Meta", "CPA", "CPC", "ROAS",
    ]
    ws = _make_sheet([
        headers,
        ["fr", None, 947, 381.55, 4.49, 0.37, 1421, 283.3, 0.79, 0.23, 17.69],
    ])
    rows = parse_sheet(ws, "MK2")
    assert rows[0].channels["Search"].spent == 381.55
    assert rows[0].channels["Meta"].spent == 283.3


def test_skips_total_and_marker_rows():
    headers = ["Pays", "Budget total", "Budget Search", "Budget dépensé", "CPA", "CPC"]
    ws = _make_sheet([
        headers,
        ["fr", None, 947, 811.1, 4, 0.29],
        [None, None, "=SUM(...)", None, None, None],
        ["A dépenser", None, None, None, None, None],
    ])
    rows = parse_sheet(ws, "MK2")
    assert len(rows) == 1
    assert rows[0].country == "fr"


def test_handles_two_stacked_tables_in_one_sheet():
    ws = _make_sheet([
        ["Pays", "Budget total", "Budget Search", "Budget dépensé", "CPA", "CPC"],
        ["fr", None, 947, 811.1, 4, 0.29],
        [],
        ["Pays", "Budget total", "Budget Search", "Budget dépensé", "CPA", "CPC"],
        ["fr", None, 947, 381.55, 4.49, 0.37],
    ])
    rows = parse_sheet(ws, "MK2")
    assert len(rows) == 2
    assert rows[0].table == "MK2 (tableau 1)"
    assert rows[1].table == "MK2 (tableau 2)"
    assert rows[0].channels["Search"].spent == 811.1
    assert rows[1].channels["Search"].spent == 381.55


def test_missing_channel_data_does_not_crash():
    headers = [
        "Pays", "Budget total", "Budget Search", "Budget dépensé", "CPA", "CPC",
        "Budget TikTok", "Budget TikTok", "CPA", "CPC",
    ]
    ws = _make_sheet([
        headers,
        ["lu", None, 158, 139.56, 2.95, 0.25, None, None, None, None],
    ])
    rows = parse_sheet(ws, "MK2")
    assert rows[0].channels["TikTok"].budget == 0
    assert rows[0].channels["TikTok"].spent == 0
