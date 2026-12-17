from hashlib import sha256
import json
from pathlib import Path
import runpy

root = Path(__file__).parent
ns = runpy.run_path(str(root / "ispeziona.py"))
pins = ns["verified_scm"]().__globals__["SERVICE_CHECKS"]
receipt = json.loads((root / "scm-output-elevato.json").read_text(encoding="utf-8-sig"))
full = receipt["stdout"].encode("ascii")
ordinary = full.split(b"S:", 1)[0] + b"\r\n"
assert receipt["elevated"] is True and receipt["bootId"] == 24 and not receipt["stderr"]
assert sha256(ordinary).hexdigest() == "dafdec3f374dfc53918ac25d920029bbb8d4acdebdbd321de1e576312fe11643"
assert sha256(full).hexdigest() == pins["sdshow"] == receipt["sha256"]
for altered in (ordinary, full.replace(b"(AU;FA;", b"(AU;SA;"), full.replace(b";;;IU)", b";;;BA)")):
    assert altered != full and sha256(altered).hexdigest() != pins["sdshow"]
print(json.dumps({"elevatedOutputMatches": True, "ordinaryOutputRejected": True, "auditMutationRejected": True, "daclMutationRejected": True}))