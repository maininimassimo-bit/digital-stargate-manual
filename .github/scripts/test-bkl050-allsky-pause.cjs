// Exercise the real preview controller with local markup and controlled image responses.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {chromium, firefox, webkit} = require('playwright');
const root = process.argv[2] || 'site';
const photo = fs.readFileSync('docs/assets/images/osservatorio-hero.jpg');
const script = 'docs/javascripts/allsky-live-preview.js';

async function exercise(browser, file) {
  const page = await browser.newPage({serviceWorkers:'block'});
  const html = fs.readFileSync(path.join(root,file),'utf8').replace(/<script\b[^>]*>[\s\S]*?<\/script>/gi,'');
  const requests = [];
  await page.route('**/*', route => {
    const url = new URL(route.request().url());
    if (url.href==='https://local.test/'+file) return route.fulfill({contentType:'text/html',body:html});
    if (url.pathname==='/current/image.jpg') {
      assert.equal(route.request().headers().referer, undefined);
      requests.push(route);
      return;
    }
    return route.abort();
  });
  await page.goto('https://local.test/'+file);
  await page.clock.install();
  await page.addStyleTag({path:'docs/styles/immersive-portal.css'});
  const stage = page.locator('[data-dsg-allsky-live]');
  const mode = stage.locator('.dsg-scene__mode');
  const image = stage.locator('[data-dsg-allsky-image]');
  const state = value => page.waitForFunction(value =>
    document.querySelector('[data-dsg-allsky-live]').dataset.dsgSceneState===value, value, {timeout:5000});
  async function request(index) {
    for(let i=0;i<100 && !requests[index];i++) await page.waitForTimeout(30);
    assert.ok(requests[index], 'expected image request '+index);
    return requests[index];
  }
  async function respond(index) {
    await (await request(index)).fulfill({contentType:'image/jpeg',body:photo});
  }
  async function toggle() {
    await mode.focus();
    await page.keyboard.press('Space');
    assert.ok(await mode.evaluate(el=>document.activeElement===el));
  }
  await page.addScriptTag({path:script});
  await request(0);
  await toggle();
  await state('essential');
  await respond(0);
  await page.waitForTimeout(300);
  assert.equal(await image.isVisible(),false);
  assert.equal(await image.evaluate(i=>i.naturalWidth),0);
  await toggle();
  await respond(1);
  await state('ready');
  assert.ok(await image.isVisible());
  const frame = await image.getAttribute('src');
  const label = await image.getAttribute('alt');
  assert.match(label,/corrente/);
  await page.clock.fastForward(31000);
  await request(2);
  await toggle();
  await state('essential');
  await respond(2);
  await page.waitForTimeout(300);
  await page.clock.fastForward(61000);
  assert.equal(requests.length,3);
  assert.equal(await image.getAttribute('src'),frame);
  assert.ok(await image.isVisible());
  assert.match(await image.getAttribute('alt'),/in pausa, ricevuto alle \d/);
  assert.match(await stage.locator('.dsg-scene__status').innerText(),/sospeso/);
  await toggle();
  await request(3);
  await page.clock.fastForward(16000);
  await state('unavailable');
  await respond(3);
  await page.waitForTimeout(300);
  assert.equal(await image.isVisible(),false);
  assert.equal(await stage.getAttribute('data-dsg-scene-state'),'unavailable');
  await page.clock.fastForward(31000);
  await respond(4);
  await state('ready');
  assert.notEqual(await image.getAttribute('src'),frame);
  assert.equal(await image.getAttribute('alt'),label);
  await page.clock.fastForward(31000);
  await (await request(5)).abort();
  await state('unavailable');
  assert.equal(await image.isVisible(),false);
  await page.clock.fastForward(31000);
  await respond(6);
  await state('ready');
  assert.equal(requests.length,7);
  console.log(JSON.stringify({file,engine:browser.browserType().name(),version:browser.version(),
    lateFirstFrameIgnored:true,pausedFramePreserved:true,timeoutIgnored:true,networkFailureRecovered:true,pausedLabel:true,recovered:true,requests:requests.length}));
  await page.close();
}
(async()=>{
  for (const engine of (process.argv.includes('--all')?[chromium,firefox,webkit]:[chromium])) {
    const browser = await engine.launch(engine===chromium && process.env.DSG_BROWSER_CHANNEL
      ? {channel:process.env.DSG_BROWSER_CHANNEL} : {});
    try {
      for (const file of ['index.html','status/index.html']) await exercise(browser,file);
    } finally { await browser.close(); }
  }
})().catch(err=>{console.error(err);process.exitCode=1;});
