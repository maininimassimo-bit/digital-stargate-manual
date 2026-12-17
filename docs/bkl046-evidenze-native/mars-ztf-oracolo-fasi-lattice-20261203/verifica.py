from hashlib import file_digest,sha256
import json
from pathlib import Path
import sys

ANCHOR_PIN="383dc1789ee8eea56af49327b1b0bda5a3290ea44f98e1f13b0b93e427026841"
ORACLE_PIN="c41359c2ea48c2d0a711a17a3a058b17b180e6ac57fbac7aa968163e3c3b4022"
ACQUISITION_PIN="c3cc5bb7e3c76861f02f5400321e52f8c02f48e3d810bf945cceaf9dc1da3c9c"


def checked(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def image(path, pin, fits):
    if path.stat().st_size!=pin["byteLength"]:
        raise ValueError(f"Length differs: {path.name}")
    with path.open("rb") as stream:
        if file_digest(stream,"sha256").hexdigest()!=pin["sha256"]:
            raise ValueError(f"Pin differs: {path.name}")
    return fits.getdata(path,memmap=False)


def lattice(dq,direction,shift,stride):
    height,width=dq.shape
    return [(x,y)
        for y in range(stride//2+(shift if direction=="y" else 0),height-stride//2,stride)
        for x in range(stride//2+(shift if direction=="x" else 0),width-stride//2,stride)
        if (dq[y-16:y+17,x-16:x+17]==0).sum()>=.8*33**2]


def main(deps,inputs,acquisition,anchor_file,oracle_file,protocol,output):
    sys.path.insert(0,str(deps))
    from astropy.io import fits
    import numpy as np
    anchors=json.loads(checked(anchor_file,ANCHOR_PIN))["results"]
    pins=json.loads(checked(acquisition,ACQUISITION_PIN))
    methods={"__name__":"fixed_oracle"}
    exec(compile(checked(oracle_file,ORACLE_PIN),str(oracle_file),"exec"),methods)
    settings=json.loads(protocol.read_bytes())
    summary={}
    for field in settings["fields"]:
        ref=image(inputs/f"{field}-sci.fits",pins[field]["science"],fits).astype(np.float64)
        dq=image(inputs/f"{field}-dq.fits",pins[field]["mask"],fits)
        stars=[tuple(p) for p in anchors[field]["anchorPositions"]]
        height,width=ref.shape
        results={}
        for direction in settings["directions"]:
            grids=[lattice(dq,direction,shift,settings["gridStridePixels"]) for shift in settings["gridOffsetsPixels"]]
            if grids[0]!=[tuple(p) for p in anchors[field]["backgroundPositions"]]:
                raise ValueError("Original frozen grid did not replay")
            sectors=lambda grid:len({(4*y//height,4*x//width) for x,y in grid})
            if any(sectors(grid)!=16 for grid in grids):
                raise ValueError("A phase lattice did not cover all sectors")
            sig=np.arange(width if direction=="x" else height,dtype=float)
            cases=[]
            for period in settings["periodPixels"]:
                for phase in settings["phasesDeg"]:
                    profile=settings["amplitudeDn"]*np.sin(2*np.pi*sig/period+np.deg2rad(phase))
                    treatment=ref+(profile[None,:] if direction=="x" else profile[:,None])
                    measured=[methods["background_delta"](ref,treatment,dq,grid) for grid in grids]
                    first,second=methods["shared_measurement"](ref,treatment,dq,stars)
                    delta=100*(second/first-1)
                    span=lambda a:float(np.diff(np.percentile(a,[5,95]))[0])
                    true_span=span(profile)
                    cases.append({"periodPixels":period,"phaseDeg":phase,"trueSpanDn":true_span,
                                  "originalSpanFraction":span(measured[0])/true_span,
                                  "fourPhaseSpanFraction":span(np.concatenate(measured))/true_span,
                                  "stellarMedianPercent":float(np.median(delta)),
                                  "stellarP95AbsolutePercent":float(np.percentile(abs(delta),95))})
            results[direction]={"gridCounts":[len(grid) for grid in grids],"sectorsPerGrid":16,"cases":cases}
        summary[field]={"starCount":len(stars),"results":results}
    out={"fields":summary,"protocolSha256":sha256(protocol.read_bytes()).hexdigest(),
         "nativeExecutions":0,"scientificClosures":0}
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(out,stream,indent=2,sort_keys=True,allow_nan=False)
        stream.write("\n")


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))
