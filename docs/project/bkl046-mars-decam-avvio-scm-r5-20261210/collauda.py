from hashlib import sha256
import json
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory


ROOT = Path(__file__).parent
API = runpy.run_path(str(ROOT/"avvia-scm.py"))
INSTALLER = runpy.run_path(str(API["INSTALLER"]))
SCM = runpy.run_path(str(INSTALLER["SCM"]))
digest = lambda value:sha256(value.encode()).hexdigest()


class Fixture:
    def __init__(self, mode):
        self.mode = mode
        self.original = "commissioning"
        self.desired = "r5 dispatcher"
        self.image = self.original
        self.state = 1
        self.pid = 0
        self.error = 0
        self.elapsed = 0
        self.preflights = 0
        self.calls = []
        self.context = {"command":self.desired, "commissioningPin":digest(self.original),
                        "jobSha256":"a"*64,"dispatcherSha256":"b"*64,"handoffSha256":"c"*64}

    def observe(self):
        return {"name":SCM["NAME"],"account":SCM["ACCOUNT"],"configuredType":16,"runtimeType":16,
                "startMode":3,"sidType":3,"state":self.state,"pid":self.pid,
                "serviceError":self.error,"imagePathSha256":digest(self.image)}

    def configure(self, desired):
        self.calls.append("configure")
        self.image = desired

    def start(self):
        self.calls.append("start")
        if self.mode == "start-error":
            self.state = 2
            raise OSError("Uncertain Win32 return")
        self.state = 2

    def verify(self):
        self.preflights += 1
        if self.mode == "prior-drift" and self.preflights == 3:
            raise ValueError("LEASE_DRIFT")
        if self.mode == "running-drift" and self.preflights == 4:
            raise ValueError("LEASE_DRIFT")

    def delay(self, elapsed):
        self.elapsed += elapsed
        if self.mode == "healthy":
            self.state = 4
            self.pid = 1234

    def run(self, folder):
        return API["activate"](folder,self.context,observe=self.observe,read_image=lambda:self.image,
                               set_image=self.configure,start=self.start,verify=self.verify,
                               verify_running=SCM["verify"],clock=lambda:self.elapsed,delay=self.delay)


def refuse(expectation, call):
    try:
        call()
    except (ValueError,OSError) as error:
        assert expectation in str(error),str(error)
    else:
        raise AssertionError(expectation)


def main():
    with SCM["opened"]() as service, TemporaryDirectory(prefix="decam-r5-start-") as work:
        initial = INSTALLER["commissioning"](SCM,service)
        root = Path(work)
        normal = Fixture("healthy")
        observed = normal.run(root/"ok")
        assert observed["pid"] == 1234
        assert normal.calls == ["configure","start"]
        assert json.loads((root/"ok"/"04-running.json").read_bytes()) == observed
        assert (root/"ok"/"03-entering-start.json").is_file()
        second = Fixture("healthy")
        try:
            second.run(root/"ok")
        except FileExistsError:
            pass
        else:
            raise AssertionError("Repeated journal accepted")
        assert not second.calls
        for mode, reason, calls in (("prior-drift","LEASE_DRIFT",["configure","configure"]),
                                    ("running-drift","LEASE_DRIFT",["configure","start"]),
                                    ("start-error","Uncertain Win32",["configure","start"]),
                                    ("timeout","RUNNING_NOT_CONFIRMED",["configure","start"])):
            case = Fixture(mode)
            folder = root/mode
            refuse(reason,lambda:case.run(folder))
            assert case.calls == calls
            retained = json.loads((folder/"90-retained.json").read_bytes())
            assert retained["inspectBeforeRetry"] is True
            assert retained["startCallEntered"] == (mode!="prior-drift")
            assert retained["commissioningRestored"] == (mode=="prior-drift")
            assert not (folder/"04-running.json").exists()
        refuse("ADMIN_CONTEXT",lambda:API["main"]("a"*64,"b"*64,root/"unused-gh.exe"))
        assert SCM["snapshot"](service)==initial
    print(json.dumps({"actualCommissioningServiceObservedUnchanged":True,
                      "simulatedStartAndConfigCalls":True,"successWaitedForRunning":True,
                      "duplicateAttemptRefused":True,"preStartLeaseDriftRestoredCommissioning":True,
                      "afterStartDriftAndTimeoutRetained":True,"uncertainStartReturnRetained":True,
                      "ordinaryTokenRefused":True,"serviceStarted":False,
                      "admissionRequested":False,"pixInsightStarted":False},indent=2))


if __name__ == "__main__":
    main()
