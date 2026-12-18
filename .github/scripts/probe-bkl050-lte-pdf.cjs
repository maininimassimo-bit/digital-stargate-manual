// Offline experiment. Write only to a new directory outside the checkout.
const fs=require('node:fs/promises'), path=require('node:path');
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
(async()=>{
  const site=path.resolve(process.argv[2],'operations/lte-manciano-2026-12-17');
  const output=path.resolve(process.argv[3]);
  const repo=path.resolve(__dirname,'../..');
  assert(path.relative(repo,output).startsWith('..'+path.sep));
  await fs.mkdir(output);
  const browser=await chromium.launch({channel:process.env.DSG_BROWSER_CHANNEL||undefined});
  try {
    const page=await browser.newPage({javaScriptEnabled:false});
    await page.route('**/*',r=>r.abort());
    for(const slug of ['audit-v11','relazione-v10','riepilogo-v10','profili']){
      const html=await fs.readFile(path.join(site,slug,'index.html'),'utf8');
      const body=await page.evaluate(({html,slug})=>{
        const doc=new DOMParser().parseFromString(html,'text/html');
        const main=doc.createElement('main');
        const cells=root=>JSON.stringify(Array.from(root.querySelectorAll('tbody tr'),tr=>
          Array.from(tr.cells,c=>c.textContent.trim())));
        const original=cells(doc.querySelector(slug==='profili'?'article':'[data-lte-transcript]'));
        const title=doc.querySelector('article h1');
        title.querySelector('.headerlink')?.remove();
        main.append(title);
        const note=doc.createElement('p');
        note.textContent='Prototipo locale · Studio LTE di Manciano del 17 dicembre 2026. Documento storico, non destinato all’uso operativo.';
        main.append(note);
        if(slug==='profili'){
          const details=doc.querySelectorAll('article details:has(table)');
          if(details.length!==19)throw Error('profiles');
          for(const el of doc.querySelectorAll('article .dsg-immersive-page > p,article .dsg-immersive-page > h2')){
            el.querySelector('.headerlink')?.remove();
            if(el.querySelector('a[href*=".pdf"]')||el.textContent.trim()==='Profili per sito')continue;
            for(const a of el.querySelectorAll('a'))a.href=new URL(a.getAttribute('href'),'https://maininimassimo-bit.github.io/digital-stargate-manual/operations/lte-manciano-2026-12-17/profili/').href;
            main.append(el);
          }
          for(const group of details){
            const h=doc.createElement('h2');
            h.className='profile';
            h.textContent=group.querySelector('summary').textContent;
            main.append(h,group.querySelector('p'));
            const table=group.querySelector('table');
            const rows=Array.from(table.tBodies[0].rows);
            if(rows.length!==81)throw Error('sample count');
            for(let i=0;i<81;i+=27){
              const part=table.cloneNode(true);
              part.tBodies[0].replaceChildren(...rows.slice(i,i+27));
              part.caption.textContent+=' · campioni '+(i+1)+'–'+(i+27);
              part.className='samples';
              if(i)part.classList.add('continued');
              main.append(part);
            }
          }
        }else{
          main.append(doc.querySelector('[data-lte-transcript]'));
          const h=doc.createElement('h2');
          h.textContent='Collegamenti del PDF';
          main.append(h,doc.querySelector('[data-lte-links]'));
        }
        for(const el of main.querySelectorAll('section,div'))el.replaceWith(...el.childNodes);
        for(const li of main.querySelectorAll('ol li,ul:not([data-lte-links]) li')){
          li.textContent=li.textContent.replace(/^(?:\d+\.|•)\s*/,'');
        }
        for(const el of main.querySelectorAll('ol,ul'))el.removeAttribute('style');
        for(const a of main.querySelectorAll('a'))if(!a.href.startsWith('https://'))throw Error('link');
        if(main.querySelector('script,img,iframe,form,object'))throw Error('unexpected content');
        if(cells(main)!==original)throw Error('table rows changed');
        return main.outerHTML;
      },{html,slug});
      const style=`@page{size:A3 landscape;margin:14mm}body{font:13pt/1.35 Arial;color:#162338}
        h1{font-size:19pt}h2{font-size:14pt}h3{font-size:12pt}h1,h2,h3,caption{break-after:avoid}
        .samples{table-layout:fixed}.samples td,.samples th{padding:1.6pt}.continued,.profile{break-before:page}tr,li{break-inside:avoid}
        table{width:100%;border-collapse:collapse;font-size:11pt;break-inside:avoid}
        th,td{padding:3pt;border:0.6pt solid #708090;text-align:left;overflow-wrap:anywhere}
        th{background:#edf3fa}caption{text-align:left;font-weight:bold;margin:5pt 0}
        a{color:#134676}ul,ol{padding-left:22pt}`;
      await page.setContent('<!doctype html><html lang="it-IT"><head><meta charset="utf-8"><title>Prova locale LTE - '+slug+'</title><style>'+style+'</style></head><body>'+body+'</body></html>');
      const file=path.join(output,slug);
      await fs.writeFile(file+'.txt',await page.locator('main').evaluate(el=>{
        el=el.cloneNode(true);
        for(const list of el.querySelectorAll('ol'))Array.from(list.children).forEach((li,i)=>li.prepend((i+1)+'. '));
        return el.textContent;
      }));
      const links=await page.locator('main a').evaluateAll(as=>as.map(a=>[a.href,a.textContent.trim()]));
      await fs.writeFile(file+'.json',JSON.stringify(links));
      const headings=await page.locator('main :is(h1,h2,h3,h4,h5,h6)').evaluateAll(nodes=>
        nodes.map(h=>[Number(h.tagName.slice(1)),h.textContent.trim()]));
      await fs.writeFile(file+'.headings.json',JSON.stringify(headings));
      await page.pdf({path:file+'.pdf',tagged:true,outline:true,preferCSSPageSize:true,printBackground:true});
      console.log(slug);
    }
  } finally {await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
