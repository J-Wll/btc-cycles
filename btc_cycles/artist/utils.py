"""common utils for artists"""

from __future__ import annotations

import datetime as dt
from typing import TYPE_CHECKING

import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import pandas as pd

if TYPE_CHECKING:
    from ..bitcoin import Bitcoin


class ColorBar:
    """color bar

    Args:
        bitcoin (Bitcoin): bitcoin object

    Attributes:
        norm (matplotlib.Normalize): normalize
        cmap (matplotlib.Colormap): colormap
    """

    def __init__(self, bitcoin: Bitcoin):
        self._set_cmap(bitcoin)

    def _set_cmap(self, bitcoin: Bitcoin) -> None:
        """set colors"""
        self.norm = mcolors.Normalize(vmin=-1, vmax=0)
        self.cmap = plt.get_cmap("cool")


class ProgressLabels:
    """progress labels

    Args:
        bitcoin (Bitcoin): bitcoin object

    Attributes:
        labels (Series): labels
        predicted_halving_str (str): predicted halving string
    """

    def __init__(self, bitcoin: Bitcoin):
        self._create_labels(bitcoin)

    def _create_labels(self, bitcoin: Bitcoin) -> None:
        """create labels for [0, 0.25, 0.50, 0.75] percent of cycle progress"""
        self.labels = []
        self._get_moments(bitcoin)

    def _get_moments(self, bitcoin) -> None:
        """get moments for each progress value"""
        # for each progress value, get the corresponding dates
        # (for each cycle_id get the first date matching the progress)
        progress_marks = [0.00, 0.25, 0.50, 0.75]
        active_cycle = bitcoin.halvings["cycle_length"].last_valid_index()
        active_cycle_id = bitcoin.halvings.loc[active_cycle, "cycle_id"]
        for progress in progress_marks:
            prices = bitcoin.prices
            if progress:
                # The current cycle's quarter dates are added as estimates below.
                prices = prices[prices["cycle_id"] != active_cycle_id]
            self.labels.append(
                prices[abs(prices["cycle_progress"] - progress) < 0.0005]
                .groupby("cycle_id")
                .first()
                .reset_index()
            )
        self.labels = pd.concat(self.labels)

        # round cycle progress to 2 decimal places
        self.labels["cycle_progress"] = self.labels["cycle_progress"].apply(
            lambda x: round(x, 2)
        )
        # # concat groupby objects as formatted strings
        self.labels = (
            self.labels.groupby("cycle_progress")["Date"]
            .apply(
                lambda x: "".join(
                    f"{label}\n" for label in x.dt.strftime("%d-%m-%Y").to_list()
                )
            )
            .reindex(progress_marks, fill_value="")
        )

        self._add_predicted(bitcoin)
        self.labels = [
            f"{progress:.0%}\n{label}" for progress, label in self.labels.items()
        ]

    def _add_predicted(self, bitcoin) -> None:
        """adds predicted halving date to labels"""
        # get current cycle length
        expected_length = bitcoin.halvings["cycle_length"].dropna().iloc[-1]
        # list of predicted dates (0.25, 0.5 and 0.75 of the cycle)
        predicted_dates = [bitcoin.predicted_halving_date] + [
            bitcoin.halvings["Date"].dropna().iloc[-2].normalize()
            + dt.timedelta(days=x)
            for x in [x * expected_length for x in [0.25, 0.5, 0.75]]
        ]
        # string and add to labels
        for i, date in enumerate(predicted_dates):
            predicted_string = r"$\bf{{{}}}$".format(date.strftime("%d-%m-%Y"))
            self.labels.iloc[i] = self.labels.iloc[i] + predicted_string
