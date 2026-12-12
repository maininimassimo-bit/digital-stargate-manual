/* The parent supplies the verified PJSR storage adapter and owns the reservation. */
function evaluateG191B2BAperture(adapter) {
   var pin = "5206a2839be5afc607b29aba869646f9334db583a6952afa16c955048d7c4e19";
   var pixels = 111 * 111;

   function need(condition, reason) {
      if (!condition) throw Error(reason);
   }
   function readPlane(tiles) {
      need(Array.isArray(tiles) && tiles.length === 4, "G191_TILE_COUNT");
      var values = new Float32Array(4 * 4096);
      for (var i = 0; i < tiles.length; ++i) {
         var ref = tiles[i];
         need(/^g191b2b-(short|long|masks)-[0-3]\.f32$/.test(ref.name) &&
              /^[0-9a-f]{64}$/.test(ref.sha256), "G191_TILE_ID");
         var im = adapter.openVerifiedInput(ref);
         try {
            var data = im.toFloat32Array(0, 0, 64, 64, 0);
            need(data && data.length === 4096, "G191_TILE_LENGTH");
            for (var k = 0; k < data.length; ++k)
               need(Number.isFinite(data[k]) && data[k] >= 0 && data[k] <= 1, "G191_SAMPLE");
            values.set(data, i * 4096);
         } finally {
            adapter.release(im);
         }
      }
      for (var n = pixels; n < values.length; ++n) need(values[n] === 0, "G191_PADDING");
      return values;
   }
   function median(a) {
      need(a.length > 0, "G191_SKY_EMPTY");
      a.sort(function(x,y) { return x-y; });
      var mid = Math.floor(a.length / 2);
      return a.length % 2 ? a[mid] : (a[mid-1]+a[mid])/2;
   }
   function near(observed, expected, tolerance) {
      return Number.isFinite(observed) && Number.isFinite(expected) &&
             Math.abs(observed-expected) <= tolerance * Math.max(1, Math.abs(expected));
   }

   adapter.begin();
   var checked = adapter.readManifest(pin), fixture = checked.value;
   need(checked.sha256 === pin && fixture.schema === "BKL046_G191B2B_9661_PJSR_APERTURE_FIXTURE_V1" &&
        fixture.tileSide === 64 && fixture.stampSide === 111 &&
        fixture.cases.length === 4 && fixture.exposureSeconds.join(",") === "0.5079,3" &&
        fixture.fullWellPixels === 14 && fixture.encircledEnergy === 0.946 &&
        fixture.maskCodes.divisor === 16 && fixture.signalScale > 0, "G191_CONTRACT");
   var short = readPlane(fixture.channelFields.short);
   var long = readPlane(fixture.channelFields.long);
   var mask = readPlane(fixture.channelFields.masks);
   var results = [], modes = ["circleIncludesRecordedDQ256","excludeOnlyLongDQ256"];
   for (var c = 0; c < fixture.cases.length; ++c) {
      var expected = fixture.cases[c];
      var skyBit = c < 2 ? 4 : 8;
      var longBit = c % 2 === 0 ? 1 : 2;
      need(expected.mode === modes[c%2], "G191_MODE_ORDER");
      var skyS = [], skyL = [];
      var countS = 0, countL = 0, sumS = 0, sumL = 0;
      for (var j = 0; j < pixels; ++j) {
         var code = mask[j]*16;
         need(Number.isInteger(code) && code >= 0 && code < 16 && (!(code&2) || (code&1)), "G191_MASK");
         var s = (short[j]-.5)*fixture.signalScale;
         var l = (long[j]-.5)*fixture.signalScale;
         if (code & skyBit) { skyS.push(s); skyL.push(l); }
         if (code & 1) { sumS += s; ++countS; }
         if (code & longBit) { sumL += l; ++countL; }
      }
      need(skyS.length === expected.skyCount && countS === expected.shortCount &&
           countL === expected.longCount, "G191_MASK_COUNTS");
      var shortRate = (sumS-countS*median(skyS)) / fixture.exposureSeconds[0];
      var longRate = (sumL-countL*median(skyL)) / fixture.exposureSeconds[1];
      var ratio = longRate/shortRate-1;
      need(near(shortRate,expected.shortRate,1e-10) &&
           near(longRate,expected.longRate,1e-10) &&
           near(ratio,expected.ratioMinusOne,1e-10), "G191_NUMERIC");
      var flux = longRate*fixture.photflam[1]/fixture.encircledEnergy;
      var comparison = {};
      Object.keys(fixture.calspecPhotonWeightedMeanFlam).sort().forEach(function(name) {
         var reference = fixture.calspecPhotonWeightedMeanFlam[name];
         need(Number.isFinite(reference) && reference > 0, "G191_CALSPEC");
         comparison[name] = flux/reference-1;
      });
      results.push({mode:expected.mode,skyPixels:expected.skyPixels,shortRate:shortRate,
                    longRate:longRate,ratioMinusOne:ratio,calspecRelativeDifference:comparison});
   }
   return {schema:"BKL046_G191B2B_PJSR_APERTURE_RESULT_V1",fixtureSha256:pin,cases:results};
}
