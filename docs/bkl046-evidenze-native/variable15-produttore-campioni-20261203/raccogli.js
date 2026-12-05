/* Host component. Deliberately has no launch, filesystem, or entry point. */
var CfaSampler = (function () {
   "use strict";
   const root = "O:/BKL046-Variable15-bound-20261203";
   const fixture = "47581e2337bd18aa047e7bd95bfb796f98da930a770d426ee5e16cf005a90728";
   const prediction = "39b7f163edda34ccfa0ecb8e49282a8e26e7422101e181ee19086068791d72c8";
   const binding = "1ed958186e6395c754cbc3cc2ded6433d1b73699f65c56e39f0441ef0c8187ec";
   const axis = [16,17,23,24,28,29,30,31,34,41];
   const coords = [].concat(...axis.map(x => axis.map(y => [x,y])));
   const patterns = ["RGGB","BGGR","GRBG","GBRG"];
   const scenes = ["flat","blueImpulse","spatialGradient"];
   const geometries = ["translation","projective"];
   const guard = 1e-7;

   function need(value, message) {
      if (!value) throw Error(message);
   }

   function config(caseSpec) {
      if (caseSpec.kernel === "Square" && caseSpec.useLUT === false) return "Square";
      need(caseSpec.kernel === "Variable15" && typeof caseSpec.useLUT === "boolean", "CONFIGURATION");
      return caseSpec.useLUT ? "Variable15/LUT" : "Variable15/direct";
   }

   function key(caseSpec) {
      return [caseSpec.pattern,caseSpec.scene,caseSpec.geometry].join("/");
   }

   function validate(plan) {
      need(plan.bindingSha256 === binding && plan.root === root, "BINDING");
      need(Array.isArray(plan.cases) && plan.cases.length === 72, "CASE_COUNT");
      const seen = new Set;
      for (const spec of plan.cases) {
         need(patterns.includes(spec.pattern) && scenes.includes(spec.scene) &&
              geometries.includes(spec.geometry), "CASE_DOMAIN");
         const identity = key(spec) + "|" + config(spec);
         need(!seen.has(identity), "DUPLICATE_CASE");
         seen.add(identity);
         need(Array.isArray(spec.sidecars) && spec.sidecars.length === 4, "SIDECAR_COUNT");
         for (let frame=0; frame<4; ++frame) {
            const expected = ["sidecars/" + spec.pattern,spec.scene,spec.geometry,String(frame)].join("-") + ".xdrz";
            need(spec.sidecars[frame] === expected, "SIDECAR_NAME");
         }
      }
   }

   function configure(process, api, spec) {
      process.inputData = spec.sidecars.map(path => [true,root+"/"+path,""]);
      process.scale = 2; process.dropShrink = 1; process.kernelGridSize = 16;
      process.kernelFunction = spec.kernel === "Square" ? api.square : api.variable15;
      process.originX = .5; process.originY = .5;
      process.enableCFA = true; process.cfaPattern = spec.pattern;
      process.enableRejection = false; process.enableImageWeighting = false;
      process.enableSurfaceSplines = false; process.enableLocalDistortion = false;
      process.enableLocalNormalization = false; process.enableAdaptiveNormalization = false;
      process.useROI = false; process.closePreviousImages = false;
      process.useLUT = spec.useLUT; process.truncateOnOutOfRange = false;
      process.noGUIMessages = true; process.showImages = false; process.onError = api.abort;
   }

   function collect(window,api) {
      const image = window.mainView.image;
      need(image.width === 64 && image.height === 64 && image.numberOfChannels === 3 &&
           image.isReal === true, "OUTPUT_GEOMETRY");
      const full = api.rect(0,0,64,64);
      const channels = [];
      for (let c=0; c<3; ++c) {
         const data = new Float32Array(4096);
         data.fill(NaN);
         image.getSamples(data,full,c);
         for (const value of data) need(Number.isFinite(value),"NONFINITE_OUTPUT");
         channels.push(data);
      }
      return channels;
   }

   function bindOwned(process, api, before, owned) {
      const ids = [process.integrationImageId,process.weightImageId];
      need(ids.every(id => typeof id === "string" && id.length && !before.has(id)) &&
           ids[0] !== ids[1], "OUTPUT_IDENTITY");
      for (const id of ids) {
         const win = api.windowById(id);
         need(win && !win.isNull && win.mainView.id === id, "OUTPUT_WINDOW");
         owned.push(win);
      }
   }

   function run(plan, api) {
      validate(plan);
      need(api.build === 1719, "BUILD");
      let interrupted = false;
      const cases = [];
      for (const spec of plan.cases) {
         const record = {case:key(spec),configuration:config(spec),state:"NOT_RUN"};
         cases.push(record);
         if (interrupted) continue;
         const owned = [];
         try {
            const before = new Set(api.windowIds());
            const process = api.newDrizzle();
            configure(process,api,spec);
            record.parametersBefore = process.toSource();
            const result = process.executeGlobal();
            bindOwned(process,api,before,owned);
            need(result === true, "DRIZZLE_FALSE");
            const signal = collect(owned[0],api);
            const weight = collect(owned[1],api);
            record.samples = coords.map(([x,y]) => {
               const pixel = 64*y+x;
               return weight.map((plane,c) => {
                  const value = plane[pixel];
                  need(value >= 0,"NEGATIVE_WEIGHT");
                  return [value,value>guard ? signal[c][pixel] : null];
               });
            });
            record.state = "OBSERVED";
         } catch (error) {
            record.state = "FAILED";
            record.error = String(error);
            interrupted = true;
         } finally {
            for (const window of owned.reverse()) {
               try {
                  const id = window.mainView.id;
                  window.forceClose();
                  need(!api.windowIds().includes(id),"OUTPUT_STILL_OPEN");
               } catch (error) {
                  record.state = "FAILED";
                  record.cleanupError = String(error);
                  interrupted = true;
               }
            }
         }
      }
      return {schema:"BKL046_CFA_SAMPLED_OUTPUTS_V1",fixtureSha256:fixture,
              predictionPayloadSha256:prediction,bindingSha256:binding,build:api.build,
              coordinates:coords,cases:cases};
   }

   return {run:run};
})();