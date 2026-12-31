'use strict';
const assert = require('node:assert/strict');
const engine = process.env.DSG_ENGINE || 'chromium';
const browserType = require('playwright')[engine];
const base = process.env.DSG_TEST_BASE_URL;
const baseline = process.env.DSG_ROADMAP_BASELINE === '1';

(async () => {
  const browser = await browserType.launch(engine==='chromium' ? { channel: process.env.DSG_BROWSER_CHANNEL || undefined } : {});
  try {
    // Hold each source until the independent part has rendered. Never split the science pair.
    if (!baseline) for (const slow of ['roadmap.json', 'home-session-summary.json', 'latest-observation.json']) {
      const page = await browser.newPage();
      const science = slow === 'roadmap.json';
      let release, held = 0;
      const gate = new Promise(resolve => { release = resolve; });
      await page.route('**/*', async route => {
        const url = route.request().url();
        if (!url.startsWith(base)) return route.abort();
        if (url.endsWith('/' + slow)) {
          held++;
          await gate;
        }
        return route.continue();
      });
      try {
        await page.goto(base, {waitUntil:'domcontentloaded'});
        const ready = science ? '[data-home-latest-session]' : '[data-home-current-package]';
        const pending = science ? '[data-home-current-package]' : '[data-home-latest-session]';
        const expected = science ? /\d{4}-\d\d-\d\d_/ : /BKL-/;
        await page.locator(ready).filter({hasText:expected}).waitFor({state:'attached',timeout:6000});
        assert.ok(held > 0);
        assert.doesNotMatch(await page.locator(pending).textContent(), /BKL-|\d{4}-\d\d-\d\d_/);
        assert.equal(await page.locator('[data-home-refresh]').isDisabled(), true);
        release();
        await page.waitForFunction(() => document.querySelector('[data-home-refresh]')?.disabled === false);
        assert.match(await page.locator(pending).textContent(), science ? /BKL-/ : /\d{4}-\d\d-\d\d_/);
        console.log(engine, 'independent rendering PASS', slow);
      } finally {
        release();
        await page.close();
      }
    }
    for (const [path, selector] of [
      ['', '[data-home-current-package]'],
      ['documentation/', '[data-doc-kpi-current-package]'],
      ['roadmap/', '[data-roadmap-waves]'],
      ['architecture/', '[data-architecture-kpis] .dsg-architecture-kpi strong'],
      ['project/BACKLOG/', null]
    ]) {
      const page = await browser.newPage();
      const requests = [];
      let pkg, fault;
      await page.addInitScript(() => {
        const original = window.fetch;
        window.roadmapModes = [];
        window.fetch = function (url, options) {
          if (String(url).endsWith('/roadmap.json')) window.roadmapModes.push(options?.cache);
          return original.apply(this, arguments);
        };
      });
      await page.route('**/*', async route => {
        const url = route.request().url();
        if (!url.startsWith(base)) return route.abort();
        if (!url.endsWith('/data/roadmap.json')) return route.continue();
        requests.push(url);
        if (fault==='offline') return route.fulfill({status:503,body:'offline'});
        const response = await route.fetch();
        const json = await response.json();
        pkg ??= json.currentPackage;
        if (!path && requests.length > (baseline ? 2 : 1)) {
          const item = json.waves.flatMap(w=>w.items).find(i=>i.id===pkg);
          item.id = json.currentPackage = 'TEST-REFRESH';
          json.nextMilestone = 'Next test milestone';
        }
        if (fault==='utf8') {
          json.nextMilestone='Damaged marker';
          const body=Buffer.from(JSON.stringify(json));
          const index=body.indexOf('Damaged marker');
          assert.ok(index>=0);
          body[index]=0xff;
          return route.fulfill({status:200,contentType:'application/json',body});
        }
        if (fault==='unknown') json.currentPackage = 'ABSENT';
        if (fault==='duplicate') json.waves[0].items.push({...json.waves[0].items[0]});
        if (fault==='empty') json.currentPackage = ' ';
        if (fault==='negative') json.summary.percentCompleted = -1;
        if (fault==='overflow') json.summary.percentCompleted = 137;
        if (fault==='string') json.summary.percentCompleted = '90';
        if (fault==='wrongPercent') json.summary.percentCompleted = (json.summary.percentCompleted+1)%101;
        if (fault==='wrongTotal') json.summary.total++;
        if (fault==='swapped') { json.summary.active++; json.summary.planned--; }
        if (fault==='missingCount') delete json.summary.completed;
        if (fault==='stringCount') json.summary.completed = String(json.summary.completed);
        if (fault==='badState') json.waves[0].items[0].status = 'unknown';
        return route.fulfill({ response, json });
      });
      await Promise.all([
        page.waitForResponse(r => r.url().endsWith('/data/roadmap.json') && r.status() === 200),
        page.goto(base + path, { waitUntil: 'domcontentloaded' })
      ]);
      await page.waitForFunction(pkg => document.querySelector('[data-dsg-current-package]')?.textContent === pkg, pkg);
      if (selector) await page.waitForFunction(([sel, pkg]) => {
        const el = document.querySelector(sel);
        return sel === '[data-roadmap-waves]' ? !!el?.children.length : el?.textContent === pkg;
      }, [selector, pkg]);
      const count = baseline && selector ? 2 : 1;
      assert.equal(requests.length, count, path);
      if (!path) {
        await page.locator('[data-home-refresh]').click();
        await page.waitForFunction(() => document.querySelector('[data-home-current-package]').textContent === 'TEST-REFRESH');
        assert.equal(requests.length, count + 1);
        if (!baseline) {
          const badge = page.locator('[data-dsg-current-package]');
          assert.equal(await badge.textContent(),'TEST-REFRESH');
          assert.equal(await badge.getAttribute('title'),'Next test milestone');
          const refresh = async expected => {
            const previous = requests.length;
            await page.locator('[data-home-refresh]').click();
            await page.waitForSelector('[data-home-snapshot-loading="false"]',{state:'attached'});
            assert.equal(requests.length,previous+1);
            assert.equal(await page.locator(selector).textContent(),expected?'TEST-REFRESH':'UNKNOWN');
            assert.equal(await badge.textContent(),expected?'TEST-REFRESH':'Roadmap');
            assert.equal(await page.locator('[data-dsg-home-snapshot]').getAttribute('data-home-snapshot-state'),
              expected?'ready':'unavailable');
          };
          for (fault of ['utf8','unknown','duplicate','empty','negative','overflow','string','offline','wrongPercent','wrongTotal','swapped','missingCount','stringCount','badState']) {
            await refresh(false);
            if (fault==='utf8') {
              assert.notEqual(await page.locator('[data-home-latest-session]').textContent(),'UNKNOWN');
              assert.equal(await badge.getAttribute('title'),'Projection roadmap non disponibile');
            }
            const previousFault=fault;
            fault = undefined;
            await refresh(true);
            if(previousFault==='utf8')console.log('/ utf8 rejected and recovered');
          }
          const late = await page.evaluate(async () => {
            const badge = document.querySelector('[data-dsg-current-package]');
            let release;
            const old = window.DSG.readPackage(badge,()=>new Promise(resolve=>{release=resolve;}));
            const sample = id => ({currentPackage:id,summary:{total:1,active:1,completed:0,planned:0,percentCompleted:0},waves:[{items:[{id,status:'active'}]}]});
            await window.DSG.readPackage(badge,async()=>sample('TEST-REFRESH'));
            release(sample('LATE'));
            await old;
            return badge.textContent;
          });
          assert.equal(late,'TEST-REFRESH');
        }
      }
      assert.deepEqual(await page.evaluate(() => window.roadmapModes), requests.map(() => 'no-store'));
      console.log(path || '/', count, 'initial requests', requests.length, 'total');
      if (!baseline && !selector) {
        const cases = await page.evaluate(async () => {
          const read = window.DSG.initialRoadmap;
          let calls = 0;
          const fresh = async () => ++calls;
          const first = read('a', 'navigation', fresh);
          const second = read('a', 'page', fresh);
          const paired = first === second;
          const next = await read('a', 'page', fresh);
          const other = await read('b', 'navigation', fresh);
          const repeated = await read('b', 'navigation', fresh);
          const failed = await read('c', 'page', async () => { throw Error('offline'); })
            .catch(error => error.message);
          const retry = await read('c', 'navigation', fresh);
          return [paired, next, other, repeated, failed, retry];
        });
        assert.deepEqual(cases, [true, 2, 3, 4, 'offline', 5]);
        fault='utf8';
        await page.reload({waitUntil:'domcontentloaded'});
        await page.waitForFunction(()=>document.querySelector('[data-dsg-current-package]')?.title==='Projection roadmap non disponibile');
        assert.equal(requests.length,2);
        fault=undefined;
        await page.reload({waitUntil:'domcontentloaded'});
        await page.waitForFunction(pkg=>document.querySelector('[data-dsg-current-package]')?.textContent===pkg,pkg);
        assert.equal(requests.length,3);
        console.log(path,'utf8 rejected and recovered');
      }
      if (path && selector && !baseline) {
        for (fault of ['unknown','wrongPercent','utf8']) {
          const previous=requests.length;
          await page.reload({waitUntil:'domcontentloaded'});
          await page.waitForFunction(()=>{
            const badge=document.querySelector('[data-dsg-current-package]');
            return badge?.textContent==='Roadmap' && badge.title==='Projection roadmap non disponibile';
          });
          if (path==='roadmap/') await page.waitForSelector('[data-dsg-roadmap-ready="error"]');
          if (path==='architecture/') await page.waitForSelector('[data-architecture-state="unavailable"]');
          if (path==='documentation/') await page.waitForFunction(()=>
            document.querySelector('[data-doc-kpi-current-package]')?.textContent==='N/D');
          // A failed read is evicted immediately. A later subscriber can initiate a fresh GET.
          if (fault==='utf8') assert.ok(requests.length===previous+1 || requests.length===previous+2);
          else assert.equal(requests.length,previous+1);
          console.log(path,fault,'rejected');
        }
        fault=undefined;
        await page.reload({waitUntil:'domcontentloaded'});
        await page.waitForFunction(pkg=>document.querySelector('[data-dsg-current-package]')?.textContent===pkg,pkg);
        await page.waitForFunction(([sel,pkg])=>{
          const el=document.querySelector(sel);
          return sel==='[data-roadmap-waves]' ? !!el?.children.length : el?.textContent===pkg;
        },[selector,pkg]);
        console.log(path,'utf8 recovered');
      }
      await page.close();
    }
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
