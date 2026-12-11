"""Read and retain producer-attested artifacts through the original exit proof."""
from hashlib import sha256
import msvcrt
import os
from pathlib import Path
import re
import stat

ARTIFACTS={
    "gaiaObservation":("gaia-observation.json",8192),
    "xspdBefore":("before-spfc.xspd",1024**2),
    "xspdAfter":("after-spfc.xspd",1024**2),
    "calibration":("calibration.json",32768),
    "calibratedImage":("calibrated.xisf",80*1024**2),
    "console":("console.txt",1024**2),
    "model":("model.xisf",80*1024**2),
    "identityExport":("identity.xisf",80*1024**2),
    "treatedImage":("treated.xisf",80*1024**2),
    "afterSnapshot":("after.xisf",80*1024**2),
}
FIELDS={"Orion":1,"M20":2}
SCOPE={"operation","reservation","session","request"}

def need(ok,message):
    if not ok:
        raise ValueError(message)

def identity(path,*,directory=False):
    row=path.lstat()
    return stat_identity(row,directory=directory)

def stat_identity(row,*,directory=False):
    need(not row.st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT and row.st_ino,
         "DECAM_ARTIFACT_PATH")
    if directory:
        need(stat.S_ISDIR(row.st_mode),"DECAM_ARTIFACT_DIRECTORY")
        return row.st_dev,row.st_ino,row.st_birthtime_ns
    need(stat.S_ISREG(row.st_mode) and row.st_nlink==1,"DECAM_ARTIFACT_FILE_IDENTITY")
    return row.st_dev,row.st_ino,row.st_birthtime_ns,row.st_size,row.st_mtime_ns

