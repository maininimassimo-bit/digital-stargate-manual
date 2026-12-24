// Offline experiment. Write only to a new directory outside the checkout.
const fs=require('node:fs/promises'), path=require('node:path');
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
(async()=>{
  const site=path.resolve(process.argv[2],'operations');
  const output=path.resolve(process.argv[3]);
  const repo=path.resolve(__dirname,'../..');
  assert(path.relative(repo,output).startsWith('..'+path.sep));
  await fs.mkdir(output);
  const browser=await chromium.launch({channel:process.env.DSG_BROWSER_CHANNEL||undefined});
  try {
    const page=await browser.newPage({javaScriptEnabled:false});
    await page.route('**/*',r=>r.abort());
    for(const slug of ['collaudo-powerwalker-vevor','continuita-ups-avvisi-sms']){
      const html=await fs.readFile(path.join(site,slug,'index.html'),'utf8');
      const body=await page.evaluate(({html,slug})=>{
        const doc=new DOMParser().parseFromString(html,'text/html');
        const main=doc.querySelector('article .dsg-immersive-page');
        if(!main||main.querySelector('script,img,iframe,form,object'))throw Error('unexpected content');
        const ups=slug==='collaudo-powerwalker-vevor';
        if(main.querySelectorAll('h2').length!==(ups?5:6)||main.querySelectorAll('td').length!==(ups?65:48))
          throw Error('Review changed document');
        for(const link of main.querySelectorAll('.headerlink'))link.remove();
        for(const el of main.querySelectorAll('div[data-static-scroll]'))el.replaceWith(...el.childNodes);
        for(const a of main.querySelectorAll('a')){
          a.href=new URL(a.getAttribute('href'),'https://maininimassimo-bit.github.io/digital-stargate-manual/operations/'+slug+'/').href;
          if(!a.href.startsWith('https://'))throw Error('link');
        }
        const blanks=[...main.querySelectorAll('td')].filter(cell=>!cell.textContent.trim());
        if(blanks.length!==(ups?60:0))throw Error('Unexpected blank fields');
        if(ups){
          // Keep the command together. PDFium can treat a line-final hyphen as discretionary.
          const command = 'Get-Process';
          const paragraph = [...main.querySelectorAll('p')].find(p=>p.textContent.includes(command));
          const node = [...paragraph.childNodes].find(n=>n.nodeType===3 && n.data.includes(command));
          const parts = node.data.split(command);
          if(parts.length!==2)throw Error('Review PowerShell command');
          const token = doc.createElement('span');
          token.style.whiteSpace='nowrap';
          token.textContent=command;
          node.replaceWith(parts[0],token,parts[1]);
          for(const cell of blanks)cell.textContent='\u2014';
          const note=doc.createElement('p');
          note.textContent='Il trattino lungo indica un campo da compilare.';
          main.querySelector('h2:last-of-type').after(note);
        }
        const note=doc.createElement('p');
        note.className='notice';
        note.textContent='Prototipo locale per verifica di accessibilità. Uso operativo escluso.';
        main.querySelector('h1').after(note);
        return main.innerHTML;
      },{html,slug});
      const style=`@page{size:A4;margin:15mm 16mm}
        body{font:11.5pt/1.29 Arial;color:#142d44;margin:0}
        h1{font-size:20pt;margin:0 0 5pt}h2{font-size:16pt;margin:0 0 9pt;border-bottom:2pt solid #00665e;padding-bottom:4pt}
        h2~h2{break-before:page}h3{font-size:12pt;color:#005e57;margin:10pt 0 3pt}
        h1,h2,h3,caption{break-after:avoid}p,ul,ol{margin:3pt 0 5pt}
        .notice{color:#853509;font-weight:bold}a{color:#004e82}
        table{width:100%;border-collapse:collapse;font-size:10pt;margin:7pt 0;break-inside:avoid}
        caption{text-align:left;color:#005e57;font-size:12pt;font-weight:bold;padding-bottom:4pt}
        th,td{border:0.6pt solid #849aa6;padding:2pt 4pt;text-align:left}
        th{background:#e5f3f1}thead th{background:#16334b;color:white}`;
      await page.setContent(`<!doctype html><html lang="it-IT"><head><meta charset="utf-8">
        <title>Prova locale UPS - ${slug}</title><style>${style}</style></head>
        <body><main>${body}</main></body></html>`);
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
