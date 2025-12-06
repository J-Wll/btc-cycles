
import datetime as datetime
import os

# cli run with:
# jupyter nbconvert --to notebook --execute --inplace bitcoin.ipynb

# dates for coins in the top 10 that aren't stable coins
# just grabbed the first date I saw in the cmc all graph, not the most accurate but this is for the big picture anyway
# Bitcoin (BTC) =  (2010, 7, 17)
# Ethereum (ETH) = (2015, 8, 8)
# XRP =            (2013, 8, 5)
# BNB =            (2017, 7, 26)
# Solana (SOL) =   (2020, 4, 11)
# DOGE =           (2013, 12, 16)
# Cardano (ADA) =  (2017, 10, 2)
# Tron (TRX) =     (2017, 9, 30)

currencies = {"BTC": {"token": "BTC", "token_name": "Bitcoin", "start_date": (2010, 7, 17)}, "ETH": {"token": "ETH", "token_name": "Ethereum", "start_date": (2015, 8, 8)}}
# select the currency here, format: current = currencies["BTC"]
current = currencies["BTC"]
# used when fetching data and in the graph output
currency = "USD"

# Hard coded values as an alternative to the dictionary
if current == None: 
    token = "ETH"
    start_date = datetime.datetime(2015, 8, 8)
    token_name = "Ethereum"
else:
    # used when fetching data
    token = current["token"]
    start_date = datetime.datetime(*current["start_date"])
    # used in the graph display
    token_name = current["token_name"] 

time_now = datetime.datetime.today().strftime('%Y-%m-%d %H-%M-%S')

# Output folder for generated images
output_folder = "output"
os.makedirs(output_folder, exist_ok=True)
