from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET


HERE = Path(__file__).resolve().parent
BASE = HERE.parent
ADAPTER = BASE / "BKL046-N11B-Drizzle-adattatore-nativo-R4-20261204" / "adattatore.py"
ADAPTER_PIN = "30562ab0fc7336fa2daee8eb952898a542f3f12044c7e8baa6fbb925df654084"
JOINT = BASE / "BKL046-N11B-Drizzle-cattura-testimoni-20261204" / "collauda.py"
JOINT_PIN = "bfb7e0590ae1afbda14324e4778f593d7763fa4e84c7b47dfc882db43b435b55"
CANONICAL = Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1")
BUILD = 1719


def need(ok,message):
    if not ok:
        raise ValueError(message)


def load(runtime):
    from hashlib import sha256
    for path,binding in ((ADAPTER,ADAPTER_PIN),(JOINT,JOINT_PIN)):
        need(sha256(path.read_bytes()).hexdigest()==binding,"PACKAGE_DEPENDENCY")
    adapter = runpy.run_path(str(ADAPTER))
    joint = runpy.run_path(str(JOINT))
    return adapter,joint,adapter["load"](runtime)


def prepare(stage, manifest, state, libraries, *, test_only, activation):
    """Render a candidate without invoking PixInsight or creating a ticket."""
    adapter,joint,context = libraries
    ref,q,numeric,_ = context
    need(stage.drive=="O:" and stage==stage.resolve(strict=True) and stage.is_dir()
         and not any(stage.iterdir()),"PACKAGE_EMPTY_STAGE")
    need(type(test_only) is bool,"PACKAGE_MODE")
    if test_only:
        need(state.parent==stage and state.name=="state","PACKAGE_REPLICA_STATE")
    else:
        need(manifest==CANONICAL/"MANIFEST-R4.json" and state==CANONICAL/"state","PACKAGE_CANONICAL_R4")
    q["read"](manifest,ref["R4_MANIFEST"])
    import re
    from uuid import UUID
    need(type(activation) is dict and set(activation)=={"reservation","activeSha256","originalSha256"}
         and type(activation["reservation"]) is str and re.fullmatch(r"[a-f0-9-]{36}",activation["reservation"])
         and str(UUID(activation["reservation"]))==activation["reservation"]
         and UUID(activation["reservation"]).version==4 and activation["reservation"]!=adapter["MARS_V12"]
         and all(type(activation[key]) is str and re.fullmatch(r"[0-9a-f]{64}",activation[key])
                 for key in ("activeSha256","originalSha256")), "PACKAGE_ACTIVATION_SCOPE")
    ET.register_namespace("", "http://www.pixinsight.com/xdrz")
    ET.register_namespace("xsi", "http://www.w3.org/2001/XMLSchema-instance")
    phase_assets,dq_assets = joint["read_families"](q)
    g_original,g_staged,g = joint["stage_family"](stage/"geometry",phase_assets,q["digest"],ET)
    d_original,d_staged,d = joint["stage_family"](stage/"dq",dq_assets,q["digest"],ET)
    operations = []
    for scale in (1,2):
        x,y = numeric[0]["probes"](scale)
        operations.append(dict(family="geometry",scale=scale,variant="unmasked",x=x,y=y,rejection=False,
                               inputs=[g["reference.xdrz"],g["shifted.xdrz"]]))
    for scale in (1,2):
        x,y = q["dq_probes"](scale)
        for kind in q["KINDS"]:
            operations.append(dict(family="dq",scale=scale,variant=kind,x=x,y=y,rejection=kind!="unmasked",
                                   inputs=[d["reference.xdrz"],d[f"shifted-{kind}.xdrz"]]))
    plan = dict(build=BUILD,operation=adapter["OPERATION"],activation=activation,operations=operations,assets=g_staged|d_staged,
                geometryArchive=q["GEOMETRY_ARCHIVE"],geometryFixture=q["GEOMETRY_PROTOCOL"],dqFixture=q["DQ_ARCHIVE"],
                originalAssets={"geometry":g_original,"dq":d_original},
                output=(stage/"receipt.json").as_posix())
    plan_raw = q["encode"](plan)
    joint["write_once"](stage/"plan.json",plan_raw)
    paths = dict(plan=(stage/"plan.json").as_posix(),entry=(stage/"entry.js").as_posix(),
                 stage=(stage/"stage-manifest.json").as_posix(),ticket=(stage/"ticket.json").as_posix(),
                 manifest=manifest.as_posix(),state=state.as_posix(),testOnly=test_only)
    template = (HERE/"cattura.js").read_bytes()
    need(template.count(b"__BOUND_PLAN__")==1,"PACKAGE_ENTRY_TEMPLATE")
    entry = template.replace(b"__BOUND_PLAN__",q["encode"](paths))
    joint["write_once"](stage/"entry.js",entry)
    catalog = q["encode"](dict(schema="BKL046_N11B_WITNESS_STAGE_V1",operation=adapter["OPERATION"],build=BUILD,
                               pixInsightSha256=ref["PIXINSIGHT_SHA"],planSha256=q["digest"](plan_raw),
                               entrySha256=q["digest"](entry),geometryArchiveSha256=q["GEOMETRY_ARCHIVE"],
                               dqArchiveSha256=q["DQ_ARCHIVE"]))
    joint["write_once"](stage/"stage-manifest.json",catalog)
    return plan,catalog


def ticket(adapter, context, records, trusted_frame, stage, stage_pin, native, *, mode):
    """Issue only within an already bound launcher. The caller must attest the frame and handle."""
    ref,q,_,_ = context
    need(mode in ("REPLICA","NATIVE_CAPTURE"),"PACKAGE_TICKET_MODE")
    expect,catalog,r4,own = adapter["admission"](records,trusted_frame,stage,stage_pin,ref,q)
    child = ref["handle"](native,"ORIGINAL_HANDLE_RUNNING")
    session = native.get("session")
    need(type(session) is int and session>0 and child["pid"] not in (own["pid"],own["callerPid"],r4["coordinatorPid"])
         and native.get("originalHandleExitCode")==259 and native.get("popenExitAfter") is None
         and native.get("originalHandleExitFiletime")=="0"
         and ref["filetime"](r4["startedUTC"])<=own["creationFiletime"]<=ref["ticks"](child["creationFiletime"]),
         "PACKAGE_TICKET_NATIVE")
    scope = dict(operation=adapter["OPERATION"],reservation=expect["reservation"],**child,session=session,
                 manifestSha256=expect["manifestSha256"],planSha256=catalog["planSha256"],
                 entrySha256=catalog["entrySha256"],stageSha256=stage_pin)
    return dict(schema="BKL046_N11B_RUNTIME_TICKET_V1",mode=mode,binding=scope,
                activeSha256=expect["activeSha256"],originalSha256=expect["originalSha256"],
                originalParent=dict(pid=own["pid"],callerPid=own["callerPid"],creationFiletime=str(own["creationFiletime"])))


def fixture(stage, manifest, libraries):
    adapter,joint,context = libraries
    ref,q,_,_ = context
    pinned_manifest=stage.parent/"manifest-fixture.json"
    joint["write_once"](pinned_manifest,q["read"](manifest,ref["R4_MANIFEST"]))
    state = stage/"state"
    records,kwargs,exit = adapter["fixture"](context,"detector")
    frame = kwargs["frame"]
    pin = "134407791390663561"
    base_utc="2026-12-03T00:00:00+00:00"
    native = dict(kwargs["native"],creationFiletime=str(int(pin)+10_000_000))
    active = q["encode"](dict(q["decode"](records[0]),startedUTC=base_utc))
    original = q["encode"](dict(q["decode"](records[2]),creationFiletime=int(pin)))
    frame.update(creationFiletime=pin,activeSha256=q["digest"](active),originalSha256=q["digest"](original))
    activation = dict(reservation=frame["reservation"],activeSha256=frame["activeSha256"],
                      originalSha256=frame["originalSha256"])
    plan,catalog = prepare(stage,pinned_manifest,state,libraries,test_only=True,activation=activation)
    state.mkdir()
    for leaf,raw in (("active.json",active),(f"{frame['reservation']}-acquired.json",active),
                     (f"{frame['reservation']}-original.json",original)):
        joint["write_once"](state/leaf,raw)
    issue = ticket(adapter,context,(active,active,original),frame,catalog,q["digest"](catalog),native,mode="REPLICA")
    joint["write_once"](stage/"ticket.json",q["encode"](issue))
    fake_packet = q["decode"](kwargs["native_receipt"])
    joint["write_once"](stage/"frames.json",q["encode"](fake_packet["geometry"]+fake_packet["dq"]))
    return issue,plan,(active,active,original),frame,native


def main():
    node,runtime,manifest,scratch,out = map(Path,sys.argv[1:])
    libraries=load(runtime)
    adapter,joint,context = libraries
    ref,q,numeric,np = context
    rejects=("absentTicket","ticketAtDeadline","registryChangedWhileWaiting","wrongTicketMode","oldReservation","alteredEntry","changedOriginals",
             "otherFiletimeWithPinnedBytes","alteredAsset","gateChangedDuringIntegration","gateChangedWhileShowing")
    with tempfile.TemporaryDirectory(prefix="bkl046-n11b-stage-",dir=scratch) as root:
        stage=Path(root)/"stage"
        stage.mkdir()
        issue,plan,records,frame,native=fixture(stage,manifest,libraries)
        raw_before = (stage/"ticket.json").read_bytes()
        console_rejects=("logCollision","sealCollision","logUnavailable","emptyLog","oversizedLog",
                         "alteredLogOnWrite","gateChangedOnLogWrite","sealCollisionOnWrite")
        for scenario in (*rejects,*console_rejects,"ticketDelayed","success"):
            run=subprocess.run([node,str(HERE/"simula.cjs"),str(stage),scenario],capture_output=True,timeout=18)
            need(run.returncode==0,f"{scenario}: {run.stderr.decode(errors='replace')}")
            if scenario!="success":
                for leaf in ("receipt.json","console.bin","console-evidence.json"):
                    file=stage/leaf
                    if file.exists():
                        file.unlink()
        log=(stage/"console.bin").read_bytes()
        visual = runpy.run_path(str(HERE/"codice.py"))
        expected = visual["derive"](issue["binding"]["reservation"],issue["binding"]["entrySha256"],
                                    q["digest"]((stage/"receipt.json").read_bytes()))
        visual["verify"](log, (expected,), expected)
        seal=q["decode"]((stage/"console-evidence.json").read_bytes())
        need(seal["binding"]==issue["binding"] and seal["mode"]=="REPLICA"
             and seal["transcriptBytes"]==len(log) and seal["transcriptSha256"]==q["digest"](log)
             and seal["receiptSha256"]==q["digest"]((stage/"receipt.json").read_bytes()),"PACKAGE_CONSOLE_SEAL")
        raw = (stage/"receipt.json").read_bytes()
        packet=q["decode"](raw)
        need(packet["mode"]=="REPLICA" and packet["binding"]==issue["binding"],"PACKAGE_RECEIPT_SCOPE")
        need((stage/"ticket.json").read_bytes()==raw_before,"PACKAGE_TICKET_READBACK")
        try:
            adapter["numeric"](raw,issue["binding"],q,numeric,np)
        except ValueError as error:
            need(str(error)=="N11B_RECEIPT_SCOPE",str(error))
        else:
            raise ValueError("PACKAGE_REPLICA_AS_NATIVE")
        # Translate only the test packet after proving it cannot enter the native adapter as emitted.
        format_probe=q["encode"](dict(packet,mode="NATIVE_CAPTURE"))
        classified=adapter["numeric"](format_probe,issue["binding"],q,numeric,np)
        need(classified["supportsDetectorCoordinateModel"],"PACKAGE_NUMERIC_PIPELINE")
        need(all(q["digest"](Path(file).read_bytes())==binding for file,binding in plan["assets"].items()),
             "PACKAGE_ASSET_READBACK")
        candidate = Path(root)/"candidate"
        candidate.mkdir()
        native_plan,native_catalog = prepare(candidate,manifest,CANONICAL/"state",libraries,test_only=False,activation=plan["activation"])
        need(not (candidate/"ticket.json").exists() and not (candidate/"receipt.json").exists()
             and not (candidate/"frames.json").exists(),"PACKAGE_PREMATURE_NATIVE_OUTPUT")
        need(q["decode"](native_catalog)["entrySha256"]==q["digest"]((candidate/"entry.js").read_bytes())
             and len(native_plan["operations"])==8,"PACKAGE_NATIVE_STAGE_READBACK")
        report = dict(schema="BKL046_N11B_STAGE_TICKET_REHEARSAL_V1",requiredCoordinatorManifest=ref["R4_MANIFEST"],
                      scenarioCount=len(rejects)+len(console_rejects)+2,refused=list(rejects+console_rejects),simulatedIntegrations=16,
                      stagedAssets=len(plan["assets"]),readbackVerified=True,replicaLabelRejectedByNativeAdapter=True,
                      formatCheckAddressing=classified["addressing"],templateSha256=q["digest"]((HERE/"cattura.js").read_bytes()),
                      consoleSealReadbackVerified=True,nativeConsoleTranscriptObserved=False,nativeCandidateRenderedWithoutTicket=True,waitBoundSeconds=15,terminalMarkerReread=True,consoleShownOnlyAfterBoundTicket=True,nativeExecutions=0,canonicalAdmission=False)
    joint["write_once"](out,q["encode"](report))
    print(f"{report['simulatedIntegrations']} simulated integrations, {len(report['refused'])} refusal cases")


if __name__=="__main__":
    main()