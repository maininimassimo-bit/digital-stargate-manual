import hashlib
import io
import json
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

here = Path(__file__).parent
sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
from astropy.io import fits

raw = (here / "riscontro-catalogo.json").read_bytes()
sha = lambda v: hashlib.sha256(v).hexdigest()
pin = sha(raw)
if pin != "3ca455ced39cffec429612161862d3b8a41c8760c57708fdbb4a96242b19c9d9":
    raise ValueError("Catalogo difforme")
catalog = json.loads(raw)
filename = catalog["starfil"]
stem = filename.removesuffix("_ci_23.fits")
accepted = {stem, stem+"_ci", stem+"_ci.fits", stem+"_ci.fits.fz", filename}
take = sys.argv[1:] == ["--acquire"]
base = "https://astroarchive.noirlab.edu"


def retrieve(path, request, cap):
    if take and not path.exists():
        with urllib.request.urlopen(request,timeout=40) as reply:
            data = reply.read(cap+1)
        if not data or len(data)>cap:
            raise ValueError("Risposta assente o sopra limite")
        with path.open("xb") as file:
            file.write(data)
    return path.read_bytes()


def get_primary(product):
    md5 = product["archiveMd5"]
    if re.fullmatch(r"[a-f0-9]{32}",md5) is None:
        raise ValueError("MD5 difforme")
    path = here / (md5+"-primary.fits")
    data = retrieve(path, f"{base}/api/retrieve/{md5}/?hdus=0", 1024*1024)
    if not data.startswith(b"SIMPLE  =") or len(data)%2880:
        raise ValueError("Header incompleto")
    with fits.open(io.BytesIO(data),lazy_load_hdus=False) as image:
        if len(image)!=1 or image[0].header["NAXIS"]!=0:
            raise ValueError("Risposta con HDU inattesi")
        h = image[0].header
        value = h["FILENAME"]
    return {**product,"primaryFilename":value,"primarySha256":sha(data),"exactAlias":value in accepted}


rows, = (r["publicCandidates"] for r in catalog["queries"] if r["queryId"]=="masters-date")
candidates = [r for r in rows if r["observationType"] in {"phot flat","illumcor"} and r["filter"].split()[0]=="r"]
with ThreadPoolExecutor(max_workers=2) as pool:
    checked = list(pool.map(get_primary,candidates))
target, = (r for r in checked if r["exactAlias"])
md5 = target["archiveMd5"]
query = {"search":[["instrument","decam"],["proc_type","mastercal"],["md5sum",md5]],
         "outfields":["md5sum","hdu:hdu_idx","hdu:EXTNAME","hdu:CCDNUM","hdu:NAXIS1","hdu:NAXIS2"]}
req = urllib.request.Request(base + "/api/adv_search/find/?rectype=hdu&limit=100",
                             data=json.dumps(query,sort_keys=True).encode(),
                             headers={"Content-Type":"application/json"})
hdu_meta = retrieve(here/"hdu.reply.json",req,128*1024)
parsed = json.loads(hdu_meta)
if parsed[0]["PARAMETERS"]["json_payload"]!=query or len(parsed)>100:
    raise ValueError("Riscontro HDU difforme")
chip, = (r for r in parsed[1:] if r["hdu:EXTNAME"]=="S12" and r["md5sum"]==md5)
hdu = 1+int(chip["hdu:hdu_idx"])
path = here/(md5+"-S12.fits")
data = retrieve(path,f"{base}/api/retrieve/{md5}/?hdus=0,{hdu}",32*1024*1024)
if not data.startswith(b"SIMPLE  =") or len(data)%2880:
    raise ValueError("Dati FITS incompleti")
with fits.open(io.BytesIO(data),memmap=False,disable_image_compression=True) as stored:
    checksums = [{"checksum":h.verify_checksum(),"datasum":h.verify_datasum()} for h in stored]
with fits.open(io.BytesIO(data),memmap=False) as image:
    if len(image)!=2 or image[1].name!="S12" or image[0].header["FILENAME"]!=target["primaryFilename"]:
        raise ValueError("Identita S12 difforme")
    hdr = image[1].header
    if hdr["CCDNUM"]!=23 or chip["hdu:CCDNUM"]!=23:
        raise ValueError("CCD difforme")
    geometry = {key:hdr[key] for key in ("NAXIS2","NAXIS1","DETSEC","DATASEC","CCDNUM") if key in hdr}
    if (hdr["NAXIS2"],hdr["NAXIS1"]) != (chip["hdu:NAXIS2"],chip["hdu:NAXIS1"]):
        raise ValueError("Forma FITS difforme")
print(json.dumps({"schema":"BKL046_DECAM_STARFLAT_EXACT_ARCHIVE_BINDING_V1","catalogueSha256":pin,
                  "starfil":filename,"boundVisits":catalog["boundVisits"],"candidateHeaders":checked,
                  "matched":target,"extract":{"filename":path.name,"sha256":sha(data),"checksums":checksums,
                    "geometry":geometry,"hduReplySha256":sha(hdu_meta),"allChecksumsValid":
                    len(checksums)==2 and all(r=={"checksum":1,"datasum":1} for r in checksums)},
                  "nativeStarted":False,"scientificClosure":False},indent=2,sort_keys=True))
