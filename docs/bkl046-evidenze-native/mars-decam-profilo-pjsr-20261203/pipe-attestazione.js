"use strict";

function bindDecamPipeAttestation(plan, endpoint, openPipe, hashAscii) {
   var fields=["Orion","M20"];
   var digest=/^[0-9a-f]{64}$/;
   var scope=plan.scope;
   if (!/^\\\\\.\\pipe\\BKL046-MARS-PIPE-[0-9a-f]{32}$/.test(endpoint) ||
       scope.operation!=="BKL046_MARS_DECAM_REFERENCE_DIAGNOSTIC_001" ||
       !/^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/.test(scope.reservation) ||
       !Number.isSafeInteger(scope.session) || scope.session<1 ||
       typeof scope.request!=="string" || !/^[\x21-\x7e]{1,128}$/.test(scope.request) ||
       !/^[0-9a-f]{32}$/.test(plan.nonce) || !digest.test(plan.descriptorSha256))
      throw Error("DECAM_PJSR_PIPE_CONFIGURATION");
   var binding=Object.freeze({
      descriptorSha256:plan.descriptorSha256,nonce:plan.nonce,operation:scope.operation,
      request:scope.request,reservation:scope.reservation,session:scope.session
   });
   var invocations=fields.map(function(field){
      var value=plan.fields[field].invocation;
      if (typeof value!=="string" || !/^[\x21-\x7e]{1,128}$/.test(value))
         throw Error("DECAM_PJSR_PIPE_INVOCATION");
      return value;
   });
   var wire=null, pending=null, sequence=1, closed=false;
   var acceptanceRead=false, accepted=null, acceptedRaw=null;
   var spfcAttempted=false, spfcPin=null;
   function close() {
      if (closed) return;
      closed=true;
      if (wire!==null) wire.close();
   }
   function verifyPublication(reply,ack) {
      if (closed || !ack || ack!==pending || sequence>2 || reply.sequence!==sequence || spfcPin===null ||
          reply.artifacts.calibratedImage.sha256!==spfcPin.sha256 ||
          reply.artifacts.calibratedImage.byteLength!==spfcPin.byteLength ||
          !digest.test(ack.replySha256) || ack.sequence!==sequence || ack.requestSha256!==reply.requestSha256 ||
          fields[sequence-1]!==reply.scope.field || invocations[sequence-1]!==reply.scope.invocation ||
          Object.keys(binding).some(function(key){
             var actual=key==="descriptorSha256" || key==="nonce" ? reply[key]:reply.scope[key];
             return actual!==binding[key];
          }))
         throw Error("DECAM_PJSR_PIPE_REPLY");
      // Exact key order matches OriginalPeer's canonical ASCII JSON encoder.
      var frame=JSON.stringify({
         descriptorSha256:binding.descriptorSha256,field:fields[sequence-1],invocation:invocations[sequence-1],
         nonce:binding.nonce,operation:binding.operation,replySha256:ack.replySha256,request:binding.request,
         reservation:binding.reservation,schema:"BKL046_DECAM_ORIGINAL_OUTPUT_FRAME_V1",
         sequence:sequence,session:binding.session
      });
      wire.send(frame);
      pending=null;
      ++sequence;
      spfcAttempted=false;
      spfcPin=null;
      return true;
   }
   function canonicalAcceptance(packet) {
      return JSON.stringify(Object.fromEntries(Object.keys(packet).sort().map(function(key){
         return [key,packet[key]];
      })));
   }
   function verifySpfc(slot,n,product,custody,attestedSize,hashAscii) {
      if (closed || spfcAttempted || pending!==null || n!==sequence || sequence>2 ||
          (sequence===2 && accepted===null) || product.field!==fields[sequence-1] ||
          slot.field!==product.field || slot.invocation!==invocations[sequence-1] ||
          ["operation","request","reservation","session"].some(function(key){return slot[key]!==binding[key];}) ||
          !custody || typeof custody.sha256!=="string" || !digest.test(custody.sha256) ||
          !Number.isSafeInteger(attestedSize) || attestedSize<1 || attestedSize>80*1024*1024)
         throw Error("DECAM_PJSR_SPFC_SCOPE");
      spfcAttempted=true;
      var claim=canonicalAcceptance(Object.assign({},binding,{
         field:slot.field,invocation:slot.invocation,schema:"BKL046_DECAM_SPFC_CUSTODY_REQUEST_V1",
         byteLength:attestedSize,xisfSha256:custody.sha256
      }));
      if (wire===null) wire=openPipe(endpoint);
      wire.send(claim);
      var packet=JSON.parse(wire.receiveAcceptance());
      var proof=packet.proof;
      if (Object.keys(packet).sort().join(",")!=="claimSha256,proof,schema" ||
          packet.schema!=="BKL046_DECAM_SPFC_CUSTODY_PROOF_V1" || packet.claimSha256!==hashAscii(claim) ||
          !proof || proof.field!==slot.field || proof.inputFitsSha256!==product.inputFitsSha256 ||
          proof.xisfSha256!==custody.sha256 || proof.samplesCompared!==2046*4094 ||
          proof.pixelValuesEqual!==true || proof.wcsKeywordSamples!==1089 ||
          !Number.isFinite(proof.wcsKeywordMaximumArcsec) || proof.wcsKeywordMaximumArcsec<0 ||
          proof.wcsKeywordMaximumArcsec>1e-6)
         throw Error("DECAM_PJSR_SPFC_PROOF");
      spfcPin=Object.freeze({sha256:custody.sha256,byteLength:attestedSize});
      return Object.freeze(proof);
   }
   function readAcceptance(expected) {
      if (closed || wire===null || pending!==null || sequence!==2 || acceptanceRead)
         throw Error("DECAM_PJSR_PIPE_ACCEPTANCE_ORDER");
      acceptanceRead=true;
      var raw=wire.receiveAcceptance();
      if (raw!==canonicalAcceptance(expected))
         throw Error("DECAM_PJSR_PIPE_ACCEPTANCE_BINDING");
      acceptedRaw=raw;
      accepted=Object.freeze(JSON.parse(raw));
      return accepted;
   }
   return {close:close,verifySpfc:verifySpfc,channel:{
      publishReply:function(n,reply){
         if (closed || pending!==null || wire===null || spfcPin===null || n!==sequence || sequence>2 ||
             reply.scope.field!==fields[n-1] || reply.scope.invocation!==invocations[n-1])
            throw Error("DECAM_PJSR_PIPE_SEQUENCE");
         var raw=JSON.stringify(reply,function(key,value){
            if (typeof value==="number" && !Number.isFinite(value))
               throw Error("DECAM_PJSR_REPLY_NONFINITE");
            return value;
         }).replace(/[^\x20-\x7e]/g,function(character){
            return "\\u"+("0000"+character.charCodeAt(0).toString(16)).slice(-4);
         });
         if (raw.length<1 || raw.length>65536)
            throw Error("DECAM_PJSR_REPLY_LENGTH");
         var replySha256=hashAscii(raw);
         if (!digest.test(replySha256))
            throw Error("DECAM_PJSR_REPLY_DIGEST");
         var header=canonicalAcceptance(Object.assign({},binding,{
            field:fields[n-1],invocation:invocations[n-1],schema:"BKL046_DECAM_REPLY_UPLOAD_V1",
            sequence:n,byteLength:raw.length,replySha256:replySha256
         }));
         wire.send(header);
         for (var start=0;start<raw.length;start+=2048)
            wire.send(raw.slice(start,start+2048));
         var expected=canonicalAcceptance({
            schema:"BKL046_DECAM_REPLY_PUBLISHED_V1",sequence:n,replySha256:replySha256
         });
         if (wire.receiveAcceptance()!==expected)
            throw Error("DECAM_PJSR_REPLY_PUBLICATION_ACK");
         pending=Object.freeze({sequence:n,requestSha256:reply.requestSha256,replySha256:replySha256});
         return pending;
      },
      verifyPublication:verifyPublication,
      readAcceptance:readAcceptance,
      verifyAcceptance:function(packet,expected){
         return !closed && packet!==null && packet===accepted && acceptedRaw===canonicalAcceptance(expected);
      }
   }};
}

