"""Transfer the fitted SMP27 differential kernel to the other DeMCELS tile."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np


def pinned(path,digest):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError(f"{path.name}: source digest differs")
    return raw


def template(p,offsets,width):
    w=p["windows"][0]
    pos=(np.asarray(w["detectorRows"])-w["peakRow"])*p["crossDispersionArcsecPerPixel"]
    src=np.asarray(w["countsPerDetectorRow"],dtype=float)
    shift=np.round(np.arange(-1.20,1.201,.01),4)
    sigma=width/np.sqrt(8*np.log(2))
    delta=offsets[None,:,None]-shift[:,None,None]-pos[None,None,:]
    kernel=np.exp(-0.5*(delta/sigma)**2)/sigma
    profiles=(kernel*src[None,None,:]).sum(axis=2)
    return p["file"],p["extver"],np.full_like(shift,width),shift,profiles


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    base=args.archive
    old=base/"BKL046-SMP27-proiezione-STIS-DeMCELS-20261205"
    obs=base/"BKL046-SMP27-STIS-Halpha-profilo-trasversale-20261205"
    evidence="b606373263027b9e57ec2983884dd75a41c797c52da37e6331b37052bbaa779f"
    stis="7f289f5578ab4d04ed855bf100eedcb8bd2ae0db8344fd9452f1f832774cf872"
    method="4862f1905c0f169ad0528cd994bec3767a9c53dc9e39a32f8f4ec62bd80b48e9"
    code=pinned(old/"verifica.py",method)
    module={}
    exec(compile(code,"<fit-selection-frozen>","exec"),module)
    reference=json.loads(pinned(obs/"riscontro.json",stis))
    profile_map={(r["file"],r["extver"]):r for r in reference["profiles"]}
    rows=json.loads(pinned(old/"riscontro.json",evidence))["rows"]
    face={(r["tile"],r["halfProjectionWidthArcsec"],tuple(r["backgroundRingArcsec"])):r for r in rows}
    tiles=sorted({r["tile"] for r in rows})
    if len(tiles)!=2 or len(face)!=8 or len(rows)!=8:
        raise ValueError("Unexpected projection cohort")
    memo={}
    compared=[]
    for row in rows:
        tile=row["tile"]
        other=next(t for t in tiles if t!=tile)
        counterpart=face[(other,row["halfProjectionWidthArcsec"],tuple(row["backgroundRingArcsec"]))]
        donor={(x["stisFile"],x["extver"]):x for x in counterpart["fits"]}
        offsets=np.asarray(row["positionArcsec"])
        observed=np.asarray(row["deMcelsProfile"])
        for fit in row["fits"]:
            identity=fit["stisFile"],fit["extver"]
            recovered={}
            for label,known in (("local",fit),("transferred",donor[identity])):
                width=known["gaussianKernelFwhmArcsec"]
                key=(*identity,width)
                if key not in memo:
                    memo[key]=template(profile_map[identity],offsets,width)
                recovered[label]=module["selection"](offsets,observed,memo[key])
            local=recovered["local"]
            remote=recovered["transferred"]
            for k in ("centroidShiftArcsec","coreRmsRelativeToAmplitude","heldOutWingRmsRelativeToAmplitude"):
                if not np.isclose(local[k],fit[k],rtol=0,atol=1e-12):
                    raise ValueError("Locally optimized result cannot be reproduced")
            if abs(remote["centroidShiftArcsec"])>=1.2:
                raise ValueError("Transferred result reaches shift boundary")
            compared.append(dict(tile=tile,donorTile=other,stisFile=identity[0],extver=identity[1],
                                 projectionHalfWidthArcsec=row["halfProjectionWidthArcsec"],
                                 backgroundRingArcsec=row["backgroundRingArcsec"],
                                 localKernelArcsec=local["gaussianKernelFwhmArcsec"],
                                 transferredKernelArcsec=remote["gaussianKernelFwhmArcsec"],
                                 coreRmsLocal=local["coreRmsRelativeToAmplitude"],
                                 coreRmsTransferred=remote["coreRmsRelativeToAmplitude"],
                                 wingRmsLocal=local["heldOutWingRmsRelativeToAmplitude"],
                                 wingRmsTransferred=remote["heldOutWingRmsRelativeToAmplitude"]))
    summary={}
    for tile in tiles:
        subset=[r for r in compared if r["tile"]==tile]
        weights=[r["coreRmsTransferred"]/r["coreRmsLocal"] for r in subset]
        summary[tile]=dict(cases=len(subset),coreRmsFactorRange=[min(weights),max(weights)],
                           coreAgreementWorse=sum(r["coreRmsTransferred"]>r["coreRmsLocal"] for r in subset),
                           heldOutWingAgreementWorse=sum(r["wingRmsTransferred"]>r["wingRmsLocal"] for r in subset))
    report=dict(schema="BKL046_SMP27_DEMCELS_CROSS_TILE_SMOOTHING_TRANSFER_V1",
                evidenceSha256=dict(differentialSmoothing=evidence,stis=stis,model=method),summary=summary,
                fittingScope="Scale, constant and translation refit; differential kernel fixed at donor width.",
                independentObjects=1,twoDimensionalPsfQualified=False,scientificClosuresAdded=0,compared=compared)
    payload=json.dumps(report,indent=2,allow_nan=False)+"\n"
    with args.output.open("x",encoding="utf-8",newline="\n") as out:
        out.write(payload)


if __name__=="__main__":
    main()
