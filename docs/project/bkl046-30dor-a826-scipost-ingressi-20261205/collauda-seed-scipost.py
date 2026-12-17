"""Exercise seed ISO readback with a clearly synthetic 32-member transfer."""
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

work, wheel = map(Path, sys.argv[1:])
script = work / "prepara-seed-scipost.py"
names = [(f"PIXTABLE_OBJECT_0001-{ifu:02}.fits","PIXTABLE_OBJECT") for ifu in range(1,25)]
roles = "ASTROMETRY_WCS EXTINCT_TABLE FILTER_LIST LSF_PROFILE STD_RESPONSE STD_TELLURIC SKY_LINES SKY_CONTINUUM".split()
names.extend((role+".fits",role) for role in roles)
with tempfile.TemporaryDirectory(prefix="seed-scipost-fixture-",dir=work) as temporary:
    directory = Path(temporary)
    tar_path = directory/"ingressi.tar"
    sums, sof = [], []
    with tarfile.open(tar_path,"w",format=tarfile.USTAR_FORMAT) as tar:
        for name,role in names:
            content=("synthetic seed fixture for "+name+"\n").encode()
            member=tarfile.TarInfo(name)
            member.size=len(content)
            tar.addfile(member,io.BytesIO(content))
            sums.append(f"{hashlib.sha256(content).hexdigest()}  {name}\n")
            sof.append(f"/mnt/dsg-scipost/input/{name} {role}\n")
    for name,value in (("stage.sof",sof),("SHA256SUMS",sums)):
        (directory/name).write_bytes("".join(value).encode())
    delivery={
        "stage":"MUSE.2014-08-19T09:10:05.503_pst","authoritySha256":"a"*64,
        "recipeArguments":["--skymethod=subtract-model","--save=individual,stacked,cube,skymodel","--format=sdpCube"],
        "transfer":{"bytes":tar_path.stat().st_size,"sha256":hashlib.sha256(tar_path.read_bytes()).hexdigest()},
        "sidecarDigests":{a:hashlib.sha256((directory/a).read_bytes()).hexdigest() for a in ("stage.sof","SHA256SUMS")},
        "inputOrder":[name for name,role in names],
    }
    receipt=directory/"consegna.json"
    receipt.write_text(json.dumps(delivery),encoding="utf-8")
    subprocess.run([sys.executable,"-I","-S","-B",str(script),str(directory),str(work),str(wheel)],check=True,timeout=60)
    verified=json.loads((directory/"seed-verificato.json").read_bytes())
    if not verified["allIsoMembersReread"] or len(verified["members"])!=8 or verified["verifiedTransferMemberCount"]!=32:
        raise ValueError("ISO readback incomplete")
    (directory/"stage.sof").write_bytes(b"altered")
    negative=subprocess.run([sys.executable,"-I","-S","-B",str(script),str(directory),str(work),str(wheel)],
                            capture_output=True,text=True,timeout=60)
    if negative.returncode!=1 or "seed sidecar differs" not in negative.stderr:
        raise ValueError("Altered sidecar was not rejected")
report={**verified,"scope":"synthetic ISO readback fixture","alteredSidecarRefused":True,"guestLaunched":False}
with (work/"seed-scipost-collaudo.json").open("x", encoding="utf-8",newline="\n") as out:
    json.dump(report,out,sort_keys=True,indent=2)
    out.write("\n")
print(json.dumps(report))