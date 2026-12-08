import hashlib
import json
from pathlib import Path
import runpy
import sys

run = runpy.run_path(sys.argv[1])
nonce = "a" * 24
sid = "S-1-5-80-1-2-3-4-5"
pin = "a" * 64
role = "arb"
service = "DSGZtfR3Arb" + nonce
assert run["parse_launch"]([role,nonce,service,sid,pin]) == (role,nonce,service,sid,pin)

def reject(fn, args, expected):
    try:
        fn(*args)
    except ValueError as error:
        assert str(error) == expected
    else:
        raise AssertionError(expected)

reject(run["parse_launch"], (["arb",nonce,"DSGMarsV12Arb",sid,pin],), "ZTF_SCM_SERVICE_NAME")
reject(run["parse_launch"], (["rq",nonce,service,sid,pin],), "ZTF_SCM_SERVICE_NAME")
reject(run["parse_launch"], ([role,nonce,service,"S-1-5-18",pin],), "ZTF_SCM_ARGUMENT_PIN")
base = run["LAB"] / nonce
inputs = {name: pin for name in run["INPUTS"]}
descriptor = dict(schema="ZTF_ORIENTATION_WINDOWS_ISSUER_V1", role=role, outputRoot=str(base/"out"),
                  vaultBlob=str(base/"custody"/role/"fixture.dpapi"), inputSha256=inputs)
def encoded(value):
    raw = json.dumps(value, sort_keys=True).encode()
    return raw, hashlib.sha256(raw).hexdigest()
raw,digest=encoded(descriptor)
assert run["decode_descriptor"](raw,digest,role,nonce)==inputs
reject(run["decode_descriptor"],(raw,pin,role,nonce),"ZTF_SCM_BUNDLE_PIN")
raw,digest=encoded(dict(descriptor,vaultBlob="C:/Program Files/DSG-MARS-v12-Signer/vault/arb/key.dpapi"))
reject(run["decode_descriptor"],(raw,digest,role,nonce),"ZTF_SCM_LAB_DESCRIPTOR")
raw,digest=encoded(dict(descriptor,outputRoot="K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state"))
reject(run["decode_descriptor"],(raw,digest,role,nonce),"ZTF_SCM_LAB_DESCRIPTOR")
raw,digest=encoded(dict(descriptor,inputSha256={"trust.json":pin}))
reject(run["decode_descriptor"],(raw,digest,role,nonce),"ZTF_SCM_INPUT_PINS")
for name, digest in run["MODULES"].items():
    assert hashlib.sha256((Path(sys.argv[1]).parent/name).read_bytes()).hexdigest()==digest
try:
    run["verify_identity"](Path("C:/Windows/System32"),{},sid)
except ValueError as error:
    assert str(error) in ("ZTF_SCM_SESSION","ZTF_SCM_RESTRICTED_TOKEN")
else:
    raise AssertionError("Interactive test unexpectedly passed service identity check")
print(json.dumps(dict(preflightChecks=11,scmStarted=False,admissionRequested=False,pixInsightStarted=False)))
