"""Resolve the native orientation capsule before the science signer can load its key."""
from base64 import b64decode,b64encode
from contextlib import ExitStack
from hashlib import file_digest,sha256
import json
import os
from pathlib import Path
import re
import subprocess

from conferma import PIN,require,wire
from fonte_r4 import from_pairs,identity,open_record,record_identity

PYTHON=Path("C:/Program Files/DSG-MARS-v12-Signer/python/python.exe")
PYTHON_PIN="c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d"
SCRIPT="verifica-layout-cli.py"
LEAF=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,80}")


def digest(raw):
    return sha256(raw).hexdigest()


def read_native_orientation(*,distribution,distribution_sha256,probe_work,policy_raw,policy_sha256):
    root=Path(distribution)
    require(root.is_absolute() and root.resolve(strict=True)==root and PIN.fullmatch(distribution_sha256),
            "ZTF_SCIENCE_ORIENTATION_DISTRIBUTION")
    root_pin=identity(root,directory=True)
    with ExitStack() as stack:
        held={}

        def pin(path,maximum):
            before=identity(path)
            handle=stack.enter_context(open_record(path))
            require(0<before[3]<=maximum and record_identity(os.fstat(handle.fileno()))==before==identity(path),
                    "ZTF_SCIENCE_ORIENTATION_PIN")
            held[path]=(before,handle)
            return handle

        manifest=pin(root/"dist.json",65536).read(65537)
        require(digest(manifest)==distribution_sha256,"ZTF_SCIENCE_ORIENTATION_MANIFEST")
        record=json.loads(manifest,object_pairs_hook=from_pairs)
        require(set(record)=={"schema","files"} and record["schema"]=="BKL046_ZTF_ORIENTATION_VERIFIER_DIST_V1" and
                0<len(record["files"])<=100,"ZTF_SCIENCE_ORIENTATION_MANIFEST")
        names={"dist.json"}
        for row in record["files"]:
            name=row["file"]
            require(set(row)=={"file","bytes","sha256"} and LEAF.fullmatch(name) and name not in names and
                    Path(name).suffix in {".py",".cjs",".js",".json",".md"} and type(row["bytes"]) is int and
                    0<row["bytes"]<=1024**2 and PIN.fullmatch(row["sha256"]),"ZTF_SCIENCE_ORIENTATION_MEMBER")
            names.add(name)
            item=root/name
            stream=pin(item,row["bytes"])
            require(held[item][0][3]==row["bytes"] and file_digest(stream,"sha256").hexdigest()==row["sha256"],
                    "ZTF_SCIENCE_ORIENTATION_MEMBER")
        require(SCRIPT in names and {path.name for path in root.iterdir()}==names,
                "ZTF_SCIENCE_ORIENTATION_MEMBERS")
        require(file_digest(pin(PYTHON,1024**2),"sha256").hexdigest()==PYTHON_PIN,
                "ZTF_SCIENCE_ORIENTATION_PYTHON")
        request=wire(dict(work=str(probe_work),policyRaw=b64encode(policy_raw).decode("ascii"),policySha256=policy_sha256))
        require(len(request)<=8192,"ZTF_SCIENCE_ORIENTATION_REQUEST")
        result=subprocess.run([str(PYTHON),"-I","-S","-B",str(root/SCRIPT)],input=request,capture_output=True,
                              timeout=15,creationflags=subprocess.CREATE_NO_WINDOW)
        require(result.returncode==0 and not result.stderr and 0<len(result.stdout)<=8192 and
                identity(root,directory=True)==root_pin and {path.name for path in root.iterdir()}==names and
                all(identity(path)==old==record_identity(os.fstat(handle.fileno()))
                    for path,(old,handle) in held.items()),"ZTF_SCIENCE_ORIENTATION_VERIFIER")
    output=json.loads(result.stdout,object_pairs_hook=from_pairs)
    require(wire(output)==result.stdout and set(output)=={"layout","evidence"},"ZTF_SCIENCE_ORIENTATION_RESPONSE")
    return b64decode(output["layout"],validate=True),output["evidence"]


def reviewed_probe_layout(read_verified,*,approved_layout_sha256,approved_evidence_sha256):
    """Both digests are part of the approval supplied by the caller's trust channel."""
    layout,evidence=read_verified()
    require(type(layout) is bytes and 0<len(layout)<=4096 and
            PIN.fullmatch(approved_layout_sha256) and digest(layout)==approved_layout_sha256,
            "ZTF_SCIENCE_ORIENTATION_LAYOUT_APPROVAL")
    require(type(evidence) is dict and set(evidence)=={"policySha256","layoutSha256","reservation",
            "r4ReleaseSha256","operatorPermitSha256"} and evidence["layoutSha256"]==approved_layout_sha256 and
            PIN.fullmatch(approved_evidence_sha256) and digest(wire(evidence))==approved_evidence_sha256,
            "ZTF_SCIENCE_ORIENTATION_EVIDENCE_APPROVAL")
    return layout,dict(evidence)
