"""halving module"""

import datetime
import json
from pathlib import Path

import pandas as pd
import requests

URL = "https://api.watcher.guru/bitcoinhalving/predictions"


def get_halving_data() -> tuple:
    """Get next halving data

    Gets the next halving data (date, blocknumber)
    from the watcher.guru API.

    Returns:
        tuple: date (datetime), block (int)
    """
    response = requests.get(URL, timeout=15)
    response.raise_for_status()
    target = response.json()["target"]
    date = datetime.datetime.fromtimestamp(
        target["predicted_timestamp"], tz=datetime.timezone.utc
    )
    block = int(target["block_number"])
    return date, block


def update_predicted_halving_date(data: pd.DataFrame, prediction=None) -> pd.DataFrame:
    """Update predicted halving date

    Update the predicted halving date in the halving dataframe
    by matching the block number.

    Args:
        data (DataFrame): halving data

    Returns:
        DataFrame: updated halving data
    """
    # TODO: what happends if response is not
    # updated in time? (like in 2024)
    date, block = get_halving_data() if prediction is None else prediction
    # update predicted halving date
    data.loc[data["block"] == block, "Date"] = date
    return data


class Halvings:
    """Halvings

    Halvings class that contains halving cycles data.

    Attributes:
        data (pd.DataFrame): halving data
    """

    def __init__(self):
        halvings_path = Path(__file__).resolve().parent / "halvings.json"
        # load json data into DataFrame
        with open(halvings_path, "r") as f:
            self.data = pd.DataFrame(json.load(f)).T
        # convert date to datetime
        self.data["date"] = pd.to_datetime(self.data["date"])
        self.data.index.name = "block"
        # Date with capital D
        self.data.rename(columns={"date": "Date"}, inplace=True)
        # reset index
        self.data.reset_index(inplace=True)
        self.data["block"] = self.data["block"].astype(int)
        # update predicted halving date
        prediction = get_halving_data()
        self.predicted_date, self.predicted_block = prediction
        self.data = update_predicted_halving_date(self.data, prediction)
        # Match daily closes to the UTC calendar day of each halving.
        halving_days = self.data["Date"].dt.normalize()
        self.data["cycle_length"] = (halving_days.shift(-1) - halving_days).dt.days
        # cycle id
        self.data["cycle_id"] = range(1, len(self.data) + 1)
