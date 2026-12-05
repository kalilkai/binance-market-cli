# binance-market-cli

Two tiny command-line tools for Binance **public** market data. No API key, no account, no trading.

- `price.py` – spot price + 24h change, or OHLC rows. Standard library only. Falls back across `api.binance.com` → `data-api.binance.vision` → `api.binance.us` when a host is blocked or rate-limited.
- `chart.py` – renders a dark-theme PNG candlestick chart (with optional horizontal price lines) or a labelled bar chart. Needs `matplotlib`.

## Install

```bash
git clone https://github.com/kalilkai/binance-market-cli.git
cd binance-market-cli
pip install -r requirements.txt     # only chart.py needs it
```

Python 3.9+.

## Usage

```bash
python3 price.py BTC ETH NEAR                  # spot + 24h change (USDT pairs)
python3 price.py BTC --kline 1d --limit 7      # OHLC rows
python3 price.py SOL --quote USDC --tz Asia/Tokyo
```

Exit codes: `0` ok, `1` some symbol unknown, `2` all hosts unreachable / usage error. Timezone defaults to UTC (or `$PRICE_TZ`).

```bash
python3 chart.py candles BTC --interval 1d --limit 30 --out btc.png --hline 70000
python3 chart.py bars --title "Weekly change" --source "Source: ..." --out bars.png "S&P 500=2.35" "Nasdaq=-1.2"
python3 chart.py candles TEST --csv tests/fixture_klines.csv --out demo.png   # fully offline
```

Options: `--tz` (axis dates), `--red-up` (red = up, green = down, East-Asian convention), `--quote`.

## Test

```bash
sh tests/smoke.sh
```

Runs `price.py` against the live public endpoint and `chart.py` against the bundled CSV fixture.

## 繁體中文簡介

查詢幣安公開行情的兩支小工具，不需要 API 金鑰、不碰帳戶、不下單。

- `price.py`：現貨價格與 24 小時漲跌、K 線數字，只用標準函式庫；主站被擋時自動換備援網址。
- `chart.py`：畫深色 K 線圖（可加水平線）或長條圖，輸出 PNG，需要 matplotlib。

安裝：`pip install -r requirements.txt`。範例：

```bash
python3 price.py BTC ETH --tz Asia/Taipei
python3 chart.py candles BTC --limit 30 --out btc.png --tz Asia/Taipei --red-up
```

`--red-up` 是紅漲綠跌（台股習慣）。價格與圖表資料都來自幣安公開接口，僅供參考，不是投資建議。

## License

MIT
