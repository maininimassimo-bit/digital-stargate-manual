"""Exercise the installed R4 observer on real processes and a replica registry."""
from base64 import b64encode
from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile


HERE = Path(__file__).resolve().parent
API = runpy.run_path(str(HERE / "leggi.py"))
OLD = HERE.parent / "BKL046-MARS-DECam-Lettore-Broker-V4-20261210/collauda.py"
assert sha256(OLD.read_bytes()).hexdigest() == "7162c3ccf13140f1bdec6cc9300503727c810f584782139dfa25c08ee83b01ad"


def exercise():
    fixture = runpy.run_path(str(OLD))
    installed = fixture["reader"]()
    guard = API["component"]("lease")
    records = API["component"]("claim")
    claim = {"operation": installed["OPERATION"], "sessionNonce": "a" * 32,
             "enrollmentSha256": "b" * 64, "operatorGrantSha256": "c" * 64, "subjectSha256": "d" * 64}
    before = installed["installed_material"]()
    canonical_state = installed["ROOT"] / "state"
    assert not (canonical_state / "active.json").exists()
    with ExitStack() as stack:
        replica = Path(stack.enter_context(tempfile.TemporaryDirectory(prefix="dsg-decam-broker-lease-"))) / "replica"
        work = Path(stack.enter_context(tempfile.TemporaryDirectory(prefix="dsg-decam-deploy-read-", dir="O:/")))
        enrolled, actions = work / "enrolled", work / "actions"
        enrolled.mkdir()
        actions.mkdir()
        guardian = fixture["launch"](stack, "guardian", replica)
        ready = fixture["receive"](guardian)
        assert ready["status"] == "LEASE_READY"
        parent = fixture["launch"](stack, "parent", replica)
        original = fixture["receive"](parent)
        fixture["send"](guardian, {"command": "BIND_ORIGINAL", "pid": parent.pid,
                                   "creationFiletime": original["creationFiletime"]})
        ack = fixture["receive"](guardian)
        assert ack["status"] == "ORIGINAL_BOUND"
        active, acquired, record = installed["reads"].read_records(replica, guardian.pid)
        assert active[0] == acquired[0]
        canonical = installed["PINS"]
        scope = dict(operation=installed["OPERATION"], reservation=ready["reservation"], session=original["session"],
                     request="deployment-issuer-fixture", originalParentPid=parent.pid,
                     currentSha256=canonical[installed["ROOT"] / "CURRENT.json"],
                     r4ManifestSha256=canonical[installed["ROOT"] / "MANIFEST-R4.json"])
        grant = {key: scope[key] for key in ("operation", "reservation", "currentSha256", "r4ManifestSha256")}
        grant.update(milestone="BKL-046", guardianPid=guardian.pid, activeSha256=installed["digest"](active[0]),
                     originalSha256=installed["digest"](record[0]))
        fd3 = dict(scope={**scope, "originalParentFiletime": original["creationFiletime"]},
                   ack=ack, grant=grant, guardian_pid=guardian.pid)
        own = fixture["identity"](installed, os.getpid())
        usage = {str(item.name): str(item) for item in (enrolled, actions)}
        usage.update({item.name+"_id": list(records["directory_id"](item)) for item in (enrolled, actions)})
        claim_raw = records["original_claim"](claim)
        file = enrolled / (claim["sessionNonce"] + ".json")
        file.write_bytes(claim_raw)
        handoff = dict(scope=scope, fd3=fd3, callerPid=own["pid"], callerFiletime=own["creationFiletime"],
                       bridge={}, observer={}, operatorSid="fixture", usage=usage,
                       acquisitionSha256=sha256(claim_raw).hexdigest())

        def observe(**binding):
            return guard["bind_lease"](lambda **args: installed["_observe_existing"](replica, **args), **binding)

        def sample(row=handoff, acquired_claim=claim):
            return API["observe_handoff"](row, acquired_claim, observe, records)

        first = sample()
        assert first == sample()
        assert first["lease"]["originalParentFiletime"] == original["creationFiletime"]
        assert first["acquisition"] == dict(action="ACQUIRE", claimSha256=handoff["acquisitionSha256"],
                                             sessionNonce=claim["sessionNonce"])
        reject = fixture["reject"]
        reject(lambda: sample({**handoff, "callerFiletime": "1"}), "DECAM_R4_CALLER_FILETIME")
        reject(lambda: sample(acquired_claim={**claim, "operatorGrantSha256": "e" * 64}),
               "DECAM_CONSUME_ACQUISITION_PIN")
        wrong_usage = {**usage, "enrolled_id": list(usage["enrolled_id"])}
        wrong_usage["enrolled_id"][1] += 1
        reject(lambda: sample({**handoff, "usage": wrong_usage}), "DECAM_CONSUME_DIRECTORY_PIN")
        file.write_bytes(claim_raw+b" ")
        reject(sample, "DECAM_CONSUME_ACQUISITION_BYTES")
        replacement = file.with_suffix(".tmp")
        replacement.write_bytes(claim_raw)
        os.replace(replacement,file)
        after = sample()
        assert after["lease"] == first["lease"] and after["acquisition"] == first["acquisition"]
        assert after["acquisitionIdentity"] != first["acquisitionIdentity"]
        parent.stdin.close()
        assert parent.wait(timeout=5) == 37
        reject(sample, "ORIGINAL_PROCESS_NOT_LIVE")
        assert not (replica / f"{scope['reservation']}-released.json").exists()

    payload = dict(servicePid=123, imagePathSha256="a"*64, handoff=b64encode(b"{}").decode(), claim={})
    ordinary = subprocess.run([sys.executable,"-I","-S","-B",str(HERE/"leggi.py")],
                              input=json.dumps(payload).encode(),capture_output=True,timeout=10)
    assert ordinary.returncode == 13 and ordinary.stderr.strip() == b"DECAM_DEPLOYMENT_GUARD_TOKEN"
    assert installed["installed_material"]() == before and not (canonical_state/"active.json").exists()
    print(json.dumps(dict(realProcesses=True, installedR4Replica=True, actualNtfsClaimOnO=True,
                          sameBytesReplacementDetected=True, differentClaimRefused=True, invalidDirectoryIdRefused=True,
                          callerFiletimeMismatchRefused=True, exitedParentRefused=True, tamperedClaimRefused=True,
                          ordinaryTokenRefused=True, canonicalAdmissionRequested=False, canonicalRegistryWritten=False,
                          pixInsightStarted=False),indent=2))


if __name__ == "__main__":
    exercise()