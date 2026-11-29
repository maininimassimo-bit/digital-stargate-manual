'use strict';

const assert = require('node:assert/strict');
const {once} = require('node:events');
const {createApertureCustody} = require('./aperture_store.cjs');
const max = 131072;

async function serveAperturePipe({input,output,config}) {
  const answer = createApertureCustody(config);
  let tail = Buffer.alloc(0), sealed = false;
  for await(const bytes of input) {
    let start=0;
    while(start<bytes.length) {
      const newline=bytes.indexOf(10,start);
      const end=newline<0 ? bytes.length : newline;
      assert(!sealed && tail.length+end-start <= max,'IGAPS_APPIPE_FRAME');
      tail=Buffer.concat([tail,bytes.subarray(start,end)]);
      if(newline<0) break;
      assert(tail.every(value=>value>=32 && value<=126),'IGAPS_APPIPE_ASCII');
      const line=tail.toString('ascii');
      const reply=answer(line);
      sealed=JSON.parse(line).action==='SEAL';
      if(!output.write(reply+'\n','ascii')) await once(output,'drain');
      tail=Buffer.alloc(0);
      start=end+1;
    }
  }
  assert(sealed && tail.length===0,'IGAPS_APPIPE_INCOMPLETE');
}

module.exports={serveAperturePipe};