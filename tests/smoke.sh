#!/bin/sh
set -e
cd "$(dirname "$0")/.."
python3 price.py --help >/dev/null
python3 price.py BTC ETH
python3 price.py BTC --kline 1d --limit 3
python3 chart.py candles TEST --csv tests/fixture_klines.csv --out /tmp/binance-market-cli-demo.png
test -s /tmp/binance-market-cli-demo.png
echo "smoke ok"
