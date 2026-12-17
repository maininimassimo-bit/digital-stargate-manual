'use strict';
const vm=require('node:vm');
const FILE='O:/dsg-shared-runtime-v3/calibration-pair-operation-design-20261115-r3/project/tools/scientific_transients/strict_passive_json.jsh';
const SHA='4e6bd49fa089c19e4c4688d0e2c11eab96503b7534fb40e9f2873e6e7cd04897';
function makeParser(readRaw,crypto){
 const raw=Buffer.from(readRaw(FILE));
 if(crypto.createHash('sha256').update(raw).digest('hex')!==SHA)throw Error('API_PROBE_EXACT_PASSIVE_PARSER_SOURCE');
 const parser=vm.runInThisContext('(function(){'+raw.toString('utf8')+'\nreturn parseStrictPassiveAsciiJson;})()',{filename:FILE});
 const parse=bytes=>{
  if(!(bytes instanceof Uint8Array)||Object.getPrototypeOf(bytes)!==Uint8Array.prototype||bytes.length===0||bytes.length>131072)throw Error('API_PROBE_PASSIVE_RESPONSE_BOUND');
  return parser(bytes,{maxBytes:1048576,checkBudget:null},'CALIBRATION_PATH_VALUES_512_V1');
 };
 Object.defineProperty(parse,'sourcePin',{value:Object.freeze({path:FILE,sha256:SHA,byteLength:raw.length}),enumerable:true,writable:false});
 return parse;
}
module.exports={makeParser};
