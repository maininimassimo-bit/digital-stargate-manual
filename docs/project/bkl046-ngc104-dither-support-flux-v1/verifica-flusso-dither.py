"""Measure diagnostic 12-pixel flux where repeat exposures provide clean support."""
from contextlib import ExitStack
from hashlib import file_digest
import json
from pathlib import Path
import runpy
import sys

base=Path(__file__).resolve().parent
audit=runpy.run_path(str(base/"verifica-dither.py"))
parent=audit["parent"]
phot=parent["measuring"]
np,fits=parent["np"],parent["fits"]
cases={"2018_2025":(("jdg302ctq",),("jfdp02vwq","jfdp02w3q")),
       "2025_2026":(("jfdp02vwq","jfdp02w3q"),("jfln06uxq","jfln06v3q"))}


def need(ok,message):
    if not ok:
        raise ValueError(message)


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def merge(stamps):
    valid=np.stack([m for _,m in stamps])
    data=np.stack([x for x,_ in stamps])
    hit=valid.sum(axis=0)
    values=np.where(valid,data,0.)
    mean=np.divide(values.sum(axis=0),hit,out=np.zeros(hit.shape),where=hit>0)
    earliest=np.take_along_axis(values,np.argmax(valid,axis=0)[None,:,:],axis=0)[0]
    latest=np.take_along_axis(values,len(stamps)-1-np.argmax(valid[::-1],axis=0)[None,:,:],axis=0)[0]
    return dict(mean=mean,earliest=earliest,latest=latest,hit=hit)


def observations(first,second,expected,native):
    aperture=audit["aperture"]
    distance=audit["distance"]
    good=(first["hit"]>0)&(second["hit"]>0)
    inside=good&aperture
    need(audit["summarize"](good)==expected,"Support changed since the mask audit")
    values=[]
    for low,high in audit["annuli"]:
        sky=good&(distance>=low)&(distance<=high)
        rates=[]
        for current in (first,second):
            rates.append({name:float((current[name][inside]-np.median(current[name][sky])).sum())
                          for name in ("mean","earliest","latest")})
        differences={}
        for name in ("mean","earliest","latest"):
            a,b=(r[name] for r in rates)
            differences[name]=200*(b-a)/(a+b) if min(a,b)>0 else None
        values.append(dict(annulus=[low,high],rates=rates,differencesPct=differences))
    all_deltas=[d for m in values for d in m["differencesPct"].values()]
    return dict(aperturePixels=int(inside.sum()),nominalAperturePixels=int(aperture.sum()),
                singleExposureContributions=[int(((m["hit"]==1)&inside).sum()) if n>1 else 0
                                             for m,n in zip((first,second),native,strict=True)],
                measures=values,passesFivePctForAllChoices=all(d is not None and abs(d)<=5 for d in all_deltas))


def main():
    roots,paths,points,pins=parent["load_sources"]()
    mask_path=base/"riscontro-dither-ngc104.json"
    mask=json.loads(mask_path.read_bytes())
    need(mask["astrometryPins"]==pins and mask["inputsSha256"]=={r:roots[r]["sha256"] for r in roots},
         "Input inventory changed")
    pam_path=phot["pam_base"]
    pam_pins=json.loads((pam_path/"protocollo.json").read_bytes())["files"]
    area={}
    for chip in (1,2):
        path=pam_path/f"wfc{chip}_newpam.fits"
        need(sha(path)==pam_pins[path.name],path)
        area[chip]=fits.getdata(path)
    out={}
    with ExitStack() as stack:
        images={}
        for root,path in paths.items():
            need(sha(path)==roots[root]["sha256"],path)
            h=stack.enter_context(fits.open(path,memmap=False))
            need(h[0].header["EXPTIME"]==40 and h[0].header["ROOTNAME"].lower()==root,root)
            images[root]=h
        for label,groups in cases.items():
            stars=[]
            for row in mask["sources"]:
                support=row["cases"][label]["union"]
                if not support["passes"]:
                    continue
                sid=row["gaiaDR3"]
                stacks=[]
                for group in groups:
                    stamps=[phot["read"](images[r],points[r][sid],area) for r in group]
                    need(all(s is not None for s in stamps),sid)
                    stacks.append(merge(stamps))
                stars.append(dict(gaiaDR3=sid,**observations(*stacks,support,map(len,groups))))
            need(len(stars)==mask["summary"][label]["unionPass"],label)
            out[label]=dict(results=stars,tested=len(stars),
                            withinFivePctAllChoices=sum(s["passesFivePctForAllChoices"] for s in stars))
    payload=dict(maskSha256=sha(mask_path),pairs=out,saturationRecoveryQualified=False,
                 supportRule="native integer offsets, averaged valid values; no interpolation",
                 robustness="first and last available inputs also measured as sensitivity checks",
                 subpixelAlignmentQualified=False,scientificClosures=0)
    body=(json.dumps(payload,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    result=base/"riscontro-flusso-dither-ngc104.json"
    if sys.argv[1:]==["--verify"]:
        need(result.read_bytes()==body,"Read-back differs")
    else:
        need(not sys.argv[1:],"Unknown argument")
        with result.open("xb") as stream:
            stream.write(body)
    print(json.dumps({k:dict(n=v["tested"],passAll=v["withinFivePctAllChoices"],
                              measurements=[[r["differencesPct"] for r in s["measures"]]
                                            for s in v["results"]]) for k,v in out.items()}))


if __name__=="__main__":
    main()
