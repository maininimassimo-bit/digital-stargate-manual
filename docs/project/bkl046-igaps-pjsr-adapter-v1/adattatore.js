/* PJSR library. The reviewed parent supplies storage and owns retained state. */
function createIgapsPjsrAdapter(storage, retained, byteArrayType) {
   if (!storage || !retained || !Array.isArray(retained.resources) ||
       !Array.isArray(retained.failures) || retained.resources.length !== 0 ||
       retained.failures.length !== 0 || byteArrayType !== 15)
      throw Error("IGAPS_PJSR_BINDING_INVALID");

   function demand(ok, code) {
      if (!ok) throw Error(code);
   }
   function retain(kind, native) {
      var entry = {kind:kind,native:native};
      retained.resources.push(entry);
      return entry;
   }
   function releaseEntry(entry, cleanup) {
      var index = retained.resources.indexOf(entry);
      demand(index >= 0, "IGAPS_PJSR_RESOURCE_NOT_OWNED");
      cleanup(entry.native);
      retained.resources.splice(index,1);
   }
   function sha(bytes) {
      var hasher = new CryptographicHash(256);
      hasher.initialize();
      hasher.update(bytes);
      var hex = String(hasher.finalize().toHex()).toLowerCase();
      demand(/^[a-f0-9]{64}$/.test(hex), "IGAPS_PJSR_HASH_RESULT");
      return hex;
   }
   function readExact(name, minimum, maximum, expected) {
      var path = storage.resolveReadOnlyInput(name);
      var entry = retain("FILE", new File());
      var f = entry.native;
      var bytes, primary, failed = false;
      try {
         f.openForReading(path);
         var size = f.size;
         demand(f.isOpen && f.position === 0 && Number.isSafeInteger(size) &&
                size >= minimum && size <= maximum, "IGAPS_PJSR_INPUT_RANGE");
         bytes = f.read(byteArrayType,size);
         demand(bytes && bytes.length === size && f.position === size && f.size === size,
                "IGAPS_PJSR_INPUT_SHORT_OR_CHANGED");
         demand(sha(bytes) === expected,"IGAPS_PJSR_INPUT_HASH");
      } catch (err) {
         primary = err;
         failed = true;
      }
      try {
         releaseEntry(entry,function(file) {
            if (file.isOpen) file.close();
            demand(!file.isOpen,"IGAPS_PJSR_FILE_CLOSE_READBACK");
         });
      } catch (closeError) {
         var combined = Error("IGAPS_PJSR_FILE_RETAINED");
         combined.primaryFailed = failed;
         combined.primary = primary;
         combined.closeError = closeError;
         combined.entry = entry;
         retained.failures.push(combined);
         throw combined;
      }
      if (failed) throw primary;
      return bytes;
   }
   function checkPlane(array,length) {
      demand(array && array.length === length, "IGAPS_PJSR_PIXEL_COUNT");
      for (var i=0;i<length;++i)
         demand(Number.isFinite(array[i]) && array[i]>=0 && array[i]<=1,"IGAPS_PJSR_SAMPLE_INVALID");
   }
   function ownedImage(im) {
      var entry = retain("IMAGE",im);
      if (im.width !== 64 || im.height !== 64 || im.numberOfChannels !== 1 ||
          im.bitsPerSample !== 32 || !im.isReal) {
         releaseEntry(entry,function(i){i.free();});
         throw Error("IGAPS_PJSR_IMAGE_FORMAT");
      }
      return im;
   }
   return {
      readManifest: function(expected) {
         var bytes = readExact("manifest-scienza.json",1,8388608,expected);
         return {value:JSON.parse(bytes.utf8ToString()),sha256:expected};
      },
      begin: function() {
         var sentinel = new ByteArray(new Float32Array([1]));
         demand(sentinel.toHex().toLowerCase()==="0000803f","IGAPS_PJSR_ENDIAN");
         storage.beginExclusive();
      },
      openVerifiedInput: function(input) {
         demand(/^[A-Za-z0-9-]+\.f32$/.test(input.name),"IGAPS_PJSR_INPUT_NAME");
         var pixels = readExact(input.name,16384,16384,input.sha256).toFloat32Array();
         checkPlane(pixels,4096);
         return ownedImage(new Image(pixels,64,64,1));
      },
      newTarget: function() {
         return ownedImage(new Image(64,64,1));
      },
      release: function(im) {
         for (var i=0;i<retained.resources.length;++i) {
            var entry=retained.resources[i];
            if (entry.kind==="IMAGE" && entry.native===im) {
               releaseEntry(entry,function(image){image.free();});
               return;
            }
         }
         throw Error("IGAPS_PJSR_IMAGE_NOT_OWNED");
      },
      stageInterior: function(name,target) {
         demand(/^[A-Za-z0-9-]+\.f32$/.test(name),"IGAPS_PJSR_OUTPUT_NAME");
         var pixels=target.toFloat32Array(1,1,63,63,0);
         checkPlane(pixels,3844);
         var bytes=new ByteArray(pixels), digest=sha(bytes);
         demand(bytes.length===15376,"IGAPS_PJSR_OUTPUT_SIZE");
         var row=storage.stageExclusive(name,bytes,digest);
         demand(row && row.name===name && row.bytes===15376 && row.sha256===digest,
                "IGAPS_PJSR_STAGE_READBACK");
         return row;
      },
      sealNumericalInventory: function(inventory) {
         demand(retained.resources.length===0 && retained.failures.length===0,
                "IGAPS_PJSR_RETAINER_NOT_EMPTY");
         var bytes=ByteArray.stringToUTF8(JSON.stringify(inventory));
         var digest=sha(bytes);
         var info=storage.sealExclusive("uscite.json",bytes,digest);
         demand(info && info.name==="uscite.json" && info.bytes===bytes.length &&
                info.sha256===digest,"IGAPS_PJSR_SEAL_READBACK");
      },
      retainFailure: function(error) {
         retained.failures.push(error);
      }
   };
}