class HeldArtifacts:
    def __init__(self,directory,*,scope,invocations,safe_path,api,assert_live,attested_identity):
        self._root=Path(directory)
        need(self._root.is_absolute() and self._root.name==scope["reservation"] and
             self._root.drive.upper()=="O:" and safe_path(self._root)==self._root,"DECAM_ARTIFACT_SCOPE_ROOT")
        need(set(scope)==SCOPE and scope["operation"]=="BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC"
             and type(scope["session"]) is int and scope["session"]>0 and set(invocations)==set(FIELDS)
             and len(set(invocations.values()))==2,"DECAM_ARTIFACT_SCOPE")
        self._dirs={p:identity(p,directory=True) for p in (self._root,*self._root.parents)}
        self._scope=dict(scope)
        self._slots=dict(invocations)
        self._safe=safe_path
        self._api=api
        self._live=assert_live
        self._attested=attested_identity
        self._held={}
        self._attempted=set()
        self._verified={}
        self._preverified={}
        self._closed=False

    def _guard(self,slot):
        field=slot["field"]
        need(not self._closed and field in FIELDS and slot["invocation"]==self._slots[field] and
             all(type(slot.get(k)) is type(v) and slot[k]==v for k,v in self._scope.items()),
             "DECAM_ARTIFACT_SCOPE")
        need(self._live(slot) is True,"DECAM_ARTIFACT_ADMISSION")
        need(all(identity(p,directory=True)==old for p,old in self._dirs.items()),
             "DECAM_ARTIFACT_DIRECTORY_DRIFT")

    def read(self,slot,name,size,pin):
        self._guard(slot)
        need(name in ARTIFACTS,"DECAM_ARTIFACT_NAME")
        suffix,limit=ARTIFACTS[name]
        need(type(size) is int and 0<size<=limit and isinstance(pin,str) and re.fullmatch("[a-f0-9]{64}",pin),
             "DECAM_ARTIFACT_PIN")
        field=slot["field"]
        key=(field,name)
        if key in self._preverified:
            expected_size,expected_pin=self._preverified.pop(key)
            need((size,pin)==(expected_size,expected_pin),"DECAM_ARTIFACT_PRE_MGC_PIN")
            return self._read_held(slot,key,size,pin)
        need(key not in self._attempted,"DECAM_ARTIFACT_REPLAY")
        self._attempted.add(key)
        path=self._root/f"stage-{FIELDS[field]}-{suffix}"
        need(self._safe(path)==path,"DECAM_ARTIFACT_PATH")
        expected=self._attested(slot,name,size,pin)
        need(type(expected) is tuple and len(expected)==5 and all(type(v) is int for v in expected) and
             expected[3]==size and identity(path)==expected,"DECAM_ARTIFACT_ATTESTED_IDENTITY")
        handle=self._api.open(path)
        # Keep the original handle even when a later digest or liveness check fails.
        try:
            fd=msvcrt.open_osfhandle(handle,os.O_RDONLY|os.O_BINARY)
        except BaseException:
            self._api.close(handle)
            raise
        try:
            stream=os.fdopen(fd,"rb",buffering=0)
        except BaseException:
            os.close(fd)
            raise
        self._held[key]=(stream,path,expected)
        return self._read_held(slot,key,size,pin)

    def verify_before_mgc(self,slot,size,pin,verify_product):
        """Check the SPFC output now, then hold it for one matching final read."""
        self._guard(slot)
        key=(slot["field"],"calibratedImage")
        need(key not in self._attempted and callable(verify_product),"DECAM_ARTIFACT_PRE_MGC_ORDER")
        data=self.read(slot,"calibratedImage",size,pin)
        del self._verified[key]
        proof=verify_product(slot,data)
        need(type(proof) is dict and proof.get("field")==slot["field"] and proof.get("xisfSha256")==pin,
             "DECAM_ARTIFACT_PRE_MGC_PROOF")
        self._guard(slot)
        self._preverified[key]=(size,pin)
        return proof

    def _read_held(self,slot,key,size,pin,*,record=True):
        stream,path,expected=self._held[key]
        handle=msvcrt.get_osfhandle(stream.fileno())
        self._guard(slot)
        info=self._api.info(handle)
        need(self._safe(path)==path and identity(path)==expected and
             stat_identity(os.fstat(stream.fileno()))==expected and (info[3]<<32|info[4])==size,
             "DECAM_ARTIFACT_OPEN_DRIFT")
        stream.seek(0)
        parts=[]
        digest=sha256()
        remaining=size
        while remaining:
            self._guard(slot)
            data=stream.read(min(remaining,1024**2))
            need(data and len(data)<=remaining,"DECAM_ARTIFACT_SHORT_READ")
            remaining-=len(data)
            parts.append(data)
            digest.update(data)
        self._guard(slot)
        need(not stream.read(1) and digest.hexdigest()==pin and self._api.info(handle)==info and
             identity(path)==expected,"DECAM_ARTIFACT_READBACK")
        if record:
            self._verified[key]=(size,pin)
        return b"".join(parts)

    def stage_pin(self,slot,name):
        """Return a receipt pin from the file already verified and held for this role."""
        self._guard(slot)
        key=(slot["field"],name)
        verified=self._verified.get(key,self._preverified.get(key))
        need(verified is not None,"ZTF_ARTIFACT_PIN_NOT_VERIFIED")
        size,pin=verified
        stream,path,expected=self._held[key]
        handle=msvcrt.get_osfhandle(stream.fileno())
        row=os.fstat(stream.fileno())
        info=self._api.info(handle)
        need(self._safe(path)==path and identity(path)==expected and
             stat_identity(row)==expected and (info[3]<<32|info[4])==size,
             "DECAM_ARTIFACT_OPEN_DRIFT")
        self._guard(slot)
        return dict(objectId=f"ntfs:{row.st_dev:016x}:{row.st_ino:032x}",sha256=pin,byteLength=size)

    def reread_pinned(self,slot,name,pin):
        """Read again on the existing original handle without consuming a stage reservation."""
        need(self.stage_pin(slot,name)==pin,"ZTF_ARTIFACT_REREAD_PIN")
        return self._read_held(slot,(slot["field"],name),pin["byteLength"],pin["sha256"],record=False)

    def verify_stage(self,slot):
        self._guard(slot)
        field=slot["field"]
        need(all((field,key) in self._verified for key in ("calibration","calibratedImage","console")) and
             all(key in self._verified for key in self._held if key[0]==field),
             "DECAM_ARTIFACT_STAGE_INCOMPLETE")
        for (held_field,_),(_,path,expected) in self._held.items():
            if held_field==field:
                need(self._safe(path)==path and identity(path)==expected,"DECAM_ARTIFACT_STAGE_DRIFT")
        return True

    def release_original(self,confirm_exit):
        need(not self._closed and callable(confirm_exit) and confirm_exit(dict(self._scope)) is True,
             "DECAM_ARTIFACT_EXIT_UNPROVEN")
        for key,(stream,_,_) in list(self._held.items()):
            stream.close()
            del self._held[key]
        self._closed=True