"""Package four A826 reduced-table windows and five fixed-grid SOFs."""
import argparse
from hashlib import file_digest,sha256
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("project",type=Path)
parser.add_argument("runtime",type=Path)
parser.add_argument("binding",type=Path)
parser.add_argument("binding_sha256")
parser.add_argument("destination",type=Path)
args=parser.parse_args()

GRID="454b768f2c71cfc9832ba82785a6f90c87fc3fb19e4f8eb9187a3996557e9a02"
HISTORY="08cd6d3321572c5085236dec593debe52d8f7da8d47ba68530ccbf833b6851e3"
CROPPER="191debad4853902a959cedb161e45a4b701c0a1e5d431ec721c87baf23ecda14"
OPTIONS=["--format=sdpCube","--save=cube,combined","--weight=exptime","--resample=drizzle",
         "--pixfrac=0.6","--ld=1","--crtype=median","--crsigma=10"]
GUEST="/mnt/dsg-a826-combine/inputs/"
CASES={"all":[1,2,3,4]} | {f"without{i}":[n for n in range(1,5) if n!=i] for i in range(1,5)}


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def read(path,sha):
    payload=path.read_bytes()
    if sha256(payload).hexdigest()!=sha:
        raise ValueError(f"{path.name}: frozen digest differs")
    return json.loads(payload)


root=args.project.resolve(strict=True)
dest=args.destination.resolve()
if dest.exists() or dest==root or not dest.is_relative_to(root):
    raise ValueError("Use a new delivery directory inside project storage")
work=Path(__file__).parent
grid=work/"griglia-eso-verificata"
grid_proof=read(grid/"ricevuta-griglia.json",GRID)
history=read(work/"riscontro-pesatura.json",HISTORY)
binding=read(args.binding,args.binding_sha256)
if binding["historicalBindingSha256"]!=HISTORY or binding["cases"]!=CASES:
    raise ValueError("Binding does not match the five fixed combinations")
ordered=binding["orderedInputs"]
if len(ordered)!=4 or {row["index"] for row in ordered}!={1,2,3,4}:
    raise ValueError("Binding must include each pose exactly once")
if len({row["sha256"] for row in ordered})!=4 or len({row["inputTransferSha256"] for row in ordered})!=4:
    raise ValueError("Reused table or delivery")
sky=binding["skySha256ByRole"]
if set(sky)!={"SKY_LINES","SKY_CONTINUUM"} or any(
        re.fullmatch("[0-9a-f]{64}",value) is None for value in sky.values()):
    raise ValueError("Both shared sky calibration digests are required")
crop=work/"ritaglia-pixtable.py"
if digest(crop)!=CROPPER:
    raise ValueError("Window selector differs")
wcs=grid/"output-wcs.fits"
wcs_claim=grid_proof["products"][wcs.name]
if wcs.stat().st_size!=wcs_claim["bytes"] or digest(wcs)!=wcs_claim["sha256"]:
    raise ValueError("Frozen output WCS differs")
source_rows=[]
for index,(actual,original) in enumerate(zip(ordered,history["rawInputOrder"],strict=True),1):
    raw=original["raw"]
    if (actual["index"],actual["raw"],actual["stage"],actual["exptimeSeconds"],actual["role"])!=(
        index,raw,raw+"_pst",original["exptimeSeconds"],"PIXTABLE_REDUCED"):
        raise ValueError(f"Different or inverted input pose {index}")
    source=(root/actual["path"]).resolve(strict=True)
    if (not source.is_relative_to(root) or source.name!="PIXTABLE_REDUCED_0001.fits"
            or source.stat().st_size!=actual["bytes"]):
        raise ValueError(f"Reduced table path or size differs for pose {index}")
    source_rows.append((actual,source))

core=grid_proof["airWavelengthCoreAngstrom"]
lower,upper=core[0]-3.125,core[-1]+3.125
with tempfile.TemporaryDirectory(prefix=dest.name+"-staging-",dir=dest.parent) as temp:
    stage=Path(temp)/"delivery"
    stage.mkdir()
    windows=[]
    for actual,source in source_rows:
        index=actual["index"]
        cut=stage/f"pose-{index:02}.fits"
        report=stage/f"pose-{index:02}-window.json"
        subprocess.run([sys.executable,"-I","-S","-B",str(crop),str(args.runtime),str(source),
                        actual["sha256"],str(cut),str(report),"--lower",str(lower),"--upper",str(upper)],check=True)
        proof=json.loads(report.read_bytes())
        if (proof["inputSha256"]!=actual["sha256"] or proof["coordinateUnit"]!="rad"
                or proof["outputSha256"]!=digest(cut) or proof["requestedAngstrom"]!=[lower,upper]):
            raise ValueError(f"Window receipt differs for pose {index}")
        windows.append({"pose":index,"raw":actual["raw"],"name":cut.name,"bytes":cut.stat().st_size,
                        "originalSha256":actual["sha256"],"sha256":proof["outputSha256"],
                        "windowReceiptSha256":digest(report),"rows":proof["selectedRows"]})
    shutil.copyfile(wcs,stage/wcs.name)
    if digest(stage/wcs.name)!=wcs_claim["sha256"]:
        raise ValueError("Copied output WCS differs")
    sofs={}
    for name,indices in CASES.items():
        path=stage/f"{name}.sof"
        lines=[f"{GUEST}pose-{index:02}.fits PIXTABLE_REDUCED\n" for index in indices]
        lines.append(f"{GUEST}{wcs.name} OUTPUT_WCS\n")
        path.write_bytes("".join(lines).encode("ascii"))
        sofs[name]={"tableOrder":indices,"file":path.name,"sha256":digest(path)}
    leaves=sorted([path for path in stage.iterdir() if path.is_file()])
    bundle=stage/"combinazione.tar"
    with tarfile.open(bundle,"x",format=tarfile.PAX_FORMAT) as stream:
        for path in leaves:
            info=stream.gettarinfo(str(path),arcname=path.name)
            info.mtime=0
            info.uid=info.gid=0
            info.uname=info.gname=""
            info.mode=0o444
            with path.open("rb") as file:
                stream.addfile(info,file)
    receipt={"stage":"muse_exp_combine","bindingSha256":args.binding_sha256,"gridReceiptSha256":GRID,
             "candidateRecipeOptions":OPTIONS,"windows":windows,"wcsSha256":wcs_claim["sha256"],
             "cases":sofs,"inputWindowAngstrom":[lower,upper],"skySha256ByRole":sky,
             "archive":{"name":bundle.name,"sha256":digest(bundle),"bytes":bundle.stat().st_size},
             "combineExecuted":False,"scientificEquivalenceVerified":False}
    with (stage/"consegna-combinazione.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(receipt,out,sort_keys=True,indent=2)
        out.write("\n")
    stage.rename(dest)