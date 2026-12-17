#engine v8
"use strict";

// Template for an admitted no-data witness. The launcher supplies the fixed envelope.
function sendDecamPipeWitness(endpoint, frame) {
   if (typeof endpoint!=="string" ||
       !/^\\\\\.\\pipe\\BKL046-MARS-PIPE-[0-9a-f]{32}$/.test(endpoint) ||
       typeof frame!=="string" || !/^[\x20-\x7e]{1,2048}$/.test(frame))
      throw Error("DECAM_PJSR_PIPE_WITNESS_SCOPE");
   var pipe=new File();
   var opened=false;
   try {
      pipe.openForReadWrite(endpoint);
      opened=true;
      pipe.write(ByteArray.stringToUTF8(frame));
      pipe.flush();
      msleep(1500);
   } finally {
      if (opened)
         pipe.close();
   }
   console.writeln("BKL046 MARS pipe witness sent");
   console.flush();
}
