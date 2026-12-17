"""Run the file custodian against the complete photometry FITS roster."""
import ctypes as ct
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
from custodia_fits import stage
from fonte_r4 import INVALID, kernel, open_record

PIN = "c7d371c17bef7610680c4d699d09b09e9d76bb9450360013f63d9eb4c838e272"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def expect_error(reason, operation):
    try:
        operation()
    except ValueError as error:
        require(str(error) == reason, "UNEXPECTED_REFUSAL:"+str(error))
    else:
        raise ValueError("WRONG_INPUT_ACCEPTED:"+reason)


def read_write_delete_probe(path, access):
    handle = kernel.CreateFileW(str(path),access,7,None,3,0x00200000,None)
    if handle == INVALID:
        return ct.get_last_error()
    kernel.CloseHandle(handle)
    return 0


def main(root, lab):
    raw = (root / "BKL046-Confronto-Nativo-Fotometria-Ingressi-20261207/manifest.json").read_bytes()
    require(sha256(raw).hexdigest() == PIN, "MANIFEST_PIN")
    manifest = json.loads(raw)
    compressed = plain = count = 0
    detailed = []
    with tempfile.TemporaryDirectory(dir=lab,prefix="fits-") as work:
        scratch = Path(work)
        for field in ("orion","m20"):
            for visit, roles in manifest[field]["exposures"].items():
                for role, descriptor in roles.items():
                    # Only one staged FITS at a time; the source stays read-only.
                    require(shutil.disk_usage(scratch).free >= 2*descriptor["fitsBytes"], "FITS_STAGING_CAPACITY")
                    with stage(root,scratch,descriptor) as held:
                        require(held.valid(),"FITS_HANDLE_INVALID")
                        with open_record(held.path) as reader:
                            require(reader.read(9) == b"SIMPLE  =","STAGED_FITS_HEADER")
                        write_error = read_write_delete_probe(held.path,0x40000000)
                        delete_error = read_write_delete_probe(held.path,0x00010000)
                        require(write_error == delete_error == 32,"FITS_SHARING_MODE")
                        picked = held.path
                    require(not picked.exists() and not list(scratch.iterdir()),"FITS_STAGING_RESIDUE")
                    compressed += descriptor["relativePath"].endswith(".gz")
                    plain += descriptor["relativePath"].endswith(".fits")
                    count += 1
                    detailed.append(dict(field=field,visit=visit,role=role,fitsSha256=descriptor["fitsSha256"],
                                         bytes=descriptor["fitsBytes"],writeError=write_error,
                                         deleteError=delete_error))
        descriptor = manifest["orion"]["exposures"]["20180904517975"]["sciimg"]
        def invalid(change):
            with stage(root,scratch,{**descriptor,**change}):
                raise AssertionError("MUTATED_DESCRIPTOR_STAGE")
        expect_error("FITS_ARCHIVE_READBACK",lambda: invalid(dict(archiveSha256="0"*64)))
        expect_error("FITS_CONTENT_READBACK",lambda: invalid(dict(fitsSha256="0"*64)))
        expect_error("FITS_SIZE_EXCEEDED",lambda: invalid(dict(fitsBytes=1)))
        expect_error("FITS_RELATIVE_PATH",lambda: invalid(dict(relativePath="../outside.fits")))
        require(not list(scratch.iterdir()),"FITS_FAILURE_RESIDUE")
    require(count==28 and plain+compressed==28 and plain>0 and compressed>0,"FITS_ROSTER")
    return dict(count=count,plain=plain,compressed=compressed,casesRejected=4,details=detailed,
                nativeBrokerUsed=False,pixInsightStarted=False)


if __name__ == "__main__":
    result = main(Path(sys.argv[1]),Path(sys.argv[2]))
    with Path(sys.argv[3]).open("xb") as stream:
        stream.write((json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+"\n").encode())
    print(result["count"],result["plain"],result["compressed"])
