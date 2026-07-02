"""Lecture des feuilles de reporting média (budget / dépense / CPA / CPC / ROAS par pays et par canal).

Le format réel varie d'une feuille à l'autre (colonnes "Restant" parfois absentes,
plusieurs tableaux empilés dans une même feuille, en-têtes "Budget X" dupliqués pour
distinguer budget alloué / budget dépensé). Le parseur détecte la structure à partir
des en-têtes plutôt que de positions de colonnes fixes.
"""

from dataclasses import dataclass, field

CHANNELS = ["Search", "Meta", "TikTok"]

NON_COUNTRY_MARKERS = ("a dépenser", "a depenser", "pays")


@dataclass
class ChannelMetrics:
    channel: str
    budget: float = 0.0
    spent: float = 0.0
    cpa: float | None = None
    cpc: float | None = None
    roas: float | None = None


@dataclass
class CountryRow:
    table: str
    country: str
    channels: dict = field(default_factory=dict)


def find_header_rows(ws):
    """Retourne les numéros de ligne où la colonne A contient "Pays" (une feuille peut
    contenir plusieurs tableaux empilés)."""
    rows = []
    for r in range(1, ws.max_row + 1):
        value = ws.cell(row=r, column=1).value
        if isinstance(value, str) and value.strip().lower() == "pays":
            rows.append(r)
    return rows


def build_column_roles(ws, header_row):
    """Associe à chaque colonne un couple (canal, rôle) d'après les en-têtes de la ligne.

    Rôles possibles: budget, spent, remaining, cpa, cpc, roas.
    """
    headers = {}
    for cell in ws[header_row]:
        if cell.value is not None:
            headers[cell.column] = str(cell.value).strip()
    if not headers:
        return {}
    max_col = max(headers)

    block_starts = {}
    for col in sorted(headers):
        label = headers[col].lower()
        for channel in CHANNELS:
            if label == f"budget {channel.lower()}" and channel not in block_starts:
                block_starts[channel] = col

    ordered = sorted(block_starts.items(), key=lambda kv: kv[1])
    blocks = {}
    for i, (channel, start) in enumerate(ordered):
        end = ordered[i + 1][1] - 1 if i + 1 < len(ordered) else max_col
        blocks[channel] = (start, end)

    roles = {}
    for channel, (start, end) in blocks.items():
        budget_cols_seen = 0
        for col in range(start, end + 1):
            label = headers.get(col, "").lower()
            if not label:
                continue
            if "restant" in label:
                roles[col] = (channel, "remaining")
            elif "roas" in label:
                roles[col] = (channel, "roas")
            elif "cpa" in label:
                roles[col] = (channel, "cpa")
            elif "cpc" in label:
                roles[col] = (channel, "cpc")
            elif "budget" in label or "dépensé" in label or "depense" in label:
                budget_cols_seen += 1
                roles[col] = (channel, "budget" if budget_cols_seen == 1 else "spent")
    return roles


def parse_sheet(ws, sheet_name):
    """Extrait toutes les lignes pays de tous les tableaux présents dans une feuille."""
    header_rows = find_header_rows(ws)
    results = []
    for idx, header_row in enumerate(header_rows):
        end_row = header_rows[idx + 1] - 1 if idx + 1 < len(header_rows) else ws.max_row
        roles = build_column_roles(ws, header_row)
        table_label = sheet_name if len(header_rows) == 1 else f"{sheet_name} (tableau {idx + 1})"

        for r in range(header_row + 1, end_row + 1):
            country = ws.cell(row=r, column=1).value
            if not isinstance(country, str):
                continue
            country = country.strip()
            if not country or country.lower() in NON_COUNTRY_MARKERS:
                continue

            channels = {c: ChannelMetrics(c) for c in CHANNELS}
            has_data = False
            for col, (channel, role) in roles.items():
                value = ws.cell(row=r, column=col).value
                if not isinstance(value, (int, float)):
                    continue
                has_data = True
                metrics = channels[channel]
                if role == "budget":
                    metrics.budget = value
                elif role == "spent":
                    metrics.spent = value
                elif role == "cpa":
                    metrics.cpa = value
                elif role == "cpc":
                    metrics.cpc = value
                elif role == "roas":
                    metrics.roas = value
                # "remaining" est recalculé (budget - spent) plutôt que relu, car il peut
                # être issu d'une formule non résolue selon le mode de chargement.

            if has_data:
                results.append(CountryRow(table=table_label, country=country, channels=channels))
    return results


def parse_workbook(wb):
    """Parse toutes les feuilles d'un classeur ouvert avec openpyxl (data_only=True conseillé)."""
    rows = []
    for sheet_name in wb.sheetnames:
        rows.extend(parse_sheet(wb[sheet_name], sheet_name))
    return rows
