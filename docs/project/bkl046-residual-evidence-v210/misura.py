from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parent
spec = json.loads((root/"protocollo.json").read_bytes())
for leaf,pin in spec["pins"].items():
    assert sha256((root/leaf).read_bytes()).hexdigest() == pin

file = root/"authority.py"
module = {"__name__":"authority_preflight","__file__":str(file)}
exec(compile(file.read_bytes(),str(file),"exec"),module)
installed = Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1")
server = installed/"coordinator.py"
assert module["canonical_descriptors"](server,installed/"state")["manifestSha256"] == spec["manifestPin"]
for coordinator,state in ((server,root/"state"),(root/"coordinator.py",installed/"state")):
    try:
        module["canonical_descriptors"](coordinator,state)
    except ValueError as error:
        assert str(error)=="canonical R4 state required"
    else:
        raise AssertionError("accepted alternate registry or executable")
directory = Path(sys.argv[1])
directory.mkdir()
subprocess.run([sys.argv[2],str(root/"misura.cjs"),str(directory)],check=True)
report=dict(schema="BKL046_DRIZZLE_CANONICAL_ENDPOINT_TEST_V1", installedDescriptorRead=True,
            canonicalHandoffAccepted=True, rejected=["alternate-state","alternate-coordinator",
            "isolated-scope","foreign-helper","expired-handoff"], canonicalLeaseOpened=False,
            nativeExecutions=0,scientificClosures=0,admissionRequested=False,
            computerUseFailure="WINDOWS_ERROR_3_PATH_UNRESOLVED")
(directory/"riepilogo.json").write_bytes((json.dumps(report,sort_keys=True)+"\n").encode())
print(json.dumps(report,sort_keys=True))
