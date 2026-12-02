"""prices module"""

from datetime import datetime
from typing import Optional

import pandas as pd

import btc_cycles.config as config

from .halvings import Halvings
from .sources import Source


def _find_ath(dataframe: pd.DataFrame) -> pd.DataFrame:
    """find all-time high

    Args:
        dataframe (DataFrame): historical OHLC data with
            "Close" column

    Returns:
        DataFrame: historical OHLC data with
            "ATH" and "distance_ath_perc" columns
    """
    # find ATH
    dataframe["ATH"] = dataframe["Close"].cummax()
    # find distance from ATH in percentage
    dataframe["distance_ath_perc"] = (
        dataframe["Close"] - dataframe["ATH"]
    ) / dataframe["ATH"]
    return dataframe


def _find_cycle_progress(dataframe: pd.DataFrame) -> pd.DataFrame:
    """find cycle progress

    Args:
        dataframe (DataFrame): historical OHLC data with
            "cycle" and "cycle_length" columns

    Returns:
        DataFrame: historical OHLC data with
            "cycle_progress" column
    """
    dataframe["cycle_progress"] = (
        (dataframe["Date"] - dataframe["Halving"]).dt.days
    ) / dataframe["cycle_length"]
    return dataframe


class Prices:
    """Get historical OHLC data and set metrics

    Prices class to get historical OHLC data and halving data,
    and process it.

    Gets historical OHLC data using desired `source`.

    Sets the following metrics on the OHLC dataframe:
    - ATH
    - distance from ATH in percentage
    - cycle progress

    Args:
        source (str): source to get historical OHLC data
        api_key (str): API key for source

    Attributes:
        coin (str): coin symbol
        source(str): source to get historical OHLC data
        fiat (str): currency symbol
        data (DataFrame): historical OHLC data
        halvings (DataFrame): halving data
    """

    def __init__(
        self,
        currency: str,
        source: str,
        api_key: Optional[str],
        *,
        token: Optional[str] = None,
        start_date: Optional[datetime] = None,
        halvings: Optional[pd.DataFrame] = None,
    ):
        self.coin = config.token if token is None else token
        self.source = source
        self.fiat = currency
        market = Source(source, api_key)
        base, _, quote = self.coin.partition("/")
        self.data = market.get_data(base, currency, start_date)
        if quote:
            quote_data = market.get_data(quote, currency, start_date)
            self.data = self.data.merge(
                quote_data,
                on="Date",
                how="inner",
                suffixes=("", "_quote"),
                validate="one_to_one",
            )
            if self.data.empty:
                raise ValueError(f"No common daily closes for {self.coin}.")
            self.data["Close"] /= self.data.pop("Close_quote")
        self.halvings = Halvings().data if halvings is None else halvings
        self._fmt_df()
        self._set_metrics()

    def _fmt_df(self) -> None:
        """Format DataFrame"""
        self.data["Date"] = pd.to_datetime(self.data["Date"], utc=True)
        halvings = self.halvings.dropna(subset=["Date"]).copy()
        halvings["Halving"] = halvings.pop("Date").dt.normalize()
        self.data = pd.merge_asof(
            self.data.sort_values("Date"),
            halvings.sort_values("Halving"),
            left_on="Date",
            right_on="Halving",
        )

    def _set_metrics(self) -> None:
        """set metrics to prices DataFrame"""
        # find ATH
        self.data = _find_ath(self.data)
        # find cycle progress
        self.data = _find_cycle_progress(self.data)
