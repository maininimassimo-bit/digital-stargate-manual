"""Verify both offline deposits in a process independent of the publisher."""
import json
from pathlib import Path
import sys
from hashlib import sha256

here = Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from archive_readback import PermanentReadback, root_id
from aperture_postexit import read
from terminal_contract import unique_fields

lab, physical, hosted = map(Path,sys.argv[1:])
claim = json.loads((lab / "deposito.json").read_bytes())

def pinned(path, pin, cap):
    raw = read(path, cap)
    if sha256(raw).hexdigest() != pin:
        raise ValueError("IGAPS_DEPOSIT_PIN")
    return raw

roots = {role:dict(path=str(p),identity=root_id(p))
         for role,p in (("H_PHYSICAL",physical),("K_HOSTED_VM",hosted))}
verify = PermanentReadback(roots,pinned,lambda raw:json.loads(raw,object_pairs_hook=unique_fields))
proof = verify(claim,claim)
if proof["copiesVerified"] != 2 or claim["releaseAuthorized"] is not False:
    raise ValueError("IGAPS_DEPOSIT_SCOPE")
try:
    verify(claim,{**claim,"receiptSha256":"0"*64})
except ValueError as error:
    assert str(error) == "IGAPS_DEPOSIT_PIN"
else:
    raise AssertionError("incorrect receipt accepted")
print(json.dumps(dict(proof, independentReadback=True, deliberatelyWrongReceiptRejected=True,
                      fixture=True, releaseAuthorized=False)))
