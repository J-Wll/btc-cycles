"""bitcoin module"""

from __future__ import annotations

import datetime
from typing import TYPE_CHECKING, Literal, Optional, Union

import btc_cycles.config as config

from ..artist import Artist
from .halvings import Halvings
from .prices import Prices

if TYPE_CHECKING:
    import matplotlib.figure


class Bitcoin:
    """Bitcoin

    Bitcoin class stores bitcoin prices and halvings data.
    Available data sources:
    - coinmetrics (default for USD, public API)
    - cryptocompare (API key required)
    - coinmarketcap-free (**legacy broken source**)

    Plot bitcoin prices and halvings data.

    Args:
        source (str, optional): data source. Defaults to Coin Metrics for USD.
        currency (str, optional): quote currency. Defaults to the configuration.
        api_key (str, optional): API key. Defaults to None.
        token (str, optional): asset symbol or "BTC/ETH". Defaults to the
            configured asset.

    Attributes:
        prices (DataFrame): bitcoin prices
        halvings (DataFrame): bitcoin halvings
        predicted_halving_date (datetime): predicted halving date
        predicted_halving_block (int): predicted halving block
    """

    def __init__(
        self,
        source: Optional[str] = None,
        currency: Optional[str] = None,
        api_key: Optional[str] = None,
        *,
        token: Optional[str] = None,
    ):
        self.token = config.token if token is None else token.upper()
        base, _, quote = self.token.partition("/")
        self.is_ratio = bool(quote)
        default_currency = "USD" if self.is_ratio else config.currency
        self.currency = (default_currency if currency is None else currency).upper()
        if self.is_ratio and self.currency != "USD":
            raise ValueError(f"{self.token} uses USD daily closes.")
        default_source = "coinmetrics" if self.currency == "USD" else "cryptocompare"
        self.source = default_source if source is None else source
        self.unit = f"{quote} per {base}" if self.is_ratio else self.currency

        settings = config.currencies.get(self.token)
        if self.token == config.token:
            self.token_name, start_date = config.token_name, config.start_date
        elif settings:
            self.token_name = settings["token_name"]
            start_date = datetime.datetime(*settings["start_date"])
        else:
            raise ValueError(f"Unknown asset or ratio: {self.token}")

        halvings = Halvings()
        self.halvings = halvings.data
        self.predicted_halving_date = halvings.predicted_date
        self.predicted_halving_block = halvings.predicted_block
        self.prices = Prices(
            currency=self.currency,
            source=self.source,
            api_key=api_key,
            token=self.token,
            start_date=start_date,
            halvings=self.halvings,
        ).data

    def plot(
        self,
        kind: str = "static",
        from_date: Union[str, datetime.datetime] = None,
        theme: Union[Literal["light", "dark"], dict] = "light",
        **plotting_kwargs,
    ) -> matplotlib.figure.Figure:
        """plot

        Args:
            kind (str, optional): plot kind. Defaults to "static".
            from_date (Union[str, datetime.datetime], optional): start date.
                Defaults to None, which fetches all data.
            \\*\\*plotting_kwargs: additional keyword arguments to Artist's
                plotting method.
            theme (Union[Literal["light", "dark"],dict], optional): theme
                for the plot. Defaults to "light". If a dictionary is passed,
                it should contain one of following keys. It's not required to
                pass all of them, only the ones you want to change from the
                default `light` theme:
                - background: background color
                - text: text color
                - grid: grid color
                - now_line: now line color
                - halving_line: halving line color
                - ath_marker: all-time high marker color

        Returns:
            matplotlib.figure.Figure: figure object
        """
        # update plotting kwargs
        plotting_kwargs.update({"from_date": from_date})
        # plot
        return Artist(bitcoin=self, kind=kind, theme=theme).plot(**plotting_kwargs)
