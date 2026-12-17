
function verifyRgbCfaFixture(storage,retained,manifestPin) {
   if (CoreApplication.versionBuild!==1719 || ImageWindow.windows.length!==0)
      throw Error("RGB_NATIVE_BUILD_OR_OPEN_IMAGES");
   if (new ByteArray(new Float32Array([1])).toHex().toLowerCase()!=="0000803f")
      throw Error("RGB_NATIVE_ENDIAN");
   var adapter=createIgapsPjsrAdapter(storage,retained,15);
   var manifest=adapter.readManifest(manifestPin).value;
   if (manifest.schema!=="BKL046_M8M20_RGB_FLOAT32_NATIVE_V1" || manifest.width!==64 ||
       manifest.height!==64 || manifest.maxStoredCode!==65535 || manifest.tiles.length!==6)
      throw Error("RGB_NATIVE_MANIFEST");
   var checks=0,scored=[];
   for (var input of manifest.tiles) {
      var im=adapter.openVerifiedInput(input);
      var primary;
      try {
         var pixels=im.toFloat32Array(0,0,64,64,0);
         if (pixels.length!==4096) throw Error("RGB_NATIVE_IMAGE_ROUNDTRIP");
         var hash=new CryptographicHash(256);
         var reread=String(hash.hash(new ByteArray(pixels)).toHex()).toLowerCase();
         if (reread!==input.sha256) throw Error("RGB_NATIVE_IMAGE_ROUNDTRIP");
         var codes=Float32Array.from(pixels,v=>Math.round(65535*v));
         var rawHash=String(hash.hash(new ByteArray(codes)).toHex()).toLowerCase();
         if (rawHash!==input.sourcePlaneSha256) throw Error("RGB_NATIVE_RAW_CODE_RECONSTRUCTION");
         var bands=traceCfaRgb(codes,64,64);
         for (var band of ["R","G","B"]) {
            var names=Object.keys(bands[band]);
            if (names.length!==Object.keys(input.expected[band]).length ||
                !names.every(key=>bands[band][key]===input.expected[band][key]))
               throw Error("RGB_NATIVE_EXPECTATION:"+band);
            checks++;
         }
         scored.push({name:input.name,role:input.role,bands:bands});
      } catch (error) { primary=error; }
      try { adapter.release(im); }
      catch (cleanup) {
         var failure=Error("RGB_NATIVE_IMAGE_RETAINED");
         failure.primary=primary;
         failure.cleanup=cleanup;
         retained.failures.push(failure);
         throw failure;
      }
      if(primary) throw primary;
   }
   if (retained.resources.length!==0 || retained.failures.length!==0 || checks!==18)
      throw Error("RGB_NATIVE_RESOURCES_OR_COUNT");
   return {schema:"BKL046_M8M20_RGB_NATIVE_COUNTERS_V1",manifestSha256:manifestPin,channelChecks:checks,tiles:scored};
}

