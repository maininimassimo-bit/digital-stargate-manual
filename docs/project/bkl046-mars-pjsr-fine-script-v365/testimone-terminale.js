#engine v8
"use strict";

function dsgPjsrWindowCount() {
   var windows = ImageWindow.windows;
   if (!Array.isArray(windows))
      throw Error("PJSR_WITNESS_WINDOWS_UNKNOWN");
   return windows.length;
}

function dsgPjsrWitness(endpoint, frame, marker) {
   if (typeof endpoint !== "string" ||
       !/^\\\\\.\\pipe\\BKL046-MARS-PIPE-[0-9a-f]{32}$/.test(endpoint) ||
       typeof frame !== "string" || !/^[\x20-\x7e]{1,2048}$/.test(frame) ||
       typeof marker !== "string" ||
       !/^DSG_BKL046_PJSR_TERMINAL_V2 BKL046_MARS_PJSR_PIPE_WITNESS_DSG_SHARED_1719_001 [0-9a-f-]{36} [0-9a-f]{32} [0-9a-f]{32} [0-9a-f]{64} OPEN_IMAGES=0$/.test(marker))
      throw Error("PJSR_WITNESS_TERMINAL_SCOPE");
   if (dsgPjsrWindowCount() !== 0)
      throw Error("PJSR_WITNESS_IMAGES_BEFORE");
   var pipe = new File();
   var opened = false;
   try {
      pipe.openForReadWrite(endpoint);
      opened = true;
      pipe.write(ByteArray.stringToUTF8(frame));
      pipe.flush();
      msleep(1500);
   } finally {
      if (opened)
         pipe.close();
   }
   if (dsgPjsrWindowCount() !== 0)
      throw Error("PJSR_WITNESS_IMAGES_AFTER");
   console.writeln(marker);
   console.flush();
}
