"""Use independent archived A826 poses to scale the same-pose reduction difference."""
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import sys

ENGINE="f3ef106aa51614ae6964220f01256b9d1f7d3d6d7ffa6d161c4b71f6e2b6fb57"


def calculate(project,runtime):
    source=(project/"BKL046-30Dor-A826-covarianza-posa01-20261206"/"covarianza-posa01.py")
    raw=source.read_bytes()
    if sha256(raw).hexdigest()!=ENGINE:
        raise ValueError("Frozen comparison engine changed")
    module={"__name__":"fixed_engine"}
    exec(compile(raw,str(source),"exec"),module)
    data,_=module["comparison_data"](project,runtime)
    np=data["np"]
    fits=data["fits"]
    archive=data["catalog"]
    historical=[]
    historical_mask=[]
    pins=[]
    catalogue=json.loads((archive/"acquisizione.json").read_bytes())
    for target in data["exposures"]:
        refs=[row for row in catalogue if row["raw"]==target]
        if len(refs)!=1:
            raise ValueError("Archive catalogue does not identify a unique pose")
        row=refs[0]
        path=archive/row["name"]
        if data["digest"](path)!=row["sha256"]:
            raise ValueError("Archive pose digest differs")
        with fits.open(path,memmap=True) as hdus:
            if hdus[0].header["PROV1"]!=target+".fits" or hdus[0].header["ARCFILE"]!=row["id"]+".fits":
                raise ValueError("Archive pose identity differs")
        flux,_,valid,offset=data["paired_maps"](path,data["wavelengths"],data["sky"],data["units"])
        historical.append(flux)
        historical_mask.append(valid.all(axis=0))
        pins.append({"raw":target,"sha256":row["sha256"],"channelOffsetsAngstrom":offset.tolist()})
    if not np.array_equal(historical[0],data["ref"]):
        raise ValueError("First archived pose does not reproduce")
    historical=np.stack(historical)
    shared=np.logical_and.reduce(historical_mask)&data["run_ok"].all(axis=0)
    regions={}
    for name,mask in data["regions"].items():
        support=mask&shared
        zone={"commonSamples":int(support.sum()),"contrast":{}}
        if not support.any():
            regions[name]=zone
            continue
        for kind,weights in module["WEIGHTS"].items():
            w=np.asarray(weights)
            arc=np.einsum("i,pin->pn",w,historical[:,:,support])
            new=np.einsum("i,in->n",w,data["run"][:,support])
            bias=new-arc[0]
            interpose=[{"poses":[i+1,j+1],"signed":data["stats"](arc[j]-arc[i]),
                       "absolute":data["stats"](abs(arc[j]-arc[i]))} for i,j in combinations(range(4),2)]
            range_at_pixel=np.ptp(arc,axis=0)
            zone["contrast"][kind]={
                "samePoseReductionDifference":data["stats"](bias),
                "historicalAllPairDifferences":interpose,
                "samePoseAbsExceededHistoricalRangeAtPixel":int(np.count_nonzero(abs(bias)>range_at_pixel)),
                "historicalSpanPerPixel":data["stats"](range_at_pixel),
                "samePoseDifferenceNegative":int(np.count_nonzero(bias<0)),
            }
        regions[name]=zone
    return {"scope":"first checked reduction compared with archived pose one, on pixels shared by four historical exposures",
            "comparisonEngineSha256":ENGINE,"candidateSha256":data["candidate_hash"],
            "historicalPosePins":pins,"regions":regions,"usesSamePosePairForReductionShift":True,
            "historicalRangeInterpretation":"descriptive spread across four observations, not measurement error or a confidence interval",
            "scientificEquivalenceVerified":False}


def main():
    root,runtime,output=map(Path,sys.argv[1:])
    result=calculate(root,runtime)
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,sort_keys=True,allow_nan=False,indent=2)
        out.write("\n")


if __name__=="__main__":
    main()
