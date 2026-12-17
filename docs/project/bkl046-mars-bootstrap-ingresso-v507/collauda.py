from hashlib import sha256
import json
from pathlib import Path
import runpy
import tempfile

here = Path(__file__).parent
ns = runpy.run_path(str(here/"ingresso.py"))
enc, check = ns["encode"], ns["verify_reviews"]
bundle = (here/"attivazione.json").read_bytes()
pin = sha256(bundle).hexdigest()
assert bundle == enc(ns["expected_bundle"]())
with tempfile.TemporaryDirectory() as name:
    root = Path(name)
    (root/"attivazione.json").write_bytes(bundle)
    base = {"schema":"BKL046_MARS_BOOTSTRAP_START_REVIEW_RECEIPT_V1","decision":"APPROVED",
            "scope":ns["SCOPE"],"bundleSha256":pin,"planSha256":ns["PLAN"]}
    arb = enc({**base,"role":"ARB","reviewer":ns["REVIEWERS"]["ARB"]})
    a_pin = sha256(arb).hexdigest()
    (root/"arb.json").write_bytes(arb)
    rq = {**base,"role":"RQ","reviewer":ns["REVIEWERS"]["RQ"],"arbReceiptSha256":a_pin}
    try:
        check(pin,a_pin,"1"*64,directory=root)
    except FileNotFoundError:
        pass
    else:
        raise AssertionError("RQ omission accepted")
    current = enc(rq)
    path = root/"rq.json"
    path.write_bytes(current)
    assert check(pin,a_pin,sha256(current).hexdigest(),directory=root)["startServiceOnce"] is True
    for replacement in ({"scope":"START_SERVICE"},{"bundleSha256":"a"*64},
                        {"arbReceiptSha256":"b"*64},{"reviewer":ns["REVIEWERS"]["ARB"]}):
        wrong = enc({**rq,**replacement})
        path.write_bytes(wrong)
        try:
            check(pin,a_pin,sha256(wrong).hexdigest(),directory=root)
        except ValueError as exc:
            assert str(exc) == "MARS_BOOTSTRAP_ENTRY_RQ"
        else:
            raise AssertionError(replacement)
assert not (here/"arb.json").exists() and not (here/"rq.json").exists()
print(json.dumps({"bundleSha256":pin,"twoReviewGate":True,"wrongReviewScopesRejected":True,
                  "missingReviewRejected":True,"adapterExecuted":False,"serviceStarted":False}))