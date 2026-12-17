"""Measure the fixed OH index after selected detector corrections with the archived masters."""
from hashlib import sha256
import json
from pathlib import Path
import sys

root, work, runtime, output=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
import numpy as np
from astropy.io import fits

previous=root/"BKL046-30Dor-A826-grezzi-cielo-illuminazione-20261204"
masters=root/"BKL046-30Dor-A826-master-integrali-20261204"

def checked(path,pin):
    blob=path.read_bytes()
    if sha256(blob).hexdigest()!=pin:
        raise ValueError(f"Different content: {path.name}")
    return blob

pins=dict(rawCode="b5c7bc991756e589bdbef91a9b4e5a03319e0a2f185275ea8479e088bae7b9c1",
          rawReport="38dbb4ec90bb9bebc26866a55e7262195a117db5ffaca4083343f8565ff9f35a",
          skyAcquisition="c0516e15839163121aa446c241979212b0379fa6178073bac8bb30b95ed10fbf",
          biasReport="417cb290a7a9e8d5436ed3807f294787e934944dfd4f5db5c8bc6638311724c5",
          flatReport="b70b5301208ab5270618bc7fce91c6f14ecd51d1027785ad53a1d7a928d2d913")
source=checked(previous/"misura-oh-grezzo.py",pins["rawCode"]).decode().replace("\r\n","\n")
raw_report=json.loads(checked(previous/"riscontro-oh-grezzo.json",pins["rawReport"]))
checked(previous/"riscontro.json",pins["skyAcquisition"])
before,needle,found=source.partition("\nresults=[]")
if not needle:
    raise ValueError("Pinned raw replay entry point changed")
old="    wavelengths,counts=wavelengths[okay],counts[okay]"
if before.count(old)!=1:
    raise ValueError("Pinned raw slice selection changed")
before=before.replace(old,old+"\n    samples[s]=(x[okay],y[okay],wavelengths,counts)")
before=before.replace("root, work, runtime, output=map(Path,sys.argv[1:])","root, work, runtime, output=paths")
context=dict(paths=(root,previous,runtime,output),samples={})
exec(compile(before,str(previous/"misura-oh-grezzo.py"),"exec"),context)

mfiles={}
for name,role in (("bias","MASTER_BIAS"),("flat","MASTER_FLAT")):
    row,=json.loads(checked(masters/f"riscontro-{name}.json",pins[name+"Report"]))["records"]
    file=masters/(row["archiveId"].replace(":","-")+".fits")
    if row["category"]!=role or file.stat().st_size!=row["bytes"]:
        raise ValueError("Master role or size differs")
    mfiles[name]=file
    pins[name+"FullArchiveSha256FromVerifiedInventory"]=row["sha256"]

recipe={}
for leaf in ("muse_quadrants.c","muse_basicproc.c"):
    root_src=context["cat"]/"recipe-reference"
    pair=[(root_src/ver/leaf).read_bytes() for ver in ("1.6","1.6.2")]
    if pair[0]!=pair[1]:
        raise ValueError(f"Adjacent implementations differ: {leaf}")
    recipe[leaf]=sha256(pair[0]).hexdigest()
pins["adjacentPipelineSources"]=recipe
offsets=context["tests"]
center=context["pair_center"]

def make_overscan_models(raw,quadrant,degree):
    # Vertical windows use the three-column exclusion recorded in the master.
    right=quadrant in (2,3)
    top=quadrant in (3,4)
    x0,x1=(2112,2141) if right else (2083,2112)
    y0,y1=(2120,4240) if top else (32,2120)
    strip=raw[y0:y1,x0:x1]
    good=(strip>0)&(strip<=65500)
    if not np.all(good.sum(axis=1)>=20):
        raise ValueError("Sparse vertical overscan")
    row_med=np.nanmedian(np.where(good,strip,np.nan),axis=1)
    row_raw=np.arange(y0+1,y1+1)
    # This robust row-median fit is a sensitivity model, independent of CPL's rejection.
    workmask=np.ones(len(row_med),bool)
    for _ in range(3):
        model=np.polynomial.Polynomial.fit(row_raw[workmask],row_med[workmask],degree)
        residual=row_med-model(row_raw)
        spread=1.4826*np.median(np.abs(residual-np.median(residual)))
        workmask=np.abs(residual-np.median(residual))<=max(1.,5*spread)
    return model

def measure(wave,signal,shift):
    dist=wave-(center+shift)
    core=np.abs(dist)<=.625
    blue=(dist>=-2.5)&(dist<=-1.25)
    red=(dist>=1.25)&(dist<=2.5)
    counts=[int(m.sum()) for m in (core,blue,red)]
    if min(counts)<8:
        raise ValueError("Insufficient paired sampling")
    return dict(delta=float(np.median(signal[core])-.5*(np.median(signal[blue])+np.median(signal[red]))),
                support=counts)

def aggregate(rows,mode,key):
    deltas=np.asarray([r["statistics"][mode][key]["delta"] for r in rows])
    return dict(median=float(np.median(deltas)),positive=int((deltas>0).sum()),
                q10=float(np.quantile(deltas,.1)),q90=float(np.quantile(deltas,.9)))

results=[]
with fits.open(context["path"],memmap=True) as raw, fits.open(mfiles["bias"],memmap=True) as bias, fits.open(mfiles["flat"],memmap=True) as flat:
    for ifu in (1,24):
        name=f"CHAN{ifu:02}"
        previous_record,=[r for r in raw_report["rows"] if r["channel"]==name]
        with fits.open(context["sources"]["TRACE_TABLE"],memmap=False) as t, fits.open(context["sources"]["WAVECAL_TABLE"],memmap=False) as w:
            traces={int(row["SliceNo"]):row for row in t[name].data}
            waves={int(row["SliceNo"]):row for row in w[name].data}
            trim=context["trim"](raw[name])
            plain=[context["extract_table"](traces[i],waves[i],trim) for i in range(1,49)]
        if plain!=previous_record["slices"]:
            raise ValueError("Frozen raw-sample replay differs")
        raw_image=raw[name].data
        gains=np.array([raw[name].header[f"ESO DET OUT{i} GAIN"] for i in range(1,5)])
        if any(g<=0 for g in gains) or bias[f"{name}.DATA"].header["BUNIT"]!="adu":
            raise ValueError("Units or gains differ")
        ovsc={d:[make_overscan_models(raw_image,q,d) for q in range(1,5)] for d in (1,2,5)}
        data=context["samples"]
        low=min(y.min() for x,y,w,v in data.values())-1
        high=max(y.max() for x,y,w,v in data.values())
        windows={}
        unit_sums={}
        for product,by_name in (("bias",bias),("flat",flat)):
            for plane in ("DATA","DQ"):
                subset=by_name[f"{name}.{plane}"].section[low:high,:]
                windows[product+"-"+plane]=subset
                unit_sums[product+"-"+plane]=sha256(np.ascontiguousarray(subset.astype(subset.dtype.newbyteorder("<"))).tobytes()).hexdigest()
        rows=[]
        for i in range(1,49):
            x,y,w,v=data[i]
            iy=y-low-1
            ix=x-1
            flat_data=windows["flat-DATA"][iy,ix].astype(float)
            bias_data=windows["bias-DATA"][iy,ix].astype(float)
            good=(windows["bias-DQ"][iy,ix]==0)&(windows["flat-DQ"][iy,ix]==0)
            good&=np.isfinite(bias_data)&np.isfinite(flat_data)&(flat_data>0)
            y,x,w,v,flat_data,bias_data=(arr[good] for arr in (y,x,w,v,flat_data,bias_data))
            q=np.where(y<=2056,np.where(x<=2048,0,1),np.where(x<=2048,3,2))
            raw_y=y+np.where(y<=2056,32,96)
            corrected={"rawMatched":v,"gainBiasFlatNoOverscan":(v-bias_data)*gains[q]/flat_data}
            for degree,models in ovsc.items():
                modelled=np.array([model(raw_y) for model in models])[q,np.arange(len(q))]
                corrected[f"gainBiasFlatVpoly{degree}"]=(v-modelled-bias_data)*gains[q]/flat_data
            stats={mode:{str(shift):measure(w,signal,shift) for shift in offsets} for mode,signal in corrected.items()}
            rows.append(dict(slice=i,statistics=stats,masked=int((~good).sum())))
        aggregate_modes={mode:{str(shift):aggregate(rows,mode,str(shift)) for shift in offsets} for mode in rows[0]["statistics"]}
        results.append(dict(channel=name,rows=rows,calibrationRowsZeroBased=[int(low),int(high-1)],
                            calibrationWindowSha256=unit_sums,quadrantGains=gains.tolist(),statistics=aggregate_modes))

report=dict(schema="BKL046_A826_SKY_OH_DETECTOR_CALIBRATION_SENSITIVITY_V1",pins=pins,
            fixedCenterAirAngstrom=center,sourceControlsAngstrom=offsets,results=results,
            chipCalibrationsIndependentlyVerified=True,approximateOverscan=True,
            fullPipelineReplay=False,observedCalibratedSurfaceBrightness=False,
            recoveredHistoricalSkyModel=False,scientificClosures=0,nativeExecutions=0)
with output.open("x", encoding="utf-8",newline="\n") as f:
    print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False),file=f)