function openDecamPjsrPipe(endpoint) {
   var file=new File(), closed=false;
   file.openForReadWrite(endpoint);
   function readExact(size) {
      var bytes=file.read(DataType_ByteArray,size);
      if (!bytes || bytes.length!==size)
         throw Error("DECAM_PJSR_PIPE_ACCEPTANCE_SHORT_READ");
      var text=bytes.toString();
      if (text.length!==size || !/^[\x20-\x7e]+$/.test(text))
         throw Error("DECAM_PJSR_PIPE_ACCEPTANCE_ASCII");
      return text;
   }
   return {
      receiveAcceptance:function() {
         var prefix=readExact(4);
         if (!/^[0-9a-f]{4}$/.test(prefix))
            throw Error("DECAM_PJSR_PIPE_ACCEPTANCE_LENGTH");
         var size=parseInt(prefix,16);
         if (size<1 || size>2048)
            throw Error("DECAM_PJSR_PIPE_ACCEPTANCE_LENGTH");
         return readExact(size);
      },
      send:function(frame) {
         if (!/^[\x20-\x7e]{1,2048}$/.test(frame)) throw Error("DECAM_PJSR_PIPE_FRAME");
         file.write(ByteArray.stringToUTF8(frame));
         file.flush();
      },
      close:function(){if(!closed){closed=true;file.close();}}
   };
}

function runDecamPjsrStages(plan, operations, endpoint, sharedPipe) {
   var attestation=bindDecamPipeAttestation(plan,endpoint,function(name){return sharedPipe||openDecamPjsrPipe(name);},
      function(text){return operations.hashAscii(text);});
   try {
      var wired=Object.assign({},operations,{
         spfcHooks:function(slot,n) {
            var hooks=operations.spfcHooks(slot,n);
            return Object.assign({},hooks,{
               verifyFullProduct:function(product,custody){
                  return attestation.verifySpfc(slot,n,product,custody,new FileInfo(product.outputXisf).size,
                     function(text){return operations.hashAscii(text);});
               }
            });
         }
      });
      var producer=createDecamStageBridge(plan,wired,attestation.channel);
      return [producer.advance(),producer.advance()];
   } finally {
      attestation.close();
   }
}

if (typeof module!=="undefined") module.exports={bindDecamPipeAttestation,runDecamPjsrStages};