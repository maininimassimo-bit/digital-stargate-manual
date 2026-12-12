"""Single-use transport for the admitted DECam pair.

The parent supplies a live R4 guard, evidence authenticator and a reader for
producer-attested artifacts in custody. This module never reserves or starts.
"""
from datetime import datetime
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
from time import monotonic, sleep
from types import MappingProxyType

FIELDS = ("Orion", "M20")
ARTIFACTS = {"calibration": 32768, "calibratedImage": 80*1024**2,
             "console": 1024**2, "model": 80*1024**2}
HEX = re.compile("[0-9a-f]{64}")
NONCE = re.compile("[0-9a-f]{32}")
SCOPE = {"operation","reservation","session","request","field","invocation"}


def stat_id(path, directory=False):
    row=path.lstat()
    if getattr(row,"st_file_attributes",0)&stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError("DECAM_MAILBOX_REPARSE")
    if directory:
        if not stat.S_ISDIR(row.st_mode):
            raise ValueError("DECAM_MAILBOX_TYPE")
        return (row.st_dev,row.st_ino,row.st_birthtime_ns)
    if not stat.S_ISREG(row.st_mode) or row.st_nlink!=1:
        raise ValueError("DECAM_MAILBOX_TYPE")
    return (row.st_dev,row.st_ino,row.st_birthtime_ns,row.st_size,row.st_mtime_ns)


def encode(row):
    return json.dumps(row,ensure_ascii=True,allow_nan=False,sort_keys=True,separators=(",",":")).encode()


def unique(pairs):
    result={}
    for key,value in pairs:
        if key in result:
            raise ValueError("DECAM_MAILBOX_DUPLICATE_KEY")
        result[key]=value
    return result


def metadata(path):
    identity=stat_id(path)
    if not 0<identity[3]<=65536:
        raise ValueError("DECAM_MAILBOX_METADATA_LENGTH")
    with path.open("rb") as stream:
        raw=stream.read(65537)
    if len(raw)!=identity[3] or stat_id(path)!=identity:
        raise ValueError("DECAM_MAILBOX_REPLY_CHANGED")
    return raw,identity


class DecamMailbox:
    def __init__(self, directory, *, nonce, descriptor_sha256, live, authenticate, read_artifact, before_reply=None, publish_reply=None):
        if not NONCE.fullmatch(nonce) or not HEX.fullmatch(descriptor_sha256):
            raise ValueError("DECAM_MAILBOX_DESCRIPTOR")
        self.directory=Path(directory)
        if not self.directory.is_absolute():
            raise ValueError("DECAM_MAILBOX_PATH")
        self.identities={path:stat_id(path,True) for path in (self.directory,*self.directory.parents)}
        if len({value[0] for value in self.identities.values()})!=1:
            raise ValueError("DECAM_MAILBOX_VOLUME")
        self.base=dict(nonce=nonce,descriptorSha256=descriptor_sha256)
        self.live=live
        self.authenticate=authenticate
        self.read_artifact=read_artifact
        self.before_reply=before_reply
        self.publish_reply=publish_reply
        self.sequence=0
        self.first_scope=None
        self.retained=False

    def verify(self, slot, deadline):
        if monotonic()>=deadline:
            raise ValueError("DECAM_MAILBOX_DEADLINE")
        if any(stat_id(path,True)!=old for path,old in self.identities.items()):
            raise ValueError("DECAM_MAILBOX_DIRECTORY_CHANGED")
        if self.live(slot) is not True:
            raise ValueError("DECAM_MAILBOX_ADMISSION")

    def acquire(self, slot, seconds=30):
        if self.retained or self.sequence>=len(FIELDS):
            raise ValueError("DECAM_MAILBOX_CONSUMED")
        self.retained=True
        slot=MappingProxyType(dict(slot))
        if (set(slot)!=SCOPE or slot["field"]!=FIELDS[self.sequence]
                or type(slot["session"]) is not int or slot["session"]<1
                or any(type(slot[k]) is not str or not 1<=len(slot[k])<=200 for k in SCOPE-{"session"})):
            raise ValueError("DECAM_MAILBOX_SCOPE")
        if self.first_scope is not None and (
            any(slot[k]!=self.first_scope[k] for k in ("operation","reservation","session","request"))
            or slot["invocation"]==self.first_scope["invocation"]
        ):
            raise ValueError("DECAM_MAILBOX_PAIR_DRIFT")
        if type(seconds) not in (int,float) or not 0<seconds<=120:
            raise ValueError("DECAM_MAILBOX_BUDGET")
        deadline=monotonic()+seconds
        self.verify(slot,deadline)
        sequence=self.sequence+1
        stem=f"stage-{sequence}"
        request,reply=(self.directory/f"{stem}-{kind}.json" for kind in ("request","reply"))
        temp=request.with_suffix(".tmp")
        if any(os.path.lexists(path) for path in (request,reply,temp,
               self.directory/"stage-2-reply.json",self.directory/"stage-2-request.json")):
            raise ValueError("DECAM_MAILBOX_COLLISION")
        wire_request=encode(dict(self.base, schema="BKL046_DECAM_STAGE_REQUEST_V1",
                                 sequence=sequence,scope=dict(slot)))
        with temp.open("xb") as stream:
            stream.write(wire_request)
            stream.flush()
            os.fsync(stream.fileno())
        try:
            self.verify(slot,deadline)
            os.link(temp,request)
        finally:
            temp.unlink()
        request_before=metadata(request)
        if request_before[0]!=wire_request:
            raise ValueError("DECAM_MAILBOX_REQUEST_CHANGED")
        if self.before_reply is not None and self.before_reply(slot,deadline) is not True:
            raise ValueError("DECAM_MAILBOX_PRE_MGC")
        if self.publish_reply is not None and self.publish_reply(
                slot,deadline,lambda:self.verify(slot,deadline)) is not True:
            raise ValueError("DECAM_MAILBOX_PARENT_PUBLICATION")
        while not os.path.lexists(reply):
            self.verify(slot,deadline)
            sleep(.025)
        self.verify(slot,deadline)
        raw,identity=metadata(reply)
        body=json.loads(raw,object_pairs_hook=unique)
        reply_scope=body.get("scope")
        if (body.get("schema")!="BKL046_DECAM_STAGE_REPLY_V1" or reply_scope!=slot
                or any(type(reply_scope[k]) is not type(v) for k,v in slot.items())
                or body.get("nonce")!=self.base["nonce"] or body.get("descriptorSha256")!=self.base["descriptorSha256"]
                or type(body.get("sequence")) is not int or body["sequence"]!=sequence
                or body.get("requestSha256")!=sha256(wire_request).hexdigest()):
            raise ValueError("DECAM_MAILBOX_REPLY_BINDING")
        if self.authenticate(slot,raw) is not True:
            raise ValueError("DECAM_MAILBOX_PRODUCER")
        pins=body["artifacts"]
        if not set(ARTIFACTS)-{"model"} <= set(pins) <= set(ARTIFACTS):
            raise ValueError("DECAM_MAILBOX_ARTIFACT_SET")
        data={}
        for name,pin in pins.items():
            size,digest=pin["byteLength"],pin["sha256"]
            if type(size) is not int or not 1<=size<=ARTIFACTS[name] or not HEX.fullmatch(digest):
                raise ValueError("DECAM_MAILBOX_ARTIFACT_PIN")
            proof=self.read_artifact(slot,name,size,digest)
            if type(proof) is not bytes or len(proof)!=size or sha256(proof).hexdigest()!=digest:
                raise ValueError("DECAM_MAILBOX_ARTIFACT_BYTES")
            data[name]=proof
        self.verify(slot,deadline)
        if metadata(request)!=request_before:
            raise ValueError("DECAM_MAILBOX_REQUEST_CHANGED")
        if metadata(reply)!=(raw,identity):
            raise ValueError("DECAM_MAILBOX_REPLY_CHANGED")
        row=body["evidence"]
        if set(row)!={"record","modelReadback","startUtc","endUtc","nativeOutcome","formatReadback"}:
            raise ValueError("DECAM_MAILBOX_EVIDENCE_SHAPE")
        for key in ("startUtc","endUtc"):
            row[key]=datetime.fromisoformat(row[key])
        if sequence==1:
            self.first_scope=slot
        self.sequence=sequence
        self.retained=False
        return dict(row,model=data.get("model"),calibration=data["calibration"],
                    calibratedImage=data["calibratedImage"],console=data["console"])