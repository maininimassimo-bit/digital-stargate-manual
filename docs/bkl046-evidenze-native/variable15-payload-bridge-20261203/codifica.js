/* Size-bounded successful receipt encoding. Transport and launch are provided by the caller. */
function packCfaSamples(receipt, parameterSha256) {
   "use strict";
   const require = (ok, code) => { if (!ok) throw Error(code); };
   const maximum = 262144;
   const goodHash = /^[a-f0-9]{64}$/;
   require(receipt.schema === "BKL046_CFA_SAMPLED_OUTPUTS_V1" && receipt.build === 1719 &&
           receipt.coordinates.length === 100 && receipt.cases.length === 72,"CFA_PACK_SCHEMA");
   const metadata = {schema:"BKL046_CFA_PACKED_V1",fixtureSha256:receipt.fixtureSha256,
      predictionPayloadSha256:receipt.predictionPayloadSha256,bindingSha256:receipt.bindingSha256,
      build:receipt.build,coordinates:receipt.coordinates,cases:receipt.cases.map(record => {
         require(record.state === "OBSERVED" && record.samples.length === 100 &&
                 typeof record.parametersBefore === "string","CFA_PACK_INCOMPLETE");
         const hash = parameterSha256(record.parametersBefore);
         require(goodHash.test(hash),"CFA_PACK_PARAMETER_HASH");
         return {case:record.case,configuration:record.configuration,parametersSha256:hash};
      })};
   const header = JSON.stringify(metadata);
   require(header.length<=65536 && !/[^\x20-\x7e]/.test(header),"CFA_PACK_METADATA");
   const samplesSize = 72*100*3*8;
   const length=12+header.length+samplesSize;
   require(length<=maximum,"CFA_PACK_LIMIT");
   const output=new Uint8Array(length);
   const fields=new DataView(output.buffer);
   const tag="DSGCFA01";
   for(let i=0;i<8;i++) output[i]=tag.charCodeAt(i);
   fields.setUint32(8,header.length,true);
   for(let i=0;i<header.length;i++) output[12+i]=header.charCodeAt(i);
   let pos=12+header.length;
   for(const record of receipt.cases) {
      for(const pixel of record.samples) {
         require(pixel.length===3,"CFA_PACK_CHANNELS");
         for(const pair of pixel) {
            require(pair.length===2 && Number.isFinite(pair[0]) && pair[0]>=0 &&
                    ((pair[0]>1e-7 && Number.isFinite(pair[1])) ||
                     (pair[0]<=1e-7 && pair[1]===null)),"CFA_PACK_VALUE");
            const value=pair[1]===null?0:pair[1];
            require(Math.fround(pair[0])===pair[0] && Math.fround(value)===value,"CFA_PACK_NOT_FLOAT32");
            fields.setFloat32(pos,pair[0],true);
            fields.setFloat32(pos+4,value,true);
            pos+=8;
         }
      }
   }
   require(pos===length,"CFA_PACK_EXTENT");
   return output;
}