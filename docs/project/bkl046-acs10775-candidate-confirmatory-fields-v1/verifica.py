from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import warnings

root,runtime,out=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
from astropy.io import fits


def digest(b):
    return hashlib.sha256(b).hexdigest()


def checked(path,sha):
    b=path.read_bytes()
    if digest(b)!=sha:
        raise ValueError(f"Source changed: {path.name}")
    return b


def main():
    raw=(root/"protocollo.json").read_bytes()
    cfg=json.loads(raw)
    data={n:json.loads(checked(root/n,pin)) for n,pin in cfg["pins"].items()}
    for name in ("mast.json","products.json","mast-related.json"):
        obj=data[name]
        if obj["status"]!="COMPLETE" or obj["paging"]["rowsFiltered"]!=len(obj["data"]):
            raise ValueError("MAST response incomplete")
    assoc={str(x["obsid"]):x for x in data["mast.json"]["data"] if x["target_name"] in cfg["targets"]
           and x["dataRights"]=="PUBLIC" and re.fullmatch(r"j[a-z0-9]{8}",x["obs_id"])}
    allowed={x["productFilename"]:assoc[str(x["parent_obsid"])] for x in data["products.json"]["data"]
             if str(x["parent_obsid"]) in assoc and x["dataRights"]=="PUBLIC" and x["productSubGroupDescription"]=="FLC"
             and re.fullmatch(r"j[a-z0-9]{8}_flc\.fits",x["productFilename"])}
    frozen=data["manifest.json"]
    if len(assoc)!=2 or len(allowed)!=cfg["expectedFrames"] or {x["product"] for x in frozen}!=set(allowed):
        raise ValueError("Exposure roster changed")
    rows=[]
    for m in frozen:
        a=allowed[m["product"]]
        b=checked(root/"headers"/(m["root"]+".bin"),m["prefixSha256"])
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore",message="File may have been truncated.*")
            h=fits.getheader(io.BytesIO(b),ext=0)
        if (h["ROOTNAME"]!=m["root"] or h["INSTRUME"]!="ACS" or h["DETECTOR"]!="WFC" or h["PROPOSID"]!=10775
                or "F606W" not in (h["FILTER1"],h["FILTER2"]) or h["CCDGAIN"]!=2 or h["SUBARRAY"]
                or h["EXPTIME"]!=m["seconds"] or m["target"]!=a["target_name"]):
            raise ValueError("Instrument or identity changed")
        rows.append(dict(root=m["root"],target=a["target_name"],association=a["obs_id"],
                         exposureSeconds=h["EXPTIME"],mjd=h["EXPSTART"],gain=h["CCDGAIN"],date=h["DATE-OBS"],
                         etag=m["etag"],bytes=m["fileBytes"],prefixSha256=m["prefixSha256"]))
    cohort=[]
    for target in cfg["targets"]:
        rr=[x for x in rows if x["target"]==target]
        vals=Counter(x["exposureSeconds"] for x in rr)
        levels=sorted(vals)
        cohort.append(dict(target=target,durations=[dict(seconds=v,frames=vals[v]) for v in levels],
                           longShortRatio=levels[-1]/levels[0],shortestReferenceCount=vals[levels[0]],
                           intervalMinutes=(max(x["mjd"] for x in rr)-min(x["mjd"] for x in rr))*1440,
                           sameTargetAssociationRows=sum(x["target_name"]==target and
                               re.fullmatch(r"j[a-z0-9]{8}",x["obs_id"]) is not None
                               for x in data["mast-related.json"]["data"])))
    with out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(dict(schema=cfg["schema"],protocolSha256=digest(raw),fields=cohort,frames=rows,
                       pixelDataAnalysed=False,nativeExecutions=0,scientificClosures=0),f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main()
