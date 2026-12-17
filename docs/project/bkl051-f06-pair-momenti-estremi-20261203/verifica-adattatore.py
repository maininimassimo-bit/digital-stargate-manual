from hashlib import sha256
import copy
import json
from pathlib import Path
import subprocess
import sys

NODE_DRIVER = """
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),crypto=require('node:crypto');
const [source,candidate,regions]=process.argv.slice(1);
const pins={
 '00-native_dark_statistics.js':'0603e624bac28deb5b597bda01ebb5d37d2ccb001d575dc4dec4dfc62a433357',
 '01-native_calibration_uint16_frame.jsh':'d1d6a8e4560f3e62dca48621014ed8df58c3c411c3dd50f291d0dcabf4ee84a6',
 '02-native_calibration_pair_statistics.jsh':'137b63c99242010e7f4eb02d64e94a111484f1f3fdd48396d18a9f67ec628bf2',
 '03-native_calibration_pair_adapter.jsh':'1bf00a42b7de8bcdc73870356c019b492ab0d27dfa0357676642ce5af4be4c6f'
};
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
const pieces=Object.entries(pins).map(([name,pin])=>{
    const raw=fs.readFileSync(path.join(name.startsWith('02')?candidate:source,name));
    if(hash(raw)!==pin)throw Error('Source pin mismatch');
    return raw.toString('utf8');
});
const adapter=vm.compileFunction(pieces.join('\\n')+'\\nreturn DSGCalibrationPairNativeAdapter;',[])();
const width=2752,height=2160,n=width*height;
const a=new Float64Array(n),b=new Float64Array(n),aBytes=Buffer.alloc(n*2),bBytes=Buffer.alloc(n*2);
for(let i=0;i<n;++i){
    const l=i===0?0:i<n/2?65535:65534;
    const r=i===0?65535:0;
    a[i]=l/65535;b[i]=r/65535;
    aBytes.writeUInt16LE(l,i*2);bBytes.writeUInt16LE(r,i*2);
}
console.log(JSON.stringify(adapter(a,b,width,height,JSON.parse(regions),hash(aBytes),hash(bBytes),hash,()=>{})));
"""


def main(node, sources, base, candidate, output):
    sys.path.insert(0,str(base))
    from tools.scientific_transients.calibration_batch_contract import REGIONS
    from tools.scientific_transients.calibration_pair_events import check_diagnostic as historical_check
    validator = candidate / "calibration_pair_events.py"
    raw = validator.read_bytes()
    if sha256(raw).hexdigest() != "9af1b22b85d975e335e5c1ddbbb39511ddef6198ce894c61f0fc665cbdef8c66":
        raise ValueError("Validator pin")
    scope = {}
    exec(compile(raw,str(validator),"exec"),scope)
    diagnostic = json.loads(subprocess.check_output([str(node),"-e",NODE_DRIVER,str(sources),
                             str(candidate),json.dumps(REGIONS)],timeout=35))
    left,right = [diagnostic["frameMappings"][key] for key in ("left","right")]
    inputs = [{"payloadSha256": item["payloadSha256"]} for item in (left,right)]
    scope["check_diagnostic"](diagnostic, left, right, inputs, REGIONS)
    altered = copy.deepcopy(diagnostic)
    altered["statistics"]["varianceArithmetic"] = (
        "EXISTING_WELFORD_WITH_COMPENSATED_M2_INCREMENT_ON_INTEGER_CENTERED_UINT16_VALUES")
    negatives = ((historical_check,diagnostic),(scope["check_diagnostic"],altered))
    for verify, data in negatives:
        try:
            verify(data,left,right,inputs,REGIONS)
        except ValueError as error:
            if "PAIR_STATISTICS_POLICY" not in str(error):
                raise
        else:
            raise ValueError("Different arithmetic policy accepted")
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump({"adapterAcceptedUnderCandidatePolicy": True, "historicalValidatorRefusedCandidate":True,
                   "candidateValidatorRefusedHistoricalLabel":True,"samplesPerInput":left["samplesCompared"],
                   "reportedRegions":len(diagnostic["statistics"]["regions"]),
                   "admissionRequested":False,"scientificClosures":0}, f, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
