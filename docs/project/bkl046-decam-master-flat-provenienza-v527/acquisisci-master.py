import hashlib
import json
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

here = Path(__file__).parent
sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
from astropy.io import fits

raw = (here / "riscontro-alias.json").read_bytes()
pin = hashlib.sha256(raw).hexdigest()
if pin != "5ad1941caf2d11eeef20f30890544761d61aa1e6d39d353d3d33503fdb2409e9":
    raise ValueError("Mappatura alias difforme")
rows = json.loads(raw)["bindings"]
if len(rows) != 3 or any(len(row["exactPrimaryNameMatches"]) != 1 for row in rows):
    raise ValueError("Associazione non univoca")
take = sys.argv[1:] == ["--acquire"]
base = "https://astroarchive.noirlab.edu"


def get(row):
    md5, = row["exactPrimaryNameMatches"]
    if re.fullmatch(r"[a-f0-9]{32}",md5) is None:
        raise ValueError("MD5 difforme")
    query = {"search":[["instrument","decam"],["proc_type","mastercal"],["md5sum",md5]],
             "outfields":["md5sum","archive_filename","hdu:hdu_idx","hdu:EXTNAME",
                          "hdu:CCDNUM","hdu:NAXIS1","hdu:NAXIS2"]}
    response_file = here / (md5 + ".hdu.json")
    if take and not response_file.exists():
        req = urllib.request.Request(base + "/api/adv_search/find/?rectype=hdu&limit=100",
                                     data=json.dumps(query,sort_keys=True).encode(),
                                     headers={"Content-Type":"application/json"})
        with urllib.request.urlopen(req,timeout=25) as reply:
            payload = reply.read(128*1024+1)
        if len(payload) > 128*1024:
            raise ValueError("Risposta sopra limite")
        with response_file.open("xb") as file:
            file.write(payload)
    payload = response_file.read_bytes()
    catalogue = json.loads(payload)
    if catalogue[0]["PARAMETERS"]["json_payload"] != query or len(catalogue) > 100:
        raise ValueError("Risposta HDU difforme")
    hdu, = (r for r in catalogue[1:] if r["hdu:EXTNAME"] == "S12" and r["md5sum"] == md5)
    if hdu["hdu:CCDNUM"] != 23:
        raise ValueError("Identita S12 difforme")
    index = 1 + int(hdu["hdu:hdu_idx"])
    path = here / (md5 + "-S12.fits")
    if take and not path.exists():
        part = path.with_suffix(".part")
        with urllib.request.urlopen(f"{base}/api/retrieve/{md5}/?hdus=0,{index}",timeout=45) as reply, part.open("xb") as out:
            size = 0
            while chunk := reply.read(1024*1024):
                if not size and not chunk.startswith(b"SIMPLE  ="):
                    raise ValueError("Risposta non FITS")
                size += len(chunk)
                if size > 32*1024*1024:
                    raise ValueError("FITS sopra limite")
                out.write(chunk)
        if not size or size%2880:
            raise ValueError("Lunghezza FITS difforme")
        part.rename(path)
    with path.open("rb") as file:
        sha = hashlib.file_digest(file,"sha256").hexdigest()
    with fits.open(path,memmap=False,disable_image_compression=True) as stored:
        checksums = [{"checksum":h.verify_checksum(),"datasum":h.verify_datasum()} for h in stored]
    with fits.open(path,memmap=False) as image:
        if len(image)!=2 or image[1].name!="S12":
            raise ValueError("HDU inattesi")
        p, h = image[0].header, image["S12"].header
        stem = row["flatfil"].removesuffix("_23.fits")
        if p["FILENAME"] not in {stem,stem+"_ci",stem+"_ci.fits",stem+"_ci.fits.fz"} or h["CCDNUM"]!=23:
            raise ValueError("Identita master difforme")
        shape = [h["NAXIS2"],h["NAXIS1"]]
        if shape != [hdu["hdu:NAXIS2"],hdu["hdu:NAXIS1"]]:
            raise ValueError("Forma master difforme")
        history = str(h.get("HISTORY",""))
        geometry = {key:h[key] for key in ("DETSEC","DATASEC","CCDNUM") if key in h}
        filename = p["FILENAME"]
    return {"flatfil":row["flatfil"],"visits":row["visits"],"primaryFilename":filename,
            "archiveMd5":md5,"file":path.name,"sha256":sha,"requestedHdus":[0,index],
            "hduReplySha256":hashlib.sha256(payload).hexdigest(),"shapeYX":shape,"geometry":geometry,
            "hasS12PipelineHistory":bool(history),"checksums":checksums,
            "allChecksumsValid":len(checksums)==2 and all(r=={"checksum":1,"datasum":1} for r in checksums)}


with ThreadPoolExecutor(max_workers=3) as pool:
    records = list(pool.map(get,rows))
print(json.dumps({"schema":"BKL046_DECAM_INSTCAL_MASTER_EXTRACTS_V1","bindingsSha256":pin,"records":records,
                  "nativeStarted":False,"scientificClosure":False},indent=2,sort_keys=True))
