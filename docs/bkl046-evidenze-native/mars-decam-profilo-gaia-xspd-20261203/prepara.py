"""Freeze the stable DECam settings from verified inputs, without launching."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

BASE=Path("O:/")
ROOT=Path("U:/coordinatore-r4-bkl046/Gaia-DR3-SP-PixInsight-small-1.0.0")
DESCRIPTOR="87de96a7244cae86df004de20f01e372c4c9ccc5421d292d11b8cec9c3fe5b32"

def digest(data):
    return sha256(data).hexdigest()

def canonical(value):
    return json.dumps(value,ensure_ascii=True,allow_nan=False,sort_keys=True,separators=(",",":")).encode("ascii")

def prepare():
    raw=(BASE/"BKL046-MARS-DECam-descrittore-Gaia-v3/descrittore-candidato-Gaia-v3.json").read_bytes()
    if digest(raw)!=DESCRIPTOR:
        raise ValueError("DECAM_PROFILE_DESCRIPTOR_PIN")
    descriptor=json.loads(raw)
    gaia=[{"name":row["name"],"size":row["byteLength"],"sha256":row["sha256"]} for row in descriptor["gaiaDr3Sp"]]
    paths=[ROOT/row["name"] for row in gaia]
    for path,row in zip(paths,gaia):
        if not path.is_file() or path.stat().st_size!=row["size"]:
            raise ValueError("DECAM_PROFILE_GAIA_SIZE")
    fits={}
    archive="BKL046-MARS-DECam-GaiaXP-v1.zip"
    p=BASE/"BKL046-MARS-DECam-GaiaXP-v1"/archive
    if digest(p.read_bytes())!=descriptor["archives"][archive]:
        raise ValueError("DECAM_PROFILE_FITS_ARCHIVE")
    with ZipFile(p) as z:
        for row in descriptor["members"]:
            if row["archive"]==archive:
                value=z.read(row["name"])
                if digest(value)!=row["sha256"]:
                    raise ValueError("DECAM_PROFILE_FITS_PIN")
                fits[row["label"]]={"member":row["name"],"byteLength":len(value),"sha256":row["sha256"]}
    xspd="BKL046-MARS-DECam-SPFC-XSPD-v1.zip"
    p=BASE/"BKL046-MARS-DECam-SPFC-XSPD-v1"/xspd
    if digest(p.read_bytes())!=descriptor["archives"][xspd]:
        raise ValueError("DECAM_PROFILE_XSPD_ARCHIVE")
    name=next(row["name"] for row in descriptor["members"] if row["archive"]==xspd)
    with ZipFile(p) as z:
        fragment=z.read(name)
    if digest(fragment)!=descriptor["spectralBinding"]["spectralFragmentSha256"]:
        raise ValueError("DECAM_PROFILE_XSPD_PIN")
    settings=dict(gaiaDr3Sp=gaia,spectralBinding=descriptor["spectralBinding"],consolePayloadRules=[])
    return canonical(settings),fragment,dict(descriptorSha256=DESCRIPTOR,settingsSha256=digest(canonical(settings)),
        configuredGaiaSha256=digest(canonical(gaia)),gaiaPaths=[path.as_posix() for path in paths],
        gaiaFilesSizeChecked=len(paths),fitsVerified=fits,slot=221,reviewed=False,admissionRequested=False)

if __name__=="__main__":
    settings,fragment,report=prepare()
    out=Path(sys.argv[1])
    for name,value in (("settings-candidata.json",settings),("decam-fragment.xspd",fragment),
                       ("riscontro.json",canonical(report)+b"\n")):
        with (out/name).open("xb") as file:
            file.write(value)
    print(json.dumps(report,sort_keys=True))