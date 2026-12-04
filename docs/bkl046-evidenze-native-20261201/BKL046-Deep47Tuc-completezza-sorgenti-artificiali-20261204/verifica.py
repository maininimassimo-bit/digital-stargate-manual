"""Measure archive artificial-source recoveries near four registered GO-9433 positions."""
from hashlib import file_digest,sha256
import io
import json
from pathlib import Path
import sys


HERE=Path(__file__).resolve().parent
BASE=HERE.parent
CANDIDATES=BASE/"BKL046-Deep47Tuc-registrazione-triangoli-20261204"/"riscontro-picchi.json"
CATALOGUE=Path("O:/BKL046-ACS11677-DEEP47TUC-v1/catalog.txt")
PINS={"candidates":"14d55e8d591f0ba87b5edb665a9d8ef3fb410793322c461b2f207df563d3bedc",
      "catalogue":"bcedbc057f9fc1a1dd0fb6d7c02a80a48c04ece8be041ef2ef90748f78d7a943"}
RADII=(.15,.35,.5,1.0,2.0,5.0)
EDGES=(16,18,20,22,24,26,28,30,32)
MAG_LIMIT=.5
BRIGHT_NEIGHBOR=20
CROWD_RANGE=(.15,.35)


def read(path,key):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=PINS[key]:
        raise ValueError(f"Pin differs: {key}")
    return raw


def main():
    report=Path(sys.argv[1])
    sys.path[0:0]=[str(BASE/"BKL046-F656N-NGC6440-pairability-20261204"/"runtime-scipy"),
                   "O:/BKL046-ACS-WFC-runtime-7.2.0"]
    import numpy as np
    from scipy.spatial import cKDTree

    position_doc=json.loads(read(CANDIDATES,"candidates"))
    if position_doc["heldOutRegistrationP90Pixels"]>1.5 or len(position_doc["results"])!=4:
        raise ValueError("Incorrect registration evidence")
    scale=position_doc["pixelScaleArcsec"]
    positions=np.array([row["mosaicPixelZeroBased"] for row in position_doc["results"]])
    cat=np.loadtxt(io.BytesIO(read(CATALOGUE,"catalogue")),comments="#")
    bright=cat[cat[:,3]<BRIGHT_NEIGHBOR,1:3]-1
    tree=cKDTree(bright)
    rows=[]
    for release in json.loads((HERE/"acquisizione.json").read_bytes()):
        path=HERE/(release["name"]+".txt")
        with path.open("rb") as file:
            header=file.readline().decode("ascii").split()
            if header[:7]!=["#","ID","X_V","Y_V","Vin","err","Vout"]:
                raise ValueError("Artificial catalogue column layout changed")
            file.seek(0)
            if path.stat().st_size!=release["bytes"] or file_digest(file,"sha256").hexdigest()!=release["sha256"]:
                raise ValueError("Artificial catalogue changed")
            file.seek(0)
            data=np.loadtxt(file,comments=b"#",usecols=(1,2,3,5))
        xy=data[:,:2]-1
        injected=data[:,2]
        recovered=data[:,3]
        if not np.isfinite(data).all() or np.any(injected>=99):
            raise ValueError("Nonfinite or invalid input magnitude")
        valid_output=recovered<99
        accurate=valid_output&(np.abs(recovered-injected)<=MAG_LIMIT)
        focus=np.linalg.norm(xy[:,None,:]-positions[None,:,:],axis=2)*scale
        near=focus.min(axis=1)<=max(RADII)
        subset=xy[near]
        offset=focus[near]
        crowd=tree.query(subset)[0]*scale
        near_bright=(crowd>=CROWD_RANGE[0])&(crowd<=CROWD_RANGE[1])
        magnitude=injected[near]
        resolved=valid_output[near]
        reliable=accurate[near]
        measurements=[]
        for radius in RADII:
            inside=offset.min(axis=1)<=radius
            for cohort,mask in (("all",inside),("nearBrightCatalogueSource",inside&near_bright)):
                bins=[]
                for lo,hi in zip(EDGES,EDGES[1:]):
                    selected=mask&(magnitude>=lo)&(magnitude<hi)
                    bins.append(dict(inputMagnitudeRange=[lo,hi],injected=int(selected.sum()),
                        returned=int((selected&resolved).sum()),withinHalfMagnitude=int((selected&reliable).sum())))
                measurements.append(dict(radiusArcsec=radius,cohort=cohort,injected=int(mask.sum()),
                    returned=int((mask&resolved).sum()),withinHalfMagnitude=int((mask&reliable).sum()),bins=bins))
        per_occurrence=[dict(occurrence=row["occurrence"],nearestBrightArcsec=float(tree.query(point)[0]*scale),
                counts=[dict(radiusArcsec=radius,injected=int((offset[:,i]<=radius).sum())) for radius in RADII])
                for i,(row,point) in enumerate(zip(position_doc["results"],positions,strict=True))]
        rows.append(dict(release=release,trials=len(data),unionCounts=measurements,perOccurrence=per_occurrence))
    result=dict(schema="BKL046_DEEP47TUC_LOCAL_ARTSTAR_COMPLETENESS_V1",pins=PINS,
                catalogueCrowdingMagnitudeLimit=BRIGHT_NEIGHBOR,crowdNearestStarArcsecRange=CROWD_RANGE,
                recoveryMagnitudeTolerance=MAG_LIMIT,registrationP90Pixels=position_doc["heldOutRegistrationP90Pixels"],
                results=rows,cohortCoordinatesDeduplicatedAcrossOccurrenceWindows=True,
                individualBlendCompletenessQualified=False,scientificClosures=0,nativeExecutions=0)
    with report.open("x",encoding="utf-8") as file:
        json.dump(result,file,indent=2,sort_keys=True,allow_nan=False)
        file.write("\n")
    for row in rows:
        print(row["release"]["name"],row["trials"],[(m["radiusArcsec"],m["cohort"],m["injected"],
             m["returned"],m["withinHalfMagnitude"]) for m in row["unionCounts"]])


if __name__=="__main__":
    main()
