// All Finnhub calls live here, so you can switch providers without changing the API.
const BASE = 'https://finnhub.io/api/v1';

async function call(path, params) {
  const url = `${BASE}${path}?${new URLSearchParams(params)}`;
  const res = await fetch(url, {
    headers: { 'X-Finnhub-Token': process.env.FINNHUB_KEY },
    signal: AbortSignal.timeout(8000),
  });
  if (!res.ok) throw new Error(`Finnhub returned ${res.status}`);
  return res.json();
}

async function getQuote(symbol) {
  const q = await call('/quote', { symbol });
  if (!q.t) return null; // unknown symbol
  return {
    symbol, price: q.c, change: q.d, changePercent: q.dp,
    high: q.h, low: q.l, open: q.o, previousClose: q.pc,
    asOf: new Date(q.t * 1000).toISOString(),
  };
}

async function getNews(symbol) {
  const day = (ms) => new Date(ms).toISOString().slice(0, 10);
  const items = await call('/company-news', {
    symbol, from: day(Date.now() - 7 * 864e5), to: day(Date.now()),
  });
  return items.slice(0, 10).map((n) => ({
    headline: n.headline, summary: n.summary, source: n.source, url: n.url,
    publishedAt: new Date(n.datetime * 1000).toISOString(),
  }));
}

module.exports = { getQuote, getNews };
