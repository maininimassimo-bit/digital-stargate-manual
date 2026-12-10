"""Verify guarded start, stopped readback and uncertain outcomes in an NTFS replica."""
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory


ROOT=Path(__file__).resolve().parent
API=runpy.run_path(str(ROOT/"avvia.py"))
OP=API["load"](API["HELPER"])
LAYOUT=API["load"](API["LAYOUT"])
COMMISSIONING="commissioning-fixture"
SERVICE="DSGDecamV4Arb"
APPROVED="receipt-dispatch-fixture"
SCOPE={"role":"arb","operation":"review","requestSha256":"a"*64,"approvalSha256":"b"*64}


def refuse(action,label):
    try:
        action()
    except ValueError as error:
        assert str(error)==label,str(error)
    else:
        raise AssertionError(label)


class Fixture:
    def __init__(self,phase):
        self.image=COMMISSIONING
        self.phase=phase
        self.checks=0
        self.states=[]
        self.changes=[]
        self.starts=0

    def read(self):
        state,pid=self.states.pop(0) if self.states else (1,0)
        return {"name":SERVICE,"account":"NT SERVICE\\"+SERVICE,"configuredType":16,"runtimeType":16,
                "startMode":3,"sidType":3,"state":state,"pid":pid,"winError":0,"serviceError":0,
                "imagePathSha256":API["digest"](self.image.encode())}

    def config(self,command):
        self.changes.append(command)
        self.image=command

    def guard(self):
        self.checks+=1
        if self.phase=="before" and self.checks==3 or self.phase=="after" and self.starts:
            raise ValueError("APPROVAL_DRIFT")

    def start(self):
        self.starts+=1
        self.states=[(2,0),(4,1234),(3,1234),(1,0)]

    def response(self):
        if self.phase=="empty":
            raise ValueError("RECEIPT_ABSENT")
        return b'{"fixture":true}'

    def run(self,journal,save):
        return API["activate"](journal,service=SERVICE,commissioning=API["digest"](COMMISSIONING.encode()),
              command=APPROVED,scope=SCOPE,observe=self.read,image=lambda:self.image,change=self.config,
              start=self.start,verify=self.guard,response=self.response,save=save,wait=lambda _:None)


if __name__=="__main__":
    owner,=sys.argv[1:]
    installer=runpy.run_path(str(ROOT/"installa.py"))
    release=OP["load"](OP["ACTIVATE"])
    scm=LAYOUT["helpers"]()
    services=scm["load"](scm["SCM"])
    actual=ROOT.parent/"BKL046-MARS-DECam-Custodia-Firme-R5-20261210/ruolo.py"
    API["read"](actual,"71b6bfb72319005af08cca483ea574ad9d084be3a5de02adbcf7fde1af54589b")
    guard=runpy.run_path(str(actual))
    for service,_,commissioning in guard["ROLES"].values():
        services["NAME"]=service
        with services["opened"]() as reader:
            assert API["ready"](OP["snapshot"](services,reader),service,commissioning)
    with TemporaryDirectory(prefix="decam-receipt-start-") as work:
        root=Path(work).resolve()
        save=release["durable"]
        success=Fixture("ok")
        path=root/"valid"
        receipt=success.run(path,save)
        assert receipt["serviceStopped"] and receipt["commissioningRestored"] and receipt["runningPidObserved"]==1234
        assert success.changes==[APPROVED,COMMISSIONING] and success.starts==1
        refuse(lambda:Fixture("ok").run(path,save),"DECAM_RECEIPT_ACTIVATION_ALREADY_USED")
        for mode,label in (("before","APPROVAL_DRIFT"),("after","APPROVAL_DRIFT"),("empty","RECEIPT_ABSENT")):
            case=Fixture(mode)
            journal=root/mode
            refuse(lambda:case.run(journal,save),label)
            record=json.loads((journal/"90-retained.json").read_bytes())
            expected=mode!="before"
            assert record["startCallEntered"] is expected and record["commissioningRestored"] is not expected
            assert case.starts==int(expected) and not (journal/"04-stopped.json").exists()
        package=Path(LAYOUT["HERE"])
        manifest=API["read"](package/"manifest-runtime.json",API["MANIFEST"])
        archive=API["read"](package/"receiver-runtime.zip",installer["ARCHIVE_PIN"])
        action=lambda api:installer["install"](root,manifest,archive,layout=LAYOUT,operations=OP,
                                               activation=api,owner=owner)
        refuse(lambda:action({**API,"ready":lambda *_:False}),
               "DECAM_RECEIPT_INSTALL_SERVICE_BASELINE DSGDecamV4Arb")
        residue=root/".receipt-r5-interrupted"
        residue.mkdir()
        refuse(lambda:action(API),"DECAM_RECEIPT_INSTALL_INSPECTION_REQUIRED")
        residue.rmdir()
        installed=action(API)
        assert installed["files"]==80 and len(installed["servicesVerifiedStopped"])==4
        assert (root/"receipt-r5"/"manifest.json").read_bytes()==manifest
        refuse(lambda:action(API),"DECAM_RECEIPT_PACKAGE_EXISTS")
    refuse(lambda:API["main"]("arb","a"*64),"DECAM_RECEIPT_ACTIVATION_ADMIN_CONTEXT")
    print(json.dumps({"actualCommissioningSnapshotsForFourServices":True,"actualNtfsJournal":True,
                      "simulatedReceiptAfterObservedStop":True,"originalImagePathRestored":True,
                      "cancelBeforeStartRestoresConfiguration":True,"uncertainOutcomeRetained":True,
                      "alreadyUsedJournalRefused":True,"ordinaryTokenRefusedAtEntry":True,
                      "installedInactiveReplicaFiles":installed["files"],
                      "badServiceBaselineAndInterruptedStageRefused":True,
                      "actualScmStart":False,"pixInsightStarted":False,"admissionRequested":False},indent=2))
