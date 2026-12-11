"""Read the installed R4 bytes against the launcher subject approved for MARS."""
from hashlib import sha256
import json
from pathlib import Path
import re
import winreg


CANONICAL = Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1")
STATE = CANONICAL / "state-v2"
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


def machine_policy():
    access = winreg.KEY_QUERY_VALUE | winreg.KEY_WOW64_64KEY
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r"SOFTWARE\DigitalStarGate\PixInsight\R4",0,access) as key:
            value, kind = winreg.QueryValueEx(key,"RegistryIdentity")
    except FileNotFoundError as error:
        raise ValueError("MARS_CONTROLLER_R4_MACHINE_POLICY_MISSING") from error
    require(kind==winreg.REG_SZ and isinstance(value,str) and 0<len(value)<=16384,"MACHINE_POLICY_TYPE")
    return value.encode("utf-8")


def verified_command(python, proposal_bytes, proposal_pin, installed, *, read_policy=machine_policy):
    require(pin(proposal_bytes)==proposal_pin,"PROPOSAL_PIN")
    body=json.loads(proposal_bytes)
    require(canonical(body)==proposal_bytes and body["schema"]==SCHEMA and body["host"]=="DSG-SHARED"
            and body["operation"]==OPERATION and body["qualification"]=="READ_ONLY_ORIENTATION"
            and body["authorizesAdmission"] is False,"PROPOSAL_SCOPE")
    runtime=body["runtime"]
    require(Path(runtime["path"])==Path(python) and Path(python).is_absolute(),"RUNTIME_SCOPE")
    read(Path(python),runtime["sha256"],"RUNTIME_PIN")
    current=json.loads(read(installed/"CURRENT.json",body["currentSha256"],"CURRENT_PIN"))
    require(current["root"]==str(CANONICAL) and current["sharedState"]==str(STATE)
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
    subject=json.loads(read(installed/"COMMON-SUBJECT.json",body["commonSubjectSha256"],"COMMON_SUBJECT_PIN"))
    require(subject["f06SubjectSha256"]==body["f06SubjectSha256"] and
            subject["manifestSha256"]==body["manifestSha256"],"COMMON_SUBJECT_SCOPE")
    reviews=current["reviews"]
    require(set(reviews)=={"COMMON-ARB.json","COMMON-RQ.json"},"COMMON_REVIEWS_SCOPE")
    predecessor=None
    for role, name in (("ARB","COMMON-ARB.json"),("RQ","COMMON-RQ.json")):
        entry=reviews[name]
        require(entry["result"]=="APPROVED" and entry["path"]==str(CANONICAL/name),"COMMON_REVIEW_PATH")
        raw=read(installed/name,entry["sha256"],"COMMON_REVIEW_PIN")
        statement=json.loads(raw)["body"]
        require(statement["role"]==role and statement["decision"]=="APPROVED" and
                statement["subjectSha256"]==body["commonSubjectSha256"] and
                statement["manifestSha256"]==body["manifestSha256"],"COMMON_REVIEW_SCOPE")
        if predecessor is not None:
            require(statement["arbSha256"]==predecessor,"COMMON_REVIEW_ORDER")
        predecessor=pin(raw)
    raw_policy=read_policy()
    require(isinstance(raw_policy,bytes) and pin(raw_policy)==body["machinePolicySha256"],"MACHINE_POLICY_PIN")
    policy=json.loads(raw_policy)
    observer=current["archiveObserver"]
    require(type(policy) is dict and set(policy)=={"protocol","next","previousChain","previousLock","selectorId","selectorSha256"}
            and policy["protocol"]=="DSG_R4_GENERATION_IDENTITY_V1","GENERATION_POLICY_REQUIRED")
    require(policy["next"]==dict(protocol="DSG_R4_REGISTRY_IDENTITY_V1",statePath=str(STATE),
                         currentSha256=body["currentSha256"],stateChain=observer["stateIds"],
                         lock=observer["lockId"]),"MACHINE_POLICY_SCOPE")
    marker=json.loads(read(installed/"GENERATION.json",policy["selectorSha256"],"SELECTOR_PIN"))
    require(marker=={"old":policy["previousLock"],"new":observer["lockId"]}
            and marker["old"]!=marker["new"],"SELECTOR_SCOPE")
    command=[runtime["path"],"-I","-S","-B",str(CANONICAL/"coordinator.py"),"--milestone","BKL-046",
             "--operation",OPERATION,"--guardian","--identity-v2","--registry-current-sha256",
             body["currentSha256"]]
    require(pin(canonical(command))==body["argvSha256"],"COMMAND_PIN")
    return command
