"""Independent readback for a separately authorized IGAPS launcher context."""
from contextlib import ExitStack
from hashlib import sha256
import re

OPERATION = "BKL046_IGAPS_NATIVE_APERTURE_REPLAY_2003_001"
MANIFEST = "61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150"
INPUT_MANIFEST = "d1ef8fda6debe6ec011867077284c7b80d8f6e5203b402595fa61a00daed081f"
HEX = re.compile("[0-9a-f]{64}")
UUID4 = re.compile("[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}")
OUTPUT = ("operation", "requestId", "reservation", "subjectSha256", "admissionBindingSha256",
          "pid", "creationFiletime", "inputManifestSha256")


def need(condition, label):
    if not condition:
        raise ValueError(label)


class LeaseWitness:
    """Own independent OS observation handles for the life of a bound session."""

    def __init__(self, state, bound, collector, observers):
        self.state = state
        self.bound = dict(bound)
        self.collector = collector
        self.observers = observers
        b = self.bound
        need(b["operation"] == OPERATION and b["commonR4ManifestSha256"] == MANIFEST and
             b["inputManifestSha256"] == INPUT_MANIFEST, "IGAPS_LEASE_PROFILE")
        need(all(type(b[key]) is str and UUID4.fullmatch(b[key]) for key in
                 ("requestId", "reservation")), "IGAPS_LEASE_UUID")
        need(all(type(b[key]) is str and HEX.fullmatch(b[key]) for key in
                 ("subjectSha256","admissionBindingSha256","activeSha256","originalSha256")),
             "IGAPS_LEASE_DIGEST")
        pids = (b["operatorPid"], b["guardianPid"], b["pid"])
        need(len(set(pids))==3 and all(type(p) is int and 0<p<2**32 for p in pids),
             "IGAPS_LEASE_PROCESS_ROLES")
        need(type(b["creationFiletime"]) is str and
             re.fullmatch("[1-9][0-9]{14,19}", b["creationFiletime"]) is not None,
             "IGAPS_LEASE_FILETIME")
        self.stack = ExitStack()
        self.handles = {}
        self.failed = False
        self.first_snapshot = None
        try:
            self.handles = {p:self.stack.enter_context(observers.open(p)) for p in pids}
            self.check()
        except BaseException:
            self.close()
            raise

    def _check(self):
        b = self.bound
        before = self.observers.sample(self.handles)
        operator, guardian, original = (before[b[k]] for k in ("operatorPid","guardianPid","pid"))
        need(original["parentPid"]==guardian["parentPid"]==operator["pid"], "IGAPS_LEASE_PARENTAGE")
        need(str(original["creationFiletime"])==b["creationFiletime"], "IGAPS_LEASE_ORIGINAL_FILETIME")
        snapshots = self.collector.read_records(self.state,b["guardianPid"])
        active, acquired, parent = (v[0] for v in snapshots)
        need(active==acquired and sha256(active).hexdigest()==b["activeSha256"] and
             sha256(parent).hexdigest()==b["originalSha256"],"IGAPS_LEASE_RECORD_HASH")
        a = self.collector.record(active,self.collector.ACTIVE_FIELDS)
        need(a["protocol"]=="DSG_PI_SERIAL_V1" and a["milestone"]=="BKL-046" and
             a["operation"]==OPERATION and a["reservation"]==b["reservation"],
             "IGAPS_LEASE_RECORD_BINDING")
        p = self.collector.record(parent,{"pid","callerPid","creationFiletime"})
        need(all(type(v) is int for v in p.values()) and
             p==dict(pid=original["pid"],callerPid=operator["pid"],
                     creationFiletime=original["creationFiletime"]), "IGAPS_LEASE_ORIGINAL_RECORD")
        need(snapshots==self.collector.read_records(self.state,b["guardianPid"]) and
             before==self.observers.sample(self.handles), "IGAPS_LEASE_UNSTABLE")
        need(self.first_snapshot is None or snapshots==self.first_snapshot,
             "IGAPS_LEASE_RECORD_IDENTITY_CHANGED")
        self.first_snapshot = snapshots
        return {key:b[key] for key in OUTPUT}

    def check(self):
        need(not self.failed and bool(self.handles),"IGAPS_LEASE_SESSION_CLOSED_OR_FAILED")
        try:
            return self._check()
        except BaseException:
            self.failed=True
            raise

    def close(self):
        self.handles={}
        self.stack.close()

    def __enter__(self):
        return self

    def __exit__(self,*_):
        self.close()
