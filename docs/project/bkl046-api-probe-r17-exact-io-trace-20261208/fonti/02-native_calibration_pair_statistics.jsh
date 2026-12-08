/* Candidate pure diagnostic extension. Load the existing DSGDarkStats first.
 * No File/ImageWindow/process APIs. The reviewed native owner must supply
 * original mapped samples, source/History verification and a budget monitor.
 * Spatial sample scatter is not detector gain/read noise or an IID attestation.
 */
function DSGCalibrationPairStatistics(left, right, width, height, regions, monitor) {
   function need(ok, code) { if (!ok) throw Error('CAL_PAIR_' + code); }
   function integer(v, lo, hi) { return Number.isInteger(v) && v >= lo && v <= hi; }
   need(typeof monitor === 'function', 'MONITOR_REQUIRED');
   monitor();
   need(typeof DSGDarkStats === 'object' && typeof DSGDarkStats.update === 'function' &&
        typeof DSGDarkStats.variance === 'function', 'ORIGINAL_STATS_REQUIRED');
   need(integer(width, 1, 100000) && integer(height, 1, 100000) &&
        width * height >= 2 && width * height <= 5944320, 'GEOMETRY');
   need(left instanceof Float64Array && right instanceof Float64Array &&
        left.length === width * height && right.length === left.length, 'SAMPLES');
   need(Array.isArray(regions) && regions.length <= 9, 'REGIONS');
   var names = {}, planned = [{regionRef:'FULL_FRAME', x:0, y:0, width:width, height:height}];
   for (var i = 0; i < regions.length; ++i) {
      var r = regions[i];
      need(r && typeof r === 'object' && !Array.isArray(r) &&
           Object.keys(r).sort().join(',') === 'height,regionRef,width,x,y', 'REGION_FIELDS');
      need(typeof r.regionRef === 'string' && /^[A-Za-z0-9-]{1,64}$/.test(r.regionRef) &&
           r.regionRef !== 'FULL_FRAME' && !Object.prototype.hasOwnProperty.call(names, r.regionRef), 'REGION_ID');
      names[r.regionRef] = true;
      need(integer(r.x,0,width-1) && integer(r.y,0,height-1) &&
           integer(r.width,1,width-r.x) && integer(r.height,1,height-r.y) &&
           r.width*r.height >= 2, 'REGION_GEOMETRY');
      planned.push({regionRef:r.regionRef,x:r.x,y:r.y,width:r.width,height:r.height});
   }
   var output = [], steps = 0;
   function check() { if (++steps >= 4096) { steps=0;monitor(); } }
   for (var regionIndex=0; regionIndex<planned.length; ++regionIndex) {
      monitor();
      var region=planned[regionIndex], mean=new Float64Array(3), m2=new Float64Array(3);
      var values=new Float64Array(3), count=0, zero=[0,0], one=[0,0], integerSums=[0,0,0];
      var centered=new Float64Array(3), anchor=null;
      var previousMean=new Float64Array(3),previousM2=new Float64Array(3),compensation=new Float64Array(3);
      var minimum=[Infinity,Infinity,Infinity], maximum=[-Infinity,-Infinity,-Infinity];
      for (var y=region.y; y<region.y+region.height; ++y) {
         for (var x=region.x; x<region.x+region.width; ++x) {
            var p=y*width+x, a=left[p], b=right[p];
            need(Number.isFinite(a) && Number.isFinite(b) && a>=0 && a<=1 && b>=0 && b<=1, 'NATIVE_SAMPLE');
            // The admitted source contract is raw UInt16. Recover the integer
            // before subtraction; rounded mapped values can otherwise create
            // spurious scatter in a perfectly constant ADU difference.
            var ai=Math.round(a*65535),bi=Math.round(b*65535),di=ai-bi;
            need(a===ai/65535 && b===bi/65535, 'NATIVE_SAMPLE_MAPPING');
            values[0]=a;values[1]=b;values[2]=di/65535;
            if(anchor===null)anchor=[ai,bi,di];
            // Variance is translation-invariant. Center in exact integer ADU
            // before mapping, so a large electronic pedestal does not erode
            // the precision of low-amplitude spatial fluctuations.
            centered[0]=(ai-anchor[0])/65535;
            centered[1]=(bi-anchor[1])/65535;
            centered[2]=(di-anchor[2])/65535;
            // At most 5,944,320 * 65,535 < 2^39: all three sums and
            // count*65535 are exact integers in binary64, including negatives.
            integerSums[0]+=ai;integerSums[1]+=bi;integerSums[2]+=di;
            previousMean.set(mean);previousM2.set(m2);
            DSGDarkStats.update(mean,m2,centered,++count);
            // Keep the original mean recurrence and original validation. Add
            // compensated accumulation of the same Welford M2 increment so
            // millions of small terms are not lost in the growing M2 sum.
            for(var momentAxis=0;momentAxis<3;++momentAxis) {
               var increment=(centered[momentAxis]-previousMean[momentAxis])*(centered[momentAxis]-mean[momentAxis]);
               var adjusted=increment-compensation[momentAxis];
               var updated=previousM2[momentAxis]+adjusted;
               compensation[momentAxis]=(updated-previousM2[momentAxis])-adjusted;
               need(Number.isFinite(updated) && updated>=0 && Number.isFinite(compensation[momentAxis]), 'COMPENSATED_MOMENT');
               m2[momentAxis]=updated;
            }
            for (var axis=0;axis<3;++axis) {
               minimum[axis]=Math.min(minimum[axis],values[axis]);
               maximum[axis]=Math.max(maximum[axis],values[axis]);
            }
            if(a===0)++zero[0];if(b===0)++zero[1];
            if(a===1)++one[0];if(b===1)++one[1];
            check();
         }
      }
      var variance=DSGDarkStats.variance(m2,count);
      output.push({regionRef:region.regionRef,geometry:{x:region.x,y:region.y,width:region.width,height:region.height},
         samples:count,axes:['LEFT','RIGHT','LEFT_MINUS_RIGHT'],
         means:[integerSums[0]/(count*65535),integerSums[1]/(count*65535),integerSums[2]/(count*65535)],
         sampleVariances:[variance[0],variance[1],variance[2]],
         minima:minimum,maxima:maximum,nativeZeroSamples:zero,nativeOneSamples:one});
   }
   monitor();
   return {protocol:'DSG_CALIBRATION_PAIR_SPATIAL_STATISTICS_V1',
      meanUnit:'PIXINSIGHT_NATIVE_SAMPLE',varianceUnit:'PIXINSIGHT_NATIVE_SAMPLE_SQUARED',
      differenceConvention:'LEFT_MINUS_RIGHT',regions:output,
      admittedMapping:'RAW_UINT16_DIVIDED_BY_65535_EXACT_ROUNDTRIP',
      meanArithmetic:'EXACT_BOUNDED_INTEGER_SUM_ONE_FINAL_DIVISION',
      varianceArithmetic:'EXISTING_WELFORD_WITH_COMPENSATED_M2_INCREMENT_ON_INTEGER_CENTERED_UINT16_VALUES',
      supportPolicy:'FULL_FRAME_PLUS_PREDECLARED_REGIONS_NO_PIXEL_REJECTION',
      overlappingSummariesIndependent:false,iidAttested:false,detectorStationarityAttested:false,
      illuminationEqualityAttested:false,physicalGainElectronsPerADU:null,readNoiseElectrons:null,
      fullPhysicalVariance:null,significance:null,scientificValidation:'NOT_VALIDATED',qualifiedControls:0};
}
