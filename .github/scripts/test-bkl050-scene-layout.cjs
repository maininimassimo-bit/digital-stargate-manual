// Serve a partial document to expose layout changes before the first scene is parsed.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const http = require('node:http');
const path = require('node:path');
const {chromium, firefox, webkit} = require('playwright');
const root = fs.realpathSync(process.argv[2]);
const pages = ['index.html', 'status/index.html', 'analytics/index.html', 'project/index.html'];
const homeStyle = fs.readFileSync(path.join(root,'styles/enterprise-home.css'),'utf8')
  .replaceAll('\r\n','\n').replaceAll('../assets/images/osservatorio-hero.jpg','./assets/images/osservatorio-hero.jpg');
const marker = '<meta name="dsg-scene-layout"';
const scenes = JSON.parse(fs.readFileSync('overrides/main.html','utf8').match(/set scenes = (.+) %}/)[1]);
for (const [file,kind] of Object.entries(scenes)) {
  const name = file.replace(/\.md$/,'.html');
  if (process.argv.includes('--all-scenes') && !pages.includes(name)) pages.push(name);
  const built = fs.readFileSync(path.join(root,name), 'utf8');
  const embedded = built.replaceAll('\r\n','\n').split('</head>')[0]
    .includes('<style data-dsg-home-css>'+homeStyle+'</style>');
  assert.equal(embedded, file==='index.md', file);
  if (embedded) assert.doesNotMatch(built, /<link[^>]*enterprise-home\.css/);
  assert.doesNotMatch(built.split('</head>')[0], /https:\/\/fonts\.(googleapis|gstatic)\.com\//,file);
  assert.ok(built.split('</head>')[0].includes(marker+' content="'+kind+'">'),file);
  assert.ok(built.includes('data-dsg-scene-kind="'+kind+'"'),file);
}
let resume;
const server = http.createServer((req, res) => {
  const url = new URL(req.url, 'http://127.0.0.1');
  const name = url.pathname.slice(1);
  if (pages.includes(name)) {
    let html = fs.readFileSync(path.join(root, name), 'utf8');
    const scene = /data-dsg-scene-kind="[^"]+"/.test(html);
    assert.equal(scene, name !== 'project/index.html');
    assert.equal(html.includes(marker), scene);
    if (url.search === '?late') html = html.replace(/<meta name="dsg-scene-layout"[^>]*>/, '');
    const boundary = url.search === '?title'
      ? html.indexOf('<p class="dsg-hero__subtitle"')
      : html.indexOf('<div class="dsg-immersive-page"');
    assert.ok(boundary > html.indexOf('<div class="md-content"'));
    res.writeHead(200, {'Content-Type':'text/html; charset=utf-8'});
    resume = () => res.end(html.slice(boundary));
    res.write(html.slice(0, boundary));
    return;
  }
  if (name.endsWith('.css') && !name.includes('..') && !name.includes('\\')) {
    const file = fs.realpathSync(path.resolve(root, name));
    assert.ok(file.startsWith(root + path.sep));
    res.writeHead(200, {'Content-Type':'text/css'});
    res.end(fs.readFileSync(file));
    return;
  }
  res.writeHead(404).end();
});
async function geometry(page) {
  return page.evaluate(async () => {
    await new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)));
    const main = document.querySelector('.md-content').getBoundingClientRect();
    const sidebar = document.querySelector('.md-sidebar--primary');
    return [main.x,main.width,getComputedStyle(sidebar).display,
      getComputedStyle(document.querySelector('.md-content__inner')).paddingTop];
  });
}
async function homeGeometry(page) {
  return page.evaluate(async () => {
    await new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)));
    const bounds = selector => {
      const box = document.querySelector(selector)?.getBoundingClientRect();
      return box ? [box.x,box.y,box.width,box.height] : null;
    };
    return {title:bounds('#dsg-home-title'), scene:bounds('.dsg-hero--home > .dsg-scene'),
      content:bounds('.dsg-hero__content'), trust:bounds('.dsg-hero__trust')};
  });
}
(async () => {
  await new Promise(resolve => server.listen(0,'127.0.0.1',resolve));
  const base = 'http://127.0.0.1:' + server.address().port + '/';
  for (const engine of (process.argv.includes('--all') ? [chromium, firefox, webkit] : [chromium])) {
    const browser = await engine.launch(engine===chromium && process.env.DSG_BROWSER_CHANNEL ? {channel:process.env.DSG_BROWSER_CHANNEL} : {});
    try {
      for (const width of [1440,390]) {
        const page = await browser.newPage({viewport:{width,height:900}, serviceWorkers:'block'});
        if (engine===chromium) await page.addInitScript(() => {
          window.sceneShifts = [];
          new PerformanceObserver(list => {
            for (const entry of list.getEntries()) {
              if (!entry.hadRecentInput) window.sceneShifts.push(entry.value);
            }
          }).observe({type:'layout-shift', buffered:true});
        });
        await page.route('**/*', route => {
          const req = route.request();
          return req.url().startsWith(base) && ['document','stylesheet'].includes(req.resourceType())
            ? route.continue() : route.abort();
        });
        for (const name of pages) {
          for (const late of (width===1440 && name==='index.html' ? [true,false] : [false])) {
            await page.goto(base+name+(late?'?late':''), {waitUntil:'commit'});
            await page.waitForSelector('.md-content', {state:'attached'});
            await page.waitForFunction(() => [...document.querySelectorAll('link[rel="stylesheet"]')]
              .some(link => link.href.includes('immersive-portal.css') && link.sheet));
            await page.waitForFunction(() => [...document.querySelectorAll('link[rel="stylesheet"]')]
              .filter(link => new URL(link.href).origin===location.origin).every(link => link.sheet));
            const before = await geometry(page);
            resume();
            await page.waitForLoadState('domcontentloaded');
            const after = await geometry(page);
            console.log(JSON.stringify({engine:engine.name(),version:browser.version(),name,width,late,before,after}));
            if (late) {
              assert.ok(before[0] > after[0]);
              // The static body marker fixes padding even without scene metadata.
              assert.equal(before[3], '20px');
              assert.equal(before[3],after[3]);
            }
            else if (name==='project/index.html') assert.deepEqual(before.slice(0,3),after.slice(0,3));
            else assert.deepEqual(before,after);
            if (width===1440) assert.equal(after[2]==='none',name!=='project/index.html');
          }
        }
        for (const size of (width===390 ? [320,390,412,768] : [1024,1440])) {
          await page.setViewportSize({width:size,height:900});
          await page.goto(base+'index.html?title', {waitUntil:'commit'});
          await page.waitForSelector('#dsg-home-title');
          await page.waitForFunction(() => [...document.querySelectorAll('link[rel="stylesheet"]')]
            .filter(link => new URL(link.href).origin===location.origin).every(link => link.sheet));
          const partial = await homeGeometry(page);
          if (engine===chromium) await page.evaluate(() => { window.sceneShifts = []; });
          resume();
          await page.waitForLoadState('domcontentloaded');
          const final = await homeGeometry(page);
          assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),size,
            'Home overflow without scripts at '+size);
          const shifts = engine===chromium ? await page.evaluate(() =>
            new Promise(resolve => requestAnimationFrame(() => resolve(window.sceneShifts)))) : null;
          console.log(JSON.stringify({engine:engine.name(),size,partial,final,shifts}));
          if (engine===chromium) assert.deepEqual(shifts,[]);
          assert.equal(partial.scene,null);
          assert.deepEqual(partial.title,final.title);
          const {content,scene,trust} = final;
          assert.ok(scene[2]>0 && scene[3]>0);
          if (size<=960) assert.ok(scene[1]>=content[1]+content[3]);
          else assert.ok(scene[0]>=content[0]+content[2]);
          assert.ok(trust[1]>=scene[1]+scene[3]);
        }
        await page.close();
      }
    } finally { await browser.close(); }
  }
})().catch(err => {console.error(err); process.exitCode=1;}).finally(()=>server.close());
