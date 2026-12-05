#!/usr/bin/env python3
"""Render clean dark-theme PNG charts from real market data.

  chart.py candles BTC --interval 1d --limit 30 --out btc.png [--hline 73500 --hline 76400]
  chart.py bars --title "Weekly change" --source "Source: ..." --out bars.png "S&P 500=2.35" "Nasdaq=2.74"
  chart.py candles BTC --csv fixture.csv --out btc.png     # offline: csv of open_time_ms,open,high,low,close

Candles come from Binance public klines (no API key). Requires matplotlib.
"""
import argparse
import csv
import datetime as dt
import json
import sys
import urllib.request
from zoneinfo import ZoneInfo

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402

HOSTS = ["https://api.binance.com", "https://data-api.binance.vision", "https://api.binance.us"]
CJK_FONTS = [
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    "/System/Library/Fonts/PingFang.ttc",
    "C:/Windows/Fonts/msjh.ttc",
]
BG, FG, GRID, GOLD = "#0e1117", "#cccccc", "#444444", "#f0b90b"


def use_cjk_font():
    for path in CJK_FONTS:
        try:
            font_manager.fontManager.addfont(path)
            plt.rcParams["font.family"] = font_manager.FontProperties(fname=path).get_name()
            return
        except Exception:
            continue


def fetch_klines(symbol, interval, limit, quote):
    last = None
    for host in HOSTS:
        url = f"{host}/api/v3/klines?symbol={symbol}{quote}&interval={interval}&limit={limit}"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "binance-market-cli/1.0"})
            with urllib.request.urlopen(req, timeout=15) as r:
                return json.load(r)
        except Exception as e:  # try next host
            last = e
    raise SystemExit(f"no data from any Binance host ({last})")


def read_csv(path):
    rows = []
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.reader(f):
            if r and r[0].strip().isdigit():
                rows.append([int(r[0])] + r[1:5])
    if not rows:
        raise SystemExit(f"{path}: no rows (expected open_time_ms,open,high,low,close)")
    return rows


def style_axes(fig, ax):
    fig.patch.set_facecolor(BG)
    ax.set_facecolor(BG)
    ax.tick_params(colors=FG)
    for s in ax.spines.values():
        s.set_color(GRID)


def draw_candles(ax, data, tz, hlines, red_up):
    up, down = ("#ef5350", "#26a69a") if red_up else ("#26a69a", "#ef5350")
    for i, k in enumerate(data):
        o, hi, lo, c = (float(x) for x in k[1:5])
        col = up if c >= o else down
        ax.vlines(i, lo, hi, color=col, lw=1)
        ax.bar(i, abs(c - o) or (hi - lo) * 0.01, bottom=min(o, c), color=col, width=0.7)
    for y in hlines:
        ax.axhline(y, color=GOLD, ls="--", lw=1)
        ax.text(len(data) - 0.5, y, f" {y:,.0f}", color=GOLD, va="center")
    step = max(1, len(data) // 8)
    ticks = range(0, len(data), step)
    ax.set_xticks(list(ticks))
    ax.set_xticklabels([dt.datetime.fromtimestamp(data[i][0] / 1000, tz).strftime("%m/%d") for i in ticks])
    ax.yaxis.tick_right()


def draw_bars(ax, items, red_up):
    labels, vals = [], []
    for it in items:
        name, _, val = it.rpartition("=")
        if not name:
            raise SystemExit(f"bad item {it!r}; use LABEL=NUMBER")
        labels.append(name)
        vals.append(float(val))
    up, down = ("#ef5350", "#26a69a") if red_up else ("#26a69a", "#ef5350")
    bars = ax.bar(labels, vals, color=[up if v >= 0 else down for v in vals])
    ax.axhline(0, color="#666666")
    for r, v in zip(bars, vals):
        ax.text(r.get_x() + r.get_width() / 2, v, f"{v:+.2f}%", ha="center",
                va="bottom" if v >= 0 else "top", color="white", fontsize=14)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("kind", choices=["candles", "bars"])
    p.add_argument("items", nargs="*", help="candles: SYMBOL; bars: LABEL=VALUE ...")
    p.add_argument("--interval", default="1d")
    p.add_argument("--limit", type=int, default=30)
    p.add_argument("--quote", default="USDT")
    p.add_argument("--hline", type=float, action="append", default=[], help="horizontal price line (repeatable)")
    p.add_argument("--out", required=True)
    p.add_argument("--title", default="")
    p.add_argument("--source", default="", help="footer text")
    p.add_argument("--tz", default="UTC", help="IANA timezone for x-axis dates (default UTC)")
    p.add_argument("--red-up", action="store_true", help="red = up, green = down (East-Asian convention)")
    p.add_argument("--csv", help="offline candles: csv of open_time_ms,open,high,low,close")
    a = p.parse_args(argv)

    use_cjk_font()
    tz = ZoneInfo(a.tz)
    fig, ax = plt.subplots(figsize=(12, 6.75), dpi=120)
    style_axes(fig, ax)
    if a.kind == "candles":
        if not a.items:
            p.error("candles needs a SYMBOL")
        sym = a.items[0].upper()
        data = read_csv(a.csv) if a.csv else fetch_klines(sym, a.interval, a.limit, a.quote.upper())
        draw_candles(ax, data, tz, a.hline, a.red_up)
        title = a.title or f"{sym}/{a.quote.upper()} {a.interval} ({a.tz})"
        src = a.source or ("Data: " + ("local csv" if a.csv else f"Binance {sym}{a.quote.upper()} {a.interval} klines")
                           + f", {dt.datetime.now(tz).strftime('%Y-%m-%d %H:%M')} {a.tz}")
    else:
        if not a.items:
            p.error("bars needs LABEL=VALUE items")
        draw_bars(ax, a.items, a.red_up)
        title, src = a.title, a.source
    ax.set_title(title, color="white", fontsize=18, pad=14)
    fig.text(0.01, 0.01, src, color="#888888", fontsize=10)
    plt.tight_layout(rect=(0, 0.03, 1, 1))
    plt.savefig(a.out, facecolor=fig.get_facecolor())
    print(a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
