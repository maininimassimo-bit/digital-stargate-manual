from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path
from runpy import run_path
import sys,warnings

def sha(p):
    with p.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()

def main():
    root,base,dep,out=map(Path,sys.argv[1:])
    sys.path.insert(0,str(dep))
    from astropy.io import fits
    from astropy.time import Time
    from astropy.wcs import WCS,FITSFixedWarning
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    peers=run_path(str(base/"gaia-verifica.py"))
    rules=json.loads((base/"gaia-protocollo.json").read_bytes())
    acquisition=json.loads((base/"acquisizione.json").read_bytes())
    existing=json.loads((base/"gaia-riscontro.json").read_bytes())
    pinned={r["file"]:r["sha256"] for r in existing["evidence"]}
    for name in ("gaia-protocollo.json","gaia-catalogo.json","gaia-query.json"):
        if sha(base/name)!=pinned[name]:
            raise ValueError("Gaia input differs: "+name)
    gaia=json.loads((base/"gaia-catalogo.json").read_bytes())["data"]
    if len({g["source_id"] for g in gaia})!=len(gaia):
        raise ValueError("Duplicate Gaia IDs")
    report=root/"riscontro.json"
    replay=root/"replay.json"
    if sha(report)!=sha(replay):
        raise ValueError("Three-band replay differs")
    docs=json.loads(report.read_bytes())
    fields=[]
    ids=Counter()
    for target in docs["fields"]:
        record=dict(target=target["target"],chips=[])
        fields.append(record)
        obs=target["observationIds"]["F606W"][0]
        cap,=[r for r in acquisition["records"] if r["observation"]==obs]
        entry,=cap["entries"]
        path=base/"source"/entry["file"]
        if sha(path)!=entry["sha256"]:
            raise ValueError("Gaia reference path differs")
        with fits.open(path,memmap=False) as h:
            epoch=float(Time(h[0].header["EXPSTART"],format="mjd",scale="utc").jyear)
            projected=[(peers["project"](g,epoch),g) for g in gaia]
            for chip in target["chips"]:
                image,=[i for i in h if i.name=="SCI" and i.header["CCDCHIP"]==chip["chip"]]
                rows=[dict(referencePeak=row["referencePeak"],observed={},errors={"physicalChip":{}}) for row in chip["rows"]]
                matched,status=peers["match"](rows,WCS(image.header,h).celestial,projected,rules)
                confirmed=[{"sourceId":r["sourceId"],"offsetArcsec":r["offsetArcsec"]} for r in matched]
                ids.update(r["sourceId"] for r in confirmed)
                record["chips"].append(dict(chip=chip["chip"],tested=len(rows),confirmed=confirmed,vetoes=status))
    with out.open("x",encoding="utf-8",newline="\n") as h:
        json.dump(dict(reportSha256=sha(report),gaiaArchiveSha256=pinned["gaia-catalogo.json"],
                       fields=fields,uniqueGaiaSources=len(ids),repeatGaiaSources=sum(n>1 for n in ids.values())),
                  h,sort_keys=True,indent=2,allow_nan=False)
        h.write("\n")

if __name__=="__main__":
    main()

