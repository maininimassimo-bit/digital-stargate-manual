// Observe browser media activity with local images and synthetic camera metadata only.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const engine = process.env.DSG_ENGINE || 'chromium';
const base = new URL(process.env.DSG_TEST_BASE_URL || 'http://127.0.0.1:8766/');
const provider = 'https://digitalstargate.freeddns.it:23232/';
const camera = provider + 'dome-camera/';
const photo = fs.readFileSync('docs/assets/images/osservatorio-hero.jpg');

(async () => {
  const browser = await require('playwright')[engine].launch({headless:true,
    ...(process.env.DSG_BROWSER_CHANNEL ? {channel:process.env.DSG_BROWSER_CHANNEL} : {})});
  try {
    for (const path of ['', 'allsky/', 'status/']) {
      const page = await browser.newPage({serviceWorkers:'block'});
      page.setDefaultTimeout(12000);
      let audio = false, checks = 0, frames = 0, previews = 0;
      const activity = [];
      await page.exposeFunction('recordMedia', kind => activity.push(kind));
      await page.addInitScript(() => {
        for (const name of ['Audio','AudioContext','webkitAudioContext']) {
          if (window[name]) window[name] = new Proxy(window[name], {
            construct(target,args,receiver) {
              window.recordMedia(name);
              return Reflect.construct(target,args,receiver);
            }
          });
        }
        document.addEventListener('play', () => window.recordMedia('play'), true);
        new MutationObserver(records => {
          for (const record of records) for (const node of record.addedNodes) {
            if (node.matches?.('video,audio') || node.querySelector?.('video,audio'))
              window.recordMedia('media element');
          }
        }).observe(document,{subtree:true,childList:true});
      });
      await page.clock.install();
      await page.route('**/*', async route => {
        const req = route.request(), url = new URL(req.url());
        if (req.resourceType() === 'media') activity.push('media request');
        if (url.href === camera+'status.json') {
          const now = await page.evaluate(() => Date.now());
          return route.fulfill({headers:{'access-control-allow-origin':'*'},json:{
            schemaVersion:'1.0',kind:'DSG_DOME_CAMERA_PUBLIC_V1',state:'CURRENT',
            receivedAt:new Date(now).toISOString(),freshUntil:new Date(now+8000).toISOString(),
            sequence:++checks, frameUrl:camera+'frame.jpg',streamUrl:camera+'live.mjpg',
            commandAuthority:false,safetyAuthority:false,audio
          }});
        }
        if ([provider+'current/image.jpg',camera+'live.mjpg'].includes(url.origin+url.pathname)) {
          if (url.pathname.endsWith('.mjpg')) frames++; else previews++;
          if (req.resourceType() !== 'image') activity.push('unexpected transport');
          return route.fulfill({contentType:'image/jpeg',body:photo});
        }
        return url.origin === base.origin && url.pathname.startsWith(base.pathname)
          ? route.continue() : route.abort();
      });
      await page.goto(new URL(path,base).href);
      const sky = page.locator('[data-dsg-allsky-live]');
      const image = sky.locator('[data-dsg-allsky-image]');
      await image.waitFor({state:'visible'});
      assert(previews > 0);
      assert.match(await image.getAttribute('alt'), /Allsky/i);
      const mode = sky.locator('[data-dsg-scene-mode],[data-dsg-allsky-mode]');
      await mode.press('Enter');
      await page.waitForFunction(()=>document.querySelector('[data-dsg-allsky-image]').alt.includes('in pausa'));
      const prior = previews, previousSrc = await image.getAttribute('src');
      await page.clock.fastForward(31000);
      assert.equal(previews,prior);
      await mode.press('Enter');
      await page.waitForFunction(previous => {
        const current = document.querySelector('[data-dsg-allsky-image]');
        return current.src !== previous && current.naturalWidth > 0 && !current.alt.includes('in pausa');
      }, previousSrc);
      assert(previews > prior);
      assert.equal(frames,0);
      if (path === 'status/') {
        const stage = page.locator('[data-dsg-dome-camera]');
        const feed = stage.locator('[data-dsg-camera-image]');
        const state = expected => page.waitForFunction(v =>
          document.querySelector('[data-dsg-dome-camera]').dataset.dsgCameraState === v, expected);
        await stage.locator('[data-dsg-scene-view="section"]').press('Enter');
        await state('ready');
        assert.match(await feed.getAttribute('alt'), /TVCC/);
        for (const invalid of [true, undefined, 'false', null, 0]) {
          const before = frames;
          audio = invalid;
          await page.clock.fastForward(2100);
          await state('unavailable');
          assert.equal(await feed.getAttribute('src'),null);
          assert.equal(frames,before);
          audio = false;
          await page.clock.fastForward(2100);
          await state('ready');
          assert(frames > before);
          assert.match(await stage.locator('.dsg-scene__status').innerText(),/senza audio/);
        }
        await stage.locator('[data-dsg-scene-view="top"]').press('Enter');
        await feed.waitFor({state:'hidden'});
      }
      assert.equal(await page.locator('audio,video').count(),0);
      await page.evaluate(() => window.recordMedia('observed'));
      assert.deepEqual(activity,['observed']);
      // Positive control in the test document only. No source, playback or external request.
      await page.evaluate(() => {
        const sample = new Audio();
        document.body.append(sample);
        sample.dispatchEvent(new Event('play'));
        sample.remove();
      });
      await page.evaluate(() => window.recordMedia('barrier'));
      for (const kind of ['Audio','media element','play']) assert(activity.includes(kind),kind);
      console.log(engine,path || 'home', {previews,checks,frames},'PASS');
      await page.close();
    }
  } finally { await browser.close(); }
})().catch(error=>{console.error(error);process.exitCode=1;});
