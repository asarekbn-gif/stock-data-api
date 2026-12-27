const test = require('node:test');
const assert = require('node:assert');
const createServer = require('../app');

const realFetch = global.fetch;

test('API routes, using stand-in Finnhub data', async (t) => {
  let calls = 0;
  global.fetch = async (url, opts) => {
    if (!String(url).startsWith('https://finnhub.io')) return realFetch(url, opts);
    calls++;
    const u = new URL(url);
    const symbol = u.searchParams.get('symbol');
    if (symbol === 'DOWN') return new Response('', { status: 500 });
    if (u.pathname.endsWith('/company-news')) {
      return Response.json([{ headline: 'Hello', datetime: 1700000000 }]);
    }
    return Response.json(symbol === 'NOPE' ? { c: 0, t: 0 } : { c: 100, d: 1, dp: 1, t: 1700000000 });
  };
  const server = createServer().listen(0);
  t.after(() => server.close());
  const get = (p) => realFetch(`http://localhost:${server.address().port}${p}`);

  assert.strictEqual((await (await get('/stocks/aapl')).json()).price, 100);
  await get('/stocks/AAPL');
  assert.strictEqual(calls, 1, 'second request is served from cache');
  assert.strictEqual((await (await get('/news/AAPL')).json())[0].headline, 'Hello');
  assert.strictEqual((await get('/stocks/NOPE')).status, 404);
  assert.strictEqual((await get('/stocks/DOWN')).status, 502);
  assert.strictEqual((await get('/health')).status, 200);
});
