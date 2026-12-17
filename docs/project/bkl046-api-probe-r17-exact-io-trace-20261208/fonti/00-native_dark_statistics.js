var DSGDarkStats = {
 update: function(mean,m2,samples,count) {
  if (!Number.isInteger(count)||count<1||mean.length!==m2.length||mean.length!==samples.length) throw Error('WELFORD_GEOMETRY');
  for(var i=0;i<samples.length;++i){var value=samples[i];if(!Number.isFinite(value))throw Error('NONFINITE_SAMPLE');var delta=value-mean[i];mean[i]+=delta/count;m2[i]+=delta*(value-mean[i]);if(!Number.isFinite(mean[i])||!Number.isFinite(m2[i])||m2[i]<0)throw Error('INVALID_MOMENT');}
 },
 variance: function(m2,count) {
  if(!Number.isInteger(count)||count<2)throw Error('VARIANCE_SAMPLE_COUNT');
  var output=new Float64Array(m2.length);
  for(var i=0;i<m2.length;++i){if(!Number.isFinite(m2[i])||m2[i]<0)throw Error('INVALID_MOMENT');output[i]=m2[i]/(count-1);}
  return output;
 }
};
