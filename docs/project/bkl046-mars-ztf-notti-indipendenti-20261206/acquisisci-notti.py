"""Acquire and verify the FITS listed by the frozen independent-night plan."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import gzip
from io import BytesIO
import json
import math
from pathlib import Path
import sys
import time
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import urlopen

from astropy.io.fits import getheader

PLAN = "36fd123799d56c0bdc699738fdcc2517337fc092166049e72c86053c37864cb6"
CENTERS = {"Orion":"83.6903920773,-3.2326106313","M20":"269.8416837542,-24.6847858830"}
ROLES = {"science":"sciimg","mask":"mskimg"}
LIMIT = 65 * 1024**2


def paths(field, row, role):
    label = field["field"]
    date = row["filefracday"]
    stem = f"ztf_{date}_{int(row['field']):06d}_zr_c08_o"
    leaf = f"{stem}_q1_{ROLES[role]}.fits"
    base = f"https://irsa.ipac.caltech.edu/ibe/data/ztf/products/sci/{date[:4]}/{date[4:8]}/{date[8:]}/{leaf}"
    center, size = f"center={CENTERS[label]}", f"size={field['fitCutoutArcsec']}arcsec"
    query = [f"{center}&{size}&gzip=false", f"{size}&{center}&gzip=false",
             f"{center}&gzip=0&{size}", f"{size}&{center}&gzip=true", f"{center}&{size}", f"{size}&{center}",
             f"{center}deg&{size}&gzip=false", f"{size}&{center}&gzip=n"]
    return stem, leaf, [f"{base}?{args}" for args in query]


def check(raw,row,stem,role,size):
    assert len(raw) > 2880 and len(raw)%2880 == 0 and raw.startswith(b"SIMPLE  =")
    header = getheader(BytesIO(raw))
    assert header["FILENAME"] == f"{stem}.fits"
    assert (header["FIELDID"],header["CCD_ID"],header["FILTER"],header["EXPTIME"]) == (int(row["field"]),8,"ZTF_r",30)
    assert abs(header["OBSJD"]-float(row["obsjd"])) < 1e-8
    if role == "science":
        assert (header["QID"],header["BITPIX"],header["INFOBITS"]) == (1,-32,0)
    else:
        assert header["BITPIX"] == 16
    shape = [header["NAXIS1"],header["NAXIS2"]]
    assert header["NAXIS"] == 2 and all(size*.9 < value < size*1.1 for value in shape)
    return dict(shape=shape,obsjd=header["OBSJD"],memberName=header["FILENAME"])


def fetch(folder,field,row,role):
    stem, leaf, urls = paths(field,row,role)
    target = folder/"ritagli"/leaf
    ticket = target.with_suffix(".json")
    if target.exists() and ticket.exists():
        record = json.loads(ticket.read_bytes())
        raw = target.read_bytes()
        assert sha256(raw).hexdigest() == record["sha256"]
        assert check(raw,row,stem,role,field["fitCutoutArcsec"]) == record["header"]
        return record
    assert not target.exists() and not ticket.exists()
    errors = []
    for repeat in range(2):
        for url in urls:
            try:
                with urlopen(url, timeout=22) as reply:
                    assert urlsplit(reply.geturl()).hostname == "irsa.ipac.caltech.edu"
                    raw = reply.read(LIMIT+1)
                assert len(raw) <= LIMIT
                if raw.startswith(b"\x1f\x8b"):
                    with gzip.GzipFile(fileobj=BytesIO(raw)) as stream:
                        raw = stream.read(LIMIT+1)
                    assert len(raw) <= LIMIT
                header = check(raw,row,stem,role,field["fitCutoutArcsec"])
                record = {
                    "field":field["field"],"referenceId":row["filefracday"],
                    "role":role,"path":leaf,"responseURL":url,"sha256":sha256(raw).hexdigest(),
                    "bytes":len(raw),"header":header,
                }
                with target.open("xb") as file:
                    file.write(raw)
                with ticket.open("x", encoding="utf-8", newline="\n") as file:
                    json.dump(record,file,indent=2)
                    file.write("\n")
                print("VERIFIED", leaf, flush=True)
                return record
            except HTTPError as exc:
                errors.append(exc.code)
                if exc.code not in (429,500,502,503,504):
                    raise
            except TimeoutError:
                errors.append("timeout")
        if not repeat:
            time.sleep(2)
    print("UNAVAILABLE", leaf, errors, flush=True)
    return dict(field=field["field"],referenceId=row["filefracday"],role=role,path=leaf,errors=errors)


def main(folder, output):
    raw = (folder/"piano.json").read_bytes()
    assert sha256(raw).hexdigest() == PLAN
    plan = json.loads(raw)
    (folder/"ritagli").mkdir(exist_ok=True)
    jobs = [(folder,field,row,role) for field in plan["fields"] for pair in field["pairs"]
            for row in pair for role in ROLES]
    assert len(jobs)==16
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda item:fetch(*item),jobs))
    complete,copied = [],[r for r in results if "sha256" in r]
    for field in plan["fields"]:
        for pair in field["pairs"]:
            ids = [row["filefracday"] for row in pair]
            members = [r for r in copied if r["referenceId"] in ids]
            if len(members) != 4:
                continue
            for id_ in ids:
                one,two = [r for r in members if r["referenceId"]==id_]
                assert one["header"] == two["header"]
                assert one["role"] != two["role"]
            complete.append(dict(field=field["field"],referenceIds=ids))
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(dict(schema="BKL046_ZTF_UNTESTED_NIGHT_PAIRS_DOWNLOAD_V1",planSha256=PLAN,
                       completePairs=complete,inputs=results,nativePixInsightExecution=False),f,indent=2)
        f.write("\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]))
