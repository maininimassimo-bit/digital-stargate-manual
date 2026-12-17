/* Pure full-frame UInt16 encoding check and fixed-region descriptors.
 * No File/ImageWindow/process API, top-level IO or physical qualification.
 * The caller must freshly bind expectedPayloadSha256 to the ORIGINAL locked
 * XISF payload and supply the reviewed SHA-256 callback. A JSON claim is not
 * admission or authentication. Every original pixel and coordinate is kept.
 */
function DSGCalibrationUInt16Frame(values,width,height,regions,expectedPayloadSha256,hashBytes,guard) {
   function need(v,c){if(!v)throw Error('CALIBRATION_FRAME_'+c);}
   need(values instanceof Float64Array && Number.isInteger(width) && Number.isInteger(height) &&
      width>0 && height>0 && width<=2752 && height<=2160 && values.length===width*height,
      'GEOMETRY');
   need(typeof expectedPayloadSha256==='string' && /^[a-f0-9]{64}$/.test(expectedPayloadSha256) &&
      typeof hashBytes==='function' && typeof guard==='function','CONTEXT');
   need(Array.isArray(regions) && regions.length>0 && regions.length<=9,'REGIONS');
   var mask=new Uint8Array(values.length),seen={},descriptors=[];
   function fresh(){return {finiteSamples:0,totalADU:0,minimumADU:65535,maximumADU:0,
                            zeroSamples:0,maximumCodeSamples:0};}
   for(var r=0;r<regions.length;++r){
      var spec=regions[r];
      need(spec && Object.keys(spec).sort().join(',')==='height,regionRef,width,x,y' &&
         typeof spec.regionRef==='string' && /^[A-Za-z0-9-]{1,64}$/.test(spec.regionRef) &&
         !Object.prototype.hasOwnProperty.call(seen,spec.regionRef),'REGION_FIELDS');
      seen[spec.regionRef]=true;
      need([spec.x,spec.y,spec.width,spec.height].every(Number.isInteger) && spec.x>=0 && spec.y>=0 &&
         spec.width>0 && spec.height>0 && spec.x+spec.width<=width && spec.y+spec.height<=height,
         'REGION_EXTENT');
      for(var y=spec.y;y<spec.y+spec.height;++y){
         guard();
         for(var x=spec.x;x<spec.x+spec.width;++x){
            var p=y*width+x;need(mask[p]===0,'REGION_OVERLAP');mask[p]=r+1;
         }
      }
      descriptors.push({regionRef:spec.regionRef,x:spec.x,y:spec.y,width:spec.width,height:spec.height,
                        statistics:fresh()});
   }
   var bytes=new Uint8Array(2*values.length),full=fresh(),maxError=0,tolerance=2*Math.pow(2,-52);
   function add(s,v){
      ++s.finiteSamples;s.totalADU+=v;
      s.minimumADU=Math.min(s.minimumADU,v);s.maximumADU=Math.max(s.maximumADU,v);
      if(v===0)++s.zeroSamples;if(v===65535)++s.maximumCodeSamples;
   }
   for(var i=0;i<values.length;++i){
      if(i%width===0)guard();
      var value=values[i];
      need(Number.isFinite(value) && value>=0 && value<=1,'NORMALIZED_SAMPLE');
      var adu=Math.round(value*65535),error=Math.abs(value-adu/65535);
      need(Number.isInteger(adu) && adu>=0 && adu<=65535 && error<=tolerance,'UINT16_LATTICE');
      maxError=Math.max(maxError,error);
      bytes[2*i]=adu&255;bytes[2*i+1]=adu>>>8;
      add(full,adu);if(mask[i])add(descriptors[mask[i]-1].statistics,adu);
   }
   guard();var sha=hashBytes(bytes);guard();
   need(typeof sha==='string' && /^[a-f0-9]{64}$/.test(sha) && sha===expectedPayloadSha256,
        'PAYLOAD_DIGEST');
   function finish(s){
      need(s.finiteSamples>0 && Number.isInteger(s.totalADU) && s.totalADU<=Math.pow(2,53)-1,
           'DESCRIPTOR_RANGE');
      s.meanADU=s.totalADU/s.finiteSamples;
   }
   finish(full);for(var j=0;j<descriptors.length;++j)finish(descriptors[j].statistics);
   return {protocol:'DSG_CALIBRATION_UINT16_FRAME_ENCODING_V1',
      samplesCompared:values.length,payloadByteLength:bytes.length,payloadSha256:sha,
      expectedEncoding:'XISF_UINT16_LE_ROW_MAJOR',expectedNormalization:'ADU_DIV_65535',
      maximumAbsoluteNormalizationError:maxError,normalizationTolerance:tolerance,
      fullFrame:full,regions:descriptors,allPixelsPreserved:true,
      physicalGainQualified:false,sourceIdentityAuthenticated:false,scientificAcceptance:false};
}
