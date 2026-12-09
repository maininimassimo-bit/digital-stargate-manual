"""Read the installed R4 bytes against the launcher subject approved for MARS."""
from hashlib import sha256
import json
from pathlib import Path
import re


CANONICAL = Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1")
OPERATION = "BKL046_MARS_ZTF_ORIENTATION_ONLY"
SCHEMA = "BKL046_MARS_ZTF_R4_REBIND_REVIEW_PROPOSAL_V1"


def canonical(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode("utf-8")


def require(ok, label):
    if not ok:
        raise ValueError("MARS_CONTROLLER_R4_"+label)


def pin(raw):
    return sha256(raw).hexdigest()


def read(path, expected, label):
    require(isinstance(expected,str) and re.fullmatch("[0-9a-f]{64}",expected),label)
    raw = path.read_bytes()
    require(pin(raw)==expected,label)
    return raw


def verified_command(python, proposal_bytes, proposal_pin, installed):
    require(pin(proposal_bytes)==proposal_pin,"PROPOSAL_PIN")
    body=json.loads(proposal_bytes)
    require(canonical(body)==proposal_bytes and body["schema"]==SCHEMA and body["host"]=="DSG-SHARED"
            and body["operation"]==OPERATION and body["qualification"]=="READ_ONLY_ORIENTATION"
            and body["authorizesAdmission"] is False,"PROPOSAL_SCOPE")
    runtime=body["runtime"]
    require(Path(runtime["path"])==Path(python) and Path(python).is_absolute(),"RUNTIME_SCOPE")
    read(Path(python),runtime["sha256"],"RUNTIME_PIN")
    current=json.loads(read(installed/"CURRENT.json",body["currentSha256"],"CURRENT_PIN"))
    require(current["root"]==str(CANONICAL) and current["sharedState"]==str(CANONICAL/"state")
            and current["state"]=="COMMON_POLICY_REQUIRES_QUALIFIED_BINDINGS"
            and current["manifestSha256"]==body["manifestSha256"]
            and current["reviewedGuardianSha256"]==body["coordinatorSha256"]
            and "BKL-046" in current["participants"],"CURRENT_SCOPE")
    manifest=json.loads(read(installed/"MANIFEST-R4.json",body["manifestSha256"],"MANIFEST_PIN"))
    try:
        by_path={row["Path"]:row["Hash"].lower() for row in manifest}
    except (TypeError,KeyError,AttributeError) as error:
        raise ValueError("MARS_CONTROLLER_R4_MANIFEST_FORMAT") from error
    require(len(manifest)==len(by_path)==2 and set(by_path)=={
        str(CANONICAL/"coordinator.py"),str(CANONICAL/"original-parent-adapter.cjs")
    },"MANIFEST_SCOPE")
    require(by_path[str(CANONICAL/"coordinator.py")]==body["coordinatorSha256"],"GUARDIAN_MANIFEST")
    for name in ("coordinator.py","original-parent-adapter.cjs"):
        read(installed/name,by_path[str(CANONICAL/name)],"INSTALLED_MEMBER")
    command=[runtime["path"],"-I","-S","-B",str(CANONICAL/"coordinator.py"),"--milestone","BKL-046",
             "--operation",OPERATION,"--guardian","--identity-v2","--registry-current-sha256",
             body["currentSha256"]]
    require(pin(canonical(command))==body["argvSha256"],"COMMAND_PIN")
    return command
