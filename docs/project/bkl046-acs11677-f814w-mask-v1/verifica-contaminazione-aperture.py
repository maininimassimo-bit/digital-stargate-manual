"""Check missed pixels from frozen transient cohorts against measured apertures."""
from collections import defaultdict, Counter
from hashlib import file_digest
import json
from math import hypot
from pathlib import Path
from runpy import run_path
import sys

base=Path(__file__).resolve().parent
scorer=run_path(str(base/"verifica-rifiuto-artefatti.py"))
np,fits=(scorer[k] for k in ("np","fits"))
original=scorer["shorts"]
cohorts=("allungati","deboli")


def sha(path):
    with path.open("rb") as f:return file_digest(f,"sha256").hexdigest()


def json_read(path):
    return json.loads(path.read_bytes())


def footprints(receipt):
    cases=defaultdict(list)
    pins={}
    for cohort in cohorts:
        source=base/f"coorte-artefatti-{cohort}.json"
        result=base/f"riscontro-rifiuto-artefatti-{cohort}.json"
        winners=json_read(result)
        assert winners["cohortSha256"]==sha(source)
        assert winners["maskReceiptSha256"]==sha(base/"esito-guest.json")
        source_records=json_read(source)
        for r in source_records["records"]:
            cases[r["root"],r["ext"]].append((cohort,r))
        pins[cohort]=dict(cohortSha256=sha(source),resultSha256=sha(result),
                          expectedLostFlags=winners["overall"]["lostFlag"])
    losses={}
    totals=Counter()
    for (root,ext),rows in sorted(cases.items()):
        m=f"{root}_sci{ext}_crmask.fits"
        path=base/"export"/m
        assert sha(path)==receipt["manifest"][m]
        new=fits.getdata(path)
        source=original/"flc"/f"{root}_flc.fits"
        original_pin=json_read(base/"inputs.json")["shorts"][root]["sha256"]
        assert sha(source)==original_pin
        with fits.open(source,memmap=False) as f:
            q=f["DQ",ext].data
            chip=f["SCI",ext].header["CCDCHIP"]
            assert q.shape==new.shape==(2048,4096)
            for cohort,row in rows:
                assert row["chip"]==chip
                for x,y,signal in row["footprint"]:
                    if (int(q[y,x])&4096) and new[y,x]==1:
                        key=(root,chip,x,y)
                        hit=losses.setdefault(key,dict(cohorts=[]))
                        hit["cohorts"].append(cohort)
                        totals[cohort]+=1
    assert all(totals[k]==v["expectedLostFlags"] for k,v in pins.items())
    return losses,pins,totals


def measured_windows():
    result=base/"riscontro-flusso-maschera.json"
    tri=base/"riscontro-flusso-maschera-supporto-quattro.json"
    qualified={}
    records=json_read(result)["records"]
    for r in (r for r in records if r["status"]=="MEASURED"):
        for root,chip,xy in zip(r["shorts"],r["chips"][1:],r["skyCentres"][1:],strict=True):
            key=(root,chip,*xy)
            qualified.setdefault(key,set()).add(r["gaiaDR3"])
    for r in (r for r in json_read(tri)["trials"] if r["status"]=="WITHIN_FIVE_PCT"):
        for root,chip,xy in zip(r["shorts"],r["chips"][1:],r["centers"][1:],strict=True):
            key=(root,chip,*xy)
            qualified.setdefault(key,set()).add(r["source"])
    return qualified,dict(twoReferenceTrialSha256=sha(result),threeReferenceTrialSha256=sha(tri))


def main():
    verify=sys.argv[1:]==["--verify"]
    assert verify or not sys.argv[1:]
    receipt=base/"esito-guest.json"
    losses,pins,totals=footprints(json_read(receipt))
    windows,sources=measured_windows()
    rows=[]
    for (root,chip,x,y),meta in sorted(losses.items()):
        cross=[]
        for (r,c,sx,sy),assoc in windows.items():
            if (r,c)!=(root,chip):
                continue
            dist=hypot(x-sx,y-sy)
            cross.append((dist,sx,sy,sorted(assoc)))
        cross.sort()
        apertures=sum(t[0]<=12 for t in cross)
        skies=sum(16<=t[0]<=28 for t in cross)
        rows.append(dict(root=root,chip=int(chip),xy=[x,y],cohorts=meta["cohorts"],
                         sameChipWindows=len(cross),withinAperture=apertures,withinEitherAnnulus=skies,
                         nearestWindow=cross[0] if cross else None))
    report=dict(maskReceiptSha256=sha(receipt),cohortPins=pins,measuredPins=sources,lostFlagsByCohort=totals,
                distinctLostPixels=len(rows),measuredShortWindows=len(windows),
                lossesWithinAperture=sum(bool(r["withinAperture"]) for r in rows),
                lossesWithinEitherAnnulus=sum(bool(r["withinEitherAnnulus"]) for r in rows),
                uniformMaskFalsePositiveRateEstablished=False,scientificClosures=0,results=rows)
    payload=(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    out=base/"riscontro-contaminazione-aperture.json"
    if verify:
        assert out.read_bytes()==payload
    else:
        with out.open("xb") as f:f.write(payload)
    print(json.dumps({k:v for k,v in report.items() if k not in ("results","cohortPins","measuredPins")}))

if __name__=="__main__":
    main()
