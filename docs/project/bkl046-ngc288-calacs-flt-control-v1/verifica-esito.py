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
roots=("j9l9abyoq","j9l9ada9q")
positions=json.loads((base/"posizioni.json").read_bytes())["samples"]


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
    verify(p["ROOTNAME"].lower()==root and p["EXPTIME"]==10.0,root)
    verify(p["CAL_VER"]=="10.4.1 (08-Aug-2025)",p["CAL_VER"])
    verify(p["PCTECORR"]==pctecorr,p["PCTECORR"])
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


def analyze(root,fresh,archived):
    with fits.open(fresh,memmap=False) as new, fits.open(archived,memmap=False) as old:
        a=checks(new,root,"OMIT")
        b=checks(old,root,"PERFORM")
        samples=[]
        for s in positions:
            if s["root"]!=root:
                continue
            chip=s["chip"]
            x,y=s["flcXY"]
            verify(int(s["flcDq"])&4096, s)
            samples.append(dict(gaiaDR3=s["gaiaDR3"],chip=chip,xy=[x,y],
                                noCTE=int(a[chip][y,x]), archivedFLT=int(b[chip][y,x]),
                                archivedFLC=s["flcDq"]))
        verify(len(samples)==12,root)
        counts={str(chip):dict(noCTE=int(np.count_nonzero(a[chip]&4096)),
                               archive=int(np.count_nonzero(b[chip]&4096))) for chip in a}
    return dict(samples=samples,wholeChip4096Counts=counts)


def main():
    replay=sys.argv[1:]==["--replay-export"]
    if replay:
        result=base/"export"/"result"
        files={f.relative_to(result.parent).as_posix():dict(bytes=f.stat().st_size,sha256=sha(f))
               for f in sorted(result.rglob("*")) if f.is_file()}
    else:
        verify(not sys.argv[1:],"Unknown arguments")
        result,files=unpack()
    status=int((result/"exit.txt").read_text())
    out={}
    for row in json.loads((base/"archivio-mast.json").read_bytes()):
        root=row["root"]
        archive=base/row["name"]
        verify(root in roots and sha(archive)==row["sha256"],archive)
        run=result/root
        if not (run/"calacs-exit.txt").is_file():
            continue
        code=int((run/"calacs-exit.txt").read_text())
        records={"exit":code}
        if code==0:
            new=run/row["name"]
            verify(not (run/f"{root}_flc.fits").exists(),root)
            records.update(analyze(root,new,archive))
        out[root]=records
    payload=dict(guestExit=status, files=files, exposures=out, cteCorrectionExecuted=False,
                 astrodrizzleExecuted=False, photometryQualified=False)
    report=base/"esito-flt.json"
    if replay:
        verify(json.loads(report.read_bytes())==payload,"Replay from exported result differs")
    else:
        with report.open("x",encoding="utf-8") as f:
            json.dump(payload,f,sort_keys=True,indent=2)
            f.write("\n")
    print({k:(v["exit"],len(v.get("samples",[]))) for k,v in out.items()})


if __name__=="__main__":
    main()
