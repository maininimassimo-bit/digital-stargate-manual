"""Bind archived ACS exposures to the official status of each HST visit."""
from hashlib import file_digest
from html import unescape
import json
from pathlib import Path
import re
import sys

sys.path.insert(0,r"O:\BKL046-ACS-WFC-runtime-7.2.0")
from astropy.io import fits

base = Path(__file__).resolve().parent
sources = base/"provenienza-visite"


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def clean(html):
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", html)).split())


def visits(html):
    table = {}
    for row in re.findall(r"<tr\b[^>]*>(.*?)</tr>",html,flags=re.S|re.I):
        cells = [clean(v) for v in re.findall(r"<td\b[^>]*>(.*?)</td>",row,flags=re.S|re.I)]
        if len(cells)!=8 or not re.fullmatch(r"[0-9A-Z]{2}",cells[0]):
            continue
        visit,status,target,configs,orbits,start,end,remark = cells
        if visit in table:
            raise ValueError(f"Ambiguous visit {visit}")
        table[visit] = dict(visit=visit,status=status,target=target.split()[0],
                            remark=remark, startUtc=start,endUtc=end)
    return table


def main():
    meta = json.loads((sources/"fonti.json").read_bytes())
    for name, entry in meta.items():
        p = sources/name
        if p.stat().st_size!=entry["bytes"] or sha(p)!=entry["sha256"]:
            raise ValueError(name)
    table = visits((sources/"visit-status-program-10775.html").read_text(encoding="utf-8"))
    acquisition = json.loads((base/"manifest-acquisizione.json").read_bytes())
    observations = {}
    for oid, row in acquisition["exposures"].items():
        name = f"{oid}_flt.fits"
        path = base/"flt"/name
        if sha(path)!=acquisition["files"][name]["sha256"]:
            raise ValueError(oid)
        p = fits.getheader(path)
        if (p["ROOTNAME"].lower()!=oid or p["ASN_ID"].lower()!=row["association"] or
                p["PROPOSID"]!=10775):
            raise ValueError(oid)
        visit = p["ASN_ID"][4:6]
        observations[oid] = dict(target=row["target"],visit=visit,association=p["ASN_ID"],
                                 root=oid,status=table[visit]["status"])
    ngc288 = Path(r"O:\BKL046-NGC288-associazioni-MAST-v1\replay-H")
    drizzle = Path(r"O:\BKL046-NGC288-drizzle-replay-v1")
    files = {row["name"]: row for row in json.loads((drizzle/"associazioni.json").read_bytes())}
    for oid, association in (("j9l9abyoq","J9L9AB010"),("j9l9ada9q","J9L9AD010")):
        name=f"{oid}_flc.fits"
        path=ngc288/name
        if sha(path)!=files[name]["sha256"]:
            raise ValueError(oid)
        header=fits.getheader(path)
        if (header["ROOTNAME"].lower()!=oid or header["ASN_ID"]!=association or
                header["PROPOSID"]!=10775):
            raise ValueError(oid)
        visit=association[4:6]
        observations[oid]=dict(target="NGC288",visit=visit,association=association,
                               root=oid,status=table[visit]["status"])
    pairs = []
    for target, first, repeat, hopr in (("NGC6496","20","A9",1130),("NGC4833","31","AC",1179),
                                         ("NGC5139","61","A7",1113),("NGC288","AB","AD",1196)):
        a, b = table[first], table[repeat]
        if (a["target"]!=target or b["target"]!=target or "Failed" not in a["status"] or
                "Failed" in b["status"] or f"10775:{repeat}" not in a["remark"] or
                f"10775:{first}" not in b["remark"] or
                any(f"HOPR {hopr}" not in x["remark"] for x in (a,b))):
            raise ValueError(target)
        linked = [row for row in observations.values() if row["target"]==target]
        if {row["visit"] for row in linked}!={first,repeat}:
            raise ValueError(target)
        pairs.append(dict(target=target,failedVisit=first,repeatVisit=repeat,
                          problemReport=hopr,archiveBindings=linked,
                          rootCausePubliclyDocumentedInStatusTable=False,
                          positiveControlEligible=False))
    telemetry = {}
    for oid, visit in (("j9l920wtq","20"),("j9l9a9j8q","A9")):
        with fits.open(sources/f"{oid}_spt.fits") as hdus:
            if (hdus[0].header["LINENUM"]!=visit+".001" or
                    hdus["UDL"].header["EXPNAME"]!=oid):
                raise ValueError(oid)
            telemetry[oid] = dict(line=hdus[0].header["LINENUM"],
                                  recordedShutter=hdus["UDL"].header["SHUTTER"],
                                  recordedExposureOut=hdus["UDL"].header["EXPTMOUT"])
    result = dict(program=10775,sources=meta,pairs=pairs,telemetry=telemetry,
                  rawFluxCauseEstablished=False,scientificClosures=0)
    data=(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    out = sources/"riscontro-visite.json"
    if sys.argv[1:]==["--verify"]:
        if out.read_bytes()!=data:
            raise ValueError("Replay differs")
    else:
        if sys.argv[1:]:
            raise ValueError("Unknown argument")
        with out.open("xb") as stream:
            stream.write(data)
    print(json.dumps({v["target"]:[v["failedVisit"],v["repeatVisit"],v["problemReport"]]
                      for v in pairs}))


if __name__=="__main__":
    main()
