"""Agrégation des lignes pays/canal en synthèses par période, par canal et par pays.

Les moyennes de CPA/CPC/ROAS sont pondérées par le volume (dépense, clics, conversions)
plutôt que moyennées naïvement entre pays : une simple moyenne de CPA entre un pays qui a
dépensé 50 € et un qui a dépensé 5000 € donnerait un chiffre trompeur (paradoxe de Simpson).
"""

from collections import defaultdict


def _weighted_channel_stats(rows_for_channel):
    budget = spent = conversions = clicks = revenue = 0.0
    has_roas = False
    for m in rows_for_channel:
        budget += m.budget or 0
        spent += m.spent or 0
        if m.cpa:
            conversions += (m.spent or 0) / m.cpa
        if m.cpc:
            clicks += (m.spent or 0) / m.cpc
        if m.roas is not None:
            revenue += (m.spent or 0) * m.roas
            has_roas = True

    return {
        "budget": budget,
        "spent": spent,
        "remaining": budget - spent,
        "spend_rate": (spent / budget) if budget else None,
        "cpa": (spent / conversions) if conversions else None,
        "cpc": (spent / clicks) if clicks else None,
        "roas": (revenue / spent) if (has_roas and spent) else None,
    }


def aggregate_period(country_rows):
    """country_rows: liste de CountryRow appartenant à une seule période (un même 'table').

    Retourne un dict {"by_channel": {...}, "by_country": {...}, "total": {...}}.
    """
    by_channel_raw = defaultdict(list)
    by_country = {}

    for row in country_rows:
        country_channels = {}
        for channel, metrics in row.channels.items():
            if metrics.budget or metrics.spent or metrics.cpa or metrics.cpc or metrics.roas:
                by_channel_raw[channel].append(metrics)
                country_channels[channel] = metrics
        stats = _weighted_channel_stats(list(country_channels.values()))
        by_country[row.country] = {
            "channels": country_channels,
            **stats,
        }

    by_channel = {channel: _weighted_channel_stats(metrics_list) for channel, metrics_list in by_channel_raw.items()}

    total_budget = sum(c["budget"] for c in by_channel.values())
    total_spent = sum(c["spent"] for c in by_channel.values())
    total = {
        "budget": total_budget,
        "spent": total_spent,
        "remaining": total_budget - total_spent,
        "spend_rate": (total_spent / total_budget) if total_budget else None,
    }

    return {"by_channel": by_channel, "by_country": by_country, "total": total}


def group_by_table(country_rows):
    """Regroupe les CountryRow par période/table ('MK2', 'MK2 Final', etc.), dans l'ordre
    d'apparition."""
    grouped = {}
    for row in country_rows:
        grouped.setdefault(row.table, []).append(row)
    return grouped
