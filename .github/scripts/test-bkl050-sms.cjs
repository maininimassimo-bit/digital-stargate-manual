'use strict';
const assert=require('node:assert/strict');
const pw=require('playwright');
const base=new URL(process.env.DSG_TEST_BASE_URL);
assert.equal(base.hostname,'127.0.0.1');
(async()=>{
  const engine=process.env.DSG_ENGINE||'chromium';
  const browser=await pw[engine].launch(engine==='chromium'?{channel:process.env.DSG_BROWSER_CHANNEL}:{});
  try{
    const documents=[
      {slug:'continuita-ups-avvisi-sms',sections:6,cells:[21,6,2,3,6,10],count:11},
      {slug:'collaudo-powerwalker-vevor',sections:5,cells:[5,45,15],count:4}
    ];
    for(const chapter of ['04-impianto-elettrico','22-inventario-asset-management','35-schemi-elettrici-cablaggi']){
      for(const width of [320,1280]){
        const page=await browser.newPage({viewport:{width,height:800},reducedMotion:'reduce'});
        await page.route('**/*',r=>new URL(r.request().url()).origin===base.origin?r.continue():r.abort());
        const url=new URL('chapters/'+chapter+'/',base).href;
        for(const doc of documents){
          if(chapter.startsWith('22-') && doc.sections===5)continue;
          await page.goto(url);
          const article=page.locator('article.md-content__inner');
          const file=doc.sections===6?'DSG-Notifiche-SMS.pdf':'DSG-Collaudo-PowerWalker-VEVOR.pdf';
          const pdf=article.locator('a[href$="/assets/'+file+'"]');
          const html=article.locator('a[href$="/operations/'+doc.slug+'/"]');
          assert.equal(await pdf.count(),1);
          assert.equal(await html.count(),1);
          await pdf.focus();
          await page.keyboard.press('Tab');
          assert(await html.evaluate(a=>a===document.activeElement),chapter+' Tab to '+doc.slug);
          await page.keyboard.press('Shift+Tab');
          assert(await pdf.evaluate(a=>a===document.activeElement),chapter+' Shift+Tab to '+file);
          assert.match(await pdf.innerText(),/PDF/);
          assert.match(await html.innerText(),/HTML/);
          await page.keyboard.press('Tab');
          await Promise.all([page.waitForURL(new URL('operations/'+doc.slug+'/',base).href,{timeout:8000}),page.keyboard.press('Enter')]);
          await page.locator('article a[download]').waitFor();
          console.log(engine,width,chapter,doc.slug,'PASS chapter pair');
        }
        await page.close();
      }
    }
    for(const doc of documents)for(const width of [320,1280]){
      const page=await browser.newPage({viewport:{width,height:800}});
      await page.route('**/*',r=>new URL(r.request().url()).origin===base.origin?r.continue():r.abort());
      const response=await page.goto(new URL('operations/'+doc.slug+'/',base).href);
      assert.equal(response.status(),200);
      const article=page.locator('article.md-content__inner');
      assert.equal(await article.locator('h2').count(),doc.sections);
      assert.equal(await article.locator('table').count(),doc.cells.length);
      const result=await article.evaluate(node=>{
        const tables=[...node.querySelectorAll('table')];
        return {overflow:document.documentElement.scrollWidth-innerWidth,
          cells:tables.map(t=>t.querySelectorAll('td').length),
          valid:tables.every(t=>t.caption?.innerText.trim() &&
            [...t.querySelectorAll('th')].every(h=>h.innerText.trim()===h.textContent.trim()) &&
            [...t.tHead.rows[0].cells].every(c=>c.scope==='col') &&
            [...t.tBodies[0].rows].every(row=>row.cells[0].scope==='row' &&
              row.cells.length===t.tHead.rows[0].cells.length))};
      });
      console.log(width,result);
      assert(result.overflow<=1 && result.valid);
      assert.deepEqual(result.cells,doc.cells);
      const links=article.locator('a[href^="https://"],a[href$=".pdf"],a[download]');
      assert.equal(await links.count(),doc.count);
      assert(await links.evaluateAll(items=>items.every(a=>a.getAttribute('tabindex')==='0')));
      for(const colorScheme of ['light','dark']){
        await page.emulateMedia({colorScheme});
        await page.waitForFunction(scheme=>document.body.dataset.mdColorScheme===scheme,
          colorScheme==='dark'?'slate':'default',{timeout:5000});
        assert(await links.evaluateAll(items=>items.every(a=>getComputedStyle(a).textDecorationLine.includes('underline'))));
      }
      if(width===1280){
        await page.evaluate(()=>window.scrollTo(0,650));
        await page.waitForFunction(()=>[...document.querySelectorAll('.md-sidebar--secondary .md-nav__link--active')]
          .some(a=>a.getBoundingClientRect().width>0 && getComputedStyle(a).color==='rgb(128, 182, 255)'),
          null,{timeout:5000});
      }
      await links.first().focus();
      await page.keyboard.press('Shift+Tab');
      await page.keyboard.press('Tab');
      assert(await links.first().evaluate(a=>a===document.activeElement));
      for(let i=0;i<doc.count;i++){
        if(i>0){
          for(let j=0;j<60;j++){
            await page.keyboard.press('Tab');
            if(await links.nth(i).evaluate(a=>a===document.activeElement))break;
          }
        }
        const visible=await links.nth(i).evaluate(async a=>{
          await new Promise(resolve=>setTimeout(resolve,500));
          const parts=[...a.getClientRects()].filter(r=>r.width && r.height);
          return document.activeElement===a && parts.length>0 && parts.every(r=>
            [[0.5,0.5],[0.05,0.05],[0.95,0.95]].every(([x,y])=>
              a.contains(document.elementFromPoint(r.left+x*r.width,r.top+y*r.height))));
        });
        assert(visible,doc.slug+' keyboard visibility '+(i+1));
      }
      if(doc.slug==='collaudo-powerwalker-vevor'){
        const guide=article.locator('a[href^="https://files.plytix.com/"]');
        assert.equal(await guide.count(),1);
        assert.equal(await guide.getAttribute('href'),'https://files.plytix.com/api/v1.1/file/public_files/pim/assets/18/55/4e/5e/5e4e551814d5697e060409a6/texts/cf/1b/21/60/60211bcf8b7735310dcf8599/PowerWalker_VFI_AT_(1-3KVA)_Quick-Guide_EN.pdf#page=7');
        assert.match(await guide.textContent(),/PDF in inglese, pagina 7/);
        assert.equal(await article.locator('a[href*="ua.powerwalker.com"]').count(),0);
      }
      {
        const name=doc.sections===6?'DSG-Verbale-SMS.txt':'DSG-Verbale-PowerWalker-VEVOR.txt';
        assert.equal(await links.last().getAttribute('download'),name);
        const pending=page.waitForEvent('download',{timeout:10000});
        await page.keyboard.press('Enter');
        const file=await pending;
        assert.equal(file.suggestedFilename(),name);
        const fs=require('node:fs');
        assert.deepEqual(fs.readFileSync(await file.path()),fs.readFileSync('docs/assets/'+file.suggestedFilename()));
      }
      console.log(engine,width,doc.slug,'PASS keyboard and download');
      await page.close();
    }
  }finally{await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
