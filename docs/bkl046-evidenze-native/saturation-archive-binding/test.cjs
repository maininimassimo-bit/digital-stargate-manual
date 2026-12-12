'use strict';

const fs=require('node:fs');
const {compileFunction}=require('node:vm');
const source=fs.readFileSync(process.argv[3],'utf8');
const runner=compileFunction(source+'\n'+fs.readFileSync(process.argv[4],'utf8'),
  ['require','module','process'],{filename:process.argv[3]});
runner(require,{exports:{}},process);