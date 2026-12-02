"""Render a price history on a logarithmic polar chart."""

from __future__ import annotations

import copy
import datetime
import math
from importlib.metadata import version
from typing import TYPE_CHECKING, Union

import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import btc_cycles.config as config

from .utils import ColorBar, ProgressLabels

if TYPE_CHECKING:
    from ..core.bitcoin import Bitcoin


class StaticArtist:
    """Plot daily closes by progress through each Bitcoin halving cycle."""

    def __init__(self, bitcoin: Bitcoin, theme: dict):
        self.bitcoin = copy.copy(bitcoin)
        self.colorbar = ColorBar(bitcoin)
        self.theme = theme
        self._set_colors()

    def _set_colors(self):
        colors = self.bitcoin.prices["distance_ath_perc"].apply(
            lambda drawdown: mcolors.to_hex(
                self.colorbar.cmap(self.colorbar.norm(drawdown))
            )
        )
        self.bitcoin.prices = self.bitcoin.prices.assign(color=colors)

    def plot(self, from_date: Union[str, datetime.datetime, None]):
        self.f, self.axes = plt.subplots(
            1, 1, subplot_kw={"polar": True}, figsize=(10, 10)
        )
        self.f.subplots_adjust(left=0.15, right=0.85, bottom=0.15, top=0.85)
        self.f.set_facecolor(self.theme["background"])
        self.axes.set_facecolor(self.theme["background"])

        self.add_data(from_date)
        self.format_chart()
        self.add_now()
        self.add_halving()
        self.add_aths()
        self.add_legend()
        self.add_colorbar()
        return self.f

    def add_watermark(self) -> None:
        date_text = datetime.datetime.now(datetime.timezone.utc).strftime(
            "%Y-%m-%d %H:%M UTC"
        )
        self.axes.annotate(
            f"{date_text}\n© giocaizzi/btc-cycles · {version('btc-cycles')}",
            xy=(0.5, 0.33),
            xycoords="axes fraction",
            fontsize=8,
            ha="center",
            va="center",
            color="darkgrey",
        )

    def add_data(self, from_date: Union[str, datetime.datetime, None]) -> None:
        if from_date is not None:
            start = pd.to_datetime(from_date, utc=True)
            self.bitcoin.prices = self.bitcoin.prices[self.bitcoin.prices.Date >= start]
        prices = self.bitcoin.prices
        if prices.empty:
            raise ValueError("No daily closes in the requested chart range.")

        # Smooth only within a cycle and keep the original daily scatter points.
        for _, cycle in prices.groupby("cycle_id"):
            closes = cycle["Close"]
            if config.smoothing:
                closes = closes.rolling(window=7, center=True).mean().fillna(closes)
            self.axes.plot(
                cycle["cycle_progress"] * 2 * np.pi,
                closes,
                color="lightgrey",
                linewidth=0.5,
                alpha=0.7,
                zorder=1,
            )

        series = self.bitcoin.token
        if not self.bitcoin.is_ratio:
            series += f"/{self.bitcoin.currency}"
        self.axes.scatter(
            prices["cycle_progress"] * 2 * np.pi,
            prices["Close"],
            s=3,
            c=prices["color"],
            zorder=9,
            label=f"{series} daily close",
        )

    def format_chart(self) -> None:
        self.axes.set_rscale("log")
        self.axes.set_theta_direction(-1)
        self.axes.set_theta_offset(np.pi / 2.0)

        closes = self.bitcoin.prices["Close"]
        min_exponent = math.floor(math.log10(closes.min()))
        max_exponent = max(min_exponent + 1, math.ceil(math.log10(closes.max())))
        ticks = [10.0**exponent for exponent in range(min_exponent, max_exponent + 1)]
        labels = []
        for tick in ticks:
            if tick >= 1_000_000:
                labels.append(f"{tick / 1_000_000:g}M")
            elif tick >= 1_000:
                labels.append(f"{tick / 1_000:g}k")
            else:
                labels.append(f"{tick:g}")

        self.axes.set_rgrids(ticks, labels=labels)
        self.axes.set_ylim(ticks[0], ticks[-1])
        self.axes.set_rlabel_position(12)
        self.axes.set_xticks(np.linspace(0, 2 * np.pi, 4, endpoint=False))
        self.axes.set_xticklabels(ProgressLabels(self.bitcoin).labels, fontsize=8)
        self.axes.tick_params(pad=18, colors=self.theme["text"])
        self.axes.grid(color=self.theme["grid"])
        for spine in self.axes.spines.values():
            spine.set_edgecolor("lightgrey")

    def add_bottoms(self) -> None:
        self.axes.scatter(
            self.bitcoin.prices["cycle_progress"] * 2 * np.pi,
            self.bitcoin.prices["Close"],
            marker="o",
            c="r",
            s=20,
            zorder=10,
        )

    def add_aths(self) -> None:
        aths = self.bitcoin.prices[self.bitcoin.prices["distance_ath_perc"] == 0]
        self.axes.scatter(
            aths["cycle_progress"] * 2 * np.pi,
            aths["Close"],
            marker="x",
            c=self.theme["ath_marker"],
            s=20,
            zorder=10,
            label="New all-time high",
        )

    def add_halving(self) -> None:
        self.axes.vlines(
            0,
            *self.axes.get_ylim(),
            color=self.theme["halving_line"],
            linewidth=3,
            zorder=0,
            label="Halving day",
        )

    def add_now(self) -> None:
        latest = self.bitcoin.prices.iloc[-1]
        angle = latest["cycle_progress"] * 2 * np.pi
        self.axes.scatter(
            angle,
            latest["Close"],
            marker="D",
            c=latest["color"],
            s=50,
            zorder=11,
            label=f"Latest ({latest['Date']:%d %b %Y})",
        )
        self.axes.vlines(
            angle,
            self.axes.get_ylim()[0],
            latest["Close"],
            color=self.theme["now_line"],
            linestyle="--",
            zorder=8,
        )

    def add_legend(self) -> None:
        legend = self.axes.legend(
            loc="upper left",
            bbox_to_anchor=(0.035, 0.90),
            bbox_transform=self.f.transFigure,
            fontsize=10,
            frameon=False,
        )
        for text in legend.get_texts():
            text.set_color(self.theme["text"])

        series_type = "ratio" if self.bitcoin.is_ratio else "price"
        self.f.suptitle(
            f"{self.bitcoin.token_name} {series_type} by Bitcoin halving cycle",
            fontsize=15,
            fontweight="bold",
            color=self.theme["text"],
            y=0.98,
        )
        self.f.text(
            0.5,
            0.942,
            f"{self.bitcoin.unit} · Daily close",
            ha="center",
            color=self.theme["text"],
        )

    def add_colorbar(self) -> None:
        sm = plt.cm.ScalarMappable(cmap=self.colorbar.cmap, norm=self.colorbar.norm)
        cax = self.f.add_axes([0.85, 0.68, 0.018, 0.20])
        cbar = self.f.colorbar(
            sm,
            cax=cax,
            orientation="vertical",
            ticks=[0, -0.2, -0.4, -0.6, -0.8, -1],
        )
        cbar.ax.set_yticklabels(
            ["ATH", "-20%", "-40%", "-60%", "-80%", "-100%"],
            color=self.theme["text"],
        )
        cax.set_title(
            "Distance from ATH",
            fontsize=11,
            fontweight="bold",
            color=self.theme["text"],
            pad=9,
        )
