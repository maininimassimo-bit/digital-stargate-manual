from hashlib import sha256
import json
from pathlib import Path
import statistics
import sys

N11="3a5d23019a7369c72e66bd9b33767d6491af5dbdb8252dd9dcb4df0710c9d780"
ORION="a27d6cd514df7d2719c82c51b538bb957d839467a1deaffa1340fca6d9fc5ccf"


def read(path,expected):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=expected:
        raise ValueError(f"Different frozen source: {path.name}")
    return json.loads(raw)


def describe(groups):
    delta=[statistics.mean(abs(a)-abs(b) for a,b in group) for group in groups]
    if not delta:
        raise ValueError("Comparable rows missing")
    return dict(units=len(delta),reduced=sum(d>0 for d in delta),
                increased=sum(d<0 for d in delta),unchanged=sum(d==0 for d in delta),
                deltaAbsPpMinMedianMax=[min(delta),statistics.median(delta),max(delta)])


def main():
    root,out=map(Path,sys.argv[1:])
    n=read(root/"BKL046-ACS-PAM-N11B-47Tuc-20261204"/"confronto.json",N11)
    o=read(root/"BKL046-Orion-F658N-Drizzle-apertura-indipendente-20261204"/"riscontro.json",ORION)
    index={(r["file"],r["scale"],r["pixfrac"],r["phase"],r["radius"]):r["drizzleVsPamPercent"]
           for r in n["n11bSameAperture"]}
    filenames={b:sorted({r["file"] for r in n["n11bSameAperture"] if r["band"]==b}) for b in ("f658n","f660n")}
    if len(index)!=152 or any(len(names)!=4 for names in filenames.values()):
        raise ValueError("Different N11B coverage")
    results=[]
    for p in (.7,1.):
        for f in (0.,.5):
            ci,fi=(o["configs"].index([s,p,f]) for s in (.05,.025))
            for ri,r in enumerate(o["radii"]):
                groups={}
                for band,names in filenames.items():
                    groups[f"N11B-{band}"]=describe([
                        [(index[name,.05,p,f,r],index[name,.025,p,f,r])]
                        for name in names])
                for n_pair,label in enumerate(("short","long")):
                    roles=o["roots"][2*n_pair:2*n_pair+2]
                    eligible=[source for source in o["rows"] if source[label+"Status"]=="ELIGIBLE"]
                    pairs=[]
                    for source in eligible:
                        comparisons=[]
                        for role in roles:
                            matrix=source["exposures"][role]["changePercent"]
                            a,b=matrix[ci][ri],matrix[fi][ri]
                            if a is None or b is None:
                                raise ValueError("Coverage changed within the scale comparison")
                            comparisons.append((a,b))
                        pairs.append(comparisons)
                    groups[f"Orion-{label}"]=describe(pairs)
                results.append(dict(pixfrac=p,phase=f,radius=r,groups=groups))
    report=dict(schema="BKL046_DRIZZLE_PAIRED_SCALE_TRANSFER_V1",rows=results,
                deltaMeaning="mean within source of absolute coarse residual minus absolute fine residual",
                n11bUnit="exposure of one source, descriptive only",orionUnit="source, two same-duration exposures",
                sharedOrionSources=3,originalInputsSha256=[N11,ORION],nativeExecutions=0,scientificClosures=0)
    with out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(report,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main()

