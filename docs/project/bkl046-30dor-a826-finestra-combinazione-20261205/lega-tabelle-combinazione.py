"""Join the four verified scipost results to the A826 combine input order."""
import argparse
from hashlib import file_digest,sha256
import importlib.util
import json
from pathlib import Path
import re
import sys

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("project",type=Path)
parser.add_argument("runtime",type=Path)
parser.add_argument("report",type=Path)
parser.add_argument("--pose",nargs=3,action="append",required=True,
                    metavar=("INDEX","DELIVERY_DIR","ARCHIVE_DIR"))
args=parser.parse_args()
sys.path.insert(0,str(args.runtime))
from astropy.io import fits


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def read(path,expected=None):
    raw=path.read_bytes()
    actual=sha256(raw).hexdigest()
    if expected is not None and actual!=expected:
        raise ValueError(f"{path.name}: frozen digest differs")
    return json.loads(raw),actual


root=args.project.resolve(strict=True)
work=Path(__file__).parent
bind,bind_sha=read(work/"riscontro-pesatura.json",
                   "08cd6d3321572c5085236dec593debe52d8f7da8d47ba68530ccbf833b6851e3")
raw_inputs=bind["rawInputOrder"]
raw_assets,_=read(root/"BKL046-30Dor-A826-scibasic-quattro-pose-20261205/ingressi-statici.json")
receipt_reader=root/"BKL046-30Dor-A826-scipost-ingressi-20261205/ricevi-ingressi-scipost.py"
if digest(receipt_reader)!="f341abbb324f79f432f2f7e1cfa28573e968f67b813aa07ccb89dacebddb02ed":
    raise ValueError("Frozen seed verifier differs")
spec=importlib.util.spec_from_file_location("seed_verifier",receipt_reader)
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
poses={int(index):(Path(de).resolve(strict=True),Path(ar).resolve(strict=True))
       for index,de,ar in args.pose}
if len(args.pose)!=4 or set(poses)!=set(range(1,5)):
    raise ValueError("Exactly one delivery and archive per pose are required")
if len({p for pair in poses.values() for p in pair})!=8 or any(
    not p.is_relative_to(root) for pair in poses.values() for p in pair):
    raise ValueError("Use distinct archive and delivery directories on project storage")
inputs=[]
sky_pins=None
transfers=set()
for index in range(1,5):
    delivery,archive=poses[index]
    hist=raw_inputs[index-1]
    raw=hist["raw"]
    stage=raw+"_pst"
    seed,files=module.read_sidecars(delivery)
    seed_sha=digest(delivery/"consegna.json")
    seal,seal_sha=read(archive/"riscontro-scipost.json")
    guest,guest_sha=read(archive/"ingressi.json")
    transfer=seed["transfer"]["sha256"]
    if (re.fullmatch("[0-9a-f]{64}",transfer) is None or transfer in transfers
        or any(record["stage"]!=stage for record in (seed,seal,guest))):
        raise ValueError(f"{stage}: wrong stage or repeated transfer")
    transfers.add(transfer)
    if (seal["archiveContentVerified"] is not True or seal["verifiedInputIfus"]!=24
        or seal["inputTransferSha256"]!=transfer or guest["transferSha256"]!=transfer
        or guest["seedReceiptSha256"]!=seed_sha or guest["verifiedMembers"]!=32
        or guest["pluginSha256"]!=module.PLUGIN_SHA256
        or (archive/"exit-code.txt").read_text().strip()!="0"):
        raise ValueError(f"{stage}: inconsistent scipost custody")
    rows=(delivery/"stage.sof").read_text(encoding="ascii").splitlines()
    sky={role:files[Path(path).name] for path,role in (row.split() for row in rows)
         if role in {"SKY_LINES","SKY_CONTINUUM"}}
    if set(sky)!={"SKY_LINES","SKY_CONTINUUM"} or (sky_pins is not None and sky!=sky_pins):
        raise ValueError(f"{stage}: different sky calibration")
    sky_pins=sky

    product=archive/"PIXTABLE_REDUCED_0001.fits"
    claim=seal["products"][product.name]
    if product.stat().st_size!=claim["bytes"] or digest(product)!=claim["sha256"]:
        raise ValueError(f"{stage}: reduced table differs from archived claim")
    metadata=fits.getheader(root/raw_assets["assets"][raw+".fits"]["source"]["path"])
    if sha256(metadata.tostring().encode("ascii")).hexdigest()!=hist["rawHeaderSha256"]:
        raise ValueError(f"{stage}: raw header evidence differs")
    with fits.open(product,memmap=True) as hdus:
        h=hdus[0].header
        if (h["DATE-OBS"]!=metadata["DATE-OBS"] or h["EXPTIME"]!=hist["exptimeSeconds"]
            or abs(float(h["RA"])-hist["raDecDeg"][0])>2e-6
            or abs(float(h["DEC"])-hist["raDecDeg"][1])>2e-6):
            raise ValueError(f"{stage}: reduced table pointing, time or exposure differs")
        if tuple(hdus[key].header.get("BUNIT") for key in ("xpos","ypos"))!=("rad","rad"):
            raise ValueError(f"{stage}: reduced table requires native radian columns")
    inputs.append({"index":index,"stage":stage,"raw":raw,"exptimeSeconds":h["EXPTIME"],
                   "role":"PIXTABLE_REDUCED","path":product.relative_to(root).as_posix(),
                   "sha256":claim["sha256"],"bytes":claim["bytes"],"scipostReceiptSha256":seal_sha,
                   "guestReceiptSha256":guest_sha,"deliverySha256":seed_sha,
                   "inputTransferSha256":transfer})

report={"historicalBindingSha256":bind_sha,"skySha256ByRole":sky_pins,"orderedInputs":inputs,
        "cases":{"all":[1,2,3,4]} | {f"without{i}":[n for n in range(1,5) if n!=i] for i in range(1,5)},
        "combineExecuted":False,"scientificEquivalenceVerified":False}
with args.report.open("x",encoding="utf-8",newline="\n") as out:
    json.dump(report,out,sort_keys=True,indent=2)
    out.write("\n")