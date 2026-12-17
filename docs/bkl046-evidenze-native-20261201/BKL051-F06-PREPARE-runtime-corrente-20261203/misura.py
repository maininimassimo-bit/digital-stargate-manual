from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys

trial = Path(sys.argv[1])
sys.path.insert(0, str(trial / "package"))
from tools.scientific_transients.calibration_batch_preparation import build_proposal
from tools.scientific_transients.dark_batch_storage import calibration_storage_estimate
plan = json.loads((trial / "TEST-ONLY-plan.json").read_bytes())

def read(field):
    record = plan[field]
    raw = Path(record["path"]).read_bytes()
    if len(raw) != record["byteLength"] or sha256(raw).hexdigest() != record["sha256"]:
        raise ValueError("Frozen plan input differs")
    return raw

contract = json.loads(read("calibrationContract"))
envelope = read("calibrationEnvelope")
gate = read("calibrationEnvelopeGate")
proposal = build_proposal(contract, envelope, gate, plan["selectedGroupRef"],
                          plan["f06Storage"]["historicalOutputParent"], plan["operationRef"])
estimate = calibration_storage_estimate(proposal, contract, envelope, gate, allow_calibration_pairs=True)
free = shutil.disk_usage(plan["root"]).free
print(json.dumps(dict(outputDrive="O:", requiredFreeBytes=estimate["requiredFreeBytes"],
                      freeBytes=free, deficitBytes=max(0, estimate["requiredFreeBytes"]-free),
                      frameCount=proposal["selectedFrameCount"], sourceCopies=estimate["sourceCopies"],
                      nativeScratchAndUnboundedLogsCovered=estimate["nativeScratchAndUnboundedLogsCovered"])))