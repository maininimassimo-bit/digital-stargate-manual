'use strict';
const {spawn}=require('node:child_process');
const path=require('node:path');
const child=spawn(process.execPath,[path.join(__dirname,'native_witness.cjs')],
  {windowsHide:true,stdio:['pipe','pipe','inherit']});
process.stdin.pipe(child.stdin);
child.stdout.pipe(process.stdout);
child.on('close',code=>{process.exitCode=code ?? 1;process.stdin.destroy();});
