"""Reproduce the five SMP27 reports from public science archives and pinned GitHub files."""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1,sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from urllib.parse import urlencode,urlsplit
from urllib.request import urlopen


REPO="maininimassimo-bit/digital-stargate-manual"
HEAD="fb85dd6409f61f9bb1176307ceba81f5bd6e0bb0"
P="docs/project/"
HST="BKL046-SMP27-HST-STIS-riferimento-Halpha-20261205"
DMC="BKL046-DeMCELS-nebulose-ritagli-candidati-20261205/acquisizione-v2"
STIS="BKL046-SMP27-STIS-Halpha-profilo-trasversale-20261205"
WIDE="BKL046-SMP27-DeMCELS-larghezze-core-20261205"
AXIS="BKL046-SMP27-DeMCELS-asse-STIS-20261205"
SMOOTH="BKL046-SMP27-proiezione-STIS-DeMCELS-20261205"
TRANSFER="BKL046-SMP27-trasferimento-kernel-tessere-20261205"
SPECS={
    HST:("bkl046-smp27-hst-stis-riferimento-halpha-20261205",("riscontro.json",)),
    DMC:("bkl046-demcels-nebulose-ritagli-candidati-20261205",("riscontro.json",)),
    STIS:("bkl046-smp27-stis-halpha-profilo-trasversale-20261205",("verifica.py","riscontro.json")),
    WIDE:("bkl046-smp27-demcels-larghezze-core-20261205",("verifica.py","riscontro.json")),
    AXIS:("bkl046-smp27-demcels-asse-stis-20261205",("verifica.py","riscontro.json")),
    SMOOTH:("bkl046-smp27-proiezione-stis-demcels-20261205",("verifica.py","riscontro.json")),
    TRANSFER:("bkl046-smp27-trasferimento-kernel-tessere-20261205",("verifica.py","riscontro.json")),
}


def github(job):
    gh, path, dest=job
    raw=subprocess.check_output([gh,"api",f"repos/{REPO}/contents/{path}?ref={HEAD}"],timeout=25)
    obj=json.loads(raw)
    contents=base64.b64decode(obj["content"])
    blob=sha1(f"blob {len(contents)}\0".encode()+contents).hexdigest()
    if (obj["path"],obj["size"],obj["sha"])!=(path,len(contents),blob):
        raise ValueError(f"{path}: public Git bytes differ")
    dest.write_bytes(contents)
    return dict(path=path,gitBlob=blob,sha256=sha256(contents).hexdigest(),bytes=len(contents))


def acquire(job):
    url,destination,meta,host=job
    u=urlsplit(url)
    if (u.scheme,u.netloc)!=("https",host) or not 0<meta["bytes"]<32<<20:
        raise ValueError("Unexpected public FITS source")
    with urlopen(url,timeout=45) as response:
        raw=response.read(meta["bytes"]+1)
    if (len(raw)!=meta["bytes"] or sha256(raw).hexdigest()!=meta["sha256"]
            or not raw.startswith(b"SIMPLE  =")):
        raise ValueError(f"{destination.name}: FITS bytes differ")
    destination.write_bytes(raw)
    return dict(file=destination.name,source=host,sha256=meta["sha256"],bytes=len(raw))


def planned(base):
    hst=base/HST
    want={"o5bm30010_sx2.fits","o5bm30020_crj.fits","o5bm30020_flt.fits"}
    items=json.loads((hst/"riscontro.json").read_bytes())["files"]
    target=[row for row in items if row["file"] in want]
    if {r["file"] for r in target}!=want or len(target)!=3:
        raise ValueError("Expected three MAST products")
    for row in target:
        if not row["uri"].startswith("mast:HST/product/") or not row["uri"].endswith("/"+row["file"]):
            raise ValueError("Unexpected MAST product")
        url="https://mast.stsci.edu/api/v0.1/Download/file?"+urlencode({"uri":row["uri"]})
        yield url,hst/row["file"],row,"mast.stsci.edu"
    dem=base/DMC
    source,=[obj for obj in json.loads((dem/"riscontro.json").read_bytes())["targets"] if obj["target"]=="SMP27"]
    refs=[r for group in source["matchedTiles"].values() for r in group]
    if len(refs)!=5:
        raise ValueError("Expected five DeMCELS cutouts")
    for row in refs:
        if Path(row["file"]).name!=row["file"]:
            raise ValueError("Unexpected DeMCELS file name")
        yield row["url"],dem/row["file"],row,"datalab.noirlab.edu"


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("github_cli")
    parser.add_argument("output",type=Path)
    opt=parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="smp27-replay-",dir=opt.output.parent) as tmp:
        base=Path(tmp)
        queue=[]
        for directory,(remote,names) in SPECS.items():
            dest=base/directory
            dest.mkdir(parents=True)
            queue.extend((opt.github_cli,f"{P}{remote}/{name}",dest/name) for name in names)
        with ThreadPoolExecutor(max_workers=3) as pool:
            code=list(pool.map(github,queue))
            science=list(pool.map(acquire,planned(base)))
        results={}
        for directory in (STIS,WIDE,AXIS,SMOOTH,TRANSFER):
            source=base/directory/"verifica.py"
            expected=base/directory/"riscontro.json"
            dest=base/directory/"riprodotto.json"
            subprocess.run([sys.executable,"-B",str(source),str(base),str(dest)],check=True,timeout=150)
            computed=dest.read_bytes()
            if computed!=expected.read_bytes():
                raise ValueError(f"{directory}: measured report differs")
            expected.write_bytes(computed)
            results[directory]=dict(bytes=len(computed),sha256=sha256(computed).hexdigest())
            print(f"EXACT {directory}",flush=True)
    data=dict(schema="BKL046_SMP27_PUBLIC_SCIENCE_REPLAY_V1",sourceCommit=HEAD,githubFiles=code,
              scienceFits=science,replayedReports=results,localScienceArchiveUsed=False,
              deconvolvedTwoDimensionalPsfQualified=False,scientificClosuresAdded=0)
    with opt.output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(data,out,indent=2)
        out.write("\n")


if __name__=="__main__":
    main()
