"""Check public FLC headers and Gaia disjointness for the SN 1987A parallel field."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import itertools
import json
from pathlib import Path
import re
import sys
import urllib.parse
import urllib.request

PRODUCT_PIN="3ac5d58d60129e1782a56da761f2bd84874ae8f5cdba91db29bc0a17f39c0ddb"
CENTER=(84.1171,-69.263107)


def pinned(path,wanted):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=wanted:
        raise ValueError(f"Pin differs for {path.name}")
    return raw


def exclusive(path,data):
    with path.open("xb") as file:
        file.write(data)


def main():
    directory,runtime,prior=map(Path,sys.argv[1:])
    sys.path.insert(0,str(runtime))
    from astropy.io.fits import Header
    prod=json.loads(pinned(directory/"prodotti.json",PRODUCT_PIN))["products"]
    files={row["filename"]:row for row in prod if row["access"]=="PUBLIC"
           and row["category"]=="CALIBRATED" and row["filters"]=="F656N"
           and re.fullmatch(r"icd60[1-5][a-z0-9]{3}_flc\.fits",row["filename"])}
    if len(files)!=10:
        raise ValueError("Unexpected product scope")

    def get(row):
        leaf=row["filename"]
        root=leaf.removesuffix("_flc.fits")
        url=f"https://stpubdata.s3.amazonaws.com/hst/public/icd6/{root}/{leaf}"
        req=urllib.request.Request(url,headers={"Range":"bytes=0-65535"})
        with urllib.request.urlopen(req,timeout=25) as response:
            if response.status!=206 or response.headers["Content-Range"]!=f"bytes 0-65535/{row['size']}":
                raise ValueError(f"Unexpected ranged response for {root}")
            raw=response.read(65537)
        if len(raw)!=65536:
            raise ValueError(root)
        h=Header.fromstring(raw.decode("ascii",errors="ignore"),sep="")
        if h["ROOTNAME"].lower()!=root or h["PROPOSID"]!=13401 or h["FILTER"]!="F656N" or h["SUBARRAY"]:
            raise ValueError(f"Unexpected FITS identity: {root}")
        exclusive(directory/f"{root}.header",raw)
        return {"root":root,"dataset":row["dataset"],"url":url,"fullBytes":int(row["size"]),
                "headerSha256":sha256(raw).hexdigest(),
                "primary":{key:h.get(key) for key in ("DATE-OBS","TIME-OBS","FGSLOCK","EXPTIME","APERTURE",
                           "RA_TARG","DEC_TARG","POSTARG1","POSTARG2","PA_V3","PCTECORR")}}

    with ThreadPoolExecutor(max_workers=4) as pool:
        observations=list(pool.map(get,[files[name] for name in sorted(files)]))
    query={"service":"Mast.Catalogs.GaiaDR3.Cone","params":{"ra":CENTER[0],"dec":CENTER[1],"radius":.085},
           "format":"json","pagesize":30000,"page":1}
    form=urllib.parse.urlencode({"request":json.dumps(query,sort_keys=True)}).encode()
    req=urllib.request.Request("https://mast.stsci.edu/api/v0/invoke",data=form,
                              headers={"Content-Type":"application/x-www-form-urlencoded","Accept":"application/json"})
    with urllib.request.urlopen(req,timeout=60) as res:
        catalogue=res.read(100*2**20+1)
    if len(catalogue)>100*2**20:
        raise ValueError("Unexpected Gaia export size")
    document=json.loads(catalogue)
    stars={str(r["source_id"]) for r in document["data"]}
    history={str(r["source_id"]) for r in json.loads(prior.read_bytes())["data"]}
    if not stars or not history or len(document["data"])>=30000:
        raise ValueError("Missing or truncated Gaia export")
    overlap=sorted(stars&history)
    exclusive(directory/"gaia-response.json",catalogue)
    eligible=[]
    for a,b in itertools.combinations(observations,2):
        x,y=a["primary"],b["primary"]
        if x["FGSLOCK"]!="FINE" or y["FGSLOCK"]!="FINE" or x["DATE-OBS"]==y["DATE-OBS"] or x["EXPTIME"]!=y["EXPTIME"]:
            continue
        angular=min(abs(x["PA_V3"]-y["PA_V3"]),360-abs(x["PA_V3"]-y["PA_V3"]))
        offset=((x["POSTARG1"]-y["POSTARG1"])**2+(x["POSTARG2"]-y["POSTARG2"])**2)**.5
        eligible.append({"roots":[a["root"],b["root"]],"apertureOffsetArcsec":offset,"orientationDifferenceDeg":angular})
    eligible.sort(key=lambda r:(r["apertureOffsetArcsec"],r["orientationDifferenceDeg"],r["roots"]))
    report={"schema":"BKL046_F656N_SN1987A_PARALLEL_CANDIDATES_V1","productsSha256":PRODUCT_PIN,
            "observations":observations,"gaiaSha256":sha256(catalogue).hexdigest(),
            "gaiaSources":len(stars),"sharedGaiaWith30Dor":len(overlap),
            "eligiblePairsBeforePixels":eligible,"fullScienceExamined":False}
    exclusive(directory/"intestazioni.json",(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n").encode())
    print(json.dumps({key:report[key] for key in ("gaiaSources","sharedGaiaWith30Dor","eligiblePairsBeforePixels")}),flush=True)


if __name__=="__main__":
    main()
