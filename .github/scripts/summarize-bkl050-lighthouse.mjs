import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import assert from 'node:assert/strict';

const dirs = process.argv.slice(2);
const priority = dirs[0] === '--priority';
if (priority) dirs.shift();
const routes = ['', 'status/', 'roadmap/', 'analytics/'];
if (priority) routes.push('mission-control/', 'observation-planner/');
assert(dirs.length === 3 || (priority && dirs.length === 4),
  'Supply three independent output directories and optionally a fourth priority run');
const runs = dirs.map(dir => JSON.parse(readFileSync(join(dir, 'summary.json'), 'utf8')).summary);
const profiles = {};
const results = [];
const timestamps = new Set();
const diagnostics = [];
const browsers = new Set();
const incomplete = [];
const median = values => {
  const valid = values.filter(Number.isFinite).sort((a,b) => a-b);
  if (valid.length < 3) return null;
  const mid = Math.floor(valid.length / 2);
  return valid.length % 2 ? valid[mid] : (valid[mid-1]+valid[mid])/2;
};
for (const route of routes) {
  for (const preset of ['mobile', 'desktop']) {
    const samples = runs.map((run,i) => {
      assert.equal(run.length, routes.length * 2);
      const row = run.find(r => r.route === route && r.preset === preset);
      assert(row, 'Missing route or preset');
      const file = (route.slice(0,-1) || 'home') + '-' + preset + '.json';
      const report = JSON.parse(readFileSync(join(dirs[i], file), 'utf8'));
      assert.equal(new URL(report.finalDisplayedUrl).pathname, '/' + route);
      assert.equal(report.lighthouseVersion, '13.9.0');
      assert(!report.runtimeError && !timestamps.has(report.fetchTime));
      timestamps.add(report.fetchTime);
      const {formFactor,screenEmulation,throttling,throttlingMethod} = report.configSettings;
      assert.equal(formFactor, preset);
      if (priority) {
        const mobile = preset === 'mobile';
        assert.equal(new URL(report.finalDisplayedUrl).hostname, '127.0.0.1');
        assert.equal(row.gzip, true);
        assert.deepEqual(report.configSettings.blockedUrlPatterns, ['https://*']);
        const requests = report.audits['network-requests'].details.items;
        const html = requests.find(r => r.url === report.finalDisplayedUrl && r.mimeType === 'text/html');
        assert(html && html.finished && html.statusCode === 200 && html.transferSize > 0
          && html.transferSize < html.resourceSize, 'Expected a smaller HTML transfer than decoded body');
        const lcp = report.audits['lcp-breakdown-insight']?.details?.items?.find(r => r.type === 'node');
        const work = report.audits['mainthread-work-breakdown'].details.items;
        browsers.add(report.environment.hostUserAgent);
        diagnostics.push({route,preset,run:i+1,utc:report.fetchTime,htmlTransfer:html.transferSize,
          htmlDecoded:html.resourceSize,lcpSelector:lcp?.selector ?? null,
          mainThreadMs:Object.fromEntries(work.map(r=>[r.group,Math.round(r.duration)])),
          warnings:report.runWarnings});
        assert.equal(throttlingMethod, 'devtools');
        assert.equal(screenEmulation.disabled, false);
        assert.equal(screenEmulation.mobile, mobile);
        assert.equal(screenEmulation.width, mobile ? 412 : 1350);
        assert.equal(screenEmulation.height, mobile ? 823 : 940);
        assert.equal(throttling.cpuSlowdownMultiplier, mobile ? 4 : 1);
        assert(Number.isFinite(Date.parse(report.fetchTime)));
        assert.equal(row.score, report.categories.performance.score);
        assert.deepEqual(row.warnings, report.runWarnings);
      }
      assert.deepEqual(row.profile, {formFactor,screenEmulation,throttling,throttlingMethod});
      profiles[preset] ??= row.profile;
      assert.deepEqual(row.profile, profiles[preset]);
      const metrics = {score:report.categories.performance.score};
      for (const name of ['largest-contentful-paint','total-blocking-time','cumulative-layout-shift']) {
        metrics[name] = report.audits[name].numericValue ?? null;
        assert.equal(metrics[name], row.metrics[name]);
      }
      const failure = report.audits['total-blocking-time'];
      if (priority && metrics['total-blocking-time'] === null && metrics.score === null &&
          failure.scoreDisplayMode === 'error' && failure.errorMessage?.includes('NO_TTI_CPU_IDLE_PERIOD')) {
        for (const key of ['largest-contentful-paint','cumulative-layout-shift'])
          assert(Number.isFinite(metrics[key]) && metrics[key] >= 0);
        incomplete.push({route,preset,run:i+1,reason:'NO_TTI_CPU_IDLE_PERIOD'});
      } else {
        assert(Object.values(metrics).every(Number.isFinite), 'Incomplete Lighthouse metrics');
        if (priority) assert(Object.values(metrics).every(n => n >= 0));
      }
      return metrics;
    });
    const medians = Object.fromEntries(Object.keys(samples[0]).map(k => [k,median(samples.map(s => s[k]))]));
    results.push({route,preset,medians,samples});
  }
}
if (priority) assert.equal(browsers.size, 1, 'Mixed browser builds');
console.log(JSON.stringify({version:'13.9.0',profiles,results,
  ...(priority ? {browser:[...browsers][0],diagnostics,incomplete,complete:!incomplete.length} : {})},null,2));
if (incomplete.length) process.exitCode = 1;
