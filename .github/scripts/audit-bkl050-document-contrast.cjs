'use strict';
// Screen visible glyph locations against their painted background, not antialiased edge colors.
const {chromium}=require('playwright');
const fs=require('node:fs');
const base=new URL(process.env.DSG_TEST_BASE_URL);
if(base.hostname!=='127.0.0.1'||!process.argv[2])throw Error('Loopback site and output path required');

function geometry(){
  const nodes=[...document.querySelectorAll('body *')], spans=[];
  for(const [id,el] of nodes.entries()){
    if(!el.getClientRects().length)continue;
    const style=getComputedStyle(el);
    if(style.visibility!=='visible')continue;
    const size=parseFloat(style.fontSize),bold=Number(style.fontWeight)>=700;
    const threshold=size>=24||bold&&size>=18.667?3:4.5;
    let opacity=1;
    for(let p=el;p;p=p.parentElement)opacity*=Number(getComputedStyle(p).opacity);
    if(!opacity)continue;
    for(const node of el.childNodes){
      if(node.nodeType!==3||!node.textContent.trim())continue;
      const range=document.createRange();
      range.selectNodeContents(node);
      for(const r of range.getClientRects()){
        const x=Math.max(0,Math.ceil(r.left)),y=Math.max(0,Math.ceil(r.top));
        const right=Math.min(innerWidth,Math.floor(r.right)),bottom=Math.min(innerHeight,Math.floor(r.bottom));
        if(right<=x||bottom<=y)continue;
        spans.push({id,article:!!el.closest('article'),active:!!el.closest('.md-sidebar--secondary .md-nav__link--active'),label:el.localName+'.'+el.classList[0],
          sample:node.textContent.trim().slice(0,35),threshold,opacity,
          color:style.webkitTextFillColor,box:[x,y,right,bottom]});
      }
    }
  }
  return spans;
}

async function measure({spans,normal,hidden}){
  async function pixels(data){
    const img=new Image();
    img.src='data:image/png;base64,'+data;
    await img.decode();
    const canvas=document.createElement('canvas');
    canvas.width=img.width;canvas.height=img.height;
    const ctx=canvas.getContext('2d');
    ctx.drawImage(img,0,0);
    return ctx.getImageData(0,0,img.width,img.height);
  }
  const a=await pixels(normal),b=await pixels(hidden);
  const nodes=[...document.querySelectorAll('body *')];
  const lum=rgb=>rgb.reduce((v,n,i)=>{
    const x=n/255;
    return v+[.2126,.7152,.0722][i]*(x<=.04045?x/12.92:((x+.055)/1.055)**2.4);
  },0);
  const output=[];
  for(const span of spans){
    const {box:[x,y,right,bottom],color,opacity,id}=span;
    const rgba=color.match(/[0-9.]+/g).map(Number);
    if(!/^rgba?\(/.test(color))throw Error(color);
    const alpha=opacity*(rgba[3]??1);
    let minimum=Infinity,background,count=0;
    for(let j=y;j<bottom;j++)for(let i=x;i<right;i++){
      const n=(j*a.width+i)*4;
      if(Math.max(...[0,1,2].map(k=>Math.abs(a.data[n+k]-b.data[n+k])))<5)continue;
      if(document.elementFromPoint(i+.5,j+.5)!==nodes[id])continue;
      const bg=[...b.data.slice(n,n+3)];
      const l1=lum(bg),l2=lum(bg.map((v,k)=>v*(1-alpha)+rgba[k]*alpha));
      const ratio=(Math.max(l1,l2)+.05)/(Math.min(l1,l2)+.05);
      if(ratio<minimum){minimum=ratio;background=bg;}
      count++;
    }
    if(count)output.push({...span,minimum,background,count});
  }
  return output;
}

(async()=>{
  const browser=await chromium.launch({channel:process.env.DSG_BROWSER_CHANNEL||undefined});
  const rows=[];
  try{
    for(const slug of ['collaudo-powerwalker-vevor','continuita-ups-avvisi-sms'])
    for(const width of [390,1440])for(const colorScheme of ['light','dark']){
      const page=await browser.newPage({viewport:{width,height:900},colorScheme,reducedMotion:'reduce'});
      await page.route('**/*',r=>new URL(r.request().url()).origin===base.origin?r.continue():r.abort());
      const response=await page.goto(new URL('operations/'+slug+'/',base).href);
      if(!response.ok())throw Error(String(response.status()));
      await page.waitForSelector('article .dsg-document-link');
      await page.addStyleTag({content:'* {scroll-behavior:auto!important;transition:none!important;animation:none!important}'});
      await page.evaluate(()=>document.fonts.ready);
      const seen=new Map();
      let activeMinimum=Infinity;
      const last=await page.evaluate(()=>document.documentElement.scrollHeight-innerHeight);
      for(let y=0;y<last+650;y+=650){
        await page.evaluate(y=>scrollTo(0,y),Math.min(y,last));
        await page.waitForTimeout(150);
        const spans=await page.evaluate(geometry);
        const normal=(await page.screenshot()).toString('base64');
        const style=await page.addStyleTag({content:'* {-webkit-text-fill-color:transparent!important;text-shadow:none!important}'});
        const hidden=(await page.screenshot()).toString('base64');
        await style.evaluate(el=>el.remove());
        const hits=await page.evaluate(measure,{spans,normal,hidden});
        for(const hit of hits)if(hit.active)activeMinimum=Math.min(activeMinimum,hit.minimum);
        for(const hit of hits)if(!seen.has(hit.id)||seen.get(hit.id).minimum>hit.minimum)seen.set(hit.id,hit);
      }
      const items=[...seen.values()];
      const article=items.filter(x=>x.article);
      const failures=items.filter(x=>x.minimum<x.threshold);
      if(article.length<50)throw Error('Insufficient article coverage');
      if(width===1440&&!Number.isFinite(activeMinimum))throw Error('Missing active index coverage');
      const row={slug,width,colorScheme,measured:items.length,article:article.length,activeMinimum,
        minimum:Math.min(...article.map(x=>x.minimum)),failures};
      rows.push(row);
      console.log(slug,width,colorScheme,items.length,article.length,row.minimum,failures.length);
      await page.close();
    }
    fs.writeFileSync(process.argv[2],JSON.stringify(rows,null,2));
    if(rows.some(r=>r.failures.length))process.exitCode=1;
  }finally{await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
