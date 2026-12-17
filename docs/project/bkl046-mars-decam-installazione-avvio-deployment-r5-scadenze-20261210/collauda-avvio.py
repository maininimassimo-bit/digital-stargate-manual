"""Exercise one-shot activation, commissioning restoration and uncertainty on NTFS."""
from contextlib import ExitStack
import json
from pathlib import Path
import runpy
import tempfile


ROOT=Path(__file__).resolve().parent
API=runpy.run_path(str(ROOT/"avvia-deployment.py"))
STATE=API["load"](API["ACTIVATE"])
TOOLS=API["load"](API["INSTALLER"])
SCM=TOOLS["load"](TOOLS["SCM"])
ACCESS=TOOLS["load"](TOOLS["ACCESS"])
SCM["NAME"]=API["SERVICE"]
hash=API["digest"]


class Machine:
    def __init__(self,before,mode):
        self.before=before
        self.mode=mode
        self.image="initial"
        self.states=[]
        self.changes=[]
        self.starts=0
        self.checks=0

    def observe(self):
        row={**self.before,"imagePathSha256":hash(self.image.encode())}
        if self.states:
            state,pid=self.states.pop(0)
            row.update(state=state,pid=pid)
        return row

    def read_image(self):
        return self.image

    def set_image(self,value):
        self.changes.append(value)
        self.image=value

    def start(self):
        self.starts+=1
        if self.mode=="uncertain":
            raise ValueError("START_UNCERTAIN")
        if self.mode=="pid-drift":
            self.states=[(4,2000),(4,2001)]
        else:
            self.states=[(2,0),(4,2000),(3,2000),(1,0)]

    def verify(self):
        self.checks+=1
        if self.mode=="preflight" and self.checks==3:
            raise ValueError("CHECK_REFUSED")

    def response(self):
        if self.mode=="empty":
            raise ValueError("NO_RESPONSE")
        return b'{"fixture":true}'


def refuse(action,label):
    try:
        action()
    except ValueError as error:
        assert str(error)==label,str(error)
    else:
        raise AssertionError(label)


if __name__=="__main__":
    with ExitStack() as stack:
        actual=stack.enter_context(SCM["opened"]())
        observed=API["snapshot"](SCM,actual)
        API["commissioning"](observed)
        root=Path(stack.enter_context(tempfile.TemporaryDirectory(prefix="decam-deployment-activation-")))
        for relative,data in TOOLS["material"]().items():
            TOOLS["write_once"](root/relative,data)
        installed=root/"runtime"
        controller=API["verify_runtime"](installed)
        controller["component"](controller["CONTROL"])
        historical=ROOT.parent/"BKL046-MARS-DECam-Dispatch-Deployment-R5-20261210"/"dispatcher.py"
        entry=installed/API["DISPATCH"][0]
        current=entry.read_bytes()
        try:
            entry.write_bytes(historical.read_bytes())
            refuse(lambda:API["verify_runtime"](installed),"DECAM_DEPLOYMENT_START_DEPENDENCY_PIN")
            entry.write_bytes(current+b"# drift\n")
            refuse(lambda:API["verify_runtime"](installed),"DECAM_DEPLOYMENT_START_DEPENDENCY_PIN")
        finally:
            entry.write_bytes(current)
        controller=API["verify_runtime"](installed)
        # The simulation uses a synthetic commissioning command. The real SCM snapshot is read only.
        API["run_once"].__globals__["COMMISSIONING"]=hash(b"initial")
        before={**observed,"imagePathSha256":hash(b"initial")}
        raw=b'{"schema":"fixture"}'
        request_pin=hash(raw)
        policy_pin="a"*64
        command=controller["image_path"](request_pin,policy_pin)
        context={"command":command,"requestSha256":request_pin,"policySha256":policy_pin}

        def run(mode,folder):
            mock=Machine(before,mode)
            call=lambda:API["run_once"](folder,context,observe=mock.observe,read_image=mock.read_image,
                set_image=mock.set_image,start=mock.start,verify=mock.verify,response=mock.response,
                save=STATE["durable"],delay=lambda _:None)
            return mock,call

        folder=root/"ok"
        mock,call=run("ok",folder)
        receipt,response=call()
        assert mock.starts==1 and mock.changes==[command,"initial"]
        assert receipt["serviceStopped"] and receipt["responseSha256"]==hash(response)
        assert [leaf.name for leaf in sorted(folder.iterdir())]==["01-intent.json","02-prepare-start.json",
                                                                "03-response.json","04-stopped.json"]
        refuse(call,"DECAM_DEPLOYMENT_START_ONCE")
        assert mock.starts==1
        for mode,label in (("uncertain","START_UNCERTAIN"),("empty","NO_RESPONSE"),
                           ("pid-drift","DECAM_DEPLOYMENT_START_PID_DRIFT"),("preflight","CHECK_REFUSED")):
            folder=root/mode
            item,action=run(mode,folder)
            refuse(action,label)
            recovery=json.loads((folder/"90-retained.json").read_bytes())
            assert recovery["startCallEntered"]==(mode!="preflight")
            assert recovery["commissioningRestored"]==(mode=="preflight")
            assert item.image==("initial" if mode=="preflight" else command)
            assert not (folder/"04-stopped.json").exists()
        with API["lock"](root/"activation.lock",ACCESS):
            try:
                with API["lock"](root/"activation.lock",ACCESS):
                    raise AssertionError("Unexpected second holder")
            except OSError as error:
                assert error.winerror==32
        with API["lock"](root/"activation.lock",ACCESS):
            pass
        stable=controller["component"](controller["CONTROL"])["stable"]
        leaf,facts=API["stage_request"](root,raw,request_pin,stable)
        assert stable(leaf,131072)==facts
        refuse(lambda:API["stage_request"](root,raw,request_pin,stable),"DECAM_DEPLOYMENT_START_REQUEST_EXISTS")
        refuse(lambda:API["run_protected"](raw,policy_pin),"DECAM_DEPLOYMENT_START_ADMIN_CONTEXT")
        assert API["snapshot"](SCM,actual)==observed
    print(json.dumps(dict(actualNtfsJournal=True,actualExclusiveWin32Lock=True,actualScmReadOnly=True,
                          installedRuntimeVerified=True, historicalAndAlteredDispatchersRefused=True,
                          stoppedResponseRestoresCommissioning=True,replayRefused=True,
                          serviceConfigurationRetainedOnUncertainty=True,pidDriftRefused=True,
                          absentResponseRefused=True,preStartFailureRestoresCommissioning=True,
                          actualScmStarted=False,productionPolicyChanged=False,
                          canonicalAdmissionRequested=False,pixInsightStarted=False),indent=2))
