#!/usr/bin/env python3
"""Binance spot price CLI (stdlib only).

  price.py BTC ETH NEAR                 spot price + 24h change (USDT pairs)
  price.py BTC --kline 1d --limit 7     OHLC rows (default timezone UTC)
  price.py BTC --tz Asia/Tokyo          show times in another IANA timezone
  price.py SOL --quote USDC             other quote asset

Hosts tried in order: api.binance.com -> data-api.binance.vision -> api.binance.us
(next host only on network error / geo-block / rate limit, not on a bad symbol).
Exit codes: 0 ok, 1 some symbol unknown, 2 all hosts unreachable / usage error.
"""
import argparse, json, os, sys, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

HOSTS = ["https://api.binance.com", "https://data-api.binance.vision", "https://api.binance.us"]
TIMEOUT = 10
TZ = timezone.utc  # replaced in main() by --tz / PRICE_TZ
INTERVALS = {"1m","3m","5m","15m","30m","1h","2h","4h","6h","8h","12h","1d","3d","1w","1M"}
BLOCK_CODES = {403, 418, 429, 451}


class UnknownSymbol(Exception):
    pass


class Unreachable(Exception):
    pass


def get(path, params):
    qs = urllib.parse.urlencode(params)
    errors = []
    for host in HOSTS:
        url = f"{host}{path}?{qs}"
        req = urllib.request.Request(url, headers={"User-Agent": "price.py/1.0"})
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
                return json.load(r), host
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")
            if e.code == 400:
                try:
                    msg = json.loads(body).get("msg", body)
                except ValueError:
                    msg = body
                if "symbol" in msg.lower():
                    raise UnknownSymbol(params.get("symbol", "?"))
                raise Unreachable(f"{host}: HTTP 400 {msg}")
            errors.append(f"{host}: HTTP {e.code}")
            if e.code not in BLOCK_CODES and e.code < 500:
                break
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            errors.append(f"{host}: {getattr(e, 'reason', e)}")
    raise Unreachable("; ".join(errors))


def pair(sym, quote):
    s = sym.upper().replace("/", "").replace("-", "")
    return s if s.endswith(quote) and len(s) > len(quote) else s + quote


def fmt(x):
    x = float(x)
    if x >= 1000:
        return f"{x:,.2f}"
    if x >= 1:
        return f"{x:.4f}".rstrip("0").rstrip(".")
    return f"{x:.8f}".rstrip("0").rstrip(".")


def tzname():
    return getattr(TZ, "key", "UTC")


def cmd_ticker(symbols, quote):
    rc = 0
    rows = []
    for sym in symbols:
        p = pair(sym, quote)
        try:
            d, host = get("/api/v3/ticker/24hr", {"symbol": p})
        except UnknownSymbol:
            print(f"error: unknown symbol {sym.upper()} (no {p} pair on Binance)", file=sys.stderr)
            rc = 1
            continue
        rows.append((p, fmt(d["lastPrice"]), float(d["priceChangePercent"]), host))
    if rows:
        now = datetime.now(TZ).strftime("%Y-%m-%d %H:%M")
        print(f"{'PAIR':<12}{'PRICE':>16}{'24H':>10}   (as of {now} {tzname()})")
        for p, price, chg, host in rows:
            src = "" if host == HOSTS[0] else f"   [via {host.split('//')[1]}]"
            print(f"{p:<12}{price:>16}{chg:>+9.2f}%{src}")
    return rc


def cmd_kline(symbols, quote, interval, limit):
    rc = 0
    for sym in symbols:
        p = pair(sym, quote)
        try:
            data, host = get("/api/v3/klines", {"symbol": p, "interval": interval, "limit": limit})
        except UnknownSymbol:
            print(f"error: unknown symbol {sym.upper()} (no {p} pair on Binance)", file=sys.stderr)
            rc = 1
            continue
        src = "" if host == HOSTS[0] else f" [via {host.split('//')[1]}]"
        print(f"{p} {interval} x{len(data)} (open time, {tzname()}){src}")
        tf = "%Y-%m-%d" if interval in {"1d", "3d", "1w", "1M"} else "%Y-%m-%d %H:%M"
        print(f"{'DATE':<17}{'OPEN':>14}{'HIGH':>14}{'LOW':>14}{'CLOSE':>14}")
        for k in data:
            t = datetime.fromtimestamp(k[0] / 1000, TZ).strftime(tf)
            print(f"{t:<17}{fmt(k[1]):>14}{fmt(k[2]):>14}{fmt(k[3]):>14}{fmt(k[4]):>14}")
    return rc


def main():
    ap = argparse.ArgumentParser(description="Binance spot prices (stdlib only)")
    ap.add_argument("symbols", nargs="+", help="e.g. BTC ETH NEAR")
    ap.add_argument("--quote", default="USDT", help="quote asset (default USDT)")
    ap.add_argument("--kline", metavar="INTERVAL", help="kline interval, e.g. 1h 4h 1d 1w")
    ap.add_argument("--tz", default=os.environ.get("PRICE_TZ", "UTC"), help="IANA timezone for displayed times (default UTC, or $PRICE_TZ)")
    ap.add_argument("--limit", type=int, default=7, help="kline rows (1-1000, default 7)")
    a = ap.parse_args()
    global TZ
    try:
        TZ = ZoneInfo(a.tz)
    except Exception:
        ap.error(f"unknown timezone {a.tz!r}")
    quote = a.quote.upper()
    try:
        if a.kline:
            if a.kline not in INTERVALS:
                ap.error(f"bad interval {a.kline!r}; use one of {' '.join(sorted(INTERVALS))}")
            if not 1 <= a.limit <= 1000:
                ap.error("--limit must be 1-1000")
            return cmd_kline(a.symbols, quote, a.kline, a.limit)
        return cmd_ticker(a.symbols, quote)
    except Unreachable as e:
        print(f"error: Binance unreachable on all hosts ({e})", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
