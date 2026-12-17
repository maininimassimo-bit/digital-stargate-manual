"""Prepare the public Qt controller plan and exact NTFS directory identities."""
from pathlib import Path
import json
import sys
import subprocess
import os

sys.path.insert(0, str(Path(__file__).parent))

from fonte_r4 import identity
from consegna_fixture import NONCE, replica_root, write_once
from conferma import wire
from vault_dpapi import NODE


def main(nonce, installed_root, lot, output):
    if (not NONCE.fullmatch(nonce) or installed_root != Path("C:/Program Files/DSG-MARS-ZTF-R3-Lab") / nonce or
            output != replica_root(nonce) / "controller.json"):
        raise ValueError("ZTF_QT_PLAN_SCOPE")
    root = output.parent
    if root.resolve(strict=True) != root or installed_root.resolve(strict=True) != installed_root:
        raise ValueError("ZTF_QT_PLAN_IDENTITY")
    cfg = lot["authorityReadback"]
    if not cfg["bridgeVerified"] or cfg["stateCalls"] != 0:
        raise ValueError("ZTF_QT_PLAN_RECEIPTS")
    script = (
        "const {fixtureConfiguration}=require(process.argv[1]);"
        "const fs=require('node:fs');const a=JSON.parse(fs.readFileSync(0,'utf8'));"
        "console.log(JSON.stringify(fixtureConfiguration(a)));")
    settings = dict(labRoot=str(installed_root), claimDirectory=str(root/f"BKL046-R3-QtClaim-{nonce}"),
        batch=lot["batch"], trustSha256=cfg["trustSha256"], receiptHashes=cfg["receiptHashes"])
    env = {name: os.environ[name] for name in ("SystemRoot", "WINDIR") if name in os.environ}
    run = subprocess.run([str(NODE), "-e", script, str(installed_root/"configurazione-fixture.cjs")],
                         input=wire(settings), capture_output=True, check=True, timeout=20, env=env)
    if run.stderr:
        raise ValueError("ZTF_QT_PLAN_STDERR")
    bundle = json.loads(run.stdout)
    blob = installed_root/"custody/operator/fixture.dpapi"
    if blob.resolve(strict=True) != blob:
        raise ValueError("ZTF_QT_PLAN_BLOB")
    journal = json.loads((installed_root/"out/operator/enrolled.json").read_bytes())
    # Only the published digest is read. The worker opens its own DPAPI blob.
    blob_pin = journal["blobSha256"]
    if not isinstance(blob_pin, str) or len(blob_pin) != 64:
        raise ValueError("ZTF_QT_PLAN_BLOB_PIN")
    windows = Path(os.environ["SystemRoot"])/"System32"/"whoami.exe"
    logon = subprocess.check_output([str(windows), "/logonid"], text=True, timeout=5).strip()
    dirs = {key: identity(root/name, directory=True) for key,name in
            (("pendingId", "pending"), ("serviceOutId", "service-out"), ("controlOutId", "control-out"))}
    plan = dict(nonce=nonce, configuration=bundle["config"], blobSha256=blob_pin, logonSid=logon, **dirs)
    pin = write_once(output, identity(root, directory=True), wire(plan))
    print(json.dumps(dict(planSha256=pin, pending=[str(v) for v in dirs["pendingId"]],
                          serviceOut=[str(v) for v in dirs["serviceOutId"]])))


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]), json.loads(Path(sys.argv[3]).read_bytes()), Path(sys.argv[4]))
