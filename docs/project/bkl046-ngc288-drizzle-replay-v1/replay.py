from hashlib import file_digest
from importlib.metadata import version
from pathlib import Path
import argparse
import json
import os
import shutil
import sys


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def need(condition, detail):
    if not condition:
        raise ValueError(detail)


def copy_checked(source, target, digest):
    need(sha(source)==digest, f"Input SHA-256 mismatch: {source.name}")
    with source.open("rb") as src, target.open("xb") as dst:
        shutil.copyfileobj(src,dst)
    need(sha(target)==digest, f"Copy SHA-256 mismatch: {target.name}")


def prepare(config, inputs, scratch, asn):
    config,inputs,scratch = (p.resolve(strict=True) for p in (config, inputs, scratch))
    params = json.loads((config/"parametri.json").read_bytes())
    rows = {r["name"]:r for r in json.loads((config/"associazioni.json").read_bytes())}
    entries = params["associations"][asn]["inputFiles"]
    need(all(f.isascii() and f.isalnum() for f in [asn]), asn)
    need(len(entries)==len(set(entries))==5, asn)
    work = scratch / asn
    work.mkdir()
    for name in entries:
        need(Path(name).name==name and name in rows and name.endswith("_flc.fits"),name)
        copy_checked(inputs/name, work/name, rows[name]["sha256"])
    jref = work / "jref"
    jref.mkdir()
    filename = params["mdriztab"]["file"]
    pins = json.loads((config/"pins.json").read_bytes())
    need(filename=="37g1550cj_mdz.fits",filename)
    copy_checked(config/filename,jref/filename,pins[filename])
    return params, entries, work


def run(config, params, entries, work, asn):
    from astropy.io import fits
    from drizzlepac import astrodrizzle
    import numpy as np

    need(sys.platform=="linux" and tuple(sys.version_info[:3])==(3,12,13),
         "Linux CPython 3.12.13 required")
    for package,wanted in params["loggedVersions"].items():
        need(version(package)==wanted, f"Version mismatch: {package}")
    short = {"j9l9ab010":"j9l9abyoq","j9l9ad010":"j9l9ada9q"}[asn]
    points = {}
    for row in json.loads((config/"posizioni.json").read_bytes()):
        control,=[s for s in row["short"] if s["root"]==short]
        points.setdefault(control["chip"],[]).append((row["gaiaDR3"],*control["peakXY"]))
    need(sum(map(len,points.values()))==12, asn)
    baseline, original = {}, {}
    for name in entries:
        with fits.open(work/name, memmap=False) as h:
            need(h[0].header["MDRIZTAB"]=="jref$37g1550cj_mdz.fits", name)
            baseline[name] = {s.header["CCDCHIP"]:(s.ver, np.array(h["DQ",s.ver].data, dtype=np.uint16))
                              for s in h if s.name=="SCI"}
            for _, data in baseline[name].values():
                need(data.shape==(2048,4096),name)
        original[name]=sha(work/name)
    os.chdir(work)
    os.environ["jref"]=str(work/"jref")+"/"
    astrodrizzle.AstroDrizzle(input=entries, output=f"{asn}_replay",
                            mdriztab=True, resetbits=4096, crbit=4096, updatewcs=False,
                            in_memory=False, num_cores=1, proc_unit="native", stepsize=10,
                            preserve=False, clean=False, runfile=f"{asn}_replay")
    measurements, metrics = [], {}
    for name in entries:
        with fits.open(work / name, memmap=False) as h:
            chips=[]
            for chip, (ext, prior) in sorted(baseline[name].items()):
                current=np.asarray(h["DQ",ext].data, dtype=np.uint16)
                before=(prior&4096)!=0
                after=(current&4096)!=0
                changed_other=int(np.count_nonzero((prior^current)&(~4096&0xffff)))
                chips.append(dict(chip=chip, archived=int(before.sum()), replayed=int(after.sum()),
                                  overlap=int(np.count_nonzero(before&after)), otherBitsChanged=changed_other))
                if name==f"{short}_flc.fits":
                    for oid,x,y in points.get(chip,[]):
                        measurements.append(dict(gaiaDR3=oid,chip=chip,xy=[x,y],
                                                 archiveDQ=int(prior[y,x]),replayDQ=int(current[y,x])))
            metrics[name]=dict(inputSha256=original[name],outputSha256=sha(work/name),chips=chips)
    need(len(measurements)==12, asn)
    report=dict(association=asn, measures=measurements, files=metrics, clean=False,
                inputStage="archived FLC with published WCS; reset bit 4096",
                historicalMaskBytesCompared=False, shortPhotometryQualified=False)
    (work/"esito-replay.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n",encoding="utf-8")


def main():
    p=argparse.ArgumentParser()
    p.add_argument("config", type=Path)
    p.add_argument("inputs", type=Path)
    p.add_argument("scratch", type=Path)
    p.add_argument("association", choices=("j9l9ab010","j9l9ad010"))
    p.add_argument("--prepare-only",action="store_true")
    args=p.parse_args()
    if not args.prepare_only:
        need(sys.platform=="linux" and tuple(sys.version_info[:3])==(3,12,13),
             "Linux CPython 3.12.13 required")
    config=args.config.resolve(strict=True)
    params,entries,work=prepare(config,args.inputs,args.scratch,args.association)
    if not args.prepare_only:
        run(config,params,entries,work,args.association)
    print(json.dumps(dict(path=str(work),inputs=len(entries),executed=not args.prepare_only)))


if __name__=="__main__":
    main()
