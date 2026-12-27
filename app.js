const http = require('node:http');
const provider = require('./provider');

const cache = new Map();

async function cached(key, ttl, load) {
  const hit = cache.get(key);
  if (hit && Date.now() < hit.expires) return hit.data;
  const data = await load();
  if (data !== null) {
    if (cache.size >= 500) cache.delete(cache.keys().next().value);
    cache.set(key, { data, expires: Date.now() + ttl });
  }
  return data;
}

function send(res, status, body) {
  res.writeHead(status, {
    'Content-Type': 'application/json',
    'Access-Control-Allow-Origin': '*',
  });
  res.end(JSON.stringify(body));
}

async function handle(req, res) {
  if (req.method !== 'GET') return send(res, 405, { error: 'Only GET is supported' });
  const { pathname } = new URL(req.url, 'http://localhost');
  if (pathname === '/health') return send(res, 200, { ok: true });

  const match = pathname.match(/^\/(stocks|news)\/([A-Za-z0-9.\-]{1,12})$/);
  if (!match) return send(res, 404, { error: 'Not found' });
  const [, type, raw] = match;
  const symbol = raw.toUpperCase();

  try {
    const data = type === 'stocks'
      ? await cached(`q:${symbol}`, 15_000, () => provider.getQuote(symbol))
      : await cached(`n:${symbol}`, 300_000, () => provider.getNews(symbol));
    if (data === null) return send(res, 404, { error: 'Symbol not found' });
    send(res, 200, data);
  } catch (err) {
    console.error(err.message);
    send(res, 502, { error: 'Data provider unavailable' });
  }
}

module.exports = () => http.createServer(handle);
