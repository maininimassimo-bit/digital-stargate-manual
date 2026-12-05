"""Archive matching public arcs and flats for the observed Gemini standards."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
from io import BytesIO
import json
from pathlib import Path
import sys
import urllib.request

root,runtime,out=map(Path,sys.argv[1:4])
sys.path.insert(0,str(runtime))
from astropy.io import fits

standards=json.loads((root/"grezzi-standard-gmos.json").read_bytes())
files={
    "S20241001S0064":("S20241001S0063.fits","FLAT","QH"),
    "S20241209S0056":("S20241209S0055.fits","FLAT","QH"),
    "S20241209S0057":("S20241209S0055.fits","ARC","CuAr"),
}
if len(sys.argv)>4:
    files[sys.argv[4]]=("S20241001S0063.fits","ARC","CuAr")

def fetch(item):
    file,(subject,kind,lamp)=item
    expected=next(s for s in standards if s["file"]==subject)
    url=f"https://ws.cadc-ccda.hia-iha.nrc-cnrc.gc.ca/data/pub/GEMINI/{file}.fits"
    dest=root/(file+".fits")
    if dest.exists():
        blob=dest.read_bytes()
    else:
        with urllib.request.urlopen(url,timeout=25) as response:
            blob=response.read(32*1024**2+1)
    if len(blob)>32*1024**2 or not blob.startswith(b"SIMPLE  =") or len(blob)%2880:
        raise ValueError(f"{file}: invalid FITS response")
    with fits.open(BytesIO(blob),memmap=False) as ff:
        h=ff[0].header
        actual=tuple(h[k] for k in ("OBSTYPE","GCALLAMP","CENTWAVE","MASKNAME"))
        if actual!=(kind,lamp,expected["centralNm"],expected["slit"]) or len(ff)!=13 or any(amp.header["CCDSUM"]!=expected["binning"] for amp in ff[1:]):
            raise ValueError(f"{file}: unexpected standard calibration settings: {actual}")
        if tuple(h[k] for k in ("INSTRUME","GRATING","FILTER1","FILTER2","DETTYPE"))!=("GMOS-S","B600+_G5323","open1-6","open2-8","S10892"):
            raise ValueError(f"{file}: unexpected instrument settings")
        if not dest.exists():
            with dest.open("xb") as stream:
                stream.write(blob)
        return {"file":dest.name,"url":url,"sha256":hashlib.sha256(blob).hexdigest(),
                "date":h["DATE-OBS"],"utcStart":h["UTSTART"],"exposureSeconds":h["EXPTIME"],
                "kind":kind,"lamp":lamp,"subject":subject,"slit":h["MASKNAME"],"binning":expected["binning"],
                "centralNm":h["CENTWAVE"],"detectorExtensions":len(ff)-1,"program":h["GEMPRGID"],"dataset":h["DATALAB"]}

with ThreadPoolExecutor(max_workers=3) as pool:
    records=list(pool.map(fetch,files.items()))
with out.open("x",encoding="utf-8",newline="\n") as stream:
    json.dump(records,stream,indent=2,sort_keys=True)
    stream.write("\n")
print(json.dumps(records))
