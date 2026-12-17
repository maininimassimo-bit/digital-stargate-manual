"""Freeze ZTF night pairs drawn only from previously untested dates."""
import csv
from decimal import Decimal
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys
from urllib.parse import urlencode, urlsplit
from urllib.request import urlopen

PRIOR = "44cd87e5df2350965561e309387263a7981580e4eae438d24ace44ed216dca5e"
COLUMNS = "field,ccdid,qid,filtercode,filefracday,obsjd,obsdate,seeing,airmass,infobits,exptime,maglimit,crval1,crval2,imgtypecode,moonillf,moonesb"
FIELD = {"Orion": (408,"20181031393588"), "M20": (282,"20180605354387")}
SIZE = {"Orion": 2400, "M20": 1000}
D = Decimal


def dec(row, key):
    return D(row[key])


def query(field, base):
    center = dec(base,"obsjd")
    condition = (
        f"field={field} AND ccdid=8 AND qid=1 AND filtercode='zr' "
        f"AND obsjd>{center-120} AND obsjd<{center+120} "
        "AND exptime=30 AND imgtypecode='o' AND infobits=0 "
        f"AND seeing>={dec(base,'seeing')-D('0.45')} AND seeing<={dec(base,'seeing')+D('0.45')} "
        f"AND airmass>={dec(base,'airmass')-D('0.15')} AND airmass<={dec(base,'airmass')+D('0.15')}"
    )
    adql = f"SELECT TOP 1000 {COLUMNS} FROM ztf.ztf_current_meta_sci WHERE {condition} ORDER BY obsjd,filefracday"
    return "https://irsa.ipac.caltech.edu/TAP/sync?" + urlencode({
        "REQUEST":"doQuery", "LANG":"ADQL", "FORMAT":"csv", "MAXREC":1000, "QUERY":adql,
    })


def csv_rows(data):
    reader = csv.DictReader(StringIO(data.decode("utf-8-sig"), newline=""))
    assert reader.fieldnames == COLUMNS.split(","),reader.fieldnames
    return list(reader)


def get(url):
    with urlopen(url, timeout=30) as reply:
        assert urlsplit(reply.geturl()).hostname == "irsa.ipac.caltech.edu"
        raw = reply.read(2*1024**2+1)
    assert len(raw) < 2*1024**2
    return raw


def plan(root, folder, output, mode):
    base = root/"BKL046-MARS-ZTF-epoche-controllo-20261206"
    raw = (base/"epoche.json").read_bytes()
    assert sha256(raw).hexdigest() == PRIOR
    prior = json.loads(raw)
    fields = []
    for label, (field, ref) in FIELD.items():
        historical, = [r for r in csv_rows((base/f"{label}.csv").read_bytes()) if r["filefracday"] == ref]
        forbidden = {ref[:8], *(r["filefracday"][:8] for r in prior["fields"][label]["selected"])}
        url = query(field,historical)
        path = folder/f"{label}.csv"
        if mode == "acquire":
            response = get(url)
            csv_rows(response)
            with path.open("xb") as f:
                f.write(response)
        raw = path.read_bytes()
        rows = csv_rows(raw)
        assert 0 < len(rows) < 1000
        assert all((int(r["field"]),r["ccdid"],r["qid"],r["filtercode"],r["imgtypecode"],r["infobits"])
                   ==(field,"8","1","zr","o","0") and dec(r,"exptime")==30
                   and abs(dec(r,"seeing")-dec(historical,"seeing")) <= D("0.45")
                   and abs(dec(r,"airmass")-dec(historical,"airmass")) <= D("0.15")
                   and abs(dec(r,"obsjd")-dec(historical,"obsjd")) < 120 for r in rows)
        unique = {}
        # Order by separation from the old reference. Resolve alternatives on one
        # night by that same criterion and the file identifier.
        order = sorted(rows,key=lambda r:(abs(dec(r,"obsjd")-dec(historical,"obsjd")),r["filefracday"]))
        for row in order:
            day = row["filefracday"][:8]
            if day not in forbidden:
                unique.setdefault(day,row)
        dates = list(unique.values())[:4]
        pairs = [sorted(dates[i:i+2],key=lambda r:r["filefracday"]) for i in range(0,len(dates)-1,2)]
        fields.append({
            "field":label,"referenceCatalogueRowUsedOnlyForEligibility":historical,"fitCutoutArcsec":SIZE[label],
            "metadataQuery":url,"metadataSha256":sha256(raw).hexdigest(),"eligibleCatalogueRows":len(rows),
            "excludedPreviouslyExaminedDates":sorted(forbidden),"eligibleNewDates":len(unique),
            "pairs":pairs,
        })
    result = {
        "schema":"BKL046_ZTF_UNTESTED_NIGHT_PAIRS_PLAN_V1",
        "priorEpochReportSha256":PRIOR,"usesPriorReferencePixels":False,"maxPairsPerField":2,
        "pairSelectionUsesNewSciencePixels":False,"existingStellarRosterRetained":True,
        "methods":["signed truncated moment at 6 pixels","original aperture radii 3 and 7 pixels",
                   "disjoint sector training for nominal and empirical compact kernels with identical masks"],
        "interpretation":"Two disjoint exposures per pair. Shared field and detector. Use all registered failures in results.",
        "nativePixInsightExecution":False,"fields":fields,
    }
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(result,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    root,folder,output = map(Path,sys.argv[1:4])
    assert sys.argv[4] in ("acquire","verify")
    plan(root,folder,output,sys.argv[4])
