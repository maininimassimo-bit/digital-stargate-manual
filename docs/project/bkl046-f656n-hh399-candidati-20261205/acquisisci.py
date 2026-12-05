"""Freeze HH 399 candidates from the pinned HST census and check public FLC headers."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import urllib.request

CENSUS = "f1052170fe1b68905dd13cb68b6270c1ab36672203784d5a4c492ef933bbC81a".lower()
EXPECTED = {"ifrp11vxq","ifrp12a8q","ifrp13bfq","ifrp14f5q","ifrp15g8q","ifrp16hiq"}
TIME = "2026-12-05T12:20:00"


def main():
    source,out,runtime = map(Path,sys.argv[1:])
    sys.path.insert(0,str(runtime))
    from astropy.io.fits import Header
    observed=source.read_bytes()
    if sha256(observed).hexdigest()!=CENSUS:
        raise ValueError("Unexpected source metadata")
    selected = [r for r in json.loads(observed)["results"] if r["sci_pep_id"]==18209
                and r["sci_targname"].strip()=="HH-399" and r["sci_aec"]=="S"
                and r["sci_release_date"] and r["sci_release_date"]<=TIME
                and r["sci_aper_1234"].strip()=="UVIS-CENTER"]
    roots = {r["sci_data_set_name"].lower() for r in selected}
    if roots!=EXPECTED or len(selected)!=len(roots):
        raise ValueError(f"Unexpected roster: {roots}")
    findings=[]
    for row in sorted(selected,key=lambda x:x["sci_data_set_name"]):
        root=row["sci_data_set_name"].lower()
        url=f"https://stpubdata.s3.amazonaws.com/hst/public/ifrp/{root}/{root}_flc.fits"
        q=urllib.request.Request(url,headers={"Range":"bytes=0-65535"})
        with urllib.request.urlopen(q,timeout=25) as response:
            if response.status!=206 or not response.headers["Content-Range"].startswith("bytes 0-65535/"):
                raise ValueError(f"Unexpected HTTP response for {root}")
            data=response.read(65537)
            total=int(response.headers["Content-Range"].rsplit("/",1)[1])
        if len(data)!=65536:
            raise ValueError("FIT header request differs")
        header=Header.fromstring(data.decode("ascii",errors="ignore"),sep="")
        if (header["ROOTNAME"].lower()!=root or header["FILTER"]!="F656N" or header["PROPOSID"]!=18209
            or float(header["EXPTIME"])!=500 or header["SUBARRAY"]):
            raise ValueError(f"FITS identity differs: {root}")
        with (out/f"{root}.header").open("xb") as file:
            file.write(data)
        findings.append({"root":root,"url":url,"fullBytes":total,"prefixSha256":sha256(data).hexdigest(),
                         "start":row["sci_start_time"],"release":row["sci_release_date"],
                         "primary":{key:header.get(key) for key in ("FGSLOCK","MTFLAG","DATE-OBS","PCTECORR","RA_TARG",
                             "DEC_TARG","POSTARG1","POSTARG2","PA_V3","EXPTIME","APERTURE")}})
    result={"schema":"BKL046_HH399_F656N_PUBLIC_CANDIDATE_V1","catalogSha256":CENSUS,"program":18209,
      "scientificCoverageVerified":False,"files":findings}
    with (out/"intestazioni.json").open("x",encoding="utf-8",newline="\n") as file:
        json.dump(result,file,indent=2,sort_keys=True,allow_nan=False)
        file.write("\n")


if __name__=="__main__":
    main()
