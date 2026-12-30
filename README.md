# Stock Data API

Serves US stock quotes and company news from Finnhub. No packages to install. Needs Python 3.9 or newer.

## Run

    cp .env.example .env    # then put your Finnhub key in .env
    python server.py

## Endpoints

| Path | Returns | Cached for |
|---|---|---|
| `/stocks/AAPL` | Latest quote, with `asOf` time | 15 seconds |
| `/news/AAPL` | Up to 10 items from the past 7 days | 5 minutes |
| `/health` | `{ "ok": true }` | not cached |

## Test

    python -m unittest

## Before going public

- Read Finnhub's terms on showing its data to other users.
- The API has no login or rate limit, so anyone with the URL can use up your quota.
