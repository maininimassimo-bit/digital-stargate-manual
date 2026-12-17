"""Locate archive calibration frames for the GMOS longslit observations."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import time
import urllib.parse
import urllib.request
from urllib.error import HTTPError
import xml.etree.ElementTree as ET

root=Path(sys.argv[1])
service="https://ws.cadc-ccda.hia-iha.nrc-cnrc.gc.ca/argus/async"
queries={
    "gmoss-standards-night": """SELECT TOP 500 o.observationID,o.type,o.intent,a.uri,p.time_bounds_lower
        FROM caom2.Observation AS o JOIN caom2.Plane AS p ON o.obsID=p.obsID
        JOIN caom2.Artifact AS a ON p.planeID=a.planeID
        WHERE o.collection='GEMINI' AND o.instrument_name='GMOS-S'
        AND p.time_bounds_lower >= 60671.8 AND p.time_bounds_lower <= 60672.7
        AND o.type NOT IN ('ARC','FLAT','BIAS','DARK')""",
    "gmoss-standards-week": """SELECT TOP 500 o.observationID,o.type,o.intent,a.uri,p.time_bounds_lower
        FROM caom2.Observation AS o JOIN caom2.Plane AS p ON o.obsID=p.obsID
        JOIN caom2.Artifact AS a ON p.planeID=a.planeID
        WHERE o.collection='GEMINI' AND o.instrument_name='GMOS-S'
        AND p.time_bounds_lower >= 60665.0 AND p.time_bounds_lower <= 60679.5
        AND o.intent='calibration' AND o.type NOT IN ('ARC','FLAT','BIAS','DARK')
        ORDER BY p.time_bounds_lower""",
}
def query(pair):
    key,adql=pair
    (root/(key+".adql")).write_text(adql+"\n",encoding="utf-8")
    request={"REQUEST":"doQuery","LANG":"ADQL","FORMAT":"votable","MAXREC":"500","QUERY":adql}
    form=urllib.parse.urlencode(request).encode()
    report={"endpoint":service,"states":[]}
    def save():
        (root/(key+"-uws.json")).write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    try:
        with urllib.request.urlopen(urllib.request.Request(service,data=form),timeout=20) as response:
            job=response.geturl()
        if not re.fullmatch(re.escape(service)+r"/[a-zA-Z0-9]+",job):
            raise ValueError("Unexpected job location")
        report["job"]=job
        save()
        with urllib.request.urlopen(urllib.request.Request(job+"/phase",data=b"PHASE=RUN"),timeout=20) as response:
            response.read(64*1024)
        print(key,job,flush=True)
        for _ in range(12):
            with urllib.request.urlopen(job+"/phase",timeout=10) as response:
                phase=response.read(256).decode().strip()
            report["states"].append(phase)
            save()
            if phase in {"COMPLETED","ERROR","ABORTED"}:
                break
            time.sleep(7)
        if phase=="COMPLETED":
            with urllib.request.urlopen(job,timeout=12) as response:
                metadata=response.read(128*1024)
            (root/(key+"-job.xml")).write_bytes(metadata)
            for record in ET.fromstring(metadata).findall(".//{*}result"):
                if record.get("id")!="result":
                    continue
                href=record.get("{http://www.w3.org/1999/xlink}href")
                expected=f"https://ws-cadc.canfar.net/minoc/files/tmp:argus/result_{job.rsplit('/',1)[1]}.xml"
                if href!=expected:
                    raise ValueError("Unknown TAP result destination")
                with urllib.request.urlopen(href,timeout=20) as response:
                    output=response.read(4*1024**2+1)
                if len(output)>4*1024**2:
                    raise ValueError("TAP result exceeded 4 MiB")
                (root/(key+".vot")).write_bytes(output)
                report["resultSha256"]=sha256(output).hexdigest()
        elif phase=="ERROR":
            with urllib.request.urlopen(job+"/error",timeout=10) as response:
                (root/(key+"-error.xml")).write_bytes(response.read(65536))
    except HTTPError as error:
        report["httpError"]=error.code
    except (OSError,ValueError) as error:
        report["error"]=str(error)
    save()
    return key,report
with ThreadPoolExecutor(max_workers=2) as pool:
    records=dict(pool.map(query,queries.items()))
print(json.dumps(records,sort_keys=True))
