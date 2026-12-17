"""Bind M20 terminal evidence to the custody and verified MGC result of this invocation."""
from pathlib import Path
import os

ROLES={"before":"calibratedImage","after":"afterSnapshot","console":"console"}
FLAGS=("attempted","modelValid","unexpectedModelFile","treatmentPublished")


def need(ok,error):
    if not ok:
        raise ValueError(error)


class M20AfterSnapshot:
    def __init__(self, *, root, slot, owner, safe_path, identify, register, assert_live):
        root=Path(root)
        need(root.is_absolute() and root.drive=="O:" and root.name==slot["reservation"] and
             slot["field"]=="M20" and safe_path(root)==root,"ZTF_M20_AFTER_SCOPE")
        self._slot=dict(slot)
        self._root=root
        self._path=root/"stage-2-after.xisf"
        self._owner=owner
        self._safe=safe_path
        self._identify=identify
        self._register=register
        self._live=assert_live
        self._root_id=identify(root,directory=True)
        self._attempted=False

    def _guard(self):
        need(self._live(self._slot.copy()) is True and self._safe(self._root)==self._root and
             self._identify(self._root,directory=True)==self._root_id,"ZTF_M20_AFTER_AUTHORITY")

    def capture(self, baseline):
        self._guard()
        need(not self._attempted and self._owner.stage_pin(self._slot,"calibratedImage")==baseline,
             "ZTF_M20_AFTER_BASELINE")
        self._attempted=True
        raw=self._owner.reread_pinned(self._slot,"calibratedImage",baseline)
        self._guard()
        try:
            with self._path.open("xb") as stream:
                need(stream.write(raw)==len(raw),"ZTF_M20_AFTER_WRITE")
                stream.flush()
                os.fsync(stream.fileno())
        except FileExistsError as error:
            raise ValueError("ZTF_M20_AFTER_EXISTS") from error
        need(self._safe(self._path)==self._path,"ZTF_M20_AFTER_PATH")
        self._register(self._slot.copy(),"afterSnapshot",self._identify(self._path))
        restored=self._owner.read(self._slot,"afterSnapshot",baseline["byteLength"],baseline["sha256"])
        new=self._owner.stage_pin(self._slot,"afterSnapshot")
        need(raw==restored and new["objectId"]!=baseline["objectId"],"ZTF_M20_AFTER_READBACK")
        self._guard()
        return new


class M20TerminalEvidence:
    def __init__(self, *, expected, result, owner, assert_live, identity_for):
        self._expected=dict(expected)
        self._slot={key:expected[key] for key in ("operation","request","reservation","session","field","invocation")}
        need(self._slot["field"]=="M20" and all(result.get(key)==value for key,value in self._slot.items()) and
             result.get("attempted") is True and type(result.get("validModel")) is bool and
             result.get("treatmentPublished") is False,"ZTF_M20_EVIDENCE_SCOPE")
        self._window={key:result[key] for key in ("startOrdinal","endOrdinal")}
        self._flags=dict(attempted=result["attempted"],modelValid=result["validModel"],
            unexpectedModelFile=False,treatmentPublished=result["treatmentPublished"])
        self._pins=dict(before=dict(result["source"]),after=dict(result["after"]),console=dict(result["console"]))
        need(len({pin["objectId"] for pin in self._pins.values()})==3 and
             type(self._window["startOrdinal"]) is type(self._window["endOrdinal"]) is int and
             0<self._window["startOrdinal"]<self._window["endOrdinal"],"ZTF_M20_EVIDENCE_BINDING")
        self._owner=owner
        self._live=assert_live
        self._identity=identity_for

    def _guard(self,expected):
        need(expected==self._expected and self._live(self._expected.copy()) is True,"ZTF_M20_EVIDENCE_AUTHORITY")

    def acquire(self,expected,role,claim):
        self._guard(expected)
        need(role in ROLES and self._pins[role]==claim,"ZTF_M20_EVIDENCE_PIN")
        name=ROLES[role]
        raw=self._owner.reread_pinned(self._slot,name,claim)
        row=self._identity(self._slot.copy(),name)
        need(f"ntfs:{row[0]:016x}:{row[1]:032x}"==claim["objectId"],"ZTF_M20_EVIDENCE_IDENTITY")
        self._guard(expected)
        return dict(bytes=raw,identity=row,pin=dict(claim))

    def verify_window(self,expected,window):
        self._guard(expected)
        need(window==self._window,"ZTF_M20_EVIDENCE_ORDINAL")

    def verify(self,expected,receipt,held,verify_diagnostic,terminal_verifier):
        self.verify_window(expected,{key:receipt.get(key) for key in self._window})
        need(all(receipt.get(key) is self._flags[key] for key in FLAGS) and
             receipt.get("artifacts")==self._pins and all(
             held.get(role,{}).get("pin")==pin for role,pin in self._pins.items()),"ZTF_M20_EVIDENCE_DECLARATION")
        result=terminal_verifier(expected,receipt,held,verify_diagnostic)
        self._guard(expected)
        return result