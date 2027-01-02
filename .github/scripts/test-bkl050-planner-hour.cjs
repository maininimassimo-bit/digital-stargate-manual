// A fresh page and a long-lived page must agree even if the publication has not changed.
const assert = require('node:assert/strict');
const pw = require('playwright');
const base = process.env.DSG_TEST_BASE_URL;
const engine = process.env.DSG_ENGINE || 'chromium';
const data = structuredClone(require('../../docs/data/observation-planner-f9-current-night.json'));
// A late publication might have fewer than two hours left. Reserve a synthetic
// publication window in that case, without changing samples or ranking.
if (Date.parse(data.generatedAtUtc) > Date.parse(data.hourly[0].validAtUtc) ||
    Date.parse(data.forecast.runInitialisationUtc)+18*3600000 <= Date.parse(data.hourly[1].validAtUtc)) {
  data.generatedAtUtc = data.forecast.retrievedAtUtc = data.hourly[0].validAtUtc;
  data.forecast.runInitialisationUtc = new Date(Date.parse(data.generatedAtUtc)-3600000).toISOString();
}
const sample = '[data-observation-planner-f9] .dsg-op-panel:has(> .dsg-op-panel__head:has-text("REAL FORECAST SAMPLE"))';
const isForecast = r => r.url().includes('/data/observation-planner-f9-current-night.json');
const errors = [];

async function open(browser,time) {
  const page = await browser.newPage({serviceWorkers:'block'});
  page.on('pageerror', e => errors.push(e.message));
  await page.clock.setFixedTime(new Date(time));
  await page.route('**/*', r => {
    if (isForecast(r.request())) return r.fulfill({json:data});
    return r.request().url().startsWith(base) ? r.continue() : r.abort();
  });
  await page.goto(base+'observation-planner/');
  await page.locator(sample).waitFor();
  return page;
}

(async () => {
  const browser = await pw[engine].launch({channel:process.env.DSG_BROWSER_CHANNEL || undefined});
  try {
    const times = data.hourly.map(h=>Date.parse(h.validAtUtc)).filter(t=>
      t >= Date.parse(data.generatedAtUtc) && t < Date.parse(data.nightWindow.toUtcExclusive)
      && t < Date.parse(data.forecast.runInitialisationUtc)+18*3600000);
    assert(times.length >= 2);
    const middle = (times[0]+times[1])/2;
    const page = await open(browser,middle-1000);
    const reference = await open(browser,middle+1000);
    const block = page.locator(sample);
    const prior = await block.innerText();
    const expected = await reference.locator(sample).innerText();
    assert.notEqual(prior,expected);
    const filter = page.locator('#dsg-f9-status');
    await filter.selectOption({index:1});
    await filter.focus();
    const control = await filter.elementHandle();
    const results = await page.locator('#dsg-f9-results').elementHandle();
    const refresh = async time => {
      await page.clock.setFixedTime(new Date(time));
      const response = page.waitForResponse(isForecast);
      await page.evaluate(()=>document.dispatchEvent(new Event('visibilitychange')));
      await (await response).finished();
      await page.waitForTimeout(300);
    };
    await refresh(middle);
    assert.equal(await block.innerText(),prior);
    await refresh(middle+1000);
    assert.equal(await block.innerText(),expected);
    assert(await control.evaluate(e=>e.isConnected && e===document.activeElement && e.selectedIndex===1));
    assert(await results.evaluate(e=>e.isConnected));
    const pause = page.locator('[data-f9-pause]');
    await pause.click();
    await page.clock.setFixedTime(new Date(middle-1000));
    await page.evaluate(()=>document.dispatchEvent(new Event('visibilitychange')));
    await page.waitForTimeout(300);
    assert.equal(await block.innerText(),expected);
    const resumed = page.waitForResponse(isForecast);
    await pause.click();
    await (await resumed).finished();
    await page.waitForTimeout(300);
    assert.equal(await block.innerText(),prior);
    // Hold an identical response across the midpoint and pause before it arrives.
    let release;
    const hold = new Promise(resolve=>{ release=resolve; });
    await page.route('**/observation-planner-f9-current-night.json', async route=>{
      await hold;
      await route.fulfill({json:data});
    }, {times:1});
    await page.clock.setFixedTime(new Date(middle+1000));
    const started = page.waitForRequest(isForecast);
    const delayed = page.waitForResponse(isForecast);
    await page.evaluate(()=>document.dispatchEvent(new Event('visibilitychange')));
    await started;
    await pause.click();
    release();
    await (await delayed).finished();
    await page.waitForTimeout(300);
    assert.equal(await block.innerText(),prior,'Pending response changed the paused sample');
    const fresh = page.waitForResponse(isForecast);
    await pause.click();
    await (await fresh).finished();
    await page.waitForTimeout(300);
    assert.equal(await block.innerText(),expected);
    assert.equal(await filter.evaluate(e=>e.selectedIndex),1);
    assert(await results.evaluate(e=>e.isConnected));
    console.log(engine,'PASS pause during an in-flight forecast and resume');
    // A rapid resume must wait for its own request, not commit the superseded one.
    let releaseFirst, releaseNext, calls=0;
    const firstHold = new Promise(resolve=>{ releaseFirst=resolve; });
    const nextHold = new Promise(resolve=>{ releaseNext=resolve; });
    await page.route('**/observation-planner-f9-current-night.json', async route=>{
      await (++calls===1 ? firstHold : nextHold);
      await route.fulfill({json:data});
    }, {times:2});
    await page.clock.setFixedTime(new Date(middle-1000));
    const firstRequest = page.waitForRequest(isForecast);
    await page.evaluate(()=>document.dispatchEvent(new Event('visibilitychange')));
    await firstRequest;
    await pause.click();
    await pause.click();
    const nextRequest = page.waitForRequest(isForecast);
    releaseFirst();
    await nextRequest;
    assert.equal(await block.innerText(),expected,'Superseded response changed the sample');
    const nextResponse = page.waitForResponse(isForecast);
    releaseNext();
    await (await nextResponse).finished();
    await page.waitForTimeout(300);
    assert.equal(await block.innerText(),prior);
    assert.equal(calls,2);
    console.log(engine,'PASS rapid pause and resume before the first response');
    assert.deepEqual(errors,[]);
    console.log(engine,'PASS nearest sample, midpoint, filter focus, pause and resume');
  } finally { await browser.close(); }
})().catch(error=>{console.error(error);process.exitCode=1;});
