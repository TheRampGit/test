from report_dashboard.aggregate import aggregate_period, group_by_table
from report_dashboard.parser import ChannelMetrics, CountryRow


def _row(table, country, **channels):
    return CountryRow(table=table, country=country, channels=channels)


def test_weighted_cpa_avoids_naive_average():
    # Un petit pays cher (CPA 10, 10€ dépensés) et un gros pays performant
    # (CPA 1, 990€ dépensés) : la moyenne naïve donnerait 5.5, la moyenne
    # pondérée doit refléter le fait que l'essentiel du budget est efficace.
    rows = [
        _row("P1", "small", Search=ChannelMetrics("Search", budget=10, spent=10, cpa=10)),
        _row("P1", "big", Search=ChannelMetrics("Search", budget=1000, spent=990, cpa=1)),
    ]
    agg = aggregate_period(rows)
    weighted_cpa = agg["by_channel"]["Search"]["cpa"]
    assert weighted_cpa is not None
    assert weighted_cpa < 2  # loin de la moyenne naïve (5.5), proche du gros contributeur


def test_spend_rate_and_remaining():
    rows = [_row("P1", "fr", Search=ChannelMetrics("Search", budget=100, spent=75))]
    agg = aggregate_period(rows)
    assert agg["total"]["budget"] == 100
    assert agg["total"]["spent"] == 75
    assert agg["total"]["remaining"] == 25
    assert agg["total"]["spend_rate"] == 0.75


def test_channel_without_roas_data_reports_none_not_zero():
    rows = [_row("P1", "fr", Search=ChannelMetrics("Search", budget=100, spent=80, cpa=2, cpc=0.5))]
    agg = aggregate_period(rows)
    assert agg["by_channel"]["Search"]["roas"] is None


def test_group_by_table_preserves_order():
    rows = [
        _row("A", "fr"),
        _row("B", "fr"),
        _row("A", "nl"),
    ]
    grouped = group_by_table(rows)
    assert list(grouped.keys()) == ["A", "B"]
    assert len(grouped["A"]) == 2
