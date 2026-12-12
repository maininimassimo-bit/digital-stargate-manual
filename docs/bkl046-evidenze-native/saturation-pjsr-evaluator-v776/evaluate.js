/* PJSR library. The calling supervisor owns the storage and reservation. */
function evaluateSaturationFixture(adapter) {
   var fixtureHash = "5f84d7d057dc8b731e2239a64b5eea8cee86594531372f2aa9fccf803ebd3dd3";
   var side = 45;
   var pixels = side*side;
   var methods = ["long_only","core_only","trail_hard","trail_taper_two","trail_taper_three"];

   function demand(ok, reason) {
      if (!ok) throw Error(reason);
   }

   function plane(reference, kind, scale) {
      demand(reference && /^plane-\d{3}\.f32$/.test(reference.name) &&
             /^[0-9a-f]{64}$/.test(reference.sha256), "SATURATION_PLANE_ID");
      var image = adapter.openVerifiedInput(reference);
      try {
         var raw = image.toFloat32Array(9,9,54,54,0);
         demand(raw && raw.length === pixels, "SATURATION_PLANE_BOUNDS");
         var decoded = new Float64Array(pixels);
         for (var i = 0; i < pixels; ++i) {
            var v = raw[i];
            demand(Number.isFinite(v) && v >= 0 && v <= 1, "SATURATION_PLANE_SAMPLE");
            if (kind === "binary") demand(v === 0 || v === 1, "SATURATION_BINARY_MASK");
            decoded[i] = kind === "signal" ? (v-0.5)*scale : v;
         }
         return decoded;
      } finally {
         adapter.release(image);
      }
   }

   function peakCount(a, support, aperture) {
      var maximum = -Infinity;
      for (var i = 0; i < pixels; ++i)
         if (aperture[i] && support[i]) maximum = Math.max(maximum,a[i]);
      var count = 0;
      for (var y = 1; y < side-1; ++y) {
         for (var x = 1; x < side-1; ++x) {
            var n = y*side+x;
            if (!aperture[n] || !support[n] || a[n] <= 0.05*maximum) continue;
            var peak = true;
            for (var dy = -1; dy <= 1; ++dy)
               for (var dx = -1; dx <= 1; ++dx)
                  if ((dx || dy) && (!support[n+dy*side+dx] || a[n] <= a[n+dy*side+dx])) peak = false;
            if (peak) ++count;
         }
      }
      return count;
   }

   function measure(guide, ref, long, support, aperture, boundary, weight) {
      var apertureFlux = 0, apertureResidual = 0, sumCore = 0, coreCount = 0, peak = 1;
      var result = new Float64Array(pixels), residual = new Float64Array(pixels);
      for (var i = 0; i < pixels; ++i) {
         if (weight[i] > 0 && !support[i]) return {status:"REPLACEMENT_SUPPORT_DQ"};
         result[i] = long[i]+(guide[i]-long[i])*weight[i];
         residual[i] = result[i]-ref[i];
         if (aperture[i]) {
            demand(support[i] === 1, "SATURATION_APERTURE_SUPPORT");
            apertureFlux += ref[i];
            apertureResidual += residual[i];
         }
         var x = i%side-22, y = Math.floor(i/side)-22;
         if (x*x+y*y <= 9 && support[i]) {
            peak = Math.max(peak,ref[i]);
            sumCore += residual[i]*residual[i];
            ++coreCount;
         }
      }
      demand(apertureFlux > 0, "SATURATION_FLUX_DENOMINATOR");
      var edgeSum = 0, edgeCount = 0;
      for (var j = 0; j < pixels; ++j) {
         if (!support[j]) continue;
         var n = [j%side < side-1 ? j+1 : -1,j+side < pixels ? j+side : -1];
         for (var k = 0; k < n.length; ++k)
            if (n[k] >= 0 && support[n[k]] && boundary[j] !== boundary[n[k]]) {
               var d = residual[n[k]]-residual[j];
               edgeSum += d*d;
               ++edgeCount;
            }
      }
      if (edgeCount < 15 || !coreCount) return {status:"INCOMPLETE_BOUNDARY"};
      return {status:"OK",apertureRelativeError:apertureResidual/apertureFlux,
              coreRmsRelativeToReferencePeak:Math.sqrt(sumCore/coreCount)/peak,
              boundaryGradientRmsRelativeToReferencePeak:Math.sqrt(edgeSum/edgeCount)/peak,
              peakCount:peakCount(result,support,aperture),referencePeakCount:peakCount(ref,support,aperture)};
   }

   try {
      adapter.begin();
      var fixture = adapter.readManifest(fixtureHash).value;
      demand(fixture.schema === "bkl046-saturation-repair-image-fixture-v1" &&
             fixture.width === 64 && fixture.height === 64 && fixture.channels === 1 &&
             fixture.type === "float32-little-endian" && fixture.dataOriginPixels.join(",") === "9,9" &&
             fixture.dataSizePixels.join(",") === "45,45" && fixture.scenarios.length === 32,
             "SATURATION_FIXTURE_CONTRACT");
      var checks = 0, refused = 0, maxDifference = 0, ledger = [];
      var numeric = ["apertureRelativeError","coreRmsRelativeToReferencePeak","boundaryGradientRmsRelativeToReferencePeak"];
      for (var i = 0; i < fixture.scenarios.length; ++i) {
         var row = fixture.scenarios[i];
         demand(Number.isFinite(row.scale) && row.scale > 0 && row.guideReferenceLong.length === 3,
                "SATURATION_SCENARIO_FORMAT");
         var guide = plane(row.guideReferenceLong[0],"signal",row.scale);
         var ref = plane(row.guideReferenceLong[1],"signal",row.scale);
         var long = plane(row.guideReferenceLong[2],"signal",row.scale);
         var support = plane(row.support,"binary");
         var aperture = plane(row.aperture,"binary");
         var boundary = plane(row.trailBoundary,"binary");
         var methodsOut = {};
         for (var m = 0; m < methods.length; ++m) {
            var name = methods[m];
            var got = measure(guide,ref,long,support,aperture,boundary,plane(row.weights[name],"weight"));
            var expected = row.expected[name];
            demand(expected && got.status === expected.status, "SATURATION_STATUS_MISMATCH");
            ++checks;
            if (got.status === "OK") {
               demand(got.peakCount === expected.peakCount &&
                      got.referencePeakCount === expected.referencePeakCount, "SATURATION_PEAK_MISMATCH");
               for (var p = 0; p < numeric.length; ++p) {
                  var key = numeric[p];
                  var difference = Math.abs(got[key]-expected[key]);
                  demand(Number.isFinite(difference) && difference <= 1e-5, "SATURATION_METRIC_MISMATCH");
                  maxDifference = Math.max(maxDifference,difference);
               }
            } else {
               demand(got.status === "REPLACEMENT_SUPPORT_DQ", "SATURATION_UNEXPECTED_REFUSAL");
               ++refused;
            }
            methodsOut[name] = got;
         }
         ledger.push({pixel:row.pixel,roots:row.roots,methods:methodsOut});
      }
      demand(checks === 160 && refused === 2, "SATURATION_ACCOUNTING_MISMATCH");
      var result = {schema:"bkl046-saturation-repair-metrics-v1",fixtureSha256:fixtureHash,
                    cases:ledger.length,checks:checks,apertureRefusals:refused,
                    maximumMetricDifference:maxDifference,rows:ledger};
      adapter.sealNumericalInventory(result);
      return result;
   } catch (error) {
      adapter.retainFailure(error);
      throw error;
   }
}