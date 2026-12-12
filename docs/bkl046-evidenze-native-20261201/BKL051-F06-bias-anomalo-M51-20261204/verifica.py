"""Attribute the large-aperture bias excursion to original frames, not pair order."""
from datetime import datetime
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path, PureWindowsPath
import sys

HERE=Path(__file__).parent
WORK=HERE.parent
HELPER=WORK/"BKL051-F06-deriva-flat-M51-20261204"/"verifica.py"
PLAN=WORK/"BKL051-F06-trasferimento-fotonico-M51-20261204"/"protocollo.json"
PINS={"reader":"15899b4e72417c2b2a4fd192328e99d8e9aa9b55fbbe61bbc1a447974f603754",
      "plan":"4c7e960e4a68ed7df25323b8118b79cbbb49b0a448126320dd0e45f71754fd22"}
PAIR=("CAL-074","CAL-075")
PHASES=((0,0),(0,32),(32,0),(32,32))
EDGE=64

def read(path,key):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=PINS[key]:
        raise ValueError(f"Different pinned source: {key}")
    return raw

def tiles(data,np):
    out=[]
    for a,b in PHASES:
        h,w=(data.shape[0]-a)//EDGE,(data.shape[1]-b)//EDGE
        crop=data[a:a+h*EDGE,b:b+w*EDGE]
        out.append(crop.reshape(h,EDGE,w,EDGE).mean(axis=(1,3),dtype=np.float64))
    return out

def stats(frame,np):
    centered=frame-frame.mean()
    row=centered.mean(axis=1,keepdims=True)
    col=centered.mean(axis=0,keepdims=True)
    rest=centered-row-col
    energy=float(np.sum(centered*centered))
    den=max(energy,1e-100)
    split=np.array([[float(np.mean(d*d)) for d in np.array_split(q,2,axis=1)]
                    for q in np.array_split(centered,2,axis=0)])
    row_energy=float(np.sum(row*row)*frame.shape[1])/den
    col_energy=float(np.sum(col*col)*frame.shape[0])/den
    rest_energy=float(np.sum(rest*rest))/den
    if energy and abs(row_energy+col_energy+rest_energy-1)>1e-10:
        raise ValueError("Orthogonal energy accounting differs")
    j,i=np.unravel_index(int(np.argmax(np.abs(centered))),centered.shape)
    return dict(blockCount=int(frame.size),meanAdu=float(frame.mean()),centeredRmsAdu=float(np.std(centered,ddof=1)),
                centeredSpanP05ToP95Adu=float(np.quantile(centered,.95)-np.quantile(centered,.05)),
                varianceShareRows=row_energy,varianceShareColumns=col_energy,varianceShareResidual=rest_energy,
                centeredEnergyByQuadrantAdu2=split.tolist(),
                strongestTile=[int(j),int(i)],strongestTileCenteredAdu=float(centered[j,i]))

def main():
    report=Path(sys.argv[1])
    text=read(HELPER,"reader").decode()
    token='attrs["imageType"] == "FLAT"'
    if text.count(token)!=1:
        raise ValueError("Frozen XISF reader anchor differs")
    token2='    images = ET.fromstring(raw[16:end]).findall(namespace + "Image")'
    if text.count(token2)!=1:
        raise ValueError("Frozen metadata parser anchor differs")
    text=text.replace(token,'attrs["imageType"] == row["frameKind"]')
    text=text.replace(token2,token2+'''
    data = {}
    for item in images[0].findall(namespace + "FITSKeyword"):
        tag = item.get("name")
        if tag in {"CCD-TEMP", "SET-TEMP", "EXPTIME", "GAIN", "OFFSET"}:
            need(tag not in data, "REPEATED_FRAME_KEYWORD")
            data[tag] = item.get("value")
    keywords[row["inputRef"]] = data
''')
    keywords={}
    scope={"__name__":"fixed_xisf","__file__":str(HELPER),"keywords":keywords}
    exec(compile(text,str(HELPER),"exec"),scope)
    plan=json.loads(read(PLAN,"plan"))
    sys.path.insert(0,str(scope["RUNTIME"]))
    import numpy as np
    # Projection check on a pure row-varying image.
    probe=stats(np.tile(np.arange(20)[:,None],(1,20)),np)
    assert abs(probe["varianceShareRows"]-1)<1e-12 and probe["varianceShareColumns"]==0
    material=json.loads(scope["pinned"](scope["MATERIAL"]/"material.json",scope["MATERIAL_SHA"]))
    contract=scope["bound_json"](material["calibrationContract"])
    design=scope["bound_json"](material["calibrationPairDesign"])
    refs={row["inputRef"]:row for row in contract["snapshot"]["rows"]}
    group=next(row for row in design["groups"] if row["groupRef"]=="CAL-SERIES-00")
    selected={key for pair in group["pairs"] for key in pair["inputRefs"]}
    if len(selected)!=10 or tuple(group["pairs"][0]["inputRefs"])!=PAIR:
        raise ValueError("Frozen bias population differs")
    prefix=PureWindowsPath("K:/DigitalStarGate/BKL051/work")
    info, maps, full={}, {}, {}
    for key in sorted(selected):
        row=refs[key]
        if row["sha256"]!=plan["inputDigests"][key] or row["frameKind"]!="BIAS":
            raise ValueError("Bias source differs from pinned plan")
        path=WORK.joinpath(*PureWindowsPath(row["path"]).relative_to(prefix).parts)
        frame=scope["pixels"](np,row,{**row,"path":path})
        maps[key]=tiles(frame,np)
        full[key]=frame
        info[key]=dict(dateObs=row["dateObs"],camera=row["camera"],setTemperatureC=row["setTemperatureC"],
                       exposureSeconds=row["exposureSeconds"],fitsKeywords=keywords[key],
                       medianAdu=float(np.median(frame)),meanAdu=float(frame.mean()))
    reference=[key for key in sorted(selected) if key not in PAIR]
    by_frame={}
    for key in sorted(selected):
        compare=[other for other in reference if other!=key]
        pooled=[np.median([maps[other][phase] for other in compare],axis=0) for phase in range(len(PHASES))]
        by_frame[key]=dict(referenceFrames=compare,
                            phases=[dict(offset=offset,**stats(maps[key][j]-pooled[j],np))
                                    for j,offset in enumerate(PHASES)])
    matrix=[]
    for left,right in combinations(sorted(selected),2):
        data=[dict(offset=offset,**stats(a-b,np)) for offset,a,b in zip(PHASES,maps[left],maps[right],strict=True)]
        matrix.append(dict(left=left,right=right,phases=data,
                          medianRmsAdu=float(np.median([row["centeredRmsAdu"] for row in data]))))
    if len(matrix)!=45:
        raise ValueError("Expected all unique pairings")
    d=full[PAIR[0]].astype(np.float64)-full[PAIR[1]]
    pair_data=dict(elapsedSeconds=abs((datetime.fromisoformat(info[PAIR[1]]["dateObs"])-
                                      datetime.fromisoformat(info[PAIR[0]]["dateObs"])).total_seconds()),
                   pixelCenteredRmsAdu=float(np.std(d,ddof=1)),pairPixelMeanAdu=float(d.mean()))
    row_offsets=d.mean(axis=1)-d.mean()
    residual=d-row_offsets[:,None]
    before_tiles=tiles(d,np)
    after_tiles=tiles(residual,np)
    scale=EDGE*EDGE
    full_before=float(np.var(d,ddof=1))
    full_after=float(np.var(residual,ddof=1))
    pair_data["rowOffsetsFirst64MedianAdu"]=float(np.median(row_offsets[:64]))
    pair_data["rowOffsetsLast64MedianAdu"]=float(np.median(row_offsets[-64:]))
    pair_data["apertureToIndependentFullFrameRatio"]=[
        dict(offset=phase,before=float(np.var(original,ddof=1)*scale/full_before),
             afterSubtractingObservedRowMean=float(np.var(detrended,ddof=1)*scale/full_after))
        for phase,original,detrended in zip(PHASES,before_tiles,after_tiles,strict=True)]
    output=dict(schema="BKL051_F06_M51_EXCEPTIONAL_BIAS_FRAME_ATTRIBUTION_V1",pins=PINS,
                arrayGeometry=[2752,2160],blockEdge=EDGE,frameMetadata=info,frameAgainstIndependentMedian=by_frame,
                allPairComparisons=matrix,excursionPair=PAIR,excursionPairDetails=pair_data,
                framesRead=10,pairComparisonsReuseFrames=True,physicalCauseEstablished=False,
                operationalMaskChanged=False,nativeExecutions=0,scientificClosures=0)
    print(scope["stable_write"](report,output))

if __name__=="__main__":
    main()
