"""Select simultaneous ZTF control quadrants from pinned metadata responses."""
import csv
from hashlib import sha256
from io import StringIO
import json
from math import acos, cos, radians, sin, degrees
from pathlib import Path
import subprocess
import sys
from urllib.parse import urlencode

HOST = "https://irsa.ipac.caltech.edu"
ENDPOINT = HOST + "/ibe/search/ztf/products/sci"
COLS = "field,ra,dec,obsjd,filefracday,ccdid,qid,filtercode,airmass,seeing,moonillf,moonesb,exptime,infobits,ipac_gid,ipac_pub_date"


def separation(x, y):
    ra, dec = map(radians,x)
    rb, db = map(radians,y)
    return degrees(acos(max(-1,min(1,sin(dec)*sin(db)+cos(dec)*cos(db)*cos(ra-rb)))))


def run(protocol, directory):
    raw = protocol.read_bytes()
    options = json.loads(raw)
    pinned, nights = {},{}
    for exposure in options["exposures"]:
        where = f"field=282 AND qid=1 AND filtercode='zr' AND exptime=30 AND filefracday={exposure}"
        url = ENDPOINT+"?"+urlencode({"WHERE":where,"COLUMNS":COLS,"ct":"csv"})
        path = directory/("exposure-"+exposure+".csv")
        if path.exists():
            metadata=path.read_bytes()
        else:
            result = subprocess.run(["curl.exe","--fail","--silent","--show-error","--max-time","30","--retry","2",
                                     "--max-filesize","500000",url],capture_output=True,check=True)
            metadata = result.stdout
            with path.open("xb") as writer:
                writer.write(metadata)
        cohort={}
        for row in csv.DictReader(StringIO(metadata.decode("utf-8-sig"))):
            if (row["filefracday"]!=exposure or row["filtercode"]!="zr" or int(row["qid"])!=1
                    or int(row["field"])!=282 or float(row["exptime"])!=30):
                raise ValueError("Unexpected returned metadata")
            if int(row["infobits"]) or not row["ipac_pub_date"] or row["ipac_pub_date"][:10] >= "2026-12-07":
                continue
            ccd = int(row["ccdid"])
            if ccd in cohort:
                raise ValueError("Duplicate observation readout")
            cohort[ccd] = dict(ccd=ccd,center=[float(row["ra"]),float(row["dec"])],obsjd=float(row["obsjd"]),
                               airmass=float(row["airmass"]),seeing=float(row["seeing"]),ipacPubDate=row["ipac_pub_date"])
        if 8 not in cohort:
            raise ValueError("Target not in contemporaneous metadata")
        nights[exposure]=cohort
        pinned[exposure]=dict(url=url,sha256=sha256(metadata).hexdigest(),returnedUsableReadouts=len(cohort))
    common = set.intersection(*(set(nights[item]) for item in options["exposures"]))-{8}
    controls = []
    for ccd in common:
        separations = [separation(nights[ref][ccd]["center"],nights[ref][8]["center"]) for ref in options["exposures"]]
        controls.append(dict(ccd=ccd,cutoutCenter=nights[options["exposures"][1]][ccd]["center"],
                             maximumSeparationFromTargetDeg=max(separations),nights={ref:nights[ref][ccd] for ref in options["exposures"]}))
    controls.sort(key=lambda result:(result["maximumSeparationFromTargetDeg"],result["ccd"]))
    outcome = dict(schema="BKL046_ZTF_SIMULTANEOUS_SKY_CONTROL_PLAN_V1",protocolSha256=sha256(raw).hexdigest(),
                   commonAvailableReadouts=len(common),selected=controls[:options["controlsMaximum"]],
                   targetNights={ref:nights[ref][8] for ref in options["exposures"]},rawResponses=pinned)
    with (directory/"piano-controlli.json").open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(outcome,writer,sort_keys=True,indent=2)
        writer.write("\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]),Path(sys.argv[2]))
