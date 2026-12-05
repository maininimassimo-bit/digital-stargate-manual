/* Send full diagnostics through the same bound storage stream. */
function persistVariable15Diagnostics(storage,bytes,expected,hash) {
   var n=15376, size=bytes.length;
   function need(ok,message){if(!ok) throw Error(message);}
   need(size>0 && size<=2097152,"CFA_DIAGNOSTICS_SIZE");
   var hex=String(bytes.toHex()).toLowerCase();
   need(hex.length===size*2 && /^[a-f0-9]+$/.test(hex),"CFA_DIAGNOSTICS_BYTES");
   var chunks=Math.ceil(size/n);
   for(var i=0;i<chunks;++i){
      var slab=new Uint8Array(n), first=i*n, available=Math.min(n,size-first);
      for(var j=0;j<available;++j) slab[j]=parseInt(hex.substr(2*(first+j),2),16);
      var payload=new ByteArray(slab);
      var name="diagnostica-"+("000"+String(i)).slice(-3);
      var pin=hash(payload);
      var result=storage.stageExclusive(name,payload,pin);
      need(result && result.name===name && result.bytes===n && result.sha256===pin,"CFA_DIAGNOSTICS_STAGE");
   }
   var index=JSON.stringify({bytes:size,sha256:expected,chunks:chunks});
   var padded=new Uint8Array(n);
   for(var k=0;k<index.length;++k) padded[k]=index.charCodeAt(k);
   var frame=new ByteArray(padded);
   var final=storage.stageExclusive("diagnostica-indice",frame,hash(frame));
   need(final && final.name==="diagnostica-indice" && final.bytes===size &&
        final.sha256===expected,"CFA_DIAGNOSTICS_RECEIPT");
   return final;
}
/* Candidate PJSR terminal component. The reviewed launcher must call this with a live binding. */
function finishVariable15Bootstrap(bootstrap, retained, writeLine) {
   var b=bootstrap.binding;
   var uuid=/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/;
   var hex=/^[a-f0-9]{64}$/;
   function need(ok,reason) { if (!ok) throw Error(reason); }
   function hash(bytes) {
      var h=new CryptographicHash(256);
      h.initialize();
      h.update(bytes);
      return String(h.finalize().toHex()).toLowerCase();
   }
   need(b && uuid.test(b.requestId) && uuid.test(b.reservation) && hex.test(b.subjectSha256) &&
        hex.test(b.admissionBindingSha256) && 
        typeof writeLine==="function" && CoreApplication.versionBuild===1719,"CFA_TERMINAL_BINDING");
   var sealed;
   var result=runIgapsOwnedBootstrap(bootstrap,retained,{
      openStorage:function(bridge,expected){return openIgapsStorageStream(bridge,expected,24000);},
      createAdapter:function(storage){return storage;},
      runNumericalBody:function(_,storage){
         storage.beginExclusive();
         var p=storage.resolveReadOnlyInput("casi.json").replace(/\\/g,"/");
         need(p==="O:/BKL046-Variable15-bound-20261203/casi.json","CFA_TERMINAL_PLAN_PATH");
         var raw=File.readFile(p);
         need(raw && raw.length>0 && raw.length<=262144 &&
              hash(raw)==="d13a50720757b55a951b570d3bcba84d0708f23f7880d3dd6a0997f2a2f9c8ec",
              "CFA_TERMINAL_PLAN_PIN");
         var plan={
            root:"O:/BKL046-Variable15-bound-20261203",
            bindingSha256:"1ed958186e6395c754cbc3cc2ded6433d1b73699f65c56e39f0441ef0c8187ec",
            cases:JSON.parse(raw.utf8ToString())
         };
         var receipt=CfaSampler.run(plan,{
            build:CoreApplication.versionBuild,
            square:DrizzleIntegration.Kernel_Square,variable15:DrizzleIntegration.Kernel_Variable15,
            abort:DrizzleIntegration.Abort,newDrizzle:function(){return new DrizzleIntegration;},
            rect:function(x0,y0,x1,y1){return new Rect(x0,y0,x1,y1);},
            windowById:function(id){return ImageWindow.windowById(id);},
            windowIds:function(){return ImageWindow.windows.map(function(w){return w.mainView.id;});}
         });
         var diagnostics=ByteArray.stringToUTF8(JSON.stringify(receipt));
         var diagnosticPin=hash(diagnostics);
         var evidence=persistVariable15Diagnostics(storage,diagnostics,diagnosticPin,hash);
         need(evidence && evidence.sha256===diagnosticPin &&
              evidence.bytes===diagnostics.length,"CFA_TERMINAL_DIAGNOSTICS");
         var packed=packCfaSamples(receipt,function(text){return hash(ByteArray.stringToUTF8(text));});
         var bytes=new ByteArray(packed);
         need(bytes.length===packed.byteLength && bytes.length<=262144,"CFA_TERMINAL_PACKED_BYTES");
         var value=hash(bytes);
         var reply=storage.sealExclusive("uscite.bin",bytes,value);
         need(reply && reply.name==="uscite.bin" && reply.bytes===bytes.length &&
              reply.sha256===value,"CFA_TERMINAL_SEAL_RECEIPT");
         sealed=value;
         return {sha256:value,bytes:bytes.length,cases:receipt.cases.length};
      }
   });
   need(sealed && !retained.processes.length && !retained.resources.length &&
        !retained.failures.length,"CFA_TERMINAL_NOT_READY");
   writeLine(["DSG_BKL046_VARIABLE15_TERMINAL_V1",b.requestId,b.reservation,b.subjectSha256,
              b.admissionBindingSha256,sealed].join(" "));
   return result;
}
