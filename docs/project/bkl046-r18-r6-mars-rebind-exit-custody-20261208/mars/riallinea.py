"""Rebind a staged MARS package to an already verified common bundle in replica."""
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

BASE=Path("O:/BKL046-MARS-ZTF-V9-R18-R2-Candidata-Controllore-20261208/candidata")
BASE_PIN="b48ea834efdd6a46a7ffe2d46f191c6a35cc084b4b9a10611c5b2c3cdfe4ce55"
R18_SUBJECT="1a1184bc80ff7c7b79cc7742042ab775ecae1d0281c0c61bdf82bb29dae1c75f"
COMMON_MANIFEST="93f97d8968fbf1615be4c8bc488cf1f7dc918041d5f35e4302216c164e319827"
COMMON_NAMES={"CURRENT.json","MANIFEST-R4.json","coordinator.py","original-parent-adapter.cjs",
              "handoff.cjs","ARB-R4.md","RQ-R4.md"}
CANONICAL=r"K:\DigitalStarGate\pixinsight-coordination-20261114-r1"


def require(condition,error):
    if not condition:
        raise ValueError(error)


def digest(raw):
    return sha256(raw).hexdigest()


def encode(data):
    return (json.dumps(data,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()


def packet(data):
    require(set(data)=={"scope","subjectSha256","files","currentSha256","commonTrustSha256"} and
            data["scope"]=="TEST_EPHEMERAL_COMMON_RECEIPTS" and data["subjectSha256"]==R18_SUBJECT and
            re.fullmatch("[0-9a-f]{64}",data["commonTrustSha256"]) and
            set(data["files"])==COMMON_NAMES,"FIXTURE_INPUT")
    files={leaf:b64decode(raw,validate=True) for leaf,raw in data["files"].items()}
    require(digest(files["CURRENT.json"])==data["currentSha256"] and
            digest(files["MANIFEST-R4.json"])==COMMON_MANIFEST,"CURRENT_OR_MANIFEST_PIN")
    current=json.loads(files["CURRENT.json"])
    require(current["state"]=="COMMON_POLICY_REQUIRES_QUALIFIED_BINDINGS" and
            current["root"]==CANONICAL and current["sharedState"]==CANONICAL+r"\state" and
            current["manifest"]==CANONICAL+r"\MANIFEST-R4.json" and
            current["reviewedGuardianSha256"]==digest(files["coordinator.py"]) and
            current["manifestSha256"]==COMMON_MANIFEST and set(current["reviews"])=={"ARB-R4.md","RQ-R4.md"},
            "CURRENT_LINKS")
    for leaf in ("ARB-R4.md","RQ-R4.md"):
        require(current["reviews"][leaf]==dict(path=CANONICAL+"\\"+leaf,sha256=digest(files[leaf]),
                                             result="APPROVED"),"CURRENT_REVIEW_LINK")
    wanted=[dict(Path=CANONICAL+"\\"+leaf,Hash=digest(files[leaf]).upper())
            for leaf in ("coordinator.py","original-parent-adapter.cjs")]
    require(json.loads(files["MANIFEST-R4.json"])==wanted,"COMMON_FILE_PINS")
    return files


def replace(files, old, new, locations):
    before,after=old.encode(),new.encode()
    require(before!=after and {leaf for leaf,raw in files.items() if before in raw}==set(locations),
            "PIN_REFERENCE_SCOPE")
    for leaf in locations:
        require(files[leaf].count(before)==1,"PIN_REFERENCE_DUPLICATE")
        files[leaf]=files[leaf].replace(before,after)
    require(not any(before in raw for raw in files.values()),"STALE_PIN")


def main(root,output):
    require(root.resolve(strict=True)==root and root.drive=="O:" and output.parent==root and
            output.name.startswith("replica-riallineata-"),"ISOLATED_OUTPUT")
    common=packet(json.load(sys.stdin))
    raw=(BASE/"manifest-candidata.json").read_bytes()
    require(digest(raw)==BASE_PIN,"BASE_PIN")
    manifest=json.loads(raw)
    require(len(manifest["files"])==165 and not manifest["operativeSignaturesPresent"],"BASE_SCOPE")
    files={}
    for row in manifest["files"]:
        leaf=row["file"]
        path=Path(leaf)
        require(not path.is_absolute() and ".." not in path.parts and path.as_posix()==leaf and leaf not in files,
                "BASE_PATH")
        value=(BASE/path).read_bytes()
        require(len(value)==row["bytes"] and digest(value)==row["sha256"],"BASE_FILE_PIN")
        files[leaf]=value
    original=dict(files)
    pins=manifest["previousPins"]
    for key,leaf in (("CURRENT","CURRENT.json"),("MANIFEST-R4","MANIFEST-R4.json"),
                     ("coordinator","coordinator.py"),("original-parent-adapter","original-parent-adapter.cjs")):
        replace(files,pins[key]["sha256"],digest(common[leaf]),pins[key]["paths"])
    descriptor=digest(files["launcher/descrittore.json"])
    require(files["launcher/descrittore.json"]==files["test/descrittore.json"] and
            json.loads(files["launcher/descrittore.json"])["r4ManifestSha256"]==COMMON_MANIFEST,
            "DESCRIPTOR_LAYOUT")
    replace(files,pins["operation-descriptor"]["sha256"],descriptor,pins["operation-descriptor"]["paths"])
    for leaf,consumer in (("launcher/handoff.js","launcher/assembla.py"),
                          ("launcher/autorita.cjs","launcher/acquisizione_controllore.py")):
        replace(files,digest(original[leaf]),digest(files[leaf]),[consumer])
    index=json.loads(original["probe/dist.json"])
    require(len(index["files"])==57 and {row["file"] for row in index["files"]}==
            {leaf.removeprefix("probe/") for leaf in files if leaf.startswith("probe/") and leaf!="probe/dist.json"},
            "PROBE_INVENTORY")
    for row in index["files"]:
        src="probe/"+row["file"]
        require(digest(original[src])==row["sha256"] and len(original[src])==row["bytes"],"OLD_PROBE_PIN")
        row.update(sha256=digest(files[src]),bytes=len(files[src]))
    files["probe/dist.json"]=encode(index)
    changed=sorted(leaf for leaf,data in files.items() if data!=original[leaf])
    require(len(changed)==14 and files["launcher/piano-statico.json"]==original["launcher/piano-statico.json"] and
            files["launcher/candidata-pjsr.js"]==original["launcher/candidata-pjsr.js"],"CHANGE_SCOPE")
    report=dict(schema="BKL046_MARS_V9_R18_R6_REBIND_FIXTURE_V1",scope="TEST_EPHEMERAL_COMMON_RECEIPTS",
                previousManifestSha256=BASE_PIN,commonSubjectSha256=R18_SUBJECT,
                commonPins={name:digest(content) for name,content in sorted(common.items())},
                descriptorSha256=descriptor,changed=changed,filesVerified=len(files),probeIndexEntries=57,
                installedFilesWritten=False,productionAuthorized=False,nativeAdmissionRequested=False,
                files=[dict(file=leaf,sha256=digest(value),bytes=len(value)) for leaf,value in sorted(files.items())])
    output.mkdir()
    for leaf,data in files.items():
        path=output/leaf
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(data)
    common_root=output/"common-fixture"
    common_root.mkdir()
    for leaf,data in common.items():
        (common_root/leaf).write_bytes(data)
    (output/"rebind-report.json").write_bytes(encode(report))
    print(json.dumps(dict(output=str(output),reportSha256=digest(encode(report)),files=len(files),changed=len(changed))))


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))