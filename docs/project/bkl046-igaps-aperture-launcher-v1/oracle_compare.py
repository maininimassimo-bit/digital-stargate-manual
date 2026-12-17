"""Read back the sealed aperture outputs with a separate oracle."""
from hashlib import sha256
import json
from math import isfinite
import os
from pathlib import Path
import stat
import sys

ORACLE="c14fb66633bd5a53fcd7fb5b919489a07f70b0799a3598e93fb976ce1d1d8656"
MANIFEST="d1ef8fda6debe6ec011867077284c7b80d8f6e5203b402595fa61a00daed081f"
OPERATION="BKL046_IGAPS_NATIVE_APERTURE_REPLAY_2003_001"
BINDING=("operation","requestId","reservation","subjectSha256","admissionBindingSha256",
         "inputManifestSha256","pid","creationFiletime")


def digest(raw):
    return sha256(raw).hexdigest()


def read(path, limit, expected=None):
    if path.resolve(strict=True)!=path:
        raise ValueError("APERTURE_VERIFY_PATH")
    initial=path.lstat()
    if not (stat.S_ISREG(initial.st_mode) and not initial.st_file_attributes&0x400
            and initial.st_nlink==1 and 0<initial.st_size<=limit):
        raise ValueError("APERTURE_VERIFY_FILE")
    keys=("st_dev","st_ino","st_mtime_ns","st_birthtime_ns","st_size","st_nlink")

    def same(value):
        return all(getattr(value,key)==getattr(initial,key) for key in keys)

    with path.open("rb") as stream:
        raw=stream.read(limit+1)
        if not same(os.fstat(stream.fileno())):
            raise ValueError("APERTURE_VERIFY_OPEN_FILE_CHANGED")
    if len(raw)!=initial.st_size or not same(path.lstat()) or (expected and digest(raw)!=expected):
        raise ValueError("APERTURE_VERIFY_HASH")
    return json.loads(raw)


def verify(root, oracle_file, manifest_file, seal_pin):
    oracle=read(oracle_file,131072,ORACLE)
    manifest=read(manifest_file,131072,MANIFEST)
    seal=read(root/"aperture-seal.json",131072,seal_pin)
    bound=read(root/"binding.json",8192)
    if (root.name!=bound["requestId"] or seal["schema"]!="BKL046_IGAPS_APERTURE_RESULT_SEAL_V1"
        or set(bound)!=set(BINDING) or any(seal[k]!=bound[k] for k in BINDING)
        or seal["operation"]!=OPERATION or seal["inputManifestSha256"]!=MANIFEST
        or seal["caseCount"]!=562 or seal["releaseAuthorized"] is not False):
        raise ValueError("APERTURE_VERIFY_SEAL_SCOPE")
    cases=[row["id"] for row in manifest["cases"]]
    if [r["id"] for r in oracle]!=cases or [r["id"] for r in seal["cases"]]!=cases or len(set(cases))!=562:
        raise ValueError("APERTURE_VERIFY_CASES")
    expected={"binding.json","aperture-seal.json",*(name+".json" for name in cases)}
    if {entry.name for entry in root.iterdir()}!=expected:
        raise ValueError("APERTURE_VERIFY_OUTPUT_SET")
    errors=[]
    for receipt, expected_row in zip(seal["cases"],oracle,strict=True):
        row=read(root/(receipt["id"]+".json"),4096,receipt["sha256"])
        if set(row)!={"id","fluxA","fluxB"} or row["id"]!=receipt["id"]:
            raise ValueError("APERTURE_VERIFY_RESULT_SCOPE")
        for key,truth in zip(("fluxA","fluxB"),expected_row["oracle"],strict=True):
            value=row[key]
            error=abs(value-truth)
            if type(value) not in (float,int) or not isfinite(value) or error>1e-7+1e-11*abs(truth):
                raise ValueError("APERTURE_VERIFY_NUMERICAL_MISMATCH")
            errors.append(error)
    return {"verifiedCases":len(cases),"comparedApertures":len(errors),"maximumAbsoluteError":max(errors),
            "sealSha256":seal_pin,"manifestSha256":MANIFEST,"oracleSha256":ORACLE,
            "admissionRequested":False,"releaseAuthorized":False,"scientificClosure":False}


if __name__=="__main__":
    args=sys.argv[1:]
    print(json.dumps(verify(*map(Path,args[:3]),args[3]),sort_keys=True,indent=2))
