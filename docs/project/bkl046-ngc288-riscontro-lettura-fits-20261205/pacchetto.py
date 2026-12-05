"""Stage or verify the pinned NGC288 FITS witness bundle without opening PixInsight."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED,ZipFile,ZipInfo

PLAN = "7efe812ddd956184789a0f04a7cee97e4412f4b925ddec47c66df8591b720c0a"
SCRIPT = "8827ee038d90072a1c8a7dcce355c976738acf2886d3223d495d071090492975"
HEAD = "manifest-bundle.json"

def digest(data):
    return sha256(data).hexdigest()

def encode(data):
    return (json.dumps(data,sort_keys=True,allow_nan=False,separators=(",",":"))+"\n").encode()

def roster(plan_bytes):
    if digest(plan_bytes)!=PLAN:
        raise ValueError("Frozen plan differs")
    plan=json.loads(plan_bytes)
    pins=plan["planes"]
    if len(pins)!=12 or any(Path(name).name!=name or not name.endswith(".fits") for name in pins):
        raise ValueError("Unexpected FITS roster")
    return {"osserva-lettura.js":SCRIPT,"sonda/plan.json":PLAN,
            **{f"sonda/{name}":description["sha256"] for name,description in pins.items()}}

def stage(root,zout):
    pins=roster((root/"sonda"/"plan.json").read_bytes())
    payload={name:(root/name).read_bytes() for name in pins}
    if any(digest(payload[name])!=expected for name,expected in pins.items()):
        raise ValueError("Staged source differs")
    payload[HEAD]=encode({
        "schema":"BKL046_NGC288_R4_WITNESS_CANDIDATE_BUNDLE_V1","milestone":"BKL-046",
        "operationCandidate":"BKL046_NGC288_FITS_READER_WITNESS_001",
        "authorization":"requiresCanonicalR4Admission",
        "scientificExecutionAuthorized":False,"pixInsightBuildExpected":1719,
        "scriptAndInputsSha256":pins,
    })
    with ZipFile(zout,"x",compression=ZIP_DEFLATED) as out:
        for name,value in sorted(payload.items()):
            member=ZipInfo(name)
            member.compress_type=ZIP_DEFLATED
            out.writestr(member,value)

def verify(package):
    raw=package.read_bytes()
    with ZipFile(BytesIO(raw)) as z:
        names=z.namelist()
        if len(set(names))!=len(names) or "sonda/plan.json" not in names:
            raise ValueError("Duplicate or missing package member")
        pins=roster(z.read("sonda/plan.json"))
        if set(names)!=set(pins)|{HEAD}:
            raise ValueError("Package roster differs")
        if any(digest(z.read(name))!=expected for name,expected in pins.items()):
            raise ValueError("Package payload differs")
        binding=json.loads(z.read(HEAD))
        if (set(binding)!={"schema","milestone","operationCandidate","authorization","scientificExecutionAuthorized","pixInsightBuildExpected","scriptAndInputsSha256"} or
            binding.get("schema")!="BKL046_NGC288_R4_WITNESS_CANDIDATE_BUNDLE_V1" or
            binding.get("milestone")!="BKL-046" or
            binding.get("operationCandidate")!="BKL046_NGC288_FITS_READER_WITNESS_001" or
            binding.get("authorization")!="requiresCanonicalR4Admission" or
            binding.get("scientificExecutionAuthorized") is not False or
            binding.get("pixInsightBuildExpected")!=1719 or binding.get("scriptAndInputsSha256")!=pins):
            raise ValueError("Binding policy differs")
        return {"sha256":digest(raw),"bindingSha256":digest(z.read(HEAD)),"verifiedMembers":len(names),
                "scriptSha256":SCRIPT,"planSha256":PLAN,"pixInsightExecuted":False,"R4AdmissionRequested":False}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--stage",type=Path)
    args=parser.parse_args()
    if args.stage:
        stage(args.stage,args.archive)
    result=verify(args.archive)
    with args.output.open("xb") as out:
        out.write(encode(result))

if __name__=="__main__":
    main()
