"""Verify the deployed ARB-APIOP-R4-001 bytes against two permanent native dossiers."""
from datetime import datetime
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import sys
import zipfile

COMMON = "582b2ee102342daff70b32f2dcc082be2fbe8f71324d8fe3f3cd5cff0c1f66f1"
OPERATIONS = {
    "70b7974e4a8f06ae1b82ed004e7db25c": (
        "048c2a30302b31c8dfa4688e1a771fb0ad0be9b0511f873d664b247bbe316e27",
        "4485b338f1c73567e15a5f80a2cf4b52a783d32f7dff19b24567ae183e3e92f6",
        "f8286e91cdd4cc7659476743876259acc07e694f0fee390945c599ff431110f7"),
    "a70f42a6b3039e1912efc59646b9dc41": (
        "d9e1ebaf520a473a0e1773aac63609f09746857ac33072a2f43e50f1bc91345a",
        "87801ea7d15b4c103265779a46637341c0ea8c32a56171bbc0dce67f99de9a57",
        "581ef5816052476ce7a6eb42efcf969ba5a44d90c5b52101c1e73287d60f7732"),
}


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(raw):
    return sha256(raw).hexdigest()


def read(path, pin):
    raw=path.read_bytes()
    require(digest(raw)==pin,"PIN:"+path.name)
    return raw


def verify_operation(runtime, state, operation, pins):
    descriptor_pin, accounting_pin, archive_pin = pins
    launch=json.loads(read(runtime/f"BKL051-scientific-descriptor-{operation}.json",descriptor_pin))
    common=launch["modules"]["common"]
    path=Path(common)
    require(path.is_relative_to(runtime) and path.name=="probe_common_owner_r3.cjs","INSTALLED_COMMON_PATH")
    installed=read(path,COMMON)
    require(len([row for row in launch["rows"] if row["path"]==common and row["sha256"]==COMMON])==1,
            "DESCRIPTOR_COMMON_PIN")
    folder=runtime/"native-api-probe-operations"/operation
    accounting=json.loads(read(folder/"postexit-accounting.json",accounting_pin))
    require(accounting["binding"]["operationRef"]==operation and accounting["scientificAcceptance"] is False
            and accounting["originalExit"]["identityTrusted"] is True
            and accounting["originalExit"]["exitCode"]==0 and accounting["sharedReleasePerformed"] is False,
            "ACCOUNTING_SCOPE")
    capsule=accounting["permanentArchive"]
    archive=Path(capsule["path"])
    require(archive.parent==runtime.parent/"dsg-shared-r4-permanent-v3"/f"api-probe-{operation}"
            and archive.name=="operation-prefinal.zip" and capsule["sha256"]==archive_pin,"CAPSULE_SCOPE")
    package=read(archive,archive_pin)
    require(len(package)==capsule["byteLength"],"CAPSULE_SIZE")
    with zipfile.ZipFile(BytesIO(package)) as source:
        manifest=json.loads(source.read("CAPSULE-MANIFEST.json"))
        members=manifest["files"]
        require(manifest["scientificClosures"]==0 and len(members)==accounting["preFinalArchive"]["sourceFiles"]==312,
                "CAPSULE_MEMBER_SCOPE")
        require(sorted(source.namelist())==sorted(["CAPSULE-MANIFEST.json",*(row["path"] for row in members)])
                and len(set(source.namelist()))==len(source.namelist()),"CAPSULE_MEMBER_SET")
        for row in members:
            name=PurePosixPath(row["path"])
            require(not name.is_absolute() and ".." not in name.parts and name.parts[0] in
                    ("control-source","operation"),"CAPSULE_MEMBER_NAME")
            payload=source.read(row["path"])
            require(len(payload)==row["bytes"] and digest(payload)==row["sha256"],"CAPSULE_MEMBER_DIGEST")
        index=json.loads(source.read("operation/source-index.json"))
        target=[i for i,row in enumerate(index) if row["name"]=="node-control:0" and row["path"]==common]
        require(len(target)==1 and index[target[0]]["sha256"]==COMMON,"HISTORICAL_COMMON_PIN")
        leaf=f"source-{target[0]:04}.bin"
        for section in ("control-source","operation"):
            require(source.read(f"{section}/{leaf}")==installed,"HISTORICAL_COMMON_BYTE_MATCH")
        require((folder/leaf).read_bytes()==installed,"DISK_COMMON_BYTE_MATCH")
        found=[n for n in source.namelist() if n.startswith("operation/own-binding-") and n.endswith("-acquired.json")]
        require(len(found)==1,"HISTORICAL_ACQUIRED_SCOPE")
        old=source.read(found[0])
        claim=json.loads(old)
        reservation=claim["reservation"]
        copied=source.read(f"operation/own-binding-{reservation}-original.json")
    require(claim["operation"]==operation and claim["milestone"]=="BKL-051", "RESERVATION_SCOPE")
    require((state/f"{reservation}-acquired.json").read_bytes()==old and
            (state/f"{reservation}-original.json").read_bytes()==copied,"CANONICAL_HISTORICAL_EVIDENCE")
    release=(state/f"{reservation}-released.json").read_bytes()
    terminal=json.loads(release)
    require(terminal.pop("parentExitCode")==0 and
            datetime.fromisoformat(terminal.pop("releasedUTC"))>=datetime.fromisoformat(claim["startedUTC"])
            and terminal==claim,"CANONICAL_HISTORICAL_RELEASE")
    return {"operation":operation,"historicalClient":"BKL-051","reservation":reservation,
            "descriptorSha256":descriptor_pin,"permanentCapsuleSha256":archive_pin,
            "capsuleMembersVerified":len(members),"installedMatchesArchivedCommon":True,
            "canonicalHistoricalReleaseSha256":digest(release),"historicalNativeExit":0,"scientificAcceptance":False}


def main(runtime,state,out):
    active=state/"active.json"
    before=active.read_bytes()
    reports=[verify_operation(runtime,state,operation,pins) for operation,pins in OPERATIONS.items()]
    require(active.read_bytes()==before,"CURRENT_ACTIVE_CHANGED")
    result={"schema":"BKL046_API_PROBE_R4_DEPLOYED_READBACK_V1","finding":"ARB-APIOP-R4-001",
            "installedCommonSha256":COMMON,"historicalOperations":reports,"canonicalActiveUnchanged":True,
            "nativeExecutionInThisCheck":False,"scientificClosures":0}
    with out.open("x", encoding="utf-8",newline="\n") as stream:
        json.dump(result,stream,sort_keys=True,indent=2)
        stream.write("\n")


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))
