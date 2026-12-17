from collections import Counter
from hashlib import file_digest, sha256
import json, math, sys
from pathlib import Path
from statistics import median, quantiles
import warnings

STANDARD_SHA256 = "4404d50a999f7d7c2e0e18c9496cacee734267d4b6e88dce7434abde4b270cbe"

def digest(path):
    with path.open("rb") as h:
        return file_digest(h,"sha256").hexdigest()

def project(r, epoch):
    ra,dec = r["ra"],r["dec"]
    dt = epoch-r["ref_epoch"]
    x, y = r["pmra"], r["pmdec"]
    # Gaia pmra includes cos(dec); unmeasured motions are retained for ambiguity checks only.
    if x is not None and y is not None:
        ra += dt*x/(3600000*math.cos(math.radians(dec)))
        dec += dt*y/3600000
    return ra,dec

def distance(a,b):
    x,y,z,w=map(math.radians,(*a,*b))
    hav=math.sin((y-w)/2)**2+math.cos(y)*math.cos(w)*math.sin((x-z)/2)**2
    return 7200*math.degrees(math.asin(math.sqrt(min(1,hav))))

def qualified(r, rule):
    vals=tuple(r[k] for k in ("pmra","pmdec","pmra_error","pmdec_error","ruwe"))
    if any(v is None or not math.isfinite(v) for v in vals):
        return False
    ra,dec,er,ed,ruwe=vals
    # A one-component significance floor avoids relying on unmodeled PM covariance.
    return er>0 and ed>0 and ruwe<=rule["maximumRUWE"] and (
        max(abs(ra)/er, abs(dec)/ed)>=rule["minimumProperMotionSignalToNoise"])

def match(rows,wcs,gaia,rule):
    accepted=[]
    status=Counter()
    for row in rows:
        coords=wcs.pixel_to_world_values(*row["referencePeak"])
        candidates=sorted((distance(coords,p),str(g["source_id"]),g) for p,g in gaia
                          if abs(coords[1]-p[1])*3600 <= rule["ambiguityArcsec"])
        candidates=[item for item in candidates if item[0]<=rule["ambiguityArcsec"]]
        if not candidates or candidates[0][0]>rule["crossmatchArcsec"]:
            status["NO_MATCH"]+=1
            continue
        if len(candidates)!=1:
            status["AMBIGUOUS"]+=1
            continue
        offset,identity,g=candidates[0]
        if not qualified(g,rule):
            status["MOTION_OR_RUWE"]+=1
            continue
        accepted.append(dict(sourceId=identity,offsetArcsec=offset, observed=row["observed"], tabulated=row["errors"]["physicalChip"]))
    counts=Counter(r["sourceId"] for r in accepted)
    status["DUPLICATE_WITHIN_CHIP"]=sum(n for n in counts.values() if n>1)
    return [r for r in accepted if counts[r["sourceId"]]==1],status

def values(rows, predictions):
    metrics = {}
    for color, delta in predictions.items():
        zero=[r["observed"][color] for r in rows]
        methods={"zero":zero,"tabulated":[r["tabulated"][color] for r in rows],"empirical":[n-delta for n in zero]}
        metrics[color] = {}
        for name, res in methods.items():
            absolute=list(map(abs,res))
            metrics[color][name]=dict(medianAbsolute=median(absolute) if res else None,
                p90Absolute=quantiles(absolute,n=10,method="inclusive")[8] if len(res)>1 else None)
    return metrics

def main():
    root, dep, standard_file, outfile = map(Path,sys.argv[1:])
    sys.path.insert(0,str(dep))
    from astropy.io import fits
    from astropy.time import Time
    from astropy.wcs import WCS, FITSFixedWarning
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    rule=json.loads((root/"gaia-protocollo.json").read_bytes())
    if digest(root/"protocollo.json")!=rule["protocolSha256"] or digest(standard_file)!=STANDARD_SHA256:
        raise ValueError("Protocol or stellar correction differs")
    standard=json.loads(standard_file.read_bytes())["chips"]
    capture=json.loads((root/"acquisizione.json").read_bytes())["records"]
    measures=json.loads((root/"riscontro.json").read_bytes())
    if measures["acquisitionSha256"]!=digest(root/"acquisizione.json"):
        raise ValueError("Measurement binds a different acquisition record")
    gaia=json.loads((root/"gaia-catalogo.json").read_bytes())["data"]
    if len({g["source_id"] for g in gaia})!=len(gaia):
        raise ValueError("Repeated Gaia source IDs")
    results=[]
    for f in measures["fields"]:
        record=dict(target=f["target"],visit=f["visit"],state=f["state"],chips=[])
        results.append(record)
        if f["state"]!="EVALUATED":
            continue
        source,= [r for r in capture if r["visit"]==f["visit"] and r["band"]=="F606W"]
        entry,=source["entries"]
        path=root/"source"/entry["file"]
        if digest(path)!=entry["sha256"]:
            raise ValueError(f"Reference FLC changed: {path.name}")
        with fits.open(path,memmap=False) as h:
            epoch=float(Time(h[0].header["EXPSTART"],format="mjd",scale="utc").jyear)
            projected=[(project(g,epoch),g) for g in gaia]
            for c in f["chips"]:
                chip=c["chip"]
                image,=[x for x in h if x.name=="SCI" and x.header["CCDCHIP"]==chip]
                matched,status=match(c["sourceRows"],WCS(image.header,h).celestial,projected,rule)
                record["chips"].append(dict(chip=chip,photometricSources=len(c["sourceRows"]),gaiaConfirmed=len(matched),
                    vetos=status,matched=matched,errorsMmag=values(matched,standard[str(chip)]["prediction"])))
    counts=Counter(r["sourceId"] for f in results for c in f["chips"] for r in c["matched"])
    with outfile.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(dict(evidence=[dict(file=p.name,sha256=digest(p)) for p in
                      (root/"gaia-protocollo.json",root/"gaia-query.json",root/"gaia-catalogo.json",root/"riscontro.json",standard_file)],
                       catalogSources=len(gaia), fields=results, uniqueGaiaSources=len(counts),
                       repeatedGaiaSources=sum(n>1 for n in counts.values()), scientificClosures=0),
                  f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")

if __name__=="__main__":
    main()

