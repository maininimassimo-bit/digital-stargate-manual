/* Definition-only DATA binding check. No IO/process/lock/scope authentication.
 * Launcher must first hash/strict-parse the exact binding and plan files under
 * its sealed config and validate all private source/output paths. Original
 * parent admission and locks remain prerequisites, never inferred from JSON.
 */
function DSGCheckCalibrationRuntimeBinding(binding,plan,operationRef,producerPlanSha256,guard,storage) {
   function need(v,c){if(!v)throw Error('CALIBRATION_BINDING_'+c);}
   function fields(v,keys){need(v && typeof v==='object' && !Array.isArray(v) &&
      Object.keys(v).sort().join(',')===keys.slice().sort().join(','),'FIELDS');}
   function hex(v,n){return typeof v==='string' && v.length===n && /^[a-f0-9]+$/.test(v);}
   function stamp(v){return typeof v==='string' && /^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,12})?Z?$/.test(v);}
   need(typeof guard==='function' && hex(operationRef,32) && hex(producerPlanSha256,64),'CONTEXT');guard();
   fields(binding,['protocol','operationRef','selectedGroupRef','contractCanonicalSha256','proposalCanonicalSha256',
      'intakeCanonicalSha256','producerPlanSha256','selectedRows','rows','fullFrameAlwaysRequired',
      'predeclaredRegions','requiredEncoding','requiredNormalization','authority','originalSessionAuthenticated',
      'nativeRuntimeMappingVerified','scientificAcceptance']);
   need(binding.protocol==='DSG_CALIBRATION_XISF_RUNTIME_BINDING_V1' && binding.operationRef===operationRef &&
      binding.producerPlanSha256===producerPlanSha256 && hex(binding.contractCanonicalSha256,64) &&
      hex(binding.proposalCanonicalSha256,64) && hex(binding.intakeCanonicalSha256,64),'ORIGIN');
   need(binding.authority==='DATA_BINDING_ONLY' && binding.originalSessionAuthenticated===false &&
      binding.nativeRuntimeMappingVerified===false && binding.scientificAcceptance===false &&
      binding.requiredEncoding==='XISF_UINT16_LE_ROW_MAJOR' && binding.requiredNormalization==='ADU_DIV_65535' &&
      binding.fullFrameAlwaysRequired===true,'LIMITS');
   fields(plan,['protocol','width','height','groups','fullFrameAlwaysRequired','predeclaredRegions']);
   need(plan.protocol==='DSG_CALIBRATION_XISF_PRODUCER_PLAN_V1' && plan.width===2752 && plan.height===2160 &&
      plan.fullFrameAlwaysRequired===true && Array.isArray(plan.groups) && plan.groups.length===1,'PLAN');
   function regions(value){
      need(Array.isArray(value) && value.length===9,'REGIONS');
      var k=0,ys=[0,952,1904],xs=[0,1248,2496];
      for(var yi=0;yi<3;++yi)for(var xi=0;xi<3;++xi){
         var r=value[k++];fields(r,['regionRef','x','y','width','height']);
         need(r.regionRef==='GRID-'+ys[yi]+'-'+xs[xi] && r.x===xs[xi] && r.y===ys[yi] &&
            r.width===256 && r.height===256,'REGION_IDENTITY');
      }
   }
   regions(binding.predeclaredRegions);regions(plan.predeclaredRegions);
   var group=plan.groups[0];
   fields(group,['groupRef','frameKind','acquisitionDate','filter','exposureSeconds','sources','outputs']);
   fields(group.outputs,['mean','sampleVariance']);
   need(typeof group.groupRef==='string' && /^CAL-SERIES-\d\d$/.test(group.groupRef) &&
      group.groupRef===binding.selectedGroupRef && (group.frameKind==='BIAS' || group.frameKind==='FLAT') &&
      typeof group.acquisitionDate==='string' && /^\d{4}-\d\d-\d\d$/.test(group.acquisitionDate) &&
      ['L-Pro','Blu','Green','Red','HA 7nm'].indexOf(group.filter)>=0 &&
      typeof group.exposureSeconds==='string' && /^[0-9]+(?:\.[0-9]+)?$/.test(group.exposureSeconds) &&
      Number(group.exposureSeconds)>0 && Number(group.exposureSeconds)<=600 &&
      (group.frameKind!=='BIAS' || group.exposureSeconds==='0.001'),'GROUP');
   need(Array.isArray(group.sources) && group.sources.length>=2 && group.sources.length<=100 &&
      Array.isArray(binding.selectedRows) && binding.selectedRows.length===group.sources.length &&
      Array.isArray(binding.rows) && binding.rows.length===group.sources.length,'COUNT');
   var m51Leaves=[{"inputRef":"CAL-010","sha256":"271056a7efcb5e81865810450423fa82f1227992a6332105045ec8521524dc0e"},{"inputRef":"CAL-011","sha256":"0e560a36dfb5ada1f728fcd23b831e291ff9d934aae8d5f98a861658ec4eb63d"},{"inputRef":"CAL-012","sha256":"d933daec24e2567a223b57ad47c618ad35267ccc1905855788d9c3a34d9f6a61"},{"inputRef":"CAL-013","sha256":"360286d2e00a3df21b25742ea357a3a18841801baedbdbc18bd6f621285c644a"},{"inputRef":"CAL-014","sha256":"9112ef4236e38a2f62730b8bf67cb41e7722c84d8b7cd2d860f5c209fbf812f5"},{"inputRef":"CAL-015","sha256":"ab88491d6f5e8c78d324a222bd842934956820d8058cce3a2cf9a157f7b6e227"},{"inputRef":"CAL-016","sha256":"f0ca0d7a8741a20fe36782897b21c749b9e6939625aa4400fa61b2260965018e"},{"inputRef":"CAL-017","sha256":"908e23d1a73d36c7eb8ed5ce4f91abe07f02087e9aacfed47f3c6e445f3223dd"},{"inputRef":"CAL-018","sha256":"9dc6d0f530bcf82eb1004c452c1d0dc5b993d80cf562875cf51a1f05a15b8f57"},{"inputRef":"CAL-019","sha256":"5662706756466f74f20229c43a67d2c579250847488a61f8b322e31d22cf7e15"}];
   need(storage!==undefined && operationRef==="05664aa9514d4debb235d72284e00693" &&
      binding.proposalCanonicalSha256==="d160439b33bdb557ea545caa64605f2dd36932b3c8037c4b53ecae3599987c72" &&
      group.groupRef==='CAL-SERIES-04' && group.acquisitionDate==='2026-03-22' &&
      group.frameKind==='FLAT' && group.exposureSeconds==='2.0' && group.filter==='L-Pro' &&
      group.sources.length===10 && group.sources.every(function(item,index){
         return item.inputRef===m51Leaves[index].inputRef && item.sha256===m51Leaves[index].sha256;
      }),'M51_REVIEW_SCOPE');
   if (storage !== undefined) {
      fields(storage,['protocol','proposalSha256','root','sources']);
      need(storage.protocol==='DSG_BKL051_F06_NATIVE_STORAGE_V1' &&
         storage.proposalSha256===binding.proposalCanonicalSha256 &&
         group.frameKind==='FLAT' && group.sources.length===10 &&
         Array.isArray(storage.sources) && storage.sources.length===10 &&
         typeof storage.root==='string' && storage.root.length<=450 &&
         /^O:\/[A-Za-z0-9_-]+(?:\/[A-Za-z0-9_-]+)*$/.test(storage.root),'STORAGE_CONTEXT');
   }
   function sourcePath(source,index) {
      if(typeof source.path!=='string' || source.path.length>512)return false;
      if(storage===undefined)return source.path.indexOf('K:/')===0;
      var record=storage.sources[index];
      fields(record,['inputRef','path','sha256']);
      if(record.inputRef!==source.inputRef || record.path!==source.path || record.sha256!==source.sha256 ||
         source.path.indexOf(storage.root+'/')!==0)return false;
      var leaf=source.path.slice(storage.root.length+1);
      return /^[A-Za-z0-9_][A-Za-z0-9_. ()+-]*\.xisf$/.test(leaf);
   }
   var refs={},paths={},hashes={},result=[];
   for(var i=0;i<group.sources.length;++i){
      guard();var source=group.sources[i],selected=binding.selectedRows[i],row=binding.rows[i];
      fields(source,['inputRef','path','sha256']);
      fields(selected,['inputRef','path','sha256','byteLength','headerSha256','headerByteLength','attachmentOffset',
         'attachmentByteLength','dateObs','dateAvg','exposureSeconds','frameKind','filter','geometry','sampleFormat',
         'byteOrder','camera','gainSetting','offsetSetting','setTemperatureC']);
      fields(row,['inputRef','path','sourceSha256','byteLength','headerSha256','headerByteLength','payloadOffset',
         'payloadByteLength','payloadSha256','geometry','sampleFormat','byteOrder','frameKind','dateObs','dateAvg',
         'exposureSeconds','filter','fullSHA256PassesOnSameHandle','sourceIdentityCheckedAtRead',
         'pixelSamplesDecoded','nativeMappingVerified','scientificAcceptance']);
      need(typeof source.inputRef==='string' && /^CAL-[0-9]{3}$/.test(source.inputRef) &&
         sourcePath(source,i) &&
         hex(source.sha256,64) && !refs[source.inputRef] && !paths[source.path.toLowerCase()] && !hashes[source.sha256],
         'SOURCE');
      refs[source.inputRef]=true;paths[source.path.toLowerCase()]=true;hashes[source.sha256]=true;
      need(selected.inputRef===source.inputRef && row.inputRef===source.inputRef && selected.path===source.path &&
         row.path===source.path && selected.sha256===source.sha256 && row.sourceSha256===source.sha256,'SOURCE_BINDING');
      need(selected.camera==='695A-M' && selected.gainSetting===15 && selected.offsetSetting===132 &&
         selected.setTemperatureC===-10 && selected.frameKind===group.frameKind && selected.filter===group.filter &&
         selected.exposureSeconds===group.exposureSeconds && stamp(selected.dateObs) &&
         selected.dateObs.slice(0,10)===group.acquisitionDate && stamp(selected.dateAvg),'METADATA');
      need(Number.isInteger(selected.byteLength) && selected.byteLength>0 && selected.byteLength<=512*1024*1024 &&
         Number.isInteger(selected.headerByteLength) && selected.headerByteLength>16 &&
         Number.isInteger(selected.attachmentOffset) && selected.headerByteLength<=selected.attachmentOffset &&
         selected.attachmentOffset<=1024*1024+16 && selected.attachmentByteLength===11888640 &&
         selected.attachmentOffset+selected.attachmentByteLength===selected.byteLength &&
         hex(selected.headerSha256,64) && hex(row.payloadSha256,64),'FORMAT');
      need(selected.sampleFormat==='UInt16' && selected.byteOrder==='little' &&
         Array.isArray(selected.geometry) && selected.geometry.length===3 &&
         selected.geometry[0]===2752 && selected.geometry[1]===2160 && selected.geometry[2]===1 &&
         Array.isArray(row.geometry) && row.geometry.length===3 &&
         row.geometry[0]===2752 && row.geometry[1]===2160 && row.geometry[2]===1,'GEOMETRY');
      ['byteLength','headerSha256','headerByteLength','dateObs','dateAvg','exposureSeconds','frameKind',
       'filter','sampleFormat','byteOrder'].forEach(function(key){need(row[key]===selected[key],'ROW_METADATA');});
      need(row.payloadOffset===selected.attachmentOffset && row.payloadByteLength===selected.attachmentByteLength &&
         row.fullSHA256PassesOnSameHandle===2 && row.sourceIdentityCheckedAtRead===true &&
         row.pixelSamplesDecoded===false && row.nativeMappingVerified===false && row.scientificAcceptance===false,
         'ROW_LIMITS');
      result.push(JSON.parse(JSON.stringify(row)));
   }
   guard();return {protocol:'DSG_CHECKED_CALIBRATION_RUNTIME_BINDING_V1',rows:result,
      originalSessionAuthenticated:false,sourceClaimsAuthenticated:false,nativeExecutionAuthorized:false,
      nativeRuntimeMappingVerified:false,scientificAcceptance:false};
}
