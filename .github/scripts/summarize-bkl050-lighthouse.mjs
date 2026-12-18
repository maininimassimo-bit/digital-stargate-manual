import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import assert from 'node:assert/strict';

const dirs = process.argv.slice(2);
assert.equal(dirs.length, 3, 'Supply three independent Lighthouse output directories');
const runs = dirs.map(dir => JSON.parse(readFileSync(join(dir, 'summary.json'), 'utf8')).summary);
const profiles = {};
const results = [];
const timestamps = new Set();
const median = values => [...values].sort((a,b) => a-b)[1];
for (const route of ['', 'status/', 'roadmap/', 'analytics/']) {
  for (const preset of ['mobile', 'desktop']) {
    const samples = runs.map((run,i) => {
      assert.equal(run.length, 8);
      const row = run.find(r => r.route === route && r.preset === preset);
      const file = (route.slice(0,-1) || 'home') + '-' + preset + '.json';
      const report = JSON.parse(readFileSync(join(dirs[i], file), 'utf8'));
      assert.equal(new URL(report.finalDisplayedUrl).pathname, '/' + route);
      assert.equal(report.lighthouseVersion, '13.9.0');
      assert(!report.runtimeError && !timestamps.has(report.fetchTime));
      timestamps.add(report.fetchTime);
      const {formFactor,screenEmulation,throttling,throttlingMethod} = report.configSettings;
      assert.equal(formFactor, preset);
      assert.deepEqual(row.profile, {formFactor,screenEmulation,throttling,throttlingMethod});
      profiles[preset] ??= row.profile;
      assert.deepEqual(row.profile, profiles[preset]);
      const metrics = {score:report.categories.performance.score};
      for (const name of ['largest-contentful-paint','total-blocking-time','cumulative-layout-shift']) {
        metrics[name] = report.audits[name].numericValue;
        assert.equal(metrics[name], row.metrics[name]);
      }
      assert(Object.values(metrics).every(Number.isFinite));
      return metrics;
    });
    const medians = Object.fromEntries(Object.keys(samples[0]).map(k => [k,median(samples.map(s => s[k]))]));
    results.push({route,preset,medians,samples});
  }
}
console.log(JSON.stringify({version:'13.9.0',profiles,results},null,2));
