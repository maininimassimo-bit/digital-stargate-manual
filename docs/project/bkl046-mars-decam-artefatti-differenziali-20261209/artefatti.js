"use strict";

function createDecamStageFiles(directory, stage, assertLive, io) {
   var definitions=Object.freeze({
      calibration:["calibration.json",32768,true],
      calibratedImage:["calibrated.xisf",80*1024*1024,false],
      console:["console.txt",1024*1024,true],
      model:["model.xisf",80*1024*1024,false]
   });
   if (typeof directory!=="string" ||
       !/^O:\/(?:[^/\\:*?"<>|]+\/)*[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\/$/.test(directory) ||
       directory.split("/").some(function(part){return part==="." || part==="..";}) ||
       ![1,2,3].includes(stage) || typeof assertLive!=="function")
      throw Error("DECAM_STAGE_FILES_SCOPE");
   var recorded=new Map(), attempted=new Set();
   function guard() {
      if (assertLive()!==true) throw Error("DECAM_STAGE_FILES_ADMISSION");
   }
   function definition(name) {
      if (!Object.prototype.hasOwnProperty.call(definitions,name))
         throw Error("DECAM_STAGE_FILES_NAME");
      return definitions[name];
   }
   function path(name) {
      return directory+"stage-"+stage+"-"+definition(name)[0];
   }
   function inspect(target,limit) {
      guard();
      var size=io.size(target);
      if (!Number.isSafeInteger(size) || size<1 || size>limit)
         throw Error("DECAM_STAGE_FILES_LENGTH");
      var bytes=io.read(target);
      if (!bytes || bytes.length!==size || io.size(target)!==size)
         throw Error("DECAM_STAGE_FILES_SHORT_READ");
      var pin=io.hashBytes(bytes);
      if (typeof pin!=="string" || !/^[0-9a-f]{64}$/.test(pin))
         throw Error("DECAM_STAGE_FILES_HASH");
      guard();
      return Object.freeze({byteLength:size,sha256:pin});
   }
   function start(name) {
      guard();
      if (attempted.has(name)) throw Error("DECAM_STAGE_FILES_REPLAY");
      attempted.add(name);
   }
   function writeSmall(name,data) {
      var spec=definition(name), target=path(name), temp=target+".writing";
      if (!spec[2] || !data || !Number.isSafeInteger(data.length) || data.length<1 || data.length>spec[1])
         throw Error("DECAM_STAGE_FILES_WRITE");
      start(name);
      if (io.exists(target) || io.exists(temp)) throw Error("DECAM_STAGE_FILES_COLLISION");
      var pin=io.hashBytes(data);
      io.write(temp,data);
      if (inspect(temp,spec[1]).sha256!==pin || io.exists(target))
         throw Error("DECAM_STAGE_FILES_PUBLICATION");
      io.move(temp,target);
      var result=inspect(target,spec[1]);
      if (result.sha256!==pin || result.byteLength!==data.length)
         throw Error("DECAM_STAGE_FILES_PUBLICATION");
      recorded.set(name,result);
      return result;
   }
   function pinOutput(name,expected) {
      var spec=definition(name);
      if (spec[2]) throw Error("DECAM_STAGE_FILES_OUTPUT_TYPE");
      start(name);
      var result=inspect(path(name),spec[1]);
      if (expected!==undefined && result.sha256!==expected)
         throw Error("DECAM_STAGE_FILES_OUTPUT_HASH");
      recorded.set(name,result);
      return result;
   }
   function pins(requireModel) {
      guard();
      if (!recorded.has("calibration") || !recorded.has("calibratedImage") || !recorded.has("console") ||
          typeof requireModel!=="boolean" || recorded.has("model")!==requireModel)
         throw Error("DECAM_STAGE_FILES_INCOMPLETE");
      return Object.freeze(Object.fromEntries(recorded));
   }
   function writeCalibration(receipt) {
      var bytes=io.utf8(JSON.stringify(receipt,function(key,value){
         if (typeof value==="number" && !Number.isFinite(value))
            throw Error("DECAM_STAGE_FILES_NONFINITE");
         return value;
      }));
      return writeSmall("calibration",bytes);
   }
   return {path:path,writeCalibration:writeCalibration,
          writeConsole:function(bytes){return writeSmall("console",bytes);},pinOutput:pinOutput,pins:pins};
}

function decamPjsrFileIO() {
   return {
      exists:function(path){return File.exists(path);},
      size:function(path){return new FileInfo(path).size;},
      read:function(path){return File.readFile(path);},
      hashBytes:function(bytes){return new CryptographicHash(CryptographicHash.SHA256).hash(bytes).toHex();},
      utf8:function(text){return ByteArray.stringToUTF8(text);},
      write:function(path,bytes){
         var file=new File();
         file.createForWriting(path);
         try {file.write(bytes);file.flush();}
         finally {file.close();}
      },
      move:function(source,target){File.move(source,target);}
   };
}

if (typeof module!=="undefined") module.exports={createDecamStageFiles,decamPjsrFileIO};
