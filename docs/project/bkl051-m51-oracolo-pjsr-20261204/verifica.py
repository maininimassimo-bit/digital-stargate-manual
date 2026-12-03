import json
from hashlib import sha256
from pathlib import Path, PureWindowsPath
import subprocess
import sys


PROPOSAL_PIN = "e2dd87770515d0a488205572914721e4e6cb628f195a4ae2319ab81831a10785"
ORACLE_PIN = "968bcf7f2acf49d105bad4ab90bdfba9472f63aa3584a93db1977b033bd6953d"
NAMESPACE = "K:/DigitalStarGate/BKL051/work/"
SCALE = 65535
NODE = r"""
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const crypto = require('node:crypto');
const path = require('node:path');
const [proposal, work, helper, previous, current] = process.argv.slice(1);
const sha = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const checked = (file, pin) => {
    const bytes=fs.readFileSync(file);
    assert.equal(sha(bytes),pin);
    return bytes;
};
const plan=JSON.parse(checked(proposal,'e2dd87770515d0a488205572914721e4e6cb628f195a4ae2319ab81831a10785'));
const prefix='K:/DigitalStarGate/BKL051/work/';
const fixed=checked(helper,'0603e624bac28deb5b597bda01ebb5d37d2ccb001d575dc4dec4dfc62a433357').toString('utf8');
const readOperator=(name,pin)=>vm.compileFunction(fixed+'\n'+checked(name,pin).toString('utf8')+
                                             '\nreturn DSGCalibrationPairStatistics;',[])();
const operators={
    previous:readOperator(previous,'d621849911d073b2872d3e80a8f5febce2e916b9296a7f43350f769d7a89ee97'),
    candidate:readOperator(current,'137b63c99242010e7f4eb02d64e94a111484f1f3fdd48396d18a9f67ec628bf2')
};
function normalized(row) {
    assert.ok(row.path.startsWith(prefix));
    const data=checked(path.join(work,...row.path.slice(prefix.length).split('/')),row.sha256);
    assert.equal(data.length,row.byteLength);
    assert.equal(data.subarray(0,8).toString('ascii'),'XISF0100');
    assert.equal(sha(data.subarray(0,row.headerByteLength)),row.headerSha256);
    assert.equal(row.attachmentOffset+row.attachmentByteLength,data.length);
    assert.equal(row.attachmentByteLength,2752*2160*2);
    const out=new Float64Array(2752*2160);
    for(let i=0;i<out.length;i++) out[i]=data.readUInt16LE(row.attachmentOffset+2*i)/65535;
    return out;
}
const results=[];
for(let index=0;index<plan.selectedRows.length;index+=2){
    const members=plan.selectedRows.slice(index,index+2);
    const [left,right]=members.map(normalized);
    const versions={};
    for(const [name,operator] of Object.entries(operators)){
        const result=operator(left,right,2752,2160,plan.producerPlan.predeclaredRegions,()=>{});
        assert.equal(result.scientificValidation,'NOT_VALIDATED');
        versions[name]=result.regions;
    }
    results.push({pair:members.map(row=>row.inputRef),versions});
}
process.stdout.write(JSON.stringify(results));
"""


def exact(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def main(proposal, work, runtime, node, helper, previous, current, oracle_source, out):
    sys.path.insert(0, str(runtime))
    import numpy as np
    plan = json.loads(exact(proposal, PROPOSAL_PIN))
    actual = json.loads(subprocess.check_output([str(node), "-e", NODE, str(proposal), str(work), str(helper),
                                                 str(previous), str(current)], timeout=150))
    scope = {}
    exec(compile(exact(oracle_source, ORACLE_PIN), str(oracle_source), "exec"), scope)
    moments = scope["moments"]
    regions = [dict(x=0, y=0, width=2752, height=2160)] + plan["producerPlan"]["predeclaredRegions"]

    def read(row):
        if not row["path"].startswith(NAMESPACE):
            raise ValueError("Wrong pinned source namespace")
        rel = PureWindowsPath(row["path"][len(NAMESPACE):])
        raw = exact(work.joinpath(*rel.parts), row["sha256"])
        data = np.frombuffer(raw, dtype="<u2", offset=row["attachmentOffset"])
        return data.astype(np.int64).reshape(2160, 2752)

    counters = {version: dict(comparisons=0, withinBound=0, maxErrorOverBound=0, failures=[])
                for version in ("previous", "candidate")}
    for pair, a, b in zip(actual, plan["selectedRows"][::2], plan["selectedRows"][1::2], strict=True):
        if pair["pair"] != [a["inputRef"], b["inputRef"]]:
            raise ValueError("Ordered pair identity differs")
        left, right = read(a), read(b)
        for i, area in enumerate(regions):
            x, y = area["x"], area["y"]
            index = np.s_[y:y+area["height"], x:x+area["width"]]
            region_name = "FULL_FRAME" if i == 0 else area["regionRef"]
            planes = [left[index], right[index], left[index]-right[index]]
            for j, plane in enumerate(planes):
                expect = moments(plane.size, int(plane.sum(dtype=np.int64)), int((plane**2).sum(dtype=np.int64)))
                for version, rows in pair["versions"].items():
                    row = rows[i]
                    if row["samples"] != plane.size or (i and row["regionRef"] != region_name):
                        raise ValueError("Region identity differs")
                    ratio = max(abs(row["means"][j]-expect["mean"])/expect["meanTolerance"],
                                abs(row["sampleVariances"][j]-expect["sampleVariance"])/expect["varianceTolerance"])
                    summary = counters[version]
                    summary["comparisons"] += 1
                    summary["withinBound"] += int(ratio <= 1)
                    summary["maxErrorOverBound"] = max(summary["maxErrorOverBound"], ratio)
                    if ratio > 1:
                        summary["failures"].append(dict(pair=pair["pair"], region=region_name,
                                                        axis=("LEFT", "RIGHT", "LEFT_MINUS_RIGHT")[j],
                                                        errorOverBound=ratio))
    if counters["candidate"]["comparisons"] != 150 or counters["candidate"]["withinBound"] != 150:
        raise ValueError("Candidate missed exact reviewed bounds")
    result = dict(schema="BKL051_M51_PAIR_ARITHMETIC_REAL_INPUTS_V1", proposalSha256=PROPOSAL_PIN,
                  integerOracleSha256=ORACLE_PIN, observedFlats=10, pairs=5, regionsPerPair=10,
                  callbacksExercisedInNodeOnly=True, results=counters, admissionRequested=False,
                  nativeExecutions=0, scientificClosures=0)
    with out.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, sort_keys=True, indent=2, allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
