"""Connect authenticated byte pins to independently observed NTFS identities."""
from pathlib import Path
import re

from custodia_output import ARTIFACTS, FIELDS, SCOPE, identity, need

class ArtifactIdentityLedger:
    def __init__(self,directory,*,scope,invocations,assert_live):
        self._root=Path(directory)
        need(self._root.is_absolute() and self._root.drive.upper()=="O:" and
             self._root.name==scope["reservation"] and self._root.resolve(strict=True)==self._root and
             set(scope)==SCOPE and set(invocations)==set(FIELDS),"DECAM_IDENTITY_LEDGER_SCOPE")
        self._scope=dict(scope)
        self._slots=dict(invocations)
        self._live=assert_live
        self._directories={p:identity(p,directory=True) for p in (self._root,*self._root.parents)}
        self._early={}
        self._final={}

    def _guard(self,slot):
        field=slot["field"]
        need(field in FIELDS and slot["invocation"]==self._slots[field] and
             all(type(slot.get(k)) is type(v) and slot[k]==v for k,v in self._scope.items()),
             "DECAM_IDENTITY_LEDGER_SCOPE")
        need(self._live(slot) is True,"DECAM_IDENTITY_LEDGER_ADMISSION")
        need(all(identity(p,directory=True)==old for p,old in self._directories.items()),
             "DECAM_IDENTITY_LEDGER_DIRECTORY")

    def _observe(self,field,name,size,pin):
        suffix,limit=ARTIFACTS[name]
        need(type(size) is int and 0<size<=limit and isinstance(pin,str) and re.fullmatch("[0-9a-f]{64}",pin),
             "DECAM_IDENTITY_LEDGER_PIN")
        found=identity(self._root/f"stage-{FIELDS[field]}-{suffix}")
        need(found[3]==size,"DECAM_IDENTITY_LEDGER_SIZE")
        return (size,pin,found)

    def register_before_mgc(self,slot,size,pin):
        self._guard(slot)
        field=slot["field"]
        need(field not in self._early and field not in self._final,"DECAM_IDENTITY_LEDGER_REPLAY")
        entry=self._observe(field,"calibratedImage",size,pin)
        self._guard(slot)
        self._early[field]=entry

    def register_final(self,slot,artifacts):
        self._guard(slot)
        field=slot["field"]
        need(field not in self._final and field in self._early,"DECAM_IDENTITY_LEDGER_ORDER")
        need(type(artifacts) is dict and set(ARTIFACTS)-{"model"}<=set(artifacts)<=set(ARTIFACTS),
             "DECAM_IDENTITY_LEDGER_ARTIFACTS")
        observed={}
        for name,value in artifacts.items():
            need(type(value) is dict and set(value)=={"byteLength","sha256"},"DECAM_IDENTITY_LEDGER_PIN")
            observed[name]=self._observe(field,name,value["byteLength"],value["sha256"])
        need(observed["calibratedImage"]==self._early[field],"DECAM_IDENTITY_LEDGER_CALIBRATED_DRIFT")
        self._guard(slot)
        self._final[field]=observed

    def read_identity(self,slot,name,size,pin):
        self._guard(slot)
        field=slot["field"]
        stage=self._final.get(field,{"calibratedImage":self._early.get(field)})
        entry=stage.get(name)
        need(entry is not None and type(size) is int and entry[:2]==(size,pin),
             "DECAM_IDENTITY_LEDGER_UNATTESTED")
        return entry[2]