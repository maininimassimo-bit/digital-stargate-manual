"""Exercise the actual transfer with one previously verified A826 table."""
import importlib.util
import json
from pathlib import Path
import tempfile
import subprocess
import sys
import tarfile

root, work, sample, science, pilot = (Path(arg).resolve(strict=True) for arg in sys.argv[1:])
script = work / "prepara-trasferimento.py"
spec = importlib.util.spec_from_file_location("transfer", script)
transfer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(transfer)
proof = json.loads((work / "campione-fits.json").read_bytes())["sample"]
item = {"name": sample.name, "role": "PIXTABLE_OBJECT", "path": sample.relative_to(root).as_posix(),
        "bytes": proof["bytes"], "sha256": proof["sha256"]}
with tempfile.TemporaryDirectory(prefix="collaudo-tar-", dir=work) as temporary:
    staging = Path(temporary)
    tar_path = staging / "sample.tar"
    receipt = transfer.archive_payload(root, [item], tar_path)
    if tar_path.stat().st_size != receipt["bytes"] or transfer.digest(tar_path) != receipt["sha256"]:
        raise ValueError("Archived transfer differs")
    with tarfile.open(tar_path, "r:") as archive:
        members = archive.getmembers()
        if len(members) != 1 or members[0].name != sample.name or members[0].size != proof["bytes"]:
            raise ValueError("Unexpected archived input")
        with archive.extractfile(members[0]) as stream:
            from hashlib import file_digest
            if file_digest(stream, "sha256").hexdigest() != proof["sha256"]:
                raise ValueError("Archived FITS differs")
    dummy = staging / "altered.fits"
    dummy.write_bytes(b"fixture")
    altered = {"name": dummy.name, "role": "SKY_LINES", "path": dummy.relative_to(root).as_posix(),
               "bytes": dummy.stat().st_size, "sha256": "0"*64}
    try:
        transfer.archive_payload(root, [altered], staging / "rejected.tar")
    except ValueError as exc:
        if "Transfer source differs from verification" not in str(exc):
            raise
    else:
        raise ValueError("Altered payload was accepted")
    dest = staging / "absent-package"
    result = subprocess.run([sys.executable,"-I","-S","-B",str(script),str(root),
        str(work/"inventario.json"),str(work/"prodotti-riscontro-posaspecifico.json"),
        str(science),str(pilot),"1",str(dest)], capture_output=True,text=True,timeout=30)
    if result.returncode != 1 or dest.exists() or "Pose 1 has not passed input verification" not in result.stderr:
        raise ValueError(f"Incomplete pose was not refused: {result}")
report = {"scope":"one authentic A826 FITS table",
          "payload":proof,"archive":receipt,"archivedReadbackVerified":True,
          "modifiedInputRefused":True,"incompletePoseRefused":True,
          "guestReadbackVerified":False,"recipeExecuted":False}
with (work/"trasferimento-collaudo.json").open("x", encoding="utf-8",newline="\n") as out:
    json.dump(report,out,sort_keys=True,indent=2)
    out.write("\n")
print(json.dumps(report))