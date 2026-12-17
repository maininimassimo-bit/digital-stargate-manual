"""Verify artifacts under the original R4 reservation before allowing release."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from types import ModuleType

ROOT = Path("//172.30.246.1/DSG-H-Codex$/coordinatore-r4-bkl046/BKL046-BN-native")
FIXTURES = Path(__file__).parent/"lab"
PI_IMAGE = "76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943"
WITNESS_IMAGE = "1e41b4706ec65817982de158d76e0c48442ecf2ffacdf98a19fea40a3ce6c2e2"
PINS = {
    "normalize": ("BKL046-BN-reperti-PJSR-v610/normalizza.py",
        "0b924c16c409ba8907334de94a95dda17041b5a15da6bce4c872b72b6431a7e6"),
    "stage": ("BKL046-BN-staging-padre-v616/prepara.py",
        "7e1d31e111b9882bf1318c647c476dd655d8593428ba45fef4818d36cd2dc40f"),
    "reader": ("BKL046-BN-rilettura-rilascio-v603/rileggi.py",
        "508b485bc363e82aaaf8ac51fade633a35dd67297a487a8e42bf9106f2c292d7"),
    "window": ("BKL046-BN-finestra-live-R4-v634/verifica-finestra.py",
        "cc61436aeebd2f66a2c2a6132a2cd08a66538829eb208c626cb03ddc03fb0e48"),
    "parent": ("BKL046-BN-padre-nativo-v636/padre-nativo.py",
        "1b386fad1464133eb0acfe1b9be0a9bd144d605dfbdb302b2bdc9c364cfa47d2"),
}


def require(ok, label):
    if not ok:
        raise ValueError(label)


def load(root, key):
    filename,pin=PINS[key]
    raw=(root/filename).read_bytes()
    require(sha256(raw).hexdigest()==pin,key.upper()+"_PIN_MISMATCH")
    module=ModuleType(key)
    exec(compile(raw,key,"exec"),module.__dict__)
    return module


def guardian_must_hold(reader,state):
    try:
        with reader.locked_state(state):
            raise ValueError("R4_GUARDIAN_LOCK_NOT_HELD")
    except OSError as error:
        if error.winerror!=32:
            raise


def bound_record_pins(reader,stage,state,scope):
    guardian_must_hold(reader,state)
    reservation=scope["reservation"]
    require(reservation==str(stage.UUID(reservation)),"R4_RESERVATION_INVALID")
    records=tuple(reader.read(state/name) for name in
                  ("active.json",reservation+"-acquired.json",reservation+"-original.json"))
    released=reader.read(state/(reservation+"-released.json"),optional=True)
    identity={key:scope[key] for key in ("pid","callerPid","creationFiletime")}
    frame=(json.dumps(scope,separators=(",",":"))+"\n").encode()
    stage.prepare_message(frame,scope,identity,(*records,released is not None))
    guardian_must_hold(reader,state)
    return {name:sha256(raw).hexdigest() for name,raw in zip(("active","acquired","original"),records,strict=True)}


def collect(archive, message, fixture_root=None):
    """Native use is restricted to the canonical R4 state and the reserved UNC folder."""
    require(os.environ.get("COMPUTERNAME","").upper()=="DSG-SHARED","BN_WRONG_HOST")
    require(set(message)=={"scope","witness","staged","observedExclusiveGuard","nativeCommandVerified"}
            and message["observedExclusiveGuard"] is True and message["nativeCommandVerified"] is True,
            "BN_PARENT_EVIDENCE_REQUIRED")
    scope,child,staged=(message[key] for key in ("scope","witness","staged"))
    stage=load(archive,"stage")
    reader=load(archive,"reader")
    require(set(scope)==stage.FRAME_KEYS and scope["protocol"]=="BKL046_BN_PARENT_BARRIER_V1"
            and stage.HEX.fullmatch(scope["requestSha256"])
            and scope["reservation"]==str(stage.UUID(scope["reservation"]))
            and stage.re.fullmatch(r"[a-f0-9]{32}",scope["operation"]),"BN_BOUND_SCOPE_INVALID")
    if fixture_root is None:
        parent=load(archive,"parent")
        parent.verify_canonical()
        state=parent.COORDINATOR/"state"
        destination=ROOT/(scope["operation"]+"-"+scope["reservation"])
        raw=destination
        image,kind=PI_IMAGE,"observed-candidate"
    else:
        require(fixture_root.parent.resolve(strict=True)==FIXTURES.resolve(strict=True),"BN_LAB_REQUIRED")
        state=fixture_root/"state"
        destination=fixture_root/"staging"/(scope["operation"]+"-"+scope["reservation"])
        raw=destination/"pjsr-fixture"
        image,kind=WITNESS_IMAGE,"fixture"
    reader.regular(destination,directory=True)
    require(child["imageSha256"]==image and child["parentPid"]==scope["pid"]
            and type(child["exitCode"]) is int and child["exitCode"]==0
            and scope["pid"]!=child["pid"]
            and int(scope["creationFiletime"])<=int(child["creationFiletime"])<int(child["exitFiletime"]),
            "BN_ORIGINAL_CHILD_EXIT_MISMATCH")
    before=bound_record_pins(reader,stage,state,scope)

    normalizer=load(archive,"normalize")
    binder=normalizer.load(archive/"BKL046-BN-custodia-candidata-v595/riconcilia.py",normalizer.BINDER,"binder")
    classifier=normalizer.load(archive/"BKL046-BN-verifica-campioni-v593/verifica.py",normalizer.CLASSIFIER,"classifier")
    sealer=normalizer.load(archive/"BKL046-BN-XISF-R4-v607/sigilla.py",normalizer.SEALER,"sealer")
    read,decode=binder.read,classifier.decode
    require(set(staged)=={"admission-binding.json","capture-entry.js","matrix.json"},"BN_STAGED_INVENTORY")
    for name,pin in staged.items():
        require(sha256(read(destination/name,128<<10)).hexdigest()==pin,"BN_STAGED_FILE_CHANGED:"+name)
    matrix_raw=read(raw/"matrix.json",128<<10)
    require(sha256(matrix_raw).hexdigest()==normalizer.MATRIX,"BN_MATRIX_CHANGED")
    matrix=decode(matrix_raw)
    ready=decode(read(destination/"window-ready.json",8<<10))
    identity_keys=("pid","creationFiletime","imageSha256","parentPid")
    require(ready["scope"]==scope and ready["staged"]==staged
            and ready["child"]=={key:child[key] for key in identity_keys},"BN_WINDOW_READY_MISMATCH")
    if kind=="observed-candidate":
        require(ready["captureMode"]=="native" and Path(ready["folder"])==destination,"BN_NATIVE_CAPTURE_SCOPE_MISMATCH")
    ended=decode(read(destination/"window-exit.json",8<<10))
    fields=tuple(child) if kind=="observed-candidate" else ("pid","exitFiletime","exitCode")
    require(ended=={key:child[key] for key in fields},"BN_WINDOW_EXIT_MISMATCH")
    authority={"bindingSha256":staged["admission-binding.json"],"sourceSha256":staged["capture-entry.js"],
        "parent":{key:scope[key] for key in ("pid","creationFiletime")},
        "child":{key:child[key] for key in ("pid","creationFiletime")}}
    ctx,marker,rows,images,pins=normalizer.bridge(binder,decode,matrix,kind,authority,raw)
    for key in ("operation","reservation","requestSha256"):
        require(ctx[key]==scope[key],"BN_CUSTODY_SCOPE_MISMATCH")
    window=load(archive,"window").verify(archive,read,decode,scope,child,staged,raw,
                                       destination/"window-observed","windows-observer")
    if kind=="observed-candidate":
        require(window["session"]==ready["session"],"BN_SESSION_MISMATCH")

    output=destination/"verified-before-release"
    output.mkdir()
    items={"marker.json":binder.encode(marker)}
    items.update({name+".json":data for name,data in rows.items()})
    items.update({name+".xisf":data for name,data in images.items()})
    for name,data in items.items():
        with (output/name).open("xb") as file:
            file.write(data)
            file.flush()
            os.fsync(file.fileno())
    verifier=sealer.module("bn_xisf",sealer.pinned(archive,"xisf","BKL046-BN-XISF-v606/verifica-xisf.py"))
    runtime=verifier.load_runtime(archive/"BKL046-BN-XISF-v606/runtime")
    report=sealer.seal(binder,classifier.__dict__,matrix,ctx,output,verifier,runtime)
    require(report["verifiedXisfCount"]==report["completedCaseRecords"]==24,"BN_CUSTODY_INCOMPLETE")
    require(bound_record_pins(reader,stage,state,scope)==before,"BN_CUSTODY_R4_RECORDS_CHANGED")
    report.update(window=window,windowOriginalExit=child,rawSha256=pins,r4PreReleaseSha256=before,
                  parentPid=scope["pid"],parentCreationFiletime=scope["creationFiletime"],
                  requestSha256=scope["requestSha256"])
    receipt=destination/"custody-before-release.json"
    data=binder.encode(report)
    with receipt.open("xb") as file:
        file.write(data)
        file.flush()
        os.fsync(file.fileno())
    require(read(receipt,64<<10)==data,"BN_CUSTODY_REREAD_MISMATCH")
    return {**report,"archiveSha256":sha256(data).hexdigest()}


if __name__=="__main__":
    if len(sys.argv)!=4 or sys.argv[1]!="fixture":
        raise SystemExit("Only the isolated fixture is available as a command.")
    raw=sys.stdin.buffer.read(8193)
    require(0<len(raw)<=8192,"BN_PARENT_MESSAGE_SIZE")
    archive,fixture=map(Path,sys.argv[2:])
    message=load(archive,"reader").strict_object(raw)
    print(json.dumps(collect(archive,message,fixture)))
