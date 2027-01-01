const { chromium, firefox, webkit, devices } = require('playwright');
const fs = require('fs');
const http = require('http');
const path = require('path');
const root = path.resolve(process.argv[2]);
const output = process.argv[3];
const mime = { '.html':'text/html; charset=utf-8', '.js':'text/javascript', '.mjs':'text/javascript', '.css':'text/css', '.json':'application/json', '.svg':'image/svg+xml', '.png':'image/png', '.jpg':'image/jpeg', '.woff2':'font/woff2' };
const server = http.createServer((request, response) => {
  let target = path.resolve(root, '.' + decodeURIComponent(new URL(request.url, 'http://127.0.0.1').pathname));
  if (target !== root && !target.startsWith(root + path.sep)) { response.writeHead(403); response.end(); return; }
  if (fs.existsSync(target) && fs.statSync(target).isDirectory()) target = path.join(target, 'index.html');
  if (!fs.existsSync(target)) { response.writeHead(404); response.end(); return; }
  response.setHeader('Content-Type', mime[path.extname(target)] || 'application/octet-stream');
  fs.createReadStream(target).pipe(response);
});
const routes = process.argv.length > 4 ? process.argv.slice(4) : ['', 'status/', 'roadmap/', 'analytics/', 'mission-control/', 'observation-planner/'];
const desktop = { viewport: { width: 1440, height: 900 } };
const portrait = { viewport: { width: 768, height: 1024 }, hasTouch: true };
const landscape = { viewport: { width: 1024, height: 768 }, hasTouch: true };
const engines = [
  { name: 'Chrome', engine: chromium, launch: { channel: 'chrome' }, profiles: [['desktop', desktop], ['Android emulated', devices['Pixel 7']], ['tablet portrait', portrait], ['tablet landscape', landscape]] },
  { name: 'Edge', engine: chromium, launch: { channel: 'msedge' }, profiles: [['desktop', desktop], ['tablet landscape', landscape]] },
  { name: 'Firefox Playwright', engine: firefox, launch: {}, profiles: [['desktop', desktop], ['narrow viewport', { viewport: { width: 390, height: 844 } }]] },
  { name: 'WebKit Playwright', engine: webkit, launch: {}, profiles: [['desktop', desktop], ['iPhone emulated', devices['iPhone 13']], ['iPad landscape emulated', devices['iPad Mini landscape']]] },
];
(async () => {
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  const base = `http://127.0.0.1:${server.address().port}/`;
  const rows = [];
  let browser;
  try {
    for (const entry of engines.filter(entry => !process.env.DSG_COMPATIBILITY_BROWSER || entry.name === process.env.DSG_COMPATIBILITY_BROWSER)) {
      browser = await entry.engine.launch({ headless: true, ...entry.launch });
      for (const [profile, options] of entry.profiles.filter(([name]) => !process.env.DSG_COMPATIBILITY_PROFILE || name === process.env.DSG_COMPATIBILITY_PROFILE)) for (const colorScheme of ['light', 'dark']) {
        if (!options) throw new Error(`Unknown profile: ${profile}`);
        const page = await browser.newPage({ ...options, colorScheme });
        await page.route('**/*', route => new URL(route.request().url()).origin === new URL(base).origin ? route.continue() : route.abort());
        for (const route of routes) {
          const errors = []; const capture = error => errors.push(error.message); page.on('pageerror', capture);
          const response = await page.goto(base + route, { waitUntil: 'domcontentloaded' });
          await page.waitForSelector('.dsg-enterprise-nav', { state: 'attached' });
          await page.waitForTimeout(500);
          const result = await page.evaluate(() => ({ width: innerWidth, height: innerHeight, scrollWidth: document.documentElement.scrollWidth, scheme: document.body.dataset.mdColorScheme, title: document.title, navigation: Boolean(document.querySelector('.dsg-enterprise-nav')), overflow: document.documentElement.scrollWidth > innerWidth + 1 }));
          rows.push({ browser: entry.name, version: browser.version(), profile, route, colorScheme, status: response.status(), ...result, errors });
          page.off('pageerror', capture);
        }
        await page.close();
      }
      await browser.close(); browser = null;
      console.log(`${entry.name}: ${rows.filter(row => row.browser === entry.name).length} cases`);
      fs.writeFileSync(output, JSON.stringify({ scope: 'Synthetic browser engines and viewport/device emulation; physical devices, assistive technology and live providers excluded.', rows }, null, 2));
    }
    if (!rows.length) throw new Error('No matching browser profile');
    if (process.argv.length === 4 && !process.env.DSG_COMPATIBILITY_BROWSER && !process.env.DSG_COMPATIBILITY_PROFILE)
      require('./check-bkl050-compatibility.cjs')({rows});
  } finally { if (browser) await browser.close(); server.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
