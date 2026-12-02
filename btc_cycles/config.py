"""Default asset, currency and chart settings."""

import datetime
import os

currencies = {
    "BTC": {"token": "BTC", "token_name": "Bitcoin", "start_date": (2010, 7, 17)},
    "ETH": {"token": "ETH", "token_name": "Ethereum", "start_date": (2015, 8, 8)},
    "BTC/ETH": {
        "token": "BTC/ETH",
        "token_name": "BTC/ETH",
        "start_date": (2015, 8, 8),
    },
}
# Select the asset for the notebook and the CLI when an asset is omitted.
current = currencies["ETH"]
token = current["token"]
token_name = current["token_name"]
start_date = datetime.datetime(*current["start_date"])

currency = "USD"
# Smooth chart lines with a centered rolling average. Daily points stay raw.
smoothing = True

time_now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d-%H%M%SZ")
output_folder = "output"
os.makedirs(output_folder, exist_ok=True)
