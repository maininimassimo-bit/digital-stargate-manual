from hashlib import file_digest
from pathlib import Path, PurePosixPath
import json
import re
import shutil
import sys
import tarfile

sys.path.insert(0,r"O:\BKL046-ACS-WFC-runtime-7.2.0")
from astropy.io import fits
import numpy as np

base=Path(__file__).resolve().parent
acquisition = json.loads((base / "manifest-acquisizione.json").read_bytes())
roots = tuple(acquisition["exposures"])


def verify(ok, info):
    if not ok:
        raise ValueError(info)


def sha(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()


def unpack():
    out=base/"export"
    out.mkdir()
    inventory={}
    seen=set()
    with tarfile.open(base/"flt-result.raw","r:") as container:
        for entry in container:
            parts=PurePosixPath(entry.name).parts
            verify(parts and parts[0]=="result" and entry.name.casefold() not in seen,entry.name)
            seen.add(entry.name.casefold())
            if entry.isdir():
                verify(len(parts)==1 or (len(parts)==2 and parts[1] in roots),entry.name)
                out.joinpath(*parts).mkdir(parents=True,exist_ok=True)
                continue
            verify(entry.isfile() and 0<=entry.size<512*1024*1024,entry.name)
            if len(parts)==2:
                verify(parts[1] in ("exit.txt","run.log"),entry.name)
            else:
                verify(len(parts)==3 and parts[1] in roots and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*",parts[2]),entry.name)
            path=out.joinpath(*parts)
            path.parent.mkdir(parents=True,exist_ok=True)
            with container.extractfile(entry) as src, path.open("xb") as dst:
                shutil.copyfileobj(src,dst)
            verify(path.stat().st_size==entry.size,entry.name)
            inventory[entry.name]=dict(bytes=entry.size,sha256=sha(path))
    return out/"result",inventory


def checks(h,root,pctecorr):
    h.verify("exception")
    p=h[0].header
    verify(p["ROOTNAME"].lower()==root and p["EXPTIME"]==acquisition["exposures"][root]["seconds"],root)
    verify(p["CAL_VER"]==acquisition["exposures"][root]["calacs"],p["CAL_VER"])
    verify(p["PCTECORR"]==pctecorr,p["PCTECORR"])
    for key, name in acquisition["exposures"][root]["refs"].items():
        verify(p[key] == "jref$" + name, (root, key, p[key]))
    found={}
    for science in (d for d in h if d.name=="SCI"):
        chip=science.header["CCDCHIP"]
        verify(chip not in found,chip)
        verify(science.shape==(2048,4096),science.shape)
        for key,want in (("LTV1",0),("LTV2",0),("LTM1_1",1),("LTM2_2",1)):
            verify(science.header[key]==want,(root,chip,key,science.header[key]))
        found[chip]=h["DQ",science.ver].data
    verify(set(found)=={1,2},root)
    return found


def analyze(root, fresh, archived):
    with fits.open(fresh, memmap=False) as new, fits.open(archived, memmap=False) as old:
        dq_new = checks(new, root, "OMIT")
        dq_old = checks(old, root, "PERFORM")
        result = {}
        for chip in (1, 2):
            ext_new, = [h.ver for h in new if h.name == "SCI" and h.header["CCDCHIP"] == chip]
            ext_old, = [h.ver for h in old if h.name == "SCI" and h.header["CCDCHIP"] == chip]
            counts = {}
            for plane in ("SCI", "ERR"):
                a, b = new[plane, ext_new].data, old[plane, ext_old].data
                verify(a.shape == b.shape == (2048, 4096), (root, chip, plane))
                counts[plane + "Different"] = int(np.count_nonzero(
                    (a != b) & ~(np.isnan(a) & np.isnan(b))))
            a, b = (np.asarray(dq, dtype=np.uint16) for dq in (dq_new[chip], dq_old[chip]))
            verify(a.shape == b.shape == (2048, 4096), (root, chip, "DQ"))
            before, after = (b & 4096) != 0, (a & 4096) != 0
            counts.update(archive4096=int(np.count_nonzero(before)),
                          replay4096=int(np.count_nonzero(after)),
                          shared4096=int(np.count_nonzero(before & after)),
                          otherDqChanged=int(np.count_nonzero((a ^ b) & 0xefff)))
            result[str(chip)] = counts
        return result


def main():
    result, files = unpack()
    status = int((result / "exit.txt").read_text())
    verify(status == 0, f"Guest exit: {status}")
    exposures = {}
    for root in roots:
        name = f"{root}_flt.fits"
        archive = base / "flt" / name
        verify(sha(archive) == acquisition["files"][name]["sha256"], archive)
        run = result / root
        code = int((run / "calacs-exit.txt").read_text())
        row = dict(exit=code)
        if code == 0:
            verify(not (run / f"{root}_flc.fits").exists(), root)
            row["chips"] = analyze(root, run / name, archive)
        exposures[root] = row
    summary = dict(guestExit=status, files=files, exposures=exposures,
                   cteCorrectionExecuted=False, astrodrizzleExecuted=False,
                   photometryQualified=False)
    with (base / "esito-flt.json").open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(summary, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print(json.dumps({root: row["exit"] for root, row in exposures.items()}))


if __name__ == "__main__":
    main()
