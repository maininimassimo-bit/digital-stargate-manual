"use strict";

function configureDecamWorkingXspd(plan, io, NativeFilterManager, assertIsolated, authorizeBaseline, approveExports) {
   var fragmentsDigest=/^[0-9a-f]{64}$/;
   var exactUuid=/^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/;
   function need(value,error){if(!value)throw Error(error);}
   need(plan.slot===221 && typeof plan.reservation==="string" && exactUuid.test(plan.reservation) &&
        /^O:\/(?:[^/\\:*?"<>|]+\/)+$/.test(plan.directory) &&
        plan.directory.split("/").slice(-2,-1)[0]===plan.reservation && 
        !plan.directory.split("/").some(function(x){return x==="." || x==="..";}) &&
        typeof plan.fragmentSha256==="string" && fragmentsDigest.test(plan.fragmentSha256) &&
        plan.fragment===plan.directory+"decam-fragment.xspd","DECAM_WORKING_XSPD_SCOPE");
   function guard() {
      need(assertIsolated(plan.slot,plan.reservation)===true,"DECAM_WORKING_XSPD_ISOLATION");
   }
   function hashFile(path) {
      guard();
      var size=io.size(path);
      need(Number.isSafeInteger(size) && size>0 && size<=1024*1024,"DECAM_WORKING_XSPD_SIZE");
      var data=io.read(path);
      need(data && data.length===size && io.size(path)===size,"DECAM_WORKING_XSPD_BYTES");
      var digest=io.hashBytes(data);
      need(typeof digest==="string" && fragmentsDigest.test(digest),"DECAM_WORKING_XSPD_DIGEST");
      guard();
      return Object.freeze({path:path,byteLength:size,sha256:digest});
   }
   function task(action,path) {
      guard();
      var process=new NativeFilterManager();
      process.task=action;
      process.path=path;
      process.noGUIMessages=true;
      need(process.task===action && process.path===path && process.noGUIMessages===true &&
           process.executeGlobal()===true,"DECAM_WORKING_XSPD_TASK");
      guard();
   }
   need(NativeFilterManager && Number.isSafeInteger(NativeFilterManager.Task_ExportXML) &&
        Number.isSafeInteger(NativeFilterManager.Task_MergeXML) &&
        NativeFilterManager.Task_ExportXML!==NativeFilterManager.Task_MergeXML,"DECAM_WORKING_XSPD_API");
   var before=plan.directory+"filters-before.xspd", after=plan.directory+"filters-after.xspd";
   need(!io.exists(before) && !io.exists(after),"DECAM_WORKING_XSPD_COLLISION");
   var fragment=hashFile(plan.fragment);
   need(fragment.sha256===plan.fragmentSha256,"DECAM_WORKING_XSPD_FRAGMENT_PIN");
   task(NativeFilterManager.Task_ExportXML,before);
   var baseline=hashFile(before);
   need(authorizeBaseline(baseline,fragment)===true,"DECAM_WORKING_XSPD_BASELINE");
   need(hashFile(plan.fragment).sha256===fragment.sha256,"DECAM_WORKING_XSPD_FRAGMENT_PIN");
   task(NativeFilterManager.Task_MergeXML,plan.fragment);
   need(!io.exists(after),"DECAM_WORKING_XSPD_COLLISION");
   task(NativeFilterManager.Task_ExportXML,after);
   var readback=hashFile(after);
   need(hashFile(before).sha256===baseline.sha256 && hashFile(plan.fragment).sha256===fragment.sha256,
        "DECAM_WORKING_XSPD_REFERENCE_CHANGED");
   var result=approveExports(baseline,readback,fragment);
   need(result && result.baselineCatalogSha256===baseline.sha256 &&
        result.readbackCatalogSha256===readback.sha256 && result.spectralFragmentSha256===fragment.sha256,
        "DECAM_WORKING_XSPD_READBACK");
   guard();
   return Object.freeze(result);
}
if (typeof module!=="undefined") module.exports={configureDecamWorkingXspd};