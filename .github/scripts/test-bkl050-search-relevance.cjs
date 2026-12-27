// Synthetic retrieval tasks. No result or external destination is opened.
const assert = require('node:assert/strict');
const playwright = require('playwright');
const engine = process.env.DSG_ENGINE || 'chromium';
const base = process.env.DSG_TEST_BASE_URL;
const tasks = [["avvio osservatorio","chapters/16-sop-avvio/"],
  ["emergenze","chapters/18-emergenze-recovery/"],
  ["manutenzione preventiva","chapters/19-manutenzione-preventiva/"],
  ["backup disaster recovery","chapters/21-backup-disaster-recovery/"],
  ["stato osservatorio","status/"],
  ["report delle sessioni","session-reports/"],
  ["catalogo sessioni","scientific-session-catalog/"],
  ["connettività LTE","operations/lte-manciano-2026-12-17/"],
  ["pianificazione osservazioni","observation-planner/"],
  ["galleria immagini","scientific-image-gallery/"],
  ["mappa del portale","portal-map/"],
  ["roadmap","roadmap/"],
  ["Observatory Status","status/"],
  ["Observation Planner","observation-planner/"],
  ["Scientific Image Gallery","scientific-image-gallery/"],
  ["emergenza e ripristino","chapters/18-emergenze-recovery/"]];
const exploratory = [["procedure operative standard","chapters/16-sop-avvio/"],
  ["ripristino","chapters/18-emergenze-recovery/"],
  ["telemetria","status/"],
  ["planner osservativo","observation-planner/"],
  ["immagini astronomiche","scientific-image-gallery/"],
  ["report sessioni","session-reports/"],
  ["manutenzione","chapters/19-manutenzione-preventiva/"],
  ["mappa portale","portal-map/"],
  ["telemetria osservatorio","status/"],
  ["telemetria EAGLE","status/"],
  ["telemetria AllSky","status/"],
  ["telemetria meteo","status/"],
  ["telemetria cupola","status/"],
  ["telemetria montatura","status/"],
  ["telemetria BKL-043","architecture/validation/BKL-043-F3-EXACT-PILOT-AUTHORIZATION-DECISION-2026-09-24/"],
  ["telemetria architettura","architecture/warehouse/"],
  ["telemetria relay","architecture/validation/BKL-042-F7-V3-DEPLOYMENT-EVIDENCE-2026-09-24/"],
  ["backup Allsky","operations/allsky-configuration-backup/"],
  ["Allsky Pocket","operations/allsky-pocket-pwa/"],
  ["sistema Allsky","chapters/27-sistema-allsky/"],
  ["pannelli Allsky","operations/allsky-live-panels/"],
  ["privacy Allsky","operations/allsky-manciano-privacy/"],
  ["EAGLE Health Persistence","architecture/telemetry/BKL-030-G6-EAGLE-Health-History-Persistence-Design/"],
  ["EAGLE Health","status/"]];

(async () => {
  const browser = await playwright[engine].launch(engine==='chromium' && process.env.DSG_BROWSER_CHANNEL
    ? {channel:process.env.DSG_BROWSER_CHANNEL} : {});
  try {
    const page = await browser.newPage({viewport:{width:1440,height:900},serviceWorkers:'block'});
    await page.route('**/*', r=>r.request().method()==='GET' && r.request().url().startsWith(base)
      ? r.continue() : r.abort());
    const fullIndex = process.env.DSG_SEARCH_FULL_RANK === '1';
    // Optional diagnostic for Material's grouped worker replies. Keep DOM gates independent.
    if (fullIndex) await page.addInitScript(() => {
      window.Worker = class extends window.Worker {
        constructor(...args) {
          super(...args);
          if (!String(args[0]).includes('search')) return;
          this.addEventListener('message', ({data}) => {
            if (data.type !== 3 || !Array.isArray(data.data?.items)) return;
            window.dsgTestSearchPaths = data.data.items.map(group => group[0].location.split('#')[0]);
          });
        }
      };
    });
    const started = Date.now();
    const diagnostics = { indexStatus: [], indexFinished: 0, indexFailed: 0, pageErrors: 0 };
    const indexUrl = new URL('search/search_index.json', base);
    const isIndex = url => url.split('?')[0] === indexUrl.href;
    page.on('response', r => { if (isIndex(r.url())) diagnostics.indexStatus.push(r.status()); });
    page.on('requestfinished', r => { if (isIndex(r.url())) {
      diagnostics.indexFinished++;
      diagnostics.indexFinishedMs = Date.now() - started;
    } });
    page.on('requestfailed', r => { if (isIndex(r.url())) diagnostics.indexFailed++; });
    page.on('pageerror', () => { diagnostics.pageErrors++; });
    page.on('console', message => {
      if (message.type() !== 'warning') return;
      if (message.text().startsWith('Invalid query:')) diagnostics.invalidQuery = true;
      const kind = /^(RangeError|TypeError|SyntaxError|ReferenceError):/.exec(message.text());
      if (kind) diagnostics.warningKind = kind[1];
    });
    await page.goto(base);
    await page.locator('[data-dsg-search]').click();
    const input = page.locator('.md-search__input');
    const results = page.locator('.md-search-result__link');
    const ranks = [];
    for (const [query,target] of [...tasks,...exploratory]) {
      await input.fill('dsgimpossibilezzzxq123456');
      await results.first().waitFor({state:'detached',timeout:10000});
      if (fullIndex) await page.evaluate(() => { window.dsgTestSearchPaths = []; });
      await input.fill(query);
      const entered = Date.now();
      if (!ranks.length) diagnostics.firstInputMs = entered - started;
      try {
        await results.first().waitFor({state:'visible',timeout:15000});
      } catch (error) {
        diagnostics.waitedMs = Date.now() - entered;
        diagnostics.links = await results.count().catch(() => null);
        console.error(JSON.stringify({ engine, query, ...diagnostics }));
        throw error;
      }
      const paths = await results.evaluateAll((els,base) => [...new Set(els.map(e=>{
        if (!e.href.startsWith(base)) throw Error('Unexpected search origin');
        return e.href.slice(base.length).split(/[?#]/)[0];
      }))],base);
      const row = {query,target,rank:paths.indexOf(target)+1 || null,first:paths[0]};
      row.renderedDocuments = paths.length;
      row.elapsedMs = Date.now() - entered;
      if (fullIndex) {
        const all = await page.evaluate(() => window.dsgTestSearchPaths);
        assert.deepEqual(all.slice(0,paths.length), paths, query);
        row.totalDocuments = all.length;
        row.fullRank = all.indexOf(target)+1 || null;
      }
      ranks.push(row);
    }
    console.log(JSON.stringify({engine,version:browser.version(),diagnostics,ranks}));
    if (process.env.DSG_SEARCH_BASELINE !== '1') {
      for (const row of ranks.slice(0,tasks.length)) assert.equal(row.rank,1,row.query);
      for (const query of ['telemetria EAGLE','telemetria cupola','telemetria montatura',
        'telemetria architettura','telemetria relay','EAGLE Health Persistence',
        'backup Allsky','Allsky Pocket','sistema Allsky','pannelli Allsky','privacy Allsky']) {
        assert.equal(ranks.find(row=>row.query===query).rank,1,query);
      }
      for (const query of ['telemetria','telemetria meteo','telemetria AllSky']) {
        const {rank} = ranks.find(row=>row.query===query);
        assert(rank && rank<=3,query);
      }
    }
  } finally { await browser.close(); }
})().catch(err=>{console.error(err);process.exitCode=1;});
