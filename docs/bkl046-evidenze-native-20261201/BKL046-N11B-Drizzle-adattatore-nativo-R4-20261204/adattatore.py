from copy import deepcopy
from pathlib import Path
import re
import runpy
import sys
from uuid import UUID


HERE = Path(__file__).resolve().parent
BASE = HERE.parent
REFERENCE = BASE / "DSG-Shared-BKL046-Drizzle-R4-evidence-0bf67a31294a" / "r4_drizzle.py"
REFERENCE_SHA = "7d03d89cd0c2f3198f562a129cc230cb2a76e3191a8a6cff7fb44630eb057f3f"
DQ_CODE = BASE / "BKL046-N11B-Drizzle-DQ-geometria-20261204" / "valuta.py"
DQ_SHA = "d24e2a178bae96b6b99f1f2104a79123f22be7da1553048fa13f65df6adbf294"
OPERATION = "BKL046_N11B_COMBINED_WITNESS_NATIVE_001"
MARS_V12 = "fe07f35f-ab77-430a-87b7-a529f2187768"
PIN = re.compile(r"[0-9a-f]{64}")
BUILD = 1719


def need(ok,message):
    if not ok:
        raise ValueError(message)


def load(runtime):
    from hashlib import sha256
    for path,binding in ((REFERENCE,REFERENCE_SHA),(DQ_CODE,DQ_SHA)):
        need(sha256(path.read_bytes()).hexdigest()==binding,"N11B_ADAPTER_DEPENDENCY")
    ref = runpy.run_path(str(REFERENCE))
    dq = runpy.run_path(str(DQ_CODE))
    sys.path.insert(0,str(runtime))
    import numpy as np

    return ref,dq,dq["load"](np),np


def admission(records, frame, stage, stage_pin, ref, q):
    decode,sha = q["decode"],ref["sha"]
    active,acquired,original = records
    r4 = ref["record"](active,decode,ref["ACTIVE_FIELDS"])
    own = ref["record"](original,decode,{"pid","callerPid","creationFiletime"})
    need(type(acquired) is bytes and acquired==active,"N11B_ACTIVE_ACQUIRED_DIFFER")
    need(r4["protocol"]=="DSG_PI_SERIAL_V1" and r4["milestone"]=="BKL-046" and r4["operation"]==OPERATION,
         "N11B_FOREIGN_ADMISSION")
    reservation = r4["reservation"]
    need(type(reservation) is str and re.fullmatch(r"[a-f0-9-]{36}",reservation) is not None
         and str(UUID(reservation))==reservation and UUID(reservation).version==4
         and reservation not in ref["RETIRED"]|{MARS_V12},"N11B_RESERVATION_SCOPE")
    need(all(ref["pid"](p) for p in (own["pid"],own["callerPid"],r4["coordinatorPid"]))
         and len({own["pid"],own["callerPid"],r4["coordinatorPid"]})==3
         and type(own["creationFiletime"]) is int and 0<own["creationFiletime"]<2**64,"N11B_ORIGINAL_PARENT")
    expected = dict(operation=OPERATION,reservation=reservation,manifestSha256=ref["R4_MANIFEST"],
                    pid=own["pid"],callerPid=own["callerPid"],creationFiletime=str(own["creationFiletime"]),
                    activeSha256=sha(active),originalSha256=sha(original))
    need(type(frame) is dict and ref["canonical"](frame)==ref["canonical"](expected),"N11B_R4_FRAME")
    need(type(stage_pin) is str and PIN.fullmatch(stage_pin) and sha(stage)==stage_pin,"N11B_STAGE_PIN")
    catalog = decode(stage)
    need(type(catalog) is dict and set(catalog)=={
        "schema","operation","build","pixInsightSha256","planSha256","entrySha256",
        "geometryArchiveSha256","dqArchiveSha256"
    } and catalog["schema"]=="BKL046_N11B_WITNESS_STAGE_V1" and catalog["operation"]==OPERATION
         and type(catalog["build"]) is int and catalog["build"]==BUILD
         and catalog["pixInsightSha256"]==ref["PIXINSIGHT_SHA"]
         and catalog["geometryArchiveSha256"]==q["GEOMETRY_ARCHIVE"]
         and catalog["dqArchiveSha256"]==q["DQ_ARCHIVE"]
         and all(type(catalog[k]) is str and PIN.fullmatch(catalog[k]) for k in ("planSha256","entrySha256")),
         "N11B_STAGE_SCOPE")
    return expected,catalog,r4,own


