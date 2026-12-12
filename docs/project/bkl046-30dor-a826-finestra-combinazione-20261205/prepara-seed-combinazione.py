"""Build and reread the pinned NoCloud ISO for the A826 combine guest."""
import argparse
from hashlib import file_digest,sha256
from io import BytesIO
import json
from pathlib import Path
import re
import sys
import tempfile

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("project",type=Path)
parser.add_argument("package",type=Path)
parser.add_argument("receipt_sha256")
parser.add_argument("wheel",type=Path)
parser.add_argument("destination",type=Path)
args=parser.parse_args()

WHEEL_SHA="a905827335f0066af3fd416c5cf9b1f29dffaf4d0914b714555213d1809f38d4"
PINS={"ricevi-ingressi-combinazione.py":"7bad5ce4974e2b34b4e1842773973257ca4a432b8d91cb0a67e423e2717be4b1",
      "esegui-combinazioni-guest.py":"b4d3abfa7fb45b16c5e744e9c8e7a0d09dce34dcf8f521cedc3f4d9a0c653b77",
      "scrivi-risultato-scipost.py":"0f3b7bf3b4c70a6bc0af6ce9e724704898d3a80bbe7eeaeece9ff5438d3de442"}


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def read(path,sha):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=sha:
        raise ValueError(f"{path.name}: frozen digest differs")
    return data


root=args.project.resolve(strict=True)
dest=args.destination.resolve()
package=args.package.resolve(strict=True)
if dest.exists() or dest==root or not dest.is_relative_to(root) or not package.is_relative_to(root):
    raise ValueError("Use a new seed destination and an existing package inside project storage")
if digest(args.wheel)!=WHEEL_SHA:
    raise ValueError("ISO library differs")
sys.path.insert(0,str(args.wheel))
from pycdlib import PyCdlib

work=Path(__file__).parent
writer=root/"BKL046-30Dor-A826-scipost-ingressi-20261205/scrivi-risultato-scipost.py"
data=read(package/"consegna-combinazione.json",args.receipt_sha256)
receipt=json.loads(data)
bundle=receipt["archive"]
tar=package/"combinazione.tar"
if (receipt["stage"]!="muse_exp_combine" or receipt["combineExecuted"] is not False
    or bundle["name"]!=tar.name or bundle["bytes"]!=tar.stat().st_size
    or not 0<bundle["bytes"]<=2*1024**3 or bundle["bytes"]%512
    or not re.fullmatch("[0-9a-f]{64}",bundle["sha256"]) or digest(tar)!=bundle["sha256"]):
    raise ValueError("Shipment differs or exceeds raw-device envelope")
payload={"consegna-combinazione.json":data}
for name,pin in PINS.items():
    payload[name]=read(writer if name==writer.name else work/name,pin)
payload["SHA256SUMS"]="".join(f"{sha256(raw).hexdigest()}  {name}\n"
                               for name,raw in payload.items()).encode("ascii")
bootstrap=(work/"avvio-combinazione-guest.sh").read_bytes()
if not bootstrap.startswith(b"#!/bin/bash\n") or b"\r" in bootstrap or b"\0" in bootstrap:
    raise ValueError("Bootstrap must be a plain LF shell script")
user=("#cloud-config\nruncmd:\n  - [bash, /usr/local/bin/dsg-combine]\n"
      "write_files:\n  - path: /usr/local/bin/dsg-combine\n    permissions: '0755'\n    content: |\n")
user+="".join("      "+line+"\n" for line in bootstrap.decode("utf-8").splitlines())
payload["user-data"]=user.encode()
iid=args.receipt_sha256[:20]
payload["meta-data"]=f"instance-id: dsg-a826-combine-{iid}\nlocal-hostname: dsg-a826-combine\n".encode()
with tempfile.TemporaryDirectory(prefix="combine-seed-",dir=dest.parent) as temp:
    pending=Path(temp)/"verified"
    pending.mkdir()
    iso=pending/"seed.iso"
    writer_iso=PyCdlib()
    writer_iso.new(vol_ident="CIDATA",rock_ridge="1.09",interchange_level=3)
    for index,(name,raw) in enumerate(payload.items()):
        writer_iso.add_fp(BytesIO(raw),len(raw),f"/FILE{index};1",rr_name=name)
    with iso.open("xb") as file:
        writer_iso.write_fp(file)
    writer_iso.close()
    reader=PyCdlib()
    reader.open(str(iso))
    for name,value in payload.items():
        found=BytesIO()
        reader.get_file_from_iso_fp(found,rr_path="/"+name)
        if found.getvalue()!=value:
            raise ValueError(f"ISO readback differs for {name}")
    reader.close()
    proof={"stage":"muse_exp_combine","sourceTar":bundle,"receiptSha256":args.receipt_sha256,
           "bootstrapSha256":sha256(bootstrap).hexdigest(),"seedSha256":digest(iso),
           "seedBytes":iso.stat().st_size,
           "members":{name:sha256(raw).hexdigest() for name,raw in payload.items()},
           "allIsoMembersReread":True,"recipeExecuted":False}
    with (pending/"seed-verificato.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(proof,out,sort_keys=True,indent=2)
        out.write("\n")
    pending.rename(dest)
print(json.dumps({"members":len(payload),"seedBytes":proof["seedBytes"]}))