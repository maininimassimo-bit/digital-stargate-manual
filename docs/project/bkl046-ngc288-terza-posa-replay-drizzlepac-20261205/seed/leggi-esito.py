from hashlib import file_digest
from pathlib import Path, PurePosixPath
import json
import re
import shutil
import sys
import tarfile

base = Path(__file__).resolve().parent
known_visits = ("j9l929010",)
allowed_root = {"exit.txt","run.log","runtime.json"}
allowed_visit = {"esito-replay.json","replay.log","replay-exit.txt"}
mask = re.compile(r"(?:j9l929dwq|j9l929dyq|j9l929e0q|j9l929e2q|j9l929e4q)_sci[12]_crmask\.fits")


def get_hash(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def permitted(entry):
    parts = PurePosixPath(entry.name).parts
    if entry.isdir():
        return parts == ("result",) or (len(parts)==2 and parts[0]=="result" and parts[1] in known_visits)
    if not entry.isfile() or not 0 <= entry.size <= 24 * 1024 * 1024:
        return False
    if len(parts)==2:
        return parts[0]=="result" and parts[1] in allowed_root
    return (len(parts)==3 and parts[0]=="result" and parts[1] in known_visits and
            (parts[2] in allowed_visit or mask.fullmatch(parts[2]) is not None))


def main():
    disk, out = map(Path, sys.argv[1:])
    out.mkdir()
    manifest = {}
    with tarfile.open(disk,"r:") as tar:
        all_names=set()
        for item in tar:
            if item.name.casefold() in all_names or not permitted(item):
                raise ValueError(f"Unexpected result entry: {item.name}")
            all_names.add(item.name.casefold())
            p = out.joinpath(*PurePosixPath(item.name).parts)
            if item.isdir():
                p.mkdir(parents=True,exist_ok=True)
                continue
            p.parent.mkdir(parents=True,exist_ok=True)
            with tar.extractfile(item) as src, p.open("xb") as dst:
                shutil.copyfileobj(src,dst)
            if p.stat().st_size!=item.size:
                raise ValueError(f"Unexpected size: {item.name}")
            manifest[item.name]={"bytes":item.size,"sha256":get_hash(p)}
    result = out / "result"
    guest_exit = int((result/"exit.txt").read_text())
    observed = {}
    for visit in known_visits:
        loc = result / visit
        receipt = loc / "replay-exit.txt"
        if not receipt.is_file():
            continue
        observed[visit]={"exit":int(receipt.read_text())}
        if observed[visit]["exit"]!=0:
            continue
        r = json.loads((loc/"esito-replay.json").read_bytes())
        roots = ("j9l929dwq","j9l929dyq","j9l929e0q","j9l929e2q","j9l929e4q")
        products = {f"{stem}_flc.fits" for stem in roots}
        masks = {f"{stem}_sci{ext}_crmask.fits" for stem in roots for ext in (1,2)}
        observed_masks = {path.name for path in loc.glob("*_crmask.fits")}
        if (guest_exit != 0 or r["association"] != visit or len(r["measures"]) != 9
            or len({str(x["gaiaDR3"]) for x in r["measures"]}) != 9
            or set(r["files"]) != products or observed_masks != masks):
            raise ValueError(visit)
        def flagged(v,key):
            return bool(v[key]&4096)
        observed[visit].update(
            found=sum(flagged(x,"replayDQ") for x in r["measures"]),
            archive=sum(flagged(x,"archiveDQ") for x in r["measures"]),
            files=len(r["files"]),
            masks=len(list(loc.glob("*_crmask.fits"))))
    output=dict(guestExit=guest_exit, visits=observed, files=manifest)
    (out/"esito-guest.json").write_text(json.dumps(output,sort_keys=True,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:output[k] for k in ("guestExit","visits")}))


if __name__=="__main__":
    main()
