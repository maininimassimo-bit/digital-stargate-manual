const assert = require('node:assert/strict');
const engine = process.env.DSG_ENGINE || 'chromium';
const base = process.env.DSG_TEST_BASE_URL || 'http://127.0.0.1:8766/';
(async () => {
  const browser = await require('playwright')[engine].launch({channel:process.env.DSG_BROWSER_CHANNEL || undefined});
  try {
    const page = await browser.newPage({viewport:{width:320,height:800}});
    const errors = [];
    page.on('pageerror',err=>errors.push(err.message));
    await page.route('**/*',r=>r.request().method()==='GET' && r.request().url().startsWith(base) ? r.continue() : r.abort());
    await page.goto(base+'session-reports/');
    const table = page.getByRole('table',{name:'Report delle sessioni',exact:true});
    await table.waitFor();
    assert.equal(await table.getByRole('columnheader').count(),5);
    const links = await table.getByRole('link',{name:/^Apri report HTML sessione /}).evaluateAll(nodes=>
      nodes.map(n=>[n.href,n.getAttribute('aria-label').split(' ').at(-1)]));
    assert(links.length);
    const wrap = page.getByRole('region',{name:/Scorrimento orizzontale dei report/});
    const note = page.locator('[data-session-format-note] + p a');
    const entries = table.getByRole('link');
    const count = await entries.count();
    assert(count >= links.length);
    const traverse = async start => {
      for (const key of ['Tab','Shift+Tab']) {
        for (let step=0; step<count; step++) {
          const index = key==='Tab' ? step : count-2-step;
          await page.keyboard.press(key);
          const expected = index<0 ? start : entries.nth(index);
          await page.waitForFunction(el=>{
            if (el!==document.activeElement) return false;
            const b=el.getBoundingClientRect();
            if (el.matches('a') && (b.left<0 || b.right>innerWidth)) return false;
            const y=(Math.max(b.top,0)+Math.min(b.bottom,innerHeight))/2;
            return el.contains(document.elementFromPoint(b.x+b.width/2,y));
          },await expected.elementHandle(),{timeout:3000}).catch(async err=>{
            console.log(engine,key,index,await expected.evaluate(el=>{
              const b=el.getBoundingClientRect();
              return [el===document.activeElement,b.x,b.y,b.width,b.height,
                document.elementFromPoint(b.x+b.width/2,b.y+b.height/2)?.className];
            }));
            throw err;
          });
        }
      }
    };
    const narrow = async () => {
      await wrap.waitFor();
      assert.equal(await page.locator('article [data-static-scroll]').count(),0);
      assert(await wrap.evaluate(el=>el.tabIndex===0 && el.scrollWidth>el.clientWidth));
      await note.focus();
      await page.keyboard.press('Tab');
      assert(await wrap.evaluate(el=>document.activeElement===el));
      await page.keyboard.press('ArrowRight');
      await page.waitForFunction(()=>document.querySelector('[data-session-index]').closest('[role=region]').scrollLeft>0);
      await page.keyboard.press('ArrowLeft');
      await page.waitForFunction(()=>document.querySelector('[data-session-index]').closest('[role=region]').scrollLeft===0);
      await traverse(wrap);
      await page.keyboard.press('Shift+Tab');
      assert(await note.evaluate(el=>document.activeElement===el));
    };
    await narrow();
    await page.setViewportSize({width:1440,height:900});
    await wrap.waitFor({state:'detached'});
    assert(await table.evaluate(el=>!el.closest('.md-typeset__scrollwrap').hasAttribute('tabindex')));
    await note.focus();
    await traverse(note);
    await page.setViewportSize({width:320,height:800});
    await narrow();
    const targets=process.env.DSG_ALL_REPORTS==='1'?links:[links[0],links.at(-1)];
    const cdp=engine==='chromium'?await page.context().newCDPSession(page):null;
    for (const [url,id] of targets) {
      assert(url.startsWith(base+'session-reports/'));
      await page.goto(url);
      const trail=page.getByRole('navigation',{name:'Percorso pagina',exact:true});
      assert.equal(await trail.count(),1);
      assert.equal(await trail.getByRole('link',{name:'Home',exact:true}).evaluate(el=>el.href),base);
      assert.equal(await trail.locator('[aria-current="page"]').textContent(),'Report sessione '+id);
      const kpi=page.getByRole('table',{name:'KPI della sessione '+id,exact:true});
      await kpi.waitFor();
      assert.deepEqual(await kpi.getByRole('columnheader').allTextContents(),['KPI','Valore']);
      const headers=await kpi.getByRole('rowheader').allTextContents();
      assert(headers.includes('Pose LIGHT avviate') && headers.includes('RMS totale'));
      assert.equal(await kpi.getByRole('cell').count(),headers.length);
      if (cdp) {
        const {nodes}=await cdp.send('Accessibility.getFullAXTree');
        const names=role=>nodes.filter(n=>!n.ignored && n.role.value===role).map(n=>n.name.value);
        assert(names('table').includes('KPI della sessione '+id));
        // CDP returns a flat list. Follow child IDs so inline code stays in reading order.
        const byId = new Map(nodes.map(node => [node.nodeId, node]));
        const read = node => {
          if (!node.ignored && node.role.value === 'StaticText') return node.name.value;
          return (node.childIds || []).map(child => read(byId.get(child))).join('');
        };
        const compact = text => text.replace(/\s+/gu, '');
        const accessible = compact(read(nodes[0]));
        const blocks = await page.locator('article :is(h1,h2,p,li)').evaluateAll(elements => elements
          .filter(el => !el.closest('nav,.dsg-breadcrumb'))
          .map(el => el.textContent.replace(/¶$/, '').trim()).filter(Boolean));
        assert(blocks.length && blocks[0].includes(id), id);
        let cursor = 0;
        for (const block of blocks) {
          const value = compact(block);
          const position = accessible.indexOf(value, cursor);
          assert(position >= 0, id + ' missing or out of order: ' + block.slice(0, 60));
          cursor = position + value.length;
        }
        // Compare rendered labels including CSS text transformations.
        for (const role of ['columnheader','rowheader','cell']) {
          assert.deepEqual(names(role),await kpi.getByRole(role).allInnerTexts());
        }
      }
    }
    assert.deepEqual(errors,[]);
    console.log(engine,count,'index links in both directions,',links.length,'reports, narrow/wide/narrow and',targets.length,'KPI tables PASS');
  } finally {await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
