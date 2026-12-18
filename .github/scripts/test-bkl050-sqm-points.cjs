const playwright=require('playwright');
const assert=require('node:assert/strict');
const base=process.env.DSG_TEST_BASE_URL;
const engine=process.env.DSG_ENGINE||'chromium';

(async()=>{
  const browser=await playwright[engine].launch({channel:process.env.DSG_BROWSER_CHANNEL||undefined});
  let missed=0;
  try {
    for(const width of [320,390,1440]){
      const page=await browser.newPage({viewport:{width,height:800},hasTouch:width<1000,reducedMotion:'reduce'});
      await page.route('**/*',r=>new URL(r.request().url()).origin===new URL(base).origin?r.continue():r.abort());
      await page.goto(base+'session-comparison/');
      await page.waitForSelector('[data-sky-point]');
      const result=await page.evaluate(async()=>{
        const points=[...document.querySelectorAll('[data-sky-point]')];
        const table=[...document.querySelectorAll('[data-sky-session]')];
        const out={points:points.length,centers:0,edges:0,wrong:0,empty:0,alternatives:0};
        for(const a of points){
          const plot=a.closest('.dsg-sky-plot');
          plot.scrollIntoView({block:'center',behavior:'instant'});
          const rect=a.getBoundingClientRect();
          plot.scrollLeft+=rect.x+rect.width/2-plot.getBoundingClientRect().x-plot.clientWidth/2;
          await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
          const dot=a.querySelector('circle:last-of-type');
          const matrix=dot.getScreenCTM();
          const href=a.getAttribute('href');
          if(table.some(t=>t.getAttribute('href')===href))out.alternatives++;
          for(let i=-1;i<32;i++){
            const angle=i*Math.PI/16,rad=i<0?0:4;
            const p=new DOMPoint(dot.cx.baseVal.value+rad*Math.cos(angle),dot.cy.baseVal.value+rad*Math.sin(angle)).matrixTransform(matrix);
            const hit=document.elementFromPoint(p.x,p.y)?.closest('[data-sky-point]');
            if(!hit)out.empty++;
            else if(hit!==a)out.wrong++;
            else if(i<0)out.centers++;
            else out.edges++;
          }
        }
        return out;
      });
      console.log(engine,width,JSON.stringify(result));
      // Exercise browser targeting independently of elementFromPoint.
      await page.evaluate(()=>{
        window.sampleClicks=[];
        document.addEventListener('click',event=>{
          event.preventDefault();
          window.sampleClicks.push(event.target.closest('[data-sky-point]')?.getAttribute('href')||null);
        },true);
      });
      const links=page.locator('[data-sky-point]');
      const expected=[];
      for(let i=0;i<result.points;i++){
        const point=await links.nth(i).evaluate(async a=>{
          const plot=a.closest('.dsg-sky-plot');
          const r=a.getBoundingClientRect();
          plot.scrollLeft+=r.x+r.width/2-plot.getBoundingClientRect().x-plot.clientWidth/2;
          await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
          const dot=a.querySelector('circle:last-of-type');
          const pos=new DOMPoint(dot.cx.baseVal.value,dot.cy.baseVal.value).matrixTransform(dot.getScreenCTM());
          return {x:pos.x,y:pos.y,href:a.getAttribute('href')};
        });
        expected.push(point.href);
        if(width<1000) await page.touchscreen.tap(point.x,point.y);
        else await page.mouse.click(point.x,point.y);
      }
      assert.deepEqual(await page.evaluate(()=>window.sampleClicks),expected);
      console.log(engine,width,'activations',expected.length);
      assert(result.points>0 && result.alternatives===result.points);
      missed+=result.wrong+result.empty;
      if(width===320){
        await page.goto(base+'status/');
        const inline=await page.locator('[data-dsg-page="status/index.md"] > p > a[href*="scientific-platform"]').evaluate(a=>{
          const b=a.previousElementSibling;
          const r=a.getBoundingClientRect();
          const gaps=Array.from(b.getClientRects(),q=>Math.hypot(
            Math.max(0,q.left-r.x-r.width/2,r.x+r.width/2-q.right),
            Math.max(0,q.top-r.y-r.height/2,r.y+r.height/2-q.bottom)));
          return {lines:gaps.length,minGap:Math.min(...gaps),display:getComputedStyle(a).display,
            inline:a.previousSibling?.nodeType===3 && a.nextSibling?.nodeType===3};
        });
        console.log(engine,'status',JSON.stringify(inline));
        assert(inline.inline && inline.display==='inline');
      }
      await page.close();
    }
  }finally{await browser.close();}
  assert.equal(missed,0,'Unexpected session or no point under marker');
})().catch(err=>{console.error(err);process.exitCode=1;});
