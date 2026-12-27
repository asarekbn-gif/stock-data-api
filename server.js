const createServer = require('./app');

if (!process.env.FINNHUB_KEY) {
  console.error('Missing FINNHUB_KEY. Copy .env.example to .env and add your key.');
  process.exit(1);
}
const port = process.env.PORT || 3000;
createServer().listen(port, () => console.log(`Running on http://localhost:${port}`));
