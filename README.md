# Bitcoin halving cycle charts

Plot Bitcoin, Ethereum or the BTC/ETH ratio by progress through each Bitcoin
halving cycle. The ratio is the BTC USD daily close divided by the ETH USD
daily close on the same UTC date, expressed in ETH per BTC.

```sh
python -m pip install .
python generate_cycle.py BTC
python generate_cycle.py ETH
python generate_cycle.py BTC/ETH
```

Charts are saved to `output/`. With no asset argument, the CLI and notebook
use the selection in `btc_cycles/config.py`.

USD charts use the public [Coin Metrics PriceUSD
series](https://coverage.coinmetrics.io/asset-metrics/PriceUSD). To use
CryptoCompare, set `CRYPTOCOMPARE_API_KEY` in the environment or in `.env`,
then pass `--source cryptocompare`. Non-USD configurations default to
CryptoCompare. Watcher.guru supplies the estimated date of the next Bitcoin
halving.

To refresh the notebook, install Jupyter and run
`jupyter nbconvert --to notebook --execute --inplace bitcoin.ipynb`.

Based on [giocaizzi/btc-cycles](https://github.com/giocaizzi/btc-cycles).
