from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest,sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys

DOWNLOAD = "c1cd7257ceb2a71cb0004834ea418de4c54ff4cfdb39ee344ccbce72b275d687"
FIT = "95985f5b6a292c66fc4cc15129f61b398cc3390fb6f8f8a07c0fcb7e36ecd101"
RAWS = "058de8071bcefecea8b08a884656489f490410cfaf42ef1802b34a56cd218a15"
FITS = "6ef69c00c37ac64fb9f7650fab418568feaf97dc6bb28ae581f416b4defde5f4"
EXTRA = ["WFI.2002-09-25T21:14:32.691","WFI.2002-09-25T21:16:04.231"]


def pinned(path,wanted):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=wanted:
        raise ValueError(f"{path.name}: pin differs")
    return raw


def write(folder,name,value):
    with (folder/name).open("x", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(value,indent=2,allow_nan=False)+"\n")


def prepare(root,gzip):
    path=root/"acquisisci.py"
    pinned(path,DOWNLOAD)
    download=runpy.run_path(str(path))["download"]
    headers={r["id"]:r for r in json.loads((root/"riscontro-intestazioni.json").read_bytes())}
    assert all(headers[ident]["type"]=="FLAT,SCREEN" for ident in EXTRA)
    assert abs(headers[EXTRA[0]]["exposureSeconds"]-headers[EXTRA[1]]["exposureSeconds"])<.001
    with ThreadPoolExecutor(max_workers=2) as pool:
        wire=list(pool.map(lambda ident:download(ident,root/"grezzi",headers),EXTRA))
    expanded=[]
    for item in wire:
        source=root/"grezzi"/item["file"]
        out=root/"fits"/(source.stem+".fits")
        with source.open("rb") as f:
            assert file_digest(f,"sha256").hexdigest()==item["sha256"]
        with out.open("xb") as f:
            subprocess.run([str(gzip),"-dc","--",source.as_posix()],stdout=f,check=True)
        with out.open("rb") as f:
            assert f.read(9)==b"SIMPLE  ="
            f.seek(0)
            checksum=file_digest(f,"sha256").hexdigest()
        assert out.stat().st_size==141549120
        expanded.append(dict(id=item["id"],file=out.name,length=out.stat().st_size,sha256=checksum))
    write(root,"supplemento-manifest.json",dict(wire=wire,fits=expanded))


def main(root,science,gzip,output,mode):
    if mode=="fetch":
        prepare(root,gzip)
    elif mode!="offline":
        raise ValueError(mode)
    path=root/"guadagno.py"
    pinned(path,FIT)
    original_pairs=json.loads(pinned(root/"manifest-grezzi.json",RAWS))["pairs"]
    originals=json.loads(pinned(root/"manifest-fits.json",FITS))
    addition=json.loads((root/"supplemento-manifest.json").read_bytes())
    original_pairs["night26"]["flatC"]=EXTRA
    # Reuse the validated estimator, keeping all original and supplementary flat pairs.
    src=path.read_text().replace('for label in ("flatA","flatB"):', 'for label in sorted(k for k in group if k != "bias"):')
    namespace={"__name__":"wfi_extra_gain"}
    exec(compile(src,str(path),"exec"),namespace)
    results=namespace["analyze"](root,science,original_pairs,[*originals,*addition["fits"]])
    assert len(results)==10
    write(output.parent,output.name,dict(schema="BKL046_WFI_GAIN_TWO_USABLE_PAIRS_REPEAT_V1",
                                          gainSourceSha256=FIT, supplementalFrames=addition["fits"],
                                          results=results))


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:5]),sys.argv[5])
