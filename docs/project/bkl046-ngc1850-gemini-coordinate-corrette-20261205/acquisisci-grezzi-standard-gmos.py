"""Archive two observed standard-star candidates from the CADC public archive."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
from io import BytesIO
import json
from pathlib import Path
import sys
import urllib.request

root,runtime=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
from astropy.io import fits

expected={
    "S20241001S0063":("GS-2024A-Q-401-5-001","LTT7987",520.,"2.0arcsec","4 4"),
    "S20241209S0055":("GS-2024B-FT-215-5-001","LTT3218",510.,"1.5arcsec","2 2"),
}

def fetch(item):
    file,settings=item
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
        actual=tuple(h[k] for k in ("DATALAB","OBJECT","CENTWAVE","MASKNAME"))
        if actual!=settings[:4] or len(ff)!=13 or any(amp.header["CCDSUM"]!=settings[4] for amp in ff[1:]):
            raise ValueError(f"{file}: unexpected standard settings")
        if tuple(h[k] for k in ("INSTRUME","GRATING","FILTER1","FILTER2","DETTYPE"))!=("GMOS-S","B600+_G5323","open1-6","open2-8","S10892"):
            raise ValueError(f"{file}: unexpected instrument settings")
        if not dest.exists():
            with dest.open("xb") as stream:
                stream.write(blob)
        return {"file":dest.name,"url":url,"sha256":hashlib.sha256(blob).hexdigest(),
                "date":h["DATE-OBS"],"airmass":h["AIRMASS"],"exposureSeconds":h["EXPTIME"],
                "catalogName":h["OBJECT"],"slit":h["MASKNAME"],"binning":settings[4],"centralNm":h["CENTWAVE"],
                "detectorExtensions":len(ff)-1,"program":h["GEMPRGID"],"dataset":h["DATALAB"],"responseCalibrated":False}

with ThreadPoolExecutor(max_workers=2) as pool:
    records=list(pool.map(fetch,expected.items()))
with (root/"grezzi-standard-gmos.json").open("x",encoding="utf-8",newline="\n") as out:
    json.dump(records,out,indent=2,sort_keys=True)
    out.write("\n")
print(json.dumps(records))
