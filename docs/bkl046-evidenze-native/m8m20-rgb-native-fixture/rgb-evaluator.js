
'use strict';
function traceCfaRgb(tile,width,height) {
  if(!(tile instanceof Float32Array)||tile.length!==width*height||width!==64||height!==64)
    throw Error('RGB_LINEAGE_TILE');
  const ceiling=65535;
  const scales={R:7,G:9,B:11};
  const totals={};
  for(const [band,num] of Object.entries(scales)){
    const row={cfaOnly:0,both:0,normalizationOnly:0,newOutputCeiling:0,atOutputCeiling:0,
      newlyHiddenByScale:0,rawContributor:0,baselineCeiling:0};
    for(let y=2;y<height-2;y++){
      for(let x=2;x<width-2;x++){
        const oddY=y%2,oddX=x%2;
        let offsets;
        if(band==='G') offsets=oddY!==oddX?[[0,0]]:[[-1,0],[1,0],[0,-1],[0,1]];
        else {
          const anchor=band==='R'?0:1;
          const yy=oddY===anchor?[0]:[-1,1];
          const xx=oddX===anchor?[0]:[-1,1];
          offsets=yy.flatMap(dy=>xx.map(dx=>[dy,dx]));
        }
        let sum=0;
        let ancestor=false;
        for(const [dy,dx] of offsets){
          const value=tile[(y+dy)*width+x+dx];
          if(!Number.isInteger(value)||value<0||value>ceiling) throw Error('RGB_LINEAGE_CODE');
          sum+=value;
          ancestor ||= value===ceiling;
        }
        const baseline=sum===ceiling*offsets.length;
        const output=sum*num>=ceiling*offsets.length*10;
        row.cfaOnly+=Number(ancestor&&!output);
        row.both+=Number(ancestor&&output);
        row.normalizationOnly+=Number(!ancestor&&output);
        row.newOutputCeiling+=Number(!baseline&&output);
        row.atOutputCeiling+=Number(output);
        row.newlyHiddenByScale+=Number(baseline&&!output);
        row.rawContributor+=Number(ancestor);
        row.baselineCeiling+=Number(baseline);
      }
    }
    totals[band]=row;
  }
  return totals;
}

