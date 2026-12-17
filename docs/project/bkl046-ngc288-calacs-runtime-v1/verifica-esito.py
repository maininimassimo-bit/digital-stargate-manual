from hashlib import file_digest, sha256
from pathlib import Path, PurePosixPath
import json
import shutil
import sys
import tarfile

sys.path.insert(0, r"O:\BKL046-ACS-WFC-runtime-7.2.0")
from astropy.io import fits
import numpy as np

base = Path(__file__).resolve().parent
run = sys.argv[1] if len(sys.argv) > 1 else ""
evidence = base / f"export{run}"
source = Path(r"O:\BKL046-NGC288-RAW-riferimenti-v1")
samples = json.loads((source/"riscontro.json").read_bytes())["samples"]


def export():
    evidence.mkdir()
    with tarfile.open(base/f"result{run}.raw", "r:") as archive:
        paths = set()
        for entry in archive:
            parts = PurePosixPath(entry.name).parts
            if (not parts or parts[0] != "result" or
                    any(p in (".", "..") or ":" in p or "\\" in p for p in parts)):
                raise ValueError(entry.name)
            if entry.name.casefold() in paths:
                raise ValueError(f"Duplicate: {entry.name}")
            paths.add(entry.name.casefold())
            path = evidence.joinpath(*parts)
            if entry.isdir():
                path.mkdir(parents=True, exist_ok=True)
            elif entry.isfile() and 0 <= entry.size < 512 * 1024 * 1024:
                path.parent.mkdir(parents=True, exist_ok=True)
                with archive.extractfile(entry) as src, path.open("xb") as dst:
                    shutil.copyfileobj(src, dst)
                if path.stat().st_size != entry.size:
                    raise ValueError(entry.name)
            else:
                raise ValueError(entry.name)


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def inspect(path, root, label):
    records, arrays = [], {}
    with fits.open(path, memmap=False) as hdus:
        hdus.verify("exception")
        h = hdus[0].header
        if h["ROOTNAME"].lower() != root or h["EXPTIME"] != 10.0:
            raise ValueError(f"Unexpected exposure: {path.name}")
        if h["CAL_VER"] != "10.4.1 (08-Aug-2025)":
            raise ValueError(f"Unexpected CAL_VER: {h['CAL_VER']}")
        for s in (u for u in hdus if u.name == "SCI"):
            for key, value in {"LTV1": 0, "LTV2": 0, "LTM1_1": 1, "LTM2_2": 1}.items():
                if s.header.get(key) != value:
                    raise ValueError(f"Unexpected geometry: {path.name} {key}")
            chip = s.header["CCDCHIP"]
            dq = hdus["DQ", s.ver].data
            arrays[str(chip)] = {
                "SCI": sha256(np.ascontiguousarray(s.data).tobytes()).hexdigest(),
                "DQ": sha256(np.ascontiguousarray(dq).tobytes()).hexdigest(),
            }
            for item in samples:
                if item["root"] != root or item["chip"] != chip:
                    continue
                x, y = item["flcXY"]
                flag = int(dq[y,x])
                records.append(dict(gaiaDR3=item["gaiaDR3"], chip=chip, xy=[x,y], dq=flag,
                                    bit4096=bool(flag&4096), archiveDQ=item["flcDq"]))
    if len(records) != 12:
        raise ValueError(f"Expected 12 samples in {path.name}")
    return dict(file=path.name, variant=label, sha256=sha(path), samples=records,
                chipArrayHashes=arrays)


def main():
    export()
    result = evidence/"result"
    outputs, attempts = {}, {}
    for root in ("j9l9abyoq", "j9l9ada9q"):
        for label in ("archive-switches", "driz-omit"):
            attempt = result/root/label
            log = attempt/"calacs-exit.txt"
            if not log.is_file():
                continue
            code = int(log.read_text())
            attempts[f"{root}/{label}"] = code
            if code == 0:
                outputs[f"{root}/{label}"] = {
                    p: inspect(attempt/f"{root}_{p}.fits", root, label) for p in ("flt", "flc")}
    comparisons = {}
    for root in ("j9l9abyoq", "j9l9ada9q"):
        first = outputs.get(f"{root}/archive-switches")
        second = outputs.get(f"{root}/driz-omit")
        if first and second:
            comparisons[root] = {
                p: first[p]["chipArrayHashes"] == second[p]["chipArrayHashes"]
                for p in ("flt", "flc")
            }
    report = dict(guestExit=int((result/"exit.txt").read_text()), attempts=attempts,
                  outputs=outputs, sameArraysAcrossVariants=comparisons,
                  shortPhotometryQualified=False)
    (base/f"esito-confronto{run}.json").write_text(json.dumps(report, sort_keys=True, indent=2)+"\n")
    print(json.dumps(dict(attempts=attempts, sameArrays=comparisons,
                          bit4096={k:{p:sum(r["bit4096"] for r in v[p]["samples"]) for p in v}
                                   for k,v in outputs.items()})))


if __name__ == "__main__":
    main()
