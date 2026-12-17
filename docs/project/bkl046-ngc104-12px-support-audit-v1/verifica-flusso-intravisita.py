"""Measure 12-pixel photometry for the two 2025 exposures on common valid support."""
from contextlib import ExitStack
from hashlib import file_digest
import json
from pathlib import Path
import runpy
import sys

base=Path(__file__).resolve().parent
audit=runpy.run_path(str(base/"verifica-supporto.py"))
control=audit["control"]
np,fits=control["np"],control["fits"]


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def main():
    support_path=base/"riscontro-supporto-ngc104.json"
    support=json.loads(support_path.read_bytes())
    ast_path=base/"riscontro-astrometria-ngc104.json"
    audit["check"](sha(ast_path)==support["sourcePins"][ast_path.name],"Astrometry changed")
    astrometry=json.loads(ast_path.read_bytes())
    anchor,*roots=support["roots"]
    maps={r["roots"][1]:{x["gaiaDR3"]:x["right"] for x in r["matches"]}
          for r in astrometry["pairedHoldout"] if r["roots"][0]==anchor}
    pair="+".join(roots)
    targets=[row for row in support["sources"] if row["support"][pair]["acceptable"]]
    checks=control["pam_base"]
    pins=json.loads((checks/"protocollo.json").read_bytes())["files"]
    areas={}
    for chip in (1,2):
        path=checks/f"wfc{chip}_newpam.fits"
        audit["check"](sha(path)==pins[path.name],path)
        areas[chip]=fits.getdata(path)
    distance=audit["distance"]
    aperture=distance<=12
    rows=[]
    with ExitStack() as stack:
        inputs=[]
        for root in roots:
            path=control["files"][root]
            audit["check"](sha(path)==astrometry["exposures"][root]["sha256"],path)
            inputs.append(stack.enter_context(fits.open(path,memmap=False)))
        for target in targets:
            identity=target["gaiaDR3"]
            points=[maps[root][identity] for root in roots]
            stamps=[control["read"](h,p,areas) for h,p in zip(inputs,points,strict=True)]
            audit["check"](all(s is not None for s in stamps),identity)
            good=stamps[0][1]&stamps[1][1]
            subset=good&aperture
            audit["check"](subset.sum()==target["support"][pair]["validPixels"],identity)
            values=[]
            for lo,hi in ((16,22),(20,28)):
                sky=good&(distance>=lo)&(distance<=hi)
                rates=[float((image[subset]-np.median(image[sky])).sum()) for image,_ in stamps]
                delta=200*(rates[1]-rates[0])/sum(rates) if min(rates)>0 else None
                values.append(dict(annulus=[lo,hi],rates=rates,differencePct=delta))
            rows.append(dict(gaiaDR3=identity,measurements=values))
    passes=[r for r in rows if all(x["differencePct"] is not None and abs(x["differencePct"])<=5
                                  for x in r["measurements"])]
    finite=[abs(x["differencePct"]) for r in rows for x in r["measurements"] if x["differencePct"] is not None]
    summary=dict(apertureRadiusPx=12,candidates=len(rows),withinFivePctBothBackgrounds=len(passes),
                 medianAbsoluteDifferencePct=float(np.median(finite)) if finite else None,
                 maximumAbsoluteDifferencePct=max(finite,default=None))
    report=dict(roots=roots,sameVisit=True,supportReportSha256=sha(support_path),summary=summary,
                results=rows,crossVisitQualified=False,saturationRecoveryQualified=False,scientificClosures=0)
    payload=(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    output=base/"riscontro-flusso-ngc104-intravisita.json"
    if sys.argv[1:]==["--verify"]:
        audit["check"](output.read_bytes()==payload,"Replay differs")
    else:
        audit["check"](not sys.argv[1:],"Invalid argument")
        with output.open("xb") as stream:
            stream.write(payload)
    print(json.dumps(summary))


if __name__=="__main__":
    main()
