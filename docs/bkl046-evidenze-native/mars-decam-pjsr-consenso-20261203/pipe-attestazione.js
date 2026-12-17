"use strict";

function bindDecamPipeAttestation(plan, channel, endpoint, openPipe) {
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
   function close() {
      if (closed) return;
      closed=true;
      if (wire!==null) wire.close();
   }
   function verifyPublication(reply,ack) {
      if (closed || ack!==pending || sequence>2 || reply.sequence!==sequence ||
          !digest.test(ack.replySha256) || ack.sequence!==sequence || ack.requestSha256!==reply.requestSha256 ||
          fields[sequence-1]!==reply.scope.field || invocations[sequence-1]!==reply.scope.invocation ||
          Object.keys(binding).some(function(key){
             var actual=key==="descriptorSha256" || key==="nonce" ? reply[key]:reply.scope[key];
             return actual!==binding[key];
          }))
         throw Error("DECAM_PJSR_PIPE_REPLY");
      if (channel.verifyPublication(reply,ack)!==true) return false;
      // Exact key order matches OriginalPeer's canonical ASCII JSON encoder.
      var frame=JSON.stringify({
         descriptorSha256:binding.descriptorSha256,field:fields[sequence-1],invocation:invocations[sequence-1],
         nonce:binding.nonce,operation:binding.operation,replySha256:ack.replySha256,request:binding.request,
         reservation:binding.reservation,schema:"BKL046_DECAM_ORIGINAL_OUTPUT_FRAME_V1",
         sequence:sequence,session:binding.session
      });
      if (wire===null) wire=openPipe(endpoint);
      wire.send(frame);
      pending=null;
      ++sequence;
      return true;
   }
   function canonicalAcceptance(packet) {
      return JSON.stringify(Object.fromEntries(Object.keys(packet).sort().map(function(key){
         return [key,packet[key]];
      })));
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
   return {close:close,channel:{
      publishReply:function(n,reply){
         if (closed || pending!==null || n!==sequence || sequence>2)
            throw Error("DECAM_PJSR_PIPE_SEQUENCE");
         pending=channel.publishReply(n,reply);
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
   var file=new File();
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
      close:function(){file.close();}
   };
}

function runDecamPjsrStages(plan, operations, channel, endpoint) {
   var attestation=bindDecamPipeAttestation(plan,channel,endpoint,openDecamPjsrPipe);
   try {
      var producer=createDecamStageBridge(plan,operations,attestation.channel);
      return [producer.advance(),producer.advance()];
   } finally {
      attestation.close();
   }
}

if (typeof module!=="undefined") module.exports={bindDecamPipeAttestation,runDecamPjsrStages};