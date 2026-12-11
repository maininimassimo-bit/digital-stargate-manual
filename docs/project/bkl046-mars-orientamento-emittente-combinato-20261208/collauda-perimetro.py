from copy import deepcopy
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

source = Path(sys.argv[1])
sys.path.insert(0, sys.argv[2])
spec = spec_from_file_location("emittente_fixture", source)
worker = module_from_spec(spec)
spec.loader.exec_module(worker)

nonce = "a" * 24
service = "DSGZtfR3Op" + nonce
record = dict(admitted={"operation": worker.OPERATION}, claim={}, configuration={
    "claimDirectory": f"O:/BKL046-R3-QtReplica-{nonce}/BKL046-R3-QtClaim-{nonce}"
    }, state=f"O:/BKL046-R3-QtReplica-{nonce}/state", directoryId=[], original={}, guardian={},
    observer={}, observerPublic={}, caller=1, pins={}, ownerSha256="b" * 64, blobSha256="c" * 64,
    logonSid="S-1-5-5-1-2", issuerSid=worker.service_sid(service),
    observerAddress=worker.endpoint(nonce, "observer"), issuerAddress=worker.endpoint(nonce, "issuer"))
assert worker.scope(nonce, service, record)[0] == worker.LAB / nonce
assert record["observerAddress"] != record["issuerAddress"]

def rejects(change, name, expected):
    candidate = deepcopy(record)
    candidate.update(change)
    try:
        worker.scope(nonce, name, candidate)
    except ValueError as error:
        assert str(error) == expected
    else:
        raise AssertionError(expected)

rejects({}, "DSGMarsV13Operator", "ZTF_COMBINED_SERVICE")
rejects({"state": "K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state"},
        service, "ZTF_COMBINED_STATE_SCOPE")
rejects({"configuration": {"claimDirectory": "O:/another-claim"}}, service, "ZTF_COMBINED_STATE_SCOPE")
rejects({"issuerSid": "S-1-5-18"}, service, "ZTF_COMBINED_BINDING")
rejects({"issuerAddress": record["observerAddress"]}, service, "ZTF_COMBINED_PIPE_IDENTITY")
rejects({"extra": "arbitrary input"}, service, "ZTF_COMBINED_REQUEST_FIELDS")
try:
    worker.verify_service(service, nonce)
except ValueError as error:
    assert str(error) == "ZTF_COMBINED_RESTRICTED_SESSION"
else:
    raise AssertionError("Current shell unexpectedly seen as restricted service")
print('{"scopeChecks":9,"scmStarted":false,"pixInsightStarted":false,"admissionRequested":false}')
