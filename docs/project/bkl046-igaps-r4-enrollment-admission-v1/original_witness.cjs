'use strict';
const fs=require('node:fs');
const {execFileSync}=require('node:child_process');
const birth=execFileSync(process.argv[2],['-I','-B','-S',process.argv[3],String(process.pid)],
  {encoding:'utf8',windowsHide:true}).trim();
const pipe=fs.createWriteStream(null,{fd:3});
pipe.end(process.pid+' '+birth+'\n');
process.stdin.resume();
