/* PJSR callable client for an already-owned, dedicated ExternalProcess stream. */
function openIgapsApertureStream(process, binding, startupWaitMs) {
   var limit = 131072;
   var seq = 0, failed = false;

   function need(condition, code) {
      if (!condition) throw Error(code);
   }
   function exchange(action, argumentsValue) {
      need(!failed, "IGAPS_STORAGE_STREAM_POISONED");
      try {
         need(process && process.isRunning, "IGAPS_STORAGE_STREAM_NOT_LIVE");
         var request = {seq:++seq,action:action,arguments:argumentsValue};
         var frame = JSON.stringify(request) + "\n";
         need(frame.length <= limit && !/[^\x20-\x7e\x0a]/.test(frame),
              "IGAPS_STORAGE_STREAM_REQUEST");
         process.stdin = frame;
         var wait = action === "OPEN" && startupWaitMs !== undefined ? startupWaitMs : 5000;
         need(Number.isSafeInteger(wait) && wait >= 5000 && wait <= 24000, "IGAPS_STORAGE_WAIT_BOUND");
         var end = Date.now()+wait;
         var response = "";
         while (true) {
            var chunk = process.stdout;
            if (chunk && chunk.length) {
               var text=chunk.toString();
               need(!/[^\x20-\x7e\x0a]/.test(text), "IGAPS_STORAGE_STREAM_NON_ASCII");
               response+=text;
               need(response.length<=limit, "IGAPS_STORAGE_STREAM_RESPONSE_LIMIT");
               var newline=response.indexOf("\n");
               if (newline>=0) {
                  need(newline===response.length-1,"IGAPS_STORAGE_STREAM_TRAILING_DATA");
                  break;
               }
            }
            var remaining=end-Date.now();
            need(remaining>0 && process.isRunning &&
                 process.waitForDataAvailable(remaining),"IGAPS_STORAGE_STREAM_TIMEOUT_OR_EXIT");
         }
         var reply=JSON.parse(response);
         need(reply && reply.seq===seq && reply.ok===true, "IGAPS_STORAGE_STREAM_REPLY");
         return reply.value;
      } catch (error) {
         failed=true;
         throw error;
      }
   }
   var hello=exchange("OPEN",binding);
   if (!hello || hello.requestId!==binding.requestId || hello.reservation!==binding.reservation ||
       hello.subjectSha256!==binding.subjectSha256 || hello.admissionBindingSha256!==binding.admissionBindingSha256 || hello.operation!==binding.operation ||
       hello.inputManifestSha256!==binding.inputManifestSha256 || hello.pid!==binding.pid ||
       hello.creationFiletime!==binding.creationFiletime) {
      failed=true;
      throw Error("IGAPS_STORAGE_STREAM_BINDING");
   }

   return {
      readManifest:function(digest){return exchange("MANIFEST",{sha256:digest});},
      readCase:function(row){return exchange("CASE",row);},
      stage:function(row){return exchange("STAGE",row);},
      seal:function(receipt){return exchange("SEAL",receipt);}
   };
}

if(typeof module!=="undefined")
   module.exports={openIgapsApertureStream:openIgapsApertureStream};