"""Run the v519 verifier with a separately restored scientific runtime."""
import hashlib
import json
import sys
from pathlib import Path

here = Path(__file__).parent
runtime = (here / "deps").resolve()
path = Path(sys.argv[1]).resolve()
dest = Path(sys.argv[2]).resolve()
if not runtime.is_dir() or dest.parent != here.resolve() or dest.exists():
    raise ValueError("Invalid replay locations")
raw = path.read_bytes()
pin = "efcfbca87965fd1ab1c5ffa636fe19d65d6072c1c73e26768f2663c655df4855"
if hashlib.sha256(raw).hexdigest() != pin:
    raise ValueError("Published verifier differs")
source = raw.decode("utf-8")
old = 'sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")'
if source.count(old) != 1:
    raise ValueError("Runtime substitution is ambiguous")
source = source.replace(old,"sys.path.insert(0,restored_runtime)")
sys.argv = [str(path), "95be935b891b20aaa8f2c5ed5d400be6490ab5590ea91d4e60620ef389efeafe",str(dest)]
scope = {"__file__":str(path),"restored_runtime":str(runtime)}
exec(compile(source,str(path),"exec"),scope)
origins = {}
for key in ("astropy","astropy.io.fits","astropy.wcs","numpy","erfa","packaging"):
    if key not in sys.modules:
        if key in {"erfa","packaging"}:
            continue
        raise ValueError(f"{key} not imported")
    module = sys.modules[key]
    origins[key] = Path(module.__file__).resolve().relative_to(runtime).as_posix()
with dest.open("rb") as f:
    replay = hashlib.file_digest(f,"sha256").hexdigest()
if replay != "fe649c95ae06bd98db1e4709ac10c82dbcbbfa2c1f20c1c8a9ddf10ea45e0fbe":
    raise ValueError("Restored v519 result differs")
print(json.dumps({"schema":"BKL046_DECAM_REPLAY_WITH_REMOTE_RUNTIME_V1",
                  "runtimeSubstitutions":1,"originalCodeSha256":pin,"reportSha256":replay,
                  "scienceModuleOrigins":origins},sort_keys=True))
