"""Verify the stored Variable15 artifacts using stable, scope-bound reads."""
from hashlib import sha256
import json
from pathlib import Path
import stat

if not __debug__:
    raise RuntimeError("CFA_SUPERVISOR_REQUIRES_INVARIANTS")

def pin(raw):
    return sha256(raw).hexdigest()

def ordinary(path,directory):
    s=path.lstat()
    assert not (s.st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT),"CFA_SUPERVISOR_REPARSE"
    assert (stat.S_ISDIR(s.st_mode) if directory else stat.S_ISREG(s.st_mode)),"CFA_SUPERVISOR_KIND"
    if not directory:
        assert s.st_nlink==1,"CFA_SUPERVISOR_LINK"
    return s

def stable(path,limit):
    before=ordinary(path,False)
    assert 0<before.st_size<=limit,"CFA_SUPERVISOR_BYTES"
    with path.open("rb") as stream:
        raw=stream.read(limit+1)
    after=ordinary(path,False)
    for key in ("st_dev","st_ino","st_size","st_mtime_ns","st_ctime_ns"):
        assert getattr(before,key)==getattr(after,key),"CFA_SUPERVISOR_FILE_CHANGED"
    assert len(raw)==before.st_size,"CFA_SUPERVISOR_BYTES"
    return raw

class Variable15Evidence:
    def __init__(self,box,context):
        self.box=Path(box)
        self.context=dict(context)
        assert self.box.is_absolute() and self.box.name==context["requestId"],"CFA_SUPERVISOR_SCOPE"
        self.root_id=self.identity(self.box)
        self.output_id=self.identity(self.box/"numerical")
        assert list(self.root_id)==context["storageDirectoryIdentity"],"CFA_SUPERVISOR_STORAGE_ID"

    @staticmethod
    def identity(path):
        s=ordinary(path,True)
        return s.st_dev,s.st_ino

    def check(self,expected):
        assert expected==self.context,"CFA_SUPERVISOR_CONTEXT"
        assert self.identity(self.box)==self.root_id and self.identity(self.box/"numerical")==self.output_id,(
            "CFA_SUPERVISOR_DIRECTORY_CHANGED")
        ctx=self.context
        bound=stable(self.box/"binding.json",2048)
        b=json.loads(bound)
        assert pin(bound)==ctx["storageBindingSha256"],"CFA_SUPERVISOR_BINDING_PIN"
        for key in ("requestId","reservation","subjectSha256","admissionBindingSha256"):
            assert b[key]==ctx[key],"CFA_SUPERVISOR_BINDING_IDENTITY"
        assert (b["pid"],b["creationFiletime"])==(ctx["process"]["pid"],ctx["process"]["creationFiletime"]),(
            "CFA_SUPERVISOR_PROCESS_PIN")
        numeric=stable(self.box/"numerical-seal.json",4096)
        payload=stable(self.box/"numerical"/"uscite.bin",262144)
        assert pin(numeric)==ctx["sealSha256"] and pin(payload)==ctx["inventorySha256"],"CFA_SUPERVISOR_NUMERIC_PIN"
        assert json.loads(numeric)==dict(schema="BKL046_VARIABLE15_NUMERICAL_SEAL_V1",
             bindingSha256=ctx["storageBindingSha256"],manifestSha256=ctx["inventorySha256"],cases=72),(
             "CFA_SUPERVISOR_NUMERIC_SEAL")
        seal=stable(self.box/"diagnostics-seal.json",4096)
        diagnostic=stable(self.box/"diagnostics.json",2097152)
        assert pin(seal)==ctx["diagnosticSealSha256"] and pin(diagnostic)==ctx["diagnosticSha256"],(
               "CFA_SUPERVISOR_DIAGNOSTIC_PIN")
        assert json.loads(seal)==dict(schema="BKL046_VARIABLE15_DIAGNOSTICS_V1",
             bindingSha256=ctx["storageBindingSha256"],sha256=ctx["diagnosticSha256"],
             bytes=len(diagnostic),chunks=(len(diagnostic)+15375)//15376),"CFA_SUPERVISOR_DIAGNOSTIC_SEAL"
        assert self.identity(self.box)==self.root_id and self.identity(self.box/"numerical")==self.output_id,(
             "CFA_SUPERVISOR_DIRECTORY_CHANGED")
        return numeric
