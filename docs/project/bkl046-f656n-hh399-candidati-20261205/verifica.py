"""Run the frozen independent-field photometry on the preselected HH 399 pair."""
import contextlib
from hashlib import file_digest,sha256
import io
import json
from pathlib import Path
import runpy
import sys
import warnings

HERE=Path(__file__).parent
ROOT=HERE.parent
OLD=ROOT/"BKL046-F656N-NGC6440-intervalli-profilo-v710"
CODE="2af43348cecc078b1badbf2161b20a1f8826ae0a8699802b48672c22fd286206"
SELECTION="3ab91eae1af02203fd1953f9b70a0b68b0d1705d9cdee499cbed8ce7db3bf138"
HEADERS="f88ef83042e4d99f027052437103a3e07a85627dbc560da1376e8211a06808e0"
GAIA="4344cd0603bc0f77ac7b2885286b8791397e1504272402914b2de7720afad911"
FILES={"ifrp11vxq":"60451d9dc2e5c4f7879323f5ab011c680ea67ed2b3d92ad9c781fb0973453343",
       "ifrp12a8q":"f77354b84070b69a8dd600ec4f1d2e8e3cfc39b2f9364d416f3e951d1d2a9dbb"}


def check(path,pin):
    with path.open("rb") as stream:
        if file_digest(stream,"sha256").hexdigest()!=pin:
            raise ValueError(f"Pin differs: {path.name}")
    return path


def json_bytes(item):
    return (json.dumps(item,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()


def deterministic(path,item):
    value=json_bytes(item)
    if path.exists():
        if path.read_bytes()!=value:
            raise ValueError(f"Frozen file differs: {path.name}")
    else:
        with path.open("xb") as stream:
            stream.write(value)
    return sha256(value).hexdigest()


def main():
    astropy,output=map(Path,sys.argv[1:])
    scipy=ROOT/"BKL046-F656N-NGC6440-pairability-20261204/runtime-scipy"
    sys.path.insert(0,str(scipy))
    selection=json.loads(check(HERE/"selezione-pre-pixel.json",SELECTION).read_bytes())
    headers={r["root"]:r for r in json.loads(check(HERE/"intestazioni.json",HEADERS).read_bytes())["files"]}
    check(HERE/"gaia-response.json",GAIA)
    rows=[]
    for root in selection["roots"]:
        item=headers[root]
        path=check(HERE/f"{root}-flc.fits",FILES[root])
        with path.open("rb") as stream:
            if sha256(stream.read(65536)).hexdigest()!=item["prefixSha256"]:
                raise ValueError(f"Archived FITS prefix differs: {root}")
        if path.stat().st_size!=item["fullBytes"]:
            raise ValueError(f"Archived FITS length differs: {root}")
        rows.append({"root":root,"file":path.name,"bytes":path.stat().st_size,
                     "sha256":FILES[root],"archiveUrl":item["url"]})
    manifest=deterministic(HERE/"ingressi.json",{"files":rows,"gaiaSha256":GAIA})
    protocol={"schema":"BKL046_HH399_F656N_UVIS2_RESERVED_FIELD_V1","program":18209,"pairs":[selection["roots"]],
              "selectionSha256":SELECTION,"minimumPerGroup":20,"gaiaSha256":GAIA}
    pin=deterministic(HERE/"protocollo.json",protocol)
    previous=check(OLD/"verifica.py",CODE).read_text(encoding="utf-8")
    for before,after in {
        "cc09fc6c1b1923c6047379e3ebc10724494a197bf7d592b97bdab41931a10817":pin,
        "len(set(all_ids))!=4":"len(set(all_ids))!=2",
        'len({row["date"] for row in headers.values()})!=4':'len({row["date"] for row in headers.values()})!=2',
        "sharedVerificationStars=len(verification_ids[0]&verification_ids[1])":"sharedVerificationStars=None",
    }.items():
        if previous.count(before)!=1:
            raise ValueError("Frozen method layout differs")
        previous=previous.replace(before,after,1)
    scope={"__name__":"hh399_frozen_uvis2"}
    sys.argv=[str(OLD/"verifica.py"),str(ROOT),str(astropy)]
    exec(compile(previous,str(OLD/"verifica.py"),"exec"),scope)
    with contextlib.redirect_stdout(io.StringIO()) as buffer:
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore",category=scope["FITSFixedWarning"])
            scope["main"](ROOT,HERE)
    report=json.loads(buffer.getvalue())
    if [row["exposures"] for row in report["results"]]!=protocol["pairs"]:
        raise ValueError("Final pair differs from frozen selection")
    report.update(sourceMethodSha256=CODE,selectionSha256=SELECTION,manifestSha256=manifest,
                  detectorChip=2,photometricRulesUnchanged=True,nativeExecutions=0)
    deterministic(output,report)
    print(json.dumps(report),flush=True)


if __name__=="__main__":
    main()
