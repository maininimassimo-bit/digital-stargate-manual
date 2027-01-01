// Independent acceptance check for the six-route Windows laboratory matrix only.
const assert = require('node:assert/strict');
const fs = require('node:fs');

const profiles = {
  Chrome: ['desktop', 'Android emulated', 'tablet portrait', 'tablet landscape'],
  Edge: ['desktop', 'tablet landscape'],
  'Firefox Playwright': ['desktop', 'narrow viewport'],
  'WebKit Playwright': ['desktop', 'iPhone emulated', 'iPad landscape emulated'],
};
const sizes = {
  desktop: [1440, 900], 'Android emulated': [412, 839], 'tablet portrait': [768, 1024],
  'tablet landscape': [1024, 768], 'narrow viewport': [390, 844],
  'iPhone emulated': [390, 664], 'iPad landscape emulated': [1024, 768],
};
const routes = ['', 'status/', 'roadmap/', 'analytics/', 'mission-control/', 'observation-planner/'];
const titles = ['Osservatorio astronomico e cielo live a Manciano', 'Stato osservatorio',
  'Roadmap', 'Analytics Center', 'Mission Control', 'Observation Planner'];
const themes = {light: 'default', dark: 'slate'};

function verify({rows}) {
  const remaining = new Set();
  for (const [browser, names] of Object.entries(profiles))
    for (const profile of names)
      for (const route of routes)
        for (const scheme of Object.keys(themes))
          remaining.add(JSON.stringify([browser, profile, route, scheme]));
  assert.equal(remaining.size, 132);
  const versions = new Map();
  for (const row of rows) {
    const {browser, profile, route, colorScheme, version, width, height, scrollWidth} = row;
    const key = JSON.stringify([browser, profile, route, colorScheme]);
    assert(remaining.delete(key), 'Duplicate or unexpected case ' + key);
    assert.deepEqual([width, height], sizes[profile], 'Viewport ' + key);
    assert.match(version, /^\d+(?:\.\d+)+$/);
    if (!versions.has(browser)) versions.set(browser, version);
    assert.equal(version, versions.get(browser), 'Mixed versions ' + key);
    assert.equal(row.status, 200, 'HTTP ' + key);
    assert.equal(row.title, titles[routes.indexOf(route)] + ' - Digital StarGate', 'Title ' + key);
    assert.equal(row.navigation, true, 'Navigation ' + key);
    assert.equal(row.scheme, themes[colorScheme], 'Theme ' + key);
    assert.equal(row.overflow, false, 'Overflow ' + key);
    assert(Number.isInteger(scrollWidth) && scrollWidth > 0 && scrollWidth <= width + 1, 'Width ' + key);
    assert.deepEqual(row.errors, [], 'Page errors ' + key + ' ' + JSON.stringify(row.errors));
  }
  assert.equal(remaining.size, 0, 'Missing cases ' + remaining.size);
}

if (require.main === module) {
  verify(JSON.parse(fs.readFileSync(process.argv[2], 'utf8')));
  console.log('PASS 132 distinct synthetic browser cases');
}
module.exports = verify;
