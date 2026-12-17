"""Compare complete UVES and GIRAFFE OzPoz tables at the source coordinates."""
import csv
from datetime import datetime
import hashlib
from io import BytesIO, StringIO
import json
from pathlib import Path
import subprocess
import sys

from astropy.coordinates import SkyCoord
from astropy.io import fits
import numpy as np

PINS={
    "prior":"10402bd2a70217a62116c7f7c3d0527166822b69ec12f0cc937bb6ac924bfb9e",
    "giraffe":"e1136598e6d79619cc3291c179a2237919f28b0f603b29e761d8f43bf8eb850d",
    "uves":"9503df5bebb86e092fbfab0bd469820c1444a4b10c8cdb1dfadd3d7620c00398",
    "metadata2026":"41f29df15e39809d0c7cd505ae0b5b5bfcf5fd616fce75bdc24da41b38a9c30d",
}
RADIUS=0.5
TARGET=SkyCoord(77.168550912,-68.765462806,unit="deg",frame="fk5")


def pinned(path, digest):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=digest:
        raise ValueError(f"{path.name}: pin differs")
    return raw


def table(folder, snapshot, id_key, gzip_exe):
    data=pinned(folder/snapshot["file"],snapshot["sha256"])
    assert snapshot["length"]==len(data)
    if not data.startswith(b"SIMPLE"):
        data=subprocess.run([gzip_exe,"-dc"],input=data,capture_output=True,check=True,timeout=25).stdout
    with fits.open(BytesIO(data),lazy_load_hdus=False) as ff:
        ff.verify("exception")
        assert "FLAMES FIBRE Table" in ff
        header=ff[0].header
        assert header["ARCFILE"].split(".fits")[0]==id_key
        tab=ff["OzPoz_table"]
        assert tab.columns["RA"].unit==tab.columns["DEC"].unit=="degrees"
        scanned=tab.data[np.char.strip(tab.data["TYPE"])=="U"]
        assert 0<len(scanned)<=8
        entries=sorted((int(r["BUTTON"]),float(r["RA"]),float(r["DEC"])) for r in scanned)
        assert len(entries)==len({r[0] for r in entries})
        assert all(np.isfinite(v) for _,a,b in entries for v in (a,b))
        return header,entries


def manifest(path,digest,expected):
    rows=json.loads(pinned(path,digest))["results"]
    assert len(rows)==expected and all(r["status"]==200 for r in rows)
    return {r["id"]:r for r in rows}


def main(root,out,gzip_exe):
    directory=out.parent
    prior_dir=root/"BKL046-NGC1850-ESO-grezzi-spettroscopici-20261205"
    prior=json.loads(pinned(prior_dir/"riscontro-uves-a.json",PINS["prior"]))
    g=manifest(directory/"acquisizioni.json",PINS["giraffe"],17)
    uv_dir=directory/"UVES-dirette"
    u=manifest(uv_dir/"acquisizioni.json",PINS["uves"],21)
    assert len(prior["pairs"])==21
    results=[]
    for row in prior["pairs"]:
        ui,gi=row["uvesArchiveId"],row["giraffeArchiveId"]
        uv_header,uv=table(uv_dir/"originali",u[ui],ui,gzip_exe)
        gs=g.get(gi)
        gf=directory/"originali"
        if gs is None:
            gf=prior_dir/"fits"
            name=gi.replace(":","-")+".fits"
            gs=dict(file=name,length=(gf/name).stat().st_size,sha256=row["companionAllocation"]["sourceGiraffeSha256"])
        gf_header,companion=table(gf,gs,gi,gzip_exe)
        obs=row["obId"]
        assert uv_header["ESO OBS ID"]==gf_header["ESO OBS ID"]==obs
        assert uv_header["ESO TPL START"]==gf_header["ESO TPL START"]
        assert uv_header["ESO INS GRAT2 WLEN"]==580
        elapsed=abs((datetime.fromisoformat(uv_header["DATE-OBS"])-datetime.fromisoformat(gf_header["DATE-OBS"])).total_seconds())
        assert elapsed<30
        assert uv==companion
        _,ra,dec=zip(*uv,strict=True)
        distances=TARGET.separation(SkyCoord(np.array(ra),np.array(dec),unit="deg",frame="fk5")).arcsec
        results.append(dict(uvesArchiveId=ui,giraffeArchiveId=gi,blockId=obs,
                            scienceUvesFibreRows=len(uv),allocationExacts=True,
                            uvesRawSha256=u[ui]["sha256"],giraffeRawSha256=gs["sha256"],
                            nearestNominalFibreArcsec=float(min(distances)),
                            nominalSourceIntersections=int(np.count_nonzero(distances<=RADIUS))))
    future=list(csv.DictReader(StringIO(pinned(directory/"2026.csv",PINS["metadata2026"]).decode("utf-8-sig"))))
    assert len(future)==6 and {x["instrument"] for x in future}=={"UVES","GIRAFFE"}
    assert all(r["release_date"].startswith("2027-") for r in future)
    result=dict(schema="BKL046_NGC1850_DIRECT_UVES_OZPOZ_COVERAGE_V1",
                sourceReference="Gaia EDR3 4661271076597871488",nominalRadiusArcsec=RADIUS,
                directUvesTables=len(results),giraffeCompanionTables=len(results),pinnedInputs=PINS,
                actualNominalUvesRows=sum(x["scienceUvesFibreRows"] for x in results),
                nominalSourceIntersections=sum(x["nominalSourceIntersections"] for x in results),
                nearestNominalUvesFibreArcsec=min(x["nearestNominalFibreArcsec"] for x in results),
                futurePublicMetadataRows=len(future),futureDatasetReleaseUtc=sorted({x["release_date"] for x in future}),
                futureFibreTablesQualified=False,spectraExtracted=0,independentSourceSpectrumQualified=False,pairs=results)
    with out.open("x",encoding="utf-8",newline="\n") as file:
        file.write(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k not in ("pinnedInputs","pairs")}))


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
