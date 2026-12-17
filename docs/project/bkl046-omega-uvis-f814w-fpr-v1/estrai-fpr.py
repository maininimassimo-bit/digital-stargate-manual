"""Read the original ESA FPR file, count the field, and build a traceable local subset."""
from collections import Counter
import csv
import gzip
from hashlib import file_digest
import json
from math import asin, cos, radians, sin, sqrt
from pathlib import Path
import sys

base = Path(__file__).resolve().parent
area=(201.6928333333,-47.4790555556,0.065)
fields=("source_id","ref_epoch","ra","ra_error","dec","dec_error","pmra","pmra_error",
        "pmdec","pmdec_error","phot_g_mean_mag","visibility_periods_used",
        "astrometric_params_solved","astrometric_sigma5d_max","n_scans")
expected="86c79c22c546090cd019a9bc253c9dde335092c3612a97a2a12fc442de20c8f7"

def digest(path):
    with path.open("rb") as f:return file_digest(f,"sha256").hexdigest()

def inside(ra,dec):
    ra0,dec0,r=map(radians,area)
    a,b=map(radians,(ra,dec))
    if abs(b-dec0)>r:
        return False
    h=sin((b-dec0)/2)**2+cos(b)*cos(dec0)*sin((a-ra0)/2)**2
    return 2*asin(sqrt(min(1,h)))<=r

def main():
    verify=sys.argv[1:]==["--verify"]
    assert verify or not sys.argv[1:]
    source=base/"CrowdedFieldSource_001.csv.gz"
    assert digest(source)==expected
    counts=Counter()
    subset=[]
    seen=set()
    with gzip.open(source,"rt",encoding="utf-8",newline="") as f:
        reader=csv.DictReader(line for line in f if not line.startswith("#"))
        assert "ruwe" not in reader.fieldnames and set(fields)<=set(reader.fieldnames)
        for row in reader:
            id=int(row["source_id"])
            assert id not in seen and (id>>32)&7==6 and row["region_name"]=="NGC5139"
            seen.add(id)
            if not inside(float(row["ra"]),float(row["dec"])):
                continue
            counts["field"]+=1
            g=float(row["phot_g_mean_mag"])
            if g>21.5:
                continue
            counts["fieldTo21_5"]+=1
            if 18.5<=g<=21.5:
                counts["faintField"]+=1
                if row["pmra"] and row["pmdec"]:
                    counts["faintMotion"]+=1
            if row["pmra"] and row["pmdec"]:
                counts["fieldTo21_5Motion"]+=1
            subset.append(tuple(row[k] for k in fields))
    assert len(seen)==526587 and len(subset)==counts["fieldTo21_5"]
    output=base/"omega-gaia-fpr-subset.csv"
    from io import StringIO
    buf=StringIO(newline="")
    writer=csv.writer(buf,lineterminator="\n")
    writer.writerow(fields)
    writer.writerows(sorted(subset,key=lambda row:int(row[0])))
    data=buf.getvalue().encode()
    from hashlib import sha256
    receipt=dict(sourceSha256=expected,catalogueRows=len(seen),scope=dict(centerRA=area[0],centerDec=area[1],radiusDeg=area[2]),
                 ruwePresent=False,availableFields=fields,counts=counts,subsetSha256=sha256(data).hexdigest(),
                 positionValidation=False,scientificClosures=0)
    for path,raw in ((output,data),(base/"riscontro-disponibilita-fpr.json",(json.dumps(receipt,sort_keys=True,indent=2)+"\n").encode())):
        if verify:
            assert path.read_bytes()==raw
        else:
            with path.open("xb") as f:f.write(raw)
    print(json.dumps(receipt))

if __name__=="__main__":
    main()

