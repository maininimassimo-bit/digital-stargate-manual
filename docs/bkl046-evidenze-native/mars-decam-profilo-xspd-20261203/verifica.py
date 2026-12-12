"""Check actual working-copy exports against the unchanged installed catalog."""
import hashlib
from pathlib import Path
from zipfile import ZipFile

CURVE="62b18937b372cc949d8cbb69504318a1325c9c65fc147c37611df698410238fd"
FACTORY="f74d3f6dbfe4e23a6a0dc6211a91b2e0e2de1733b3a6f4bde764fe571795d372"
CURVE_DIR=Path("O:/BKL046-MARS-DECam-SPFC-XSPD-v1")
SOURCE_ZIP=Path("O:/BKL046-MARS-DECam-banda-r-v1/BKL046-MARS-DECam-banda-r-v1.zip")

def digest(data):
    return hashlib.sha256(data).hexdigest()

def pinned(path,wanted):
    raw=Path(path).read_bytes()
    if digest(raw)!=wanted:
        raise ValueError("DECAM_PROFILE_INPUT_PIN")
    return raw

def implementation():
    path=CURVE_DIR/"curva.py"
    source=pinned(path,CURVE)
    names={"__name__":"curve_verified","__file__":str(path)}
    exec(compile(source,str(path),"exec"),names)
    return names

def check_baseline(factory,before,fragment,csv,curve):
    if digest(factory)!=FACTORY:
        raise ValueError("DECAM_PROFILE_FACTORY_PIN")
    if len(before)>1024*1024 or len(fragment)>1024*1024:
        raise ValueError("DECAM_PROFILE_EXPORT_SIZE")
    if curve["parse"](factory)!=curve["parse"](before):
        raise ValueError("DECAM_PROFILE_BASELINE_CHANGED")
    if fragment!=curve["build"](csv):
        raise ValueError("DECAM_PROFILE_FRAGMENT_PIN")
    return True

def check_exports(factory,before,after,fragment,csv,curve):
    check_baseline(factory,before,fragment,csv,curve)
    if len(after)>1024*1024:
        raise ValueError("DECAM_PROFILE_EXPORT_SIZE")
    return curve["verify_readback"](csv,before,after)

def source_csv():
    with ZipFile(SOURCE_ZIP) as archive:
        return archive.read("esecuzione-1/decam-r-DR1-strumento-relativo.csv")