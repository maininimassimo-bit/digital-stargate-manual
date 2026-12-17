"use strict";

// The enrolled parent supplies the authenticated per-run channel.
function createDecamStageBridge(plan, operations, channel) {
   var hex=/^[0-9a-f]{64}$/;
   var fields=["Orion","M20"];
   var frozen=Object.freeze({
      operation:plan.scope.operation,reservation:plan.scope.reservation,session:plan.scope.session,
      request:plan.scope.request,descriptorSha256:plan.descriptorSha256,nonce:plan.nonce
   });
   var positiveReply=null;
   var sequence=1;
   var fenced=false;
   var producer=createDecamProducer(plan,Object.assign({},operations,{
      publishReplyOnce:function(n,reply) {
         if (n!==sequence || reply.scope.field!==fields[n-1])
            throw Error("DECAM_BRIDGE_SEQUENCE");
         var ack=channel.publishReply(n,reply);
         if (!ack || ack.sequence!==n || ack.requestSha256!==reply.requestSha256 ||
             typeof ack.replySha256!=="string" || !hex.test(ack.replySha256) || channel.verifyPublication(reply,ack)!==true)
            return false;
         if (n===1 && reply.evidence.nativeOutcome==="MODEL_READ_BACK" &&
             reply.evidence.modelReadback && reply.evidence.modelReadback.readWithoutNormalization===true)
            positiveReply=ack.replySha256;
         return true;
      }
   }));

   function advance() {
      if (fenced || sequence>2)
         throw Error("DECAM_BRIDGE_CONSUMED");
      fenced=true;
      if (sequence===2) {
         if (positiveReply===null)
            throw Error("DECAM_BRIDGE_POSITIVE_REQUIRED");
         var expected=Object.freeze(Object.assign({},frozen,{
            replySha256:positiveReply,decision:"MODEL_REVIEWED",stage:1,nextStage:2
         }));
         var packet=channel.readAcceptance(expected);
         if (!packet || typeof packet!=="object" ||
             Object.keys(packet).sort().join(",")!==Object.keys(expected).sort().join(",") ||
             Object.keys(expected).some(function(k){return packet[k]!==expected[k];}) ||
             channel.verifyAcceptance(packet,expected)!==true)
            throw Error("DECAM_BRIDGE_PARENT_ACCEPTANCE");
      }
      var outcome=producer.advance();
      ++sequence;
      fenced=false;
      return outcome;
   }
   return {advance:advance};
}