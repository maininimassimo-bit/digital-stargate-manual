'use strict';

const assert=require('node:assert/strict');
const {once}=require('node:events');
const {createStorageProtocol}=require('./storage_wire.cjs');
const {connect}=require('./lease_channel.cjs');
const {createStorage}=require('./storage.cjs');

const max=1048576;

async function response(stream,frame) {
  if (!stream.write(frame+'\n','ascii')) await once(stream,'drain');
}

// Supply only from the launcher's authenticated channel. Never read a binding
// from the process submitting requests on input.
async function serve({input,output,launchContext}) {
  const {config,root,kit}=launchContext;
  const native=config.binding.nativePeer;
  assert(native && native.pid===process.ppid,'IGAPS_ENDPOINT_WRONG_PARENT');
  const channel=connect(config);
  try {
    const storage=createStorage({root,kit,admission:config.binding,verifyCurrent:channel.verifyCurrent});
    const handle=createStorageProtocol(storage,config.binding);
    let tail=Buffer.alloc(0);
    for await (const bytes of input) {
      let start=0;
      while (start<bytes.length) {
        const newline=bytes.indexOf(10,start);
        const end=newline<0 ? bytes.length : newline;
        const segment=bytes.subarray(start,end);
        assert(tail.length+segment.length<=max,'IGAPS_ENDPOINT_FRAME_LIMIT');
        tail=Buffer.concat([tail,segment]);
        if (newline<0) break;
        assert(tail.every(byte=>byte>=32&&byte<=126),'IGAPS_ENDPOINT_ASCII');
        await response(output,handle(tail.toString('ascii')));
        tail=Buffer.alloc(0);
        start=end+1;
      }
    }
    assert(tail.length===0,'IGAPS_ENDPOINT_PARTIAL_FRAME');
  } finally {
    channel.close();
  }
}
module.exports={serve};
