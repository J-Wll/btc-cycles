#!/usr/bin/env python
"""Generate a price or ratio chart by Bitcoin halving cycle."""

import argparse
import os
from pathlib import Path

from dotenv import load_dotenv

from btc_cycles import Bitcoin, config


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "asset",
        nargs="?",
        type=str.upper,
        default=config.token,
        choices=sorted({*config.currencies, config.token}),
        help="asset price or BTC/ETH ratio (defaults to the configured asset)",
    )
    parser.add_argument(
        "--source",
        choices=("coinmetrics", "cryptocompare"),
        help="market data provider (Coin Metrics for USD by default)",
    )
    args = parser.parse_args()
    load_dotenv()

    try:
        cycle = Bitcoin(
            token=args.asset,
            source=args.source,
            api_key=os.getenv("CRYPTOCOMPARE_API_KEY"),
        )
    except ValueError as exc:
        parser.exit(1, f"{exc}\n")

    latest = cycle.prices.iloc[-1]
    peak = cycle.prices.loc[cycle.prices["Close"].idxmax()]
    print(
        f"{cycle.token} via {cycle.source} | {len(cycle.prices):,} daily observations"
    )
    print(
        f"Latest ({latest['Date']:%Y-%m-%d} UTC): {latest['Close']:,.2f} {cycle.unit}"
    )
    print(
        f"Peak ({peak['Date']:%Y-%m-%d} UTC): {peak['Close']:,.2f} {cycle.unit} "
        f"({latest['distance_ath_perc']:.2%} from peak)"
    )
    print(f"Bitcoin halving cycle progress: {latest['cycle_progress']:.1%}")
    print(
        f"Next Bitcoin halving (block {cycle.predicted_halving_block:,}): "
        f"{cycle.predicted_halving_date:%Y-%m-%d %H:%M UTC} (estimated)"
    )

    fig = cycle.plot(from_date="2012-11-28")
    asset_slug = cycle.token_name.replace("/", "-")
    output = Path(config.output_folder) / f"Cycle-{asset_slug}-{config.time_now}.png"
    fig.savefig(output)
    print(f"Chart saved to {output}")


if __name__ == "__main__":
    main()
