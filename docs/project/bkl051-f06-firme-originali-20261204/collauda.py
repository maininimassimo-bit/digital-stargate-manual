"""Verify the composition on the existing sparse 240-XISF fixture and fresh in-memory laboratory keys."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

here=Path(__file__).parent
base=here.parent
node,output=map(Path,sys.argv[1:])
fixture_script=base/"BKL051-F06-telemetria-header-XISF-20261204/collauda.py"
raw=fixture_script.read_bytes()
if sha256(raw).hexdigest()!="ccc64b17ebfde968c30aa29885fd5deaa7fc9fc25d9ede1bf3eb00eb780a9f38":
    raise ValueError("EVIDENCE_FIXTURE_PIN")
fixture_code=raw.decode().split('\nchecked=app["run"]',1)[0].replace(
    'root=Path(tempfile.mkdtemp(prefix="DSG-F06-XISF-bridge-",dir=parent))','root=fixture_root')
runner=runpy.run_path(str(here/"lega-e-verifica.py"))
parent=Path("C:/Users/DSGSetup/AppData/Local").resolve(strict=True)
with tempfile.TemporaryDirectory(prefix="DSG-F06-auth-originals-",dir=parent) as directory:
    fixture=Path(directory)
    ns={"__file__":str(fixture_script),"fixture_root":fixture}
    exec(compile(fixture_code,str(fixture_script),"exec"),ns)
    plan,telemetry,frames=ns["plan_file"],ns["telemetry"],ns["frames_dir"]
    originals=fixture/"sources"
    originals.mkdir()
    contents={"camera-attestation.original":"fixture camera"}
    for index in (1,2):
        contents[f"session-{index}-acquisition.original"]=f"fixture log {index}"
        contents[f"session-{index}-clock.original"]=f"fixture clock {index}"
    for name,value in contents.items():
        (originals/name).write_bytes(value.encode())
    report=runner["binding"](plan,telemetry,frames,originals)
    report_file=fixture/"binding.json"
    report_file.write_text(json.dumps(report),encoding="utf-8")
    trust,signatures,checks=(fixture/leaf for leaf in ("trust.json","signatures.json","checks.json"))
    for name in ("collauda-firme.cjs","verifica-firme.cjs"):
        with (fixture/name).open("xb") as stream:
            stream.write((here/name).read_bytes())
    subprocess.run([str(node),str(fixture/"collauda-firme.cjs"),str(report_file),str(trust),str(signatures),str(checks)],
                   check=True,timeout=25)
    fixture_checks=json.loads(checks.read_bytes())
    context,trust_pin=fixture_checks["context"],fixture_checks["expectedTrustSha256"]
    args=plan,telemetry,frames,originals,trust,trust_pin,signatures,context,node
    result=runner["verify"](*args)
    if result["planSha256"]!=report["planSha256"] or result["telemetrySha256"]!=report["telemetrySha256"]:
        raise ValueError("EVIDENCE_REPORT_REPLAY")
    (originals/"session-2-acquisition.original").write_bytes(b"tampered log")
    try:
        runner["verify"](*args)
    except ValueError as exc:
        if str(exc)!="SOURCE_HASH": raise
        fixture_checks["failures"].append(str(exc))
    else:
        raise AssertionError("Tampered log accepted")
summary={key:result[key] for key in ("schema","verifiedSourceSignatures","verifiedSlots",
         "verifiedCryptographicSignatures","physicalOriginProvenByVerifier","r4AdmissionRequested")}
summary.update(laboratoryOnly=True,negativeControls=fixture_checks["failures"],
               planSha256=result["planSha256"],telemetrySha256=result["telemetrySha256"])
with output.open("x",encoding="utf-8",newline="\n") as file:
    file.write(json.dumps(summary,indent=2,sort_keys=True,allow_nan=False)+"\n")

