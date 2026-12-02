"""Regression coverage for the BTC/ETH ratio and its chart."""

import datetime as dt

import matplotlib.pyplot as plt
import pandas as pd
import pytest

from btc_cycles import Bitcoin


def test_ratio_uses_common_dates_and_switches_cycle_on_halving_day(mocker):
    observations = {
        "BTC": [("2024-04-19", 60), ("2024-04-20", 80), ("2024-04-21", 70)],
        "ETH": [("2024-04-19", 2), ("2024-04-20", 4), ("2024-04-22", 5)],
    }

    def get_data(coin, fiat, start_date):
        assert fiat == "USD"
        assert start_date == dt.datetime(2015, 8, 8)
        return pd.DataFrame(observations[coin], columns=["Date", "Close"])

    mocker.patch("btc_cycles.core.sources.Source.get_data", side_effect=get_data)
    mocker.patch(
        "btc_cycles.core.halvings.get_halving_data",
        return_value=(dt.datetime(2028, 4, 17, tzinfo=dt.timezone.utc), 1_050_000),
    )
    ratio = Bitcoin(token="BTC/ETH")

    assert ratio.unit == "ETH per BTC"
    assert ratio.prices["Date"].dt.day.tolist() == [19, 20]
    assert ratio.prices["Close"].tolist() == [30, 20]
    assert ratio.prices["block"].tolist() == [630_000, 840_000]
    assert ratio.prices["cycle_progress"].iloc[-1] == 0
    assert ratio.prices["distance_ath_perc"].iloc[-1] == pytest.approx(-1 / 3)

    fig = ratio.plot()
    try:
        axis = fig.axes[0]
        assert axis.get_ylim()[0] <= ratio.prices["Close"].min()
        assert [label.get_text() for label in axis.get_legend().get_texts()] == [
            "BTC/ETH daily close",
            "Latest (20 Apr 2024)",
            "Halving day",
            "New all-time high",
        ]
    finally:
        plt.close(fig)
