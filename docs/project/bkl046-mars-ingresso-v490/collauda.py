from hashlib import sha256
import json
from pathlib import Path
import runpy
import tempfile

root = Path(__file__).parent
ns = runpy.run_path(str(root / "ingresso.py"))
verify = ns["verify_reviews"]
encode = lambda row: (json.dumps(row, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()
digest = lambda raw: sha256(raw).hexdigest()
original = (root / "piano.json").read_bytes()
plan_sha = digest(original)

def reject(fn, reason):
    try:
        fn()
    except (ValueError, FileNotFoundError) as error:
        assert type(error).__name__ == reason or str(error) == reason, error
    else:
        raise AssertionError(reason)

with tempfile.TemporaryDirectory() as raw:
    directory = Path(raw)
    (directory / "piano.json").write_bytes(original)
    arb = {"schema": "BKL046_MARS_REVIEW_RECEIPT_V1", "role": "ARB", "reviewer": ns["REVIEWERS"]["ARB"],
           "scope": ns["SCOPE"], "decision": "APPROVED", "planSha256": plan_sha}
    arb_bytes = encode(arb)
    arb_sha = digest(arb_bytes)
    (directory / "arb.json").write_bytes(arb_bytes)
    rq = {**arb, "role": "RQ", "reviewer": ns["REVIEWERS"]["RQ"], "arbReceiptSha256": arb_sha}
    rq_bytes = encode(rq)
    rq_sha = digest(rq_bytes)
    path = directory / "rq.json"
    call = lambda pin: verify(plan_sha, arb_sha, pin, directory=directory)
    reject(lambda: call(rq_sha), "FileNotFoundError")
    path.write_bytes(rq_bytes)
    assert call(rq_sha) == json.loads(original)
    reject(lambda: call(arb_sha), "MARS_ENTRY_DISTINCT_REVIEWS")
    path.write_bytes(rq_bytes + b" ")
    reject(lambda: call(rq_sha), "MARS_ENTRY_PIN_MISMATCH")
    for key, value in (("role", "ARB"), ("reviewer", ns["REVIEWERS"]["ARB"]),
                       ("planSha256", "0" * 64), ("arbReceiptSha256", "0" * 64),
                       ("decision", "PENDING"), ("scope", "NATIVE_PIXINSIGHT")):
        wrong = encode({**rq, key: value})
        path.write_bytes(wrong)
        reject(lambda: call(digest(wrong)), "MARS_ENTRY_REVIEW_RQ")
assert not (root / "arb.json").exists() and not (root / "rq.json").exists()
print(json.dumps({"offlineReviewGate": True, "missingReceiptRejected": True, "reviewLinkValidated": True,
                  "mutatedOrTransplantedReceiptsRejected": True, "adapterInvoked": False}))