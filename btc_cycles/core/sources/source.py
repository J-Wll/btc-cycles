"""Daily market data adapters."""

import datetime as dt
import os
import warnings
from typing import Optional

import pandas as pd
import requests
from cryptocmd import CmcScraper

import btc_cycles.config as config

COIN_METRICS_URL = "https://community-api.coinmetrics.io/v4/timeseries/asset-metrics"
CRYPTOCOMPARE_URL = "https://min-api.cryptocompare.com/data/v2/histoday"


class Source:
    def __init__(self, source: str, api_key: Optional[str] = None):
        self.source = source
        self.api_key = api_key

    def get_data(
        self, coin: str, fiat: str, start_date: Optional[dt.datetime] = None
    ) -> pd.DataFrame:
        """Return historical daily closes with timezone-naive UTC dates."""
        start_date = config.start_date if start_date is None else start_date
        if self.source in ("coinmetrics", "cryptocompare"):
            try:
                if self.source == "coinmetrics":
                    data = self._coinmetrics(coin, fiat, start_date)
                else:
                    data = self._cryptocompare(coin, fiat, start_date)
                data["Close"] = pd.to_numeric(data["Close"], errors="coerce")
                data = data.loc[
                    (data["Date"] >= start_date)
                    & data["Close"].gt(0)
                    & data["Close"].lt(float("inf")),
                    ["Date", "Close"],
                ]
                if data.empty:
                    raise ValueError(f"No daily closes available for {coin}/{fiat}.")
                return data.drop_duplicates("Date").sort_values("Date")
            except (requests.RequestException, KeyError, ValueError) as exc:
                raise ValueError(
                    f"Error getting data from '{self.source}': {exc}"
                ) from exc

        if self.source == "coinmarketcap-free":
            warnings.warn("The 'coinmarketcap-free' source is broken.")
            try:
                scraper = CmcScraper(coin, fiat=fiat)
                scraper.get_data()
                return scraper.get_dataframe()[["Date", "Close"]]
            except Exception as exc:
                raise ValueError(
                    f"Error getting data from 'coinmarketcap-free': {exc}"
                ) from exc

        if self.source == "coinmarketcap":
            raise NotImplementedError("CoinMarketCap API v2 not implemented")
        raise ValueError(f"source '{self.source}' not available")

    @staticmethod
    def _coinmetrics(coin: str, fiat: str, start_date: dt.datetime) -> pd.DataFrame:
        if fiat != "USD":
            raise ValueError("Coin Metrics supports USD only.")
        params = {
            "assets": coin.lower(),
            "metrics": "PriceUSD",
            "frequency": "1d",
            "start_time": start_date.date().isoformat(),
            "page_size": 10000,
        }
        records = []
        with requests.Session() as session:
            while True:
                response = session.get(COIN_METRICS_URL, params=params, timeout=30)
                response.raise_for_status()
                page = response.json()
                records.extend(page["data"])
                token = page.get("next_page_token")
                if not token:
                    break
                params["next_page_token"] = token
        data = pd.DataFrame(records, columns=["time", "PriceUSD"])
        data["Date"] = pd.to_datetime(data["time"], utc=True).dt.tz_localize(None)
        return data.rename(columns={"PriceUSD": "Close"})

    def _cryptocompare(
        self, coin: str, fiat: str, start_date: dt.datetime
    ) -> pd.DataFrame:
        api_key = self.api_key or os.getenv("CRYPTOCOMPARE_API_KEY")
        if not api_key:
            raise ValueError("Set CRYPTOCOMPARE_API_KEY to use CryptoCompare.")
        start = int(start_date.replace(tzinfo=dt.timezone.utc).timestamp())
        now = dt.datetime.now(dt.timezone.utc)
        end = int(now.timestamp())
        params = {"fsym": coin, "tsym": fiat, "e": "CCCAGG", "limit": 2000}
        headers = {"Authorization": f"Apikey {api_key}"}
        records = []
        with requests.Session() as session:
            while end >= start:
                params["toTs"] = end
                response = session.get(
                    CRYPTOCOMPARE_URL, params=params, headers=headers, timeout=30
                )
                response.raise_for_status()
                page = response.json()
                if page.get("Response") == "Error":
                    raise ValueError(page.get("Message", "Request failed."))
                candles = page["Data"]["Data"]
                if not candles:
                    break
                records.extend(candles)
                end = min(candle["time"] for candle in candles) - 1
        data = pd.DataFrame(records, columns=["time", "open", "close"])
        data["Date"] = pd.to_datetime(data["time"], unit="s")
        # Exclude the current UTC day while its candle is still in progress.
        complete = data["open"].gt(0) & data["Date"].lt(pd.Timestamp(now.date()))
        return data.loc[complete].rename(columns={"close": "Close"})
