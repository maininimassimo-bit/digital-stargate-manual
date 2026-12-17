"""Verify and extract a sealed A826 combination delivery without running EsoRex."""
import argparse
from hashlib import file_digest,sha256
import json
from pathlib import Path
import re
import tarfile
import tempfile

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("receipt",type=Path)
parser.add_argument("receipt_sha256")
parser.add_argument("bundle",type=Path)
parser.add_argument("destination",type=Path)
args=parser.parse_args()

GRID="454b768f2c71cfc9832ba82785a6f90c87fc3fb19e4f8eb9187a3996557e9a02"
WCS="71eb59ca6b5ea8ea5d9edcdfd0464ee5f82684c2355c62d0bc92980ce542d4cb"
OPTIONS=["--format=sdpCube","--save=cube,combined","--weight=exptime","--resample=drizzle",
         "--pixfrac=0.6","--ld=1","--crtype=median","--crsigma=10"]
GUEST="/mnt/dsg-a826-combine/inputs/"
CASES={"all":[1,2,3,4]} | {f"without{i}":[n for n in range(1,5) if n!=i] for i in range(1,5)}


def digest_ok(value):
    return isinstance(value,str) and re.fullmatch("[0-9a-f]{64}",value) is not None


raw=args.receipt.read_bytes()
if sha256(raw).hexdigest()!=args.receipt_sha256:
    raise ValueError("Frozen shipment receipt digest differs")
shipment=json.loads(raw)
if (shipment["stage"]!="muse_exp_combine" or shipment["gridReceiptSha256"]!=GRID
        or shipment["wcsSha256"]!=WCS or shipment["candidateRecipeOptions"]!=OPTIONS
        or shipment["combineExecuted"] is not False):
    raise ValueError("Stage, WCS or recipe options differ")
if set(shipment["cases"])!=set(CASES) or [row["pose"] for row in shipment["windows"]]!=list(range(1,5)):
    raise ValueError("Expected five cases and four pose windows")

expected={"output-wcs.fits":(WCS,1131840)}
for index,row in enumerate(shipment["windows"],1):
    name=f"pose-{index:02}.fits"
    if (row["name"]!=name or row["bytes"]<=0 or row["rows"]<=0 or
            not all(digest_ok(row[key]) for key in ("sha256","originalSha256","windowReceiptSha256"))):
        raise ValueError(f"Bad window receipt for {name}")
    expected[name]=(row["sha256"],row["bytes"])
    expected[f"pose-{index:02}-window.json"]=(row["windowReceiptSha256"],None)
for name,indices in CASES.items():
    claim=shipment["cases"][name]
    leaf=f"{name}.sof"
    if claim["file"]!=leaf or claim["tableOrder"]!=indices or not digest_ok(claim["sha256"]):
        raise ValueError(f"Wrong SOF claim for {name}")
    expected[leaf]=(claim["sha256"],None)

target=args.destination.resolve()
if target.exists():
    raise FileExistsError(target)
archive=shipment["archive"]
if archive["name"]!="combinazione.tar" or not digest_ok(archive["sha256"]) or archive["bytes"]<=0:
    raise ValueError("Invalid archive declaration")
with args.bundle.open("rb") as stream, tempfile.TemporaryDirectory(
         prefix="combine-incomplete-",dir=target.parent) as folder:
    if stream.seek(0,2)!=archive["bytes"]:
        raise ValueError("Shipment byte count differs")
    stream.seek(0)
    if file_digest(stream,"sha256").hexdigest()!=archive["sha256"]:
        raise ValueError("Shipment archive digest differs")
    stream.seek(0)
    pending=Path(folder)/"verified"
    pending.mkdir()
    seen=set()
    with tarfile.open(fileobj=stream,mode="r:") as tar:
        for member in tar:
            name=member.name
            if name not in expected or name in seen or not member.isfile() or member.issparse():
                raise ValueError(f"Unexpected, duplicate or non-regular member {name}")
            leaf_sha,leaf_bytes=expected[name]
            if ((leaf_bytes is not None and member.size!=leaf_bytes)
                or not 0 < member.size <= archive["bytes"]
                or (leaf_bytes is None and member.size>32768)):
                raise ValueError(f"Wrong size for {name}")
            count=0
            actual=sha256()
            with (pending/name).open("xb") as file,tar.extractfile(member) as content:
                for block in iter(lambda:content.read(1024**2),b""):
                    count+=len(block)
                    actual.update(block)
                    file.write(block)
            if count!=member.size or actual.hexdigest()!=leaf_sha:
                raise ValueError(f"Member digest differs for {name}")
            seen.add(name)
    if seen!=set(expected):
        raise ValueError("Incomplete bundle")
    for name,indices in CASES.items():
        lines=[f"{GUEST}pose-{index:02}.fits PIXTABLE_REDUCED" for index in indices]
        lines.append(f"{GUEST}output-wcs.fits OUTPUT_WCS")
        if (pending/f"{name}.sof").read_bytes()!=("\n".join(lines)+"\n").encode("ascii"):
            raise ValueError(f"SOF sequence differs for {name}")
    for index,row in enumerate(shipment["windows"],1):
        window=json.loads((pending/f"pose-{index:02}-window.json").read_bytes())
        if (window["inputSha256"]!=row["originalSha256"] or window["outputSha256"]!=row["sha256"]
            or window["selectedRows"]!=row["rows"] or window["coordinateUnit"]!="rad"
            or window["requestedAngstrom"]!=shipment["inputWindowAngstrom"]):
            raise ValueError(f"Window manifest differs for pose {index}")
    result={"inputReceiptSha256":args.receipt_sha256,"archiveSha256":archive["sha256"],
            "wcsSha256":WCS,"verifiedMembers":len(seen),"cases":CASES,
            "combineExecuted":False,"scientificEquivalenceVerified":False}
    with (pending/"ricezione-combinazione.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,sort_keys=True,indent=2)
        out.write("\n")
    pending.rename(target)