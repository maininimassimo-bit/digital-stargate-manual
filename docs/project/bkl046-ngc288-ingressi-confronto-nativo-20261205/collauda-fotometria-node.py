"""Compare the portable arithmetic against the frozen Python photometry."""
import argparse
from hashlib import file_digest,sha256
from io import BytesIO
import json
from pathlib import Path
import runpy
import subprocess
import sys
from zipfile import ZipFile

PACK = "39e9e90ce5569d5a791d2f6d6eb81d309d9d5e019296b3eaf75c406ef29090a7"
INPUTS = {
    "verifica.py":"63dae9108be8f1a7bc81623b1f4602fe678a504275042e222c84832ebb867717",
    "fotometria.json":"cb004d4367b4ccc61fda72f07fe02cd498c08f50835fb7cc9afe48b3d2a2f00c",
}
VARIANTS = {"original":"archived-dq","replay":"replay-dq","without4096":"clear4096-dq"}
NODE_DRIVER = """
const readline = require('node:readline');
const measure = require(process.argv[1]);
const input = readline.createInterface({input:process.stdin,crlfDelay:Infinity});
for await (const line of input) {
    const data = JSON.parse(line);
    try { process.stdout.write(JSON.stringify({result:measure(data)})+'\\n'); }
    catch (error) { process.stdout.write(JSON.stringify({error:error.message})+'\\n'); }
}
"""

def read_hash(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()

def validate(actual,expected,path="",record=None):
    if isinstance(expected,dict):
        if not isinstance(actual,dict) or actual.keys()!=expected.keys():
            raise ValueError(f"{path}: result fields differ")
        for key in expected:
            validate(actual[key],expected[key],f"{path}.{key}",record)
    elif isinstance(expected,list):
        if not isinstance(actual,list) or len(actual)!=len(expected):
            raise ValueError(f"{path}: array differs")
        for index,(a,b) in enumerate(zip(actual,expected,strict=True)):
            validate(a,b,f"{path}[{index}]",record)
    elif isinstance(expected,float):
        difference=abs(actual-expected)
        if path.endswith(".rate"):
            record["rate"]=max(record["rate"],difference)
        if ".errorsPct[" in path:
            record["errorPct"]=max(record["errorPct"],difference)
        if difference>1e-9:
            raise ValueError(f"{path}: numerical deviation {difference}")
    elif type(actual)!=type(expected) or actual!=expected:
        raise ValueError(f"{path}: discrete result differs")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("archive","originals","runtime","node","output"):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    if read_hash(args.archive)!=PACK or any(read_hash(args.originals/p)!=s for p,s in INPUTS.items()):
        raise ValueError("Frozen archive or references differ")
    sys.path.insert(0,str(args.runtime))
    from astropy.io import fits
    import numpy as np
    lib=runpy.run_path(str(args.originals/"verifica.py"))
    js=Path(__file__).with_name("fotometria-caso.js")
    runtime=subprocess.check_output([args.node,"--version"],text=True).strip()
    record={"rate":0.0,"errorPct":0.0}
    count=0
    with ZipFile(args.archive) as z, subprocess.Popen(
            [args.node,"--input-type=commonjs","-e","(async()=>{"+NODE_DRIVER+"})()",js],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding="utf-8"
    ) as node:
        def evaluate(payload):
            node.stdin.write(json.dumps(payload,allow_nan=False,separators=(",",":"))+"\n")
            node.stdin.flush()
            return json.loads(node.stdout.readline())
        manifest=json.loads(z.read("manifest.json"))
        protocol=manifest["apertureProtocol"]
        reference=lib["references"](protocol)
        def plane(case,label):
            leaf=case["planes"][label]
            raw=z.read(leaf)
            if sha256(raw).hexdigest()!=manifest["sha256"][leaf]:
                raise ValueError(f"Unexpected bytes in {leaf}")
            return fits.getdata(BytesIO(raw)).reshape(-1).copy()
        payload=None
        for case in manifest["cases"]:
            sci=plane(case,"sci")
            for name,label in VARIANTS.items():
                expected=dict(case["previousOfflineOutcomes"][name])
                expected.pop("centerXY")
                expected.pop("projectedXY")
                neighbor=expected.pop("nearestBrightNeighborPx")
                payload={"size":61,"exposureSeconds":130,"neighbor":neighbor,"protocol":protocol,
                         "references":[reference[case["sourceId"]][tuple(sky)] for sky in protocol["skyAnnuli"]],
                         "sci":[float(x) if np.isfinite(x) else None for x in sci],
                         "pam":plane(case,"pam").tolist(),"dq":plane(case,label).tolist()}
                answer=evaluate(payload)
                if answer.keys()!={"result"}:
                    raise ValueError(f"{case['exposure']}/{case['sourceId']}/{name}: {answer}")
                validate(answer["result"],expected,name,record)
                count+=1
        if count!=192:
            raise ValueError("Incomplete case census")
        negative={}
        for name,change,reason in (
            ("geometry",{"size":59},"BAD_PLANE_GEOMETRY"),
            ("dqNonIntegral",{"dq":[.5]+payload["dq"][1:]},"BAD_PLANE_SAMPLE"),
            ("pamNonpositive",{"pam":[0]+payload["pam"][1:]},"BAD_PLANE_SAMPLE"),
        ):
            answer=evaluate({**payload,**change})
            if answer!={"error":reason}:
                raise ValueError(f"{name}: negative case not rejected")
            negative[name]=reason
        node.stdin.close()
        if node.wait(timeout=10)!=0:
            raise RuntimeError("Node did not exit cleanly")
    report={"schema":"BKL046_NGC288_OFFLINE_JS_CORE_V1","archiveSha256":PACK,"node":runtime,
            "algorithmSha256":read_hash(js),"variantOutcomes":count,"maximumDelta":record,
            "negativeCases":negative,"pixInsightExecuted":False,"nativeFITSInterpretationVerified":False}
    with args.output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")

if __name__=="__main__":
    main()
