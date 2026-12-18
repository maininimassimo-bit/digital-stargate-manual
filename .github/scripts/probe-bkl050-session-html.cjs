const fs=require('node:fs/promises'),{chromium}=require('playwright');
(async()=>{
 const root=require('node:path').resolve(process.argv[2], 'session-reports')+'/',dir='session-ua-local/';
 await fs.mkdir(dir);
 const files=(await fs.readdir(root,{recursive:true})).filter(x=>x.replaceAll('\\','/').endsWith('report-sessione/index.html'));
 if(files.length!==27)throw Error('inventory');
 const browser=await chromium.launch({channel:process.env.DSG_BROWSER_CHANNEL||undefined,timeout:45000});
 try{
 const page=await browser.newPage({javaScriptEnabled:false});
 await page.route('**/*',r=>r.abort());
 for(const file of files){
 const id=file.replaceAll('\\','/').split('/')[2];
 if(!/^\d{4}-\d{2}-\d{2}_\d{4}-\d{2}-\d{2}$/.test(id))throw Error('session ID');
 const a=(await fs.readFile(root+file,'utf8')).split('<article')[1].split('</article>')[0];
 const body=a.slice(a.indexOf('<h1')).replace(/<a class="headerlink".*?<\/a>/g,'').trim().replace(/<\/div>$/,'');
 if(!body.startsWith('<h1')||!body.includes(id)||/<(script|img|a |iframe)/i.test(body))throw Error(id);
 await page.setContent('<!doctype html><html lang="it-IT"><head><meta charset="utf-8"><title>Prova locale - '+id+'</title><style>@page{size:A4;margin:16mm}body{font:11pt/1.35 Arial;color:#162338}h1{font-size:18pt}h2{font-size:14pt;break-after:avoid}table{width:100%;border-collapse:collapse}th,td{font-size:10pt;border-bottom:1px solid #788699;text-align:left;padding:3px}tr,li{break-inside:avoid}code{overflow-wrap:anywhere}ul{padding-left:18px}</style></head><body><main>'+body+'</main></body></html>');
 const text=await page.locator('main').textContent();
 await fs.writeFile(dir+id+'.txt',text);
 const headings=await page.locator('main :is(h1,h2,h3,h4,h5,h6)').evaluateAll(nodes=>
   nodes.map(h=>[Number(h.tagName.slice(1)),h.textContent.trim()]));
 await fs.writeFile(dir+id+'.headings.json',JSON.stringify(headings));
 await page.pdf({path:dir+id+'.pdf',tagged:true,outline:true,preferCSSPageSize:true});
 console.log(id)
 }
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
