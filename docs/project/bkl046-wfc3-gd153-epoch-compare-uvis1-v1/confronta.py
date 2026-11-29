import json,sys
from pathlib import Path
from hashlib import sha256
from statistics import median

PINS={"GD153":"c08da38fbf87080791edbdf78b11b14f5255d63d917e4a42aafbc47c1c7b564d",
      "GRW70":"5d7dacaf43fedd3211f73e33cf285b2d0e07a54d74bbf4a0818eb160ce2bc51e"}
MODES=("official","filter002","qe002","both002")

def main():
    current,prior,out=map(Path,sys.argv[1:])
    reports={}
    for star,source in (("GD153",current),("GRW70",prior)):
        raw=source.read_bytes()
        if sha256(raw).hexdigest()!=PINS[star]:
            raise ValueError(f"Input differs: {star}")
        reports[star]=json.loads(raw)
    result=dict(schema="BKL046_WFC3_UVIS1_TWO_STANDARD_COMPARE_V1",inputs=PINS,chip=1,
                method="Median of signed dither residuals within each physical visit, then median absolute residual across two visits.",
                scientificClosures=0,stars={})
    for star,report in reports.items():
        cases=[r for r in report["rows"] if r["chip"]==1]
        ranges=sorted({(r["radiusPx"],r["color"]) for r in cases})
        summaries={}
        for radius,color in ranges:
            group=[r for r in cases if (r["radiusPx"],r["color"])==(radius,color)]
            visits=sorted({r.get("physicalVisit",r["visit"]) for r in group})
            if len(visits)!=2:
                raise ValueError(f"Expected two UVIS1 visits: {star}")
            values={v:{m:median(r["epochResidualMmag"][m] for r in group if r.get("physicalVisit",r["visit"])==v)
                       for m in MODES} for v in visits}
            ranked={m:median(abs(row[m]) for row in values.values()) for m in MODES}
            minimum=min(ranked.values())
            summaries[f"{radius}px/{color}"]=dict(byVisit=values,medianAbsolute=ranked,
                                                    minimumModes=[m for m,v in ranked.items() if abs(v-minimum)<1e-6])
        result["stars"][star]=summaries
    raw=(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    if out.exists():
        if out.read_bytes()!=raw:
            raise ValueError("Replay differs")
    else:
        with out.open("xb") as f:
            f.write(raw)
    print(sha256(raw).hexdigest(),flush=True)
if __name__=="__main__":
    main()
