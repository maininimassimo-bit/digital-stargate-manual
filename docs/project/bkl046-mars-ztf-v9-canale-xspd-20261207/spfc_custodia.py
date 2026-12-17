"""Retain the SPFC baseline from its save through independent metadata reread."""
from pathlib import Path
import math
import os
import struct

CAP=80*1024**2
FILTER="BKL046 ZTF r SVO Relative v1"
QE="Ideal QE curve"
NATIVE_SETTINGS=dict(command="calibrate",narrowbandMode=False,grayFilterName=FILTER,
                     deviceQECurveName=QE,grayFilterTrCurve="",deviceQECurve="")


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


class SpfcBaseline:
    def __init__(self, *, root, slot, source_sha256, owner, api, safe_path, identity,
                 verified_stage, property_types, assert_live, assert_source, register):
        self._root=Path(root)
        self._slot=dict(slot)
        field=slot["field"]
        need(field in {"Orion","M20"} and self._root.drive=="O:" and
             self._root.name==slot["reservation"] and safe_path(self._root)==self._root,
             "ZTF_SPFC_BASELINE_SCOPE")
        self.output=self._root/f"stage-{1 if field=='Orion' else 2}-calibrated.xisf"
        self._source_sha=source_sha256
        self._owner=owner
        self._api=api
        self._safe=safe_path
        self._identity=identity
        self._verify=verified_stage
        self._property_types=dict(property_types)
        self._live=assert_live
        self._assert_source=assert_source
        self._register=register
        self._root_identity=identity(self._root,directory=True)
        self._state="NEW"
        self._pending=None

    def _guard(self):
        need(self._live(self._slot.copy()) is True and self._safe(self._root)==self._root and
             self._identity(self._root,directory=True)==self._root_identity,
             "ZTF_SPFC_BASELINE_AUTHORITY")
        need(self._assert_source(self._slot.copy(),self._source_sha) is True,"ZTF_SPFC_BASELINE_SOURCE")

    def reserve_output(self,path):
        self._guard()
        need(self._state=="NEW" and path==self.output.as_posix() and not os.path.lexists(self.output),
             "ZTF_SPFC_BASELINE_OUTPUT")
        self._state="RESERVED"

    def hold_output(self,path):
        self._guard()
        need(self._state=="RESERVED" and path==self.output.as_posix() and self._safe(self.output)==self.output,
             "ZTF_SPFC_BASELINE_HOLD_ORDER")
        self._state="HOLDING"
        handle=self._api.open(self.output)
        self._pending=handle
        info=self._api.info(handle)
        identity=self._identity(self.output)
        size=(info[3]<<32)|info[4]
        need(0<size<=CAP and identity[3]==size,"ZTF_SPFC_BASELINE_SIZE")
        digest=self._api.digest(handle,size,self._guard)
        need(self._api.info(handle)==info and self._identity(self.output)==identity,"ZTF_SPFC_BASELINE_DRIFT")
        self._register(self._slot.copy(),"calibratedImage",identity)
        self._size,self._digest,self._info=size,digest,info
        self._state="HELD"
        return dict(sha256=digest,byteLength=size)

    def verify_readback(self,observation):
        self._guard()
        need(self._state=="HELD" and self._api.info(self._pending)==self._info,"ZTF_SPFC_BASELINE_READBACK_ORDER")
        need(observation.get("executeGlobal") is True and observation.get("isValid") is True and
             observation.get("processSettings")==NATIVE_SETTINGS,"ZTF_SPFC_BASELINE_PROCESS")
        first,last,readback=observation.get("startOrdinal"),observation.get("endOrdinal"),observation.get("xisfReadback")
        need(type(first) is type(last) is int and type(readback) is dict and type(readback.get("endOrdinal")) is int and
             0<first<last<readback["endOrdinal"],"ZTF_SPFC_BASELINE_SEQUENCE")
        computed=observation.get("properties")
        reread=readback.get("properties")
        props={}
        need(type(computed) is type(reread) is list and len(computed)==len(reread)==7,"ZTF_SPFC_BASELINE_PROPERTIES")
        for declaration,stored in zip(computed,reread,strict=True):
            need(type(declaration) is type(stored) is list and len(declaration)==len(stored)==3
                 and declaration[:2]==stored[:2],"ZTF_SPFC_BASELINE_PROPERTIES")
            name,kind,value=declaration
            need(self._property_types.get(name)==kind,"ZTF_SPFC_BASELINE_PROPERTY_TYPE")
            if kind in {"F32Vector","I32Vector","F64Vector"}:
                need(type(value) is list and len(value)==1 and type(stored[2]) is list and len(stored[2])==1,
                     "ZTF_SPFC_BASELINE_PROPERTIES")
                value,observed=value[0],stored[2][0]
            else:
                observed=stored[2]
            need(name not in props and type(value) in (float,int) and math.isfinite(value) and
                 type(observed) in (float,int) and math.isfinite(observed),"ZTF_SPFC_BASELINE_PROPERTIES")
            if kind=="F32Vector":
                need(abs(value)<=3.402823466e38,"ZTF_SPFC_BASELINE_PROPERTIES")
                agreed=struct.unpack("<f",struct.pack("<f",value))[0]
            else:
                agreed=value
            need(observed==agreed,"ZTF_SPFC_BASELINE_PROPERTY_REREAD")
            props[name]=value

        def verify(slot,raw):
            claim=dict(schema="BKL046_ZTF_SPFC_BASELINE_RECEIPT_V1",scope=slot,
                       fitsSha256=self._source_sha,xisfSha256=self._digest,properties=props)
            count=self._verify(raw,claim,self._slot,source_sha256=self._source_sha,
                attest_original=lambda candidate:candidate is claim and self._live(self._slot.copy()) is True)
            need(count==7,"ZTF_SPFC_BASELINE_PROPERTY_COUNT")
            return dict(field=slot["field"],xisfSha256=self._digest,verifiedProperties=count)

        self._state="VERIFYING"
        result=self._owner.verify_before_mgc(self._slot,self._size,self._digest,verify)
        result["baseline"]=self._owner.stage_pin(self._slot,"calibratedImage")
        self._api.close(self._pending)
        self._pending=None
        self._state="VERIFIED"
        return result

    def release_pending_after_exit(self,verify_original_exit):
        need(verify_original_exit() is True,"ZTF_SPFC_BASELINE_EXIT_UNPROVEN")
        if self._pending is not None:
            self._api.close(self._pending)
            self._pending=None