def numeric(raw, native_binding, q, numerical_context, np):
    packet = q["decode"](raw)
    need(type(packet) is dict and set(packet)=={
        "schema","mode","build","binding","geometryFixture","dqFixture","geometry","dq"
    } and packet["schema"]=="BKL046_N11B_COMBINED_WITNESS_CAPTURE_V1" and packet["mode"]=="NATIVE_CAPTURE"
         and type(packet["build"]) is int and packet["build"]==BUILD
         and packet["geometryFixture"]==q["GEOMETRY_PROTOCOL"] and packet["dqFixture"]==q["DQ_ARCHIVE"],
         "N11B_RECEIPT_SCOPE")
    need(type(packet["binding"]) is dict and packet["binding"]==native_binding,"N11B_RECEIPT_BINDING")
    phase = q["encode"](dict(schema="BKL046_DRIZZLE_PHASE_NUMERIC_V1",build=BUILD,
                             fixtureSha256=packet["geometryFixture"],frames=packet["geometry"]))
    phase_sha = q["digest"](phase)
    dq = q["encode"](dict(schema="BKL046_DQ_CONDITIONAL_NUMERIC_V1",build=BUILD,
                          fixtureSha256=packet["dqFixture"],geometryCaptureSha256=phase_sha,frames=packet["dq"]))
    result = q["assess"](phase,dq,(phase_sha,q["digest"](dq)),numerical_context,np)
    need(result["supportsDetectorCoordinateModel"],"N11B_DQ_UNSUPPORTED_FOR_SCIENCE")
    return result


def preclose(context, records, *, frame, stage, stage_pin, native, native_receipt, receipt_pin,
             session, launch_started, observed):
    """Check bound numeric evidence supplied by the R4 host. This function performs no UI or gate action."""
    ref,q,numerical_context,np = context
    expected,catalog,r4,own = admission(records,frame,stage,stage_pin,ref,q)
    process = ref["handle"](native,"ORIGINAL_HANDLE_RUNNING")
    need(process["pid"] not in (own["pid"],own["callerPid"],r4["coordinatorPid"])
         and native.get("originalHandleExitCode")==259 and native.get("popenExitAfter") is None
         and native.get("originalHandleExitFiletime")=="0" and type(session) is int and 0<session<2**32
         and type(native.get("session")) is int and native["session"]==session,"N11B_NATIVE_RUNNING")
    observed_ticks = ref["filetime"](observed)
    need(ref["filetime"](r4["startedUTC"])<=own["creationFiletime"]<=ref["filetime"](launch_started)
         <=ref["ticks"](process["creationFiletime"])<=observed_ticks,"N11B_LAUNCH_TIMES")
    need(type(receipt_pin) is str and PIN.fullmatch(receipt_pin)
         and ref["sha"](native_receipt)==receipt_pin,"N11B_RECEIPT_PIN")
    native_binding = dict(operation=OPERATION,reservation=expected["reservation"],**process,session=session,
                          manifestSha256=expected["manifestSha256"],planSha256=catalog["planSha256"],
                          entrySha256=catalog["entrySha256"],stageSha256=stage_pin)
    result = numeric(native_receipt,native_binding,q,numerical_context,np)
    bind = dict(frame=expected,receiptBinding=native_binding,receiptSha256=receipt_pin,
                launchStartedUtc=launch_started,observedUtc=observed)
    seal = ref["sha"](ref["canonical"](bind))
    ui = dict(operation=OPERATION,reservation=expected["reservation"],**process,session=session,
              sourceSha256=catalog["entrySha256"],bindingSha256=seal,receiptSha256=receipt_pin,
              outcome="SUCCESS",launchStartedUtc=launch_started)
    return dict(binding=bind,bindingSha256=seal,comparison=result,uiContext=ui,
                normalCloseAuthorized=False,normalCommonReleaseAuthorized=False)


def after_exit(context, pre, frozen_pre_pin, records, native_exit, terminal, stage):
    ref,q,numerical_context,np = context
    need(ref["sha"](ref["canonical"](pre))==frozen_pre_pin,"N11B_PRECLOSE_CHANGED")
    bind = pre["binding"]
    frame = bind["frame"]
    receipt = bind["receiptBinding"]
    admission(records,frame,stage,receipt["stageSha256"],ref,q)
    process = ref["handle"](native_exit,"ORIGINAL_HANDLE_EXIT_OBSERVED")
    need(all(receipt[key]==value for key,value in process.items())
         and type(native_exit.get("session")) is int and native_exit["session"]==receipt["session"],
         "N11B_NATIVE_IDENTITY_CHANGED")
    need(type(native_exit.get("originalHandleExitCode")) is int and type(native_exit.get("popenExitAfter")) is int
         and native_exit["originalHandleExitCode"]==native_exit["popenExitAfter"]==0
         and ref["ticks"](native_exit.get("originalHandleExitFiletime"))>=ref["filetime"](bind["observedUtc"]),
         "N11B_EXIT_NOT_PROVEN")
    need(ref["sha"](terminal)==bind["receiptSha256"],"N11B_RECEIPT_CHANGED_AFTER_EXIT")
    result = numeric(terminal,receipt,q,numerical_context,np)
    need(result==pre["comparison"],"N11B_NUMERICAL_VERDICT_CHANGED")
    return dict(schema="BKL046_N11B_R4_BOUND_NUMERICAL_V1",operation=OPERATION,reservation=frame["reservation"],
                receiptSha256=bind["receiptSha256"],precloseSha256=frozen_pre_pin,comparison=result,
                sameOriginalExitedZero=True,normalCloseVerifiedByThisAdapter=False,
                normalCommonReleaseAuthorized=False,scientificClosures=0)


def fixture(context, addressing):
    ref,q,numerical_context,np = context
    reserve = "c8715644-b8ae-4d18-823d-317e01801971"
    base_utc = "2026-12-04T10:00:00+00:00"
    started = "2026-12-04T10:00:02+00:00"
    observed = "2026-12-04T10:00:04+00:00"
    base = ref["filetime"](base_utc)
    active = q["encode"](dict(protocol="DSG_PI_SERIAL_V1",milestone="BKL-046",operation=OPERATION,
                              reservation=reserve,coordinatorPid=123,startedUTC=base_utc))
    original = q["encode"](dict(pid=124,callerPid=125,creationFiletime=base+10_000_000))
    frame = dict(operation=OPERATION,reservation=reserve,manifestSha256=ref["R4_MANIFEST"],pid=124,callerPid=125,
                 creationFiletime=str(base+10_000_000),activeSha256=ref["sha"](active),originalSha256=ref["sha"](original))
    stage = q["encode"](dict(schema="BKL046_N11B_WITNESS_STAGE_V1",operation=OPERATION,build=BUILD,
                             pixInsightSha256=ref["PIXINSIGHT_SHA"],planSha256="a"*64,entrySha256="b"*64,
                             geometryArchiveSha256=q["GEOMETRY_ARCHIVE"],dqArchiveSha256=q["DQ_ARCHIVE"]))
    native = dict(schema=ref["HANDLE_SCHEMA"],state="ORIGINAL_HANDLE_RUNNING",sameOriginalPopenAndHandle=True,
                  nativeProfileIdentityObserved=True,imageSha256=ref["PIXINSIGHT_SHA"],pid=126,session=2,
                  creationFiletime=str(base+30_000_000),originalHandleClosedByCollector=False,
                  processSignalsSent=0,freshPidQueriesAfterPin=0,originalHandleExitCode=259,popenExitAfter=None,
                  originalHandleExitFiletime="0")
    native_binding = dict(operation=OPERATION,reservation=reserve,pid=126,session=2,
                          imageSha256=ref["PIXINSIGHT_SHA"],creationFiletime=native["creationFiletime"],
                          manifestSha256=ref["R4_MANIFEST"],planSha256="a"*64,entrySha256="b"*64,stageSha256=ref["sha"](stage))
    source,dq = q["mock"](numerical_context,np,[(0.,0.),(-.25,-.25)],[(-2,1),(3,-1)],[1,1],[addressing]*2)
    raw = q["encode"](dict(schema="BKL046_N11B_COMBINED_WITNESS_CAPTURE_V1",mode="NATIVE_CAPTURE",
                           build=BUILD,binding=native_binding,geometryFixture=q["GEOMETRY_PROTOCOL"],
                           dqFixture=q["DQ_ARCHIVE"],geometry=q["decode"](source)["frames"],dq=dq["frames"]))
    exit = dict(native,state="ORIGINAL_HANDLE_EXIT_OBSERVED",originalHandleExitCode=0,popenExitAfter=0,
                originalHandleExitFiletime=str(base+50_000_000))
    return (active,active,original),dict(frame=frame,stage=stage,stage_pin=ref["sha"](stage),native=native,
                  native_receipt=raw,receipt_pin=ref["sha"](raw),session=2,launch_started=started,observed=observed),exit


def self_test(context):
    ref,q,_,_ = context
    records,kwargs,exit = fixture(context,"detector")
    pre = preclose(context,records,**kwargs)
    seal = ref["sha"](ref["canonical"](pre))
    terminal = kwargs["native_receipt"]
    after = after_exit(context,pre,seal,records,exit,terminal,kwargs["stage"])
    tests = []

    def rejects(name, expected, method, *args, **kw):
        try:
            method(*args,**kw)
        except ValueError as error:
            need(str(error)==expected,str(error))
            tests.append(dict(case=name,error=expected))
        else:
            raise ValueError(f"N11B_FAILED_REJECTION:{name}")

    packet = q["decode"](terminal)
    replica = q["encode"](dict(packet,mode="REPLICA"))
    other_session = q["encode"](dict(packet,binding=dict(packet["binding"],session=1)))
    old = q["encode"](dict(q["decode"](records[0]),reservation=MARS_V12))
    wrong_records = (old,old,records[2])
    rejects("heldMarsReservation","N11B_RESERVATION_SCOPE",preclose,context,wrong_records,**kwargs)
    rejects("replicaReceipt","N11B_RECEIPT_SCOPE",preclose,context,records,
            **dict(kwargs,native_receipt=replica,receipt_pin=ref["sha"](replica)))
    rejects("receiptOtherSession","N11B_RECEIPT_BINDING",preclose,context,records,
            **dict(kwargs,native_receipt=other_session,receipt_pin=ref["sha"](other_session)))
    rejects("wrongOriginalFrame","N11B_R4_FRAME",preclose,context,records,
            **dict(kwargs,frame=dict(kwargs["frame"],pid=777)))
    rejects("differentStagePin","N11B_STAGE_PIN",preclose,context,records,**dict(kwargs,stage_pin="c"*64))
    rejects("differentReceiptPin","N11B_RECEIPT_PIN",preclose,context,records,**dict(kwargs,receipt_pin="c"*64))
    rejects("wrongObservedSession","N11B_NATIVE_RUNNING",preclose,context,records,**dict(kwargs,session=1))
    records_ref,kwargs_ref,_ = fixture(context,"reference")
    rejects("referenceAddressing","N11B_DQ_UNSUPPORTED_FOR_SCIENCE",preclose,context,records_ref,**kwargs_ref)
    rejects("differentExitPid","N11B_NATIVE_IDENTITY_CHANGED",after_exit,context,pre,seal,records,
            dict(exit,pid=127),terminal,kwargs["stage"])
    rejects("differentExitCreationTime","N11B_NATIVE_IDENTITY_CHANGED",after_exit,context,pre,seal,records,
            dict(exit,creationFiletime=str(int(exit["creationFiletime"])+1)),terminal,kwargs["stage"])
    rejects("nonzeroExit","N11B_EXIT_NOT_PROVEN",after_exit,context,pre,seal,records,
            dict(exit,originalHandleExitCode=1,popenExitAfter=1),terminal,kwargs["stage"])
    rejects("exitBeforeObservation","N11B_EXIT_NOT_PROVEN",after_exit,context,pre,seal,records,
            dict(exit,originalHandleExitFiletime=exit["creationFiletime"]),terminal,kwargs["stage"])
    rejects("terminalAltered","N11B_RECEIPT_CHANGED_AFTER_EXIT",after_exit,context,pre,seal,records,exit,
            terminal+b" ",kwargs["stage"])
    altered = deepcopy(pre)
    altered["comparison"]["addressing"] = "reference"
    rejects("precloseComparisonAltered","N11B_PRECLOSE_CHANGED",after_exit,context,altered,seal,records,exit,
            terminal,kwargs["stage"])
    return dict(schema="BKL046_N11B_R4_ADAPTER_REHEARSAL_V1",accepted=after,rejected=tests,
                inputsSynthetic=True,nativeExecutions=0,admissionRequested=False)


def main():
    runtime,out = sys.argv[1:]
    context = load(runtime)
    result = self_test(context)
    data = context[1]["encode"](result)
    with Path(out).open("xb") as file:
        file.write(data)
    need(Path(out).read_bytes()==data,"N11B_REPORT_READBACK")
    print(f"1 synthetic positive, {len(result['rejected'])} negatives")


if __name__=="__main__":
    main()