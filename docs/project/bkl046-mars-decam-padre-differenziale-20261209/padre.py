"""Compose the differential DECam parent on the admitted original connection."""

from hashlib import sha256
import json
from pathlib import Path
from types import MappingProxyType

from artefatti_integrati import DifferentialArtifacts
from server import ScientificPipe
from trasporto import ARMS, require


PLAN_SHA = "44295affa83d40494c39610e7f807b8473bd4cce20658d47eb9d34fb2deee63a"


class DifferentialParent:
    def __init__(self, connection, producer, *, plan_file, scope, launch_facts, invocations,
                 directory, assert_admitted, assert_directory, attested_identity, verify_product, read_xisf):
        body = Path(plan_file).read_bytes()
        require(sha256(body).hexdigest() == PLAN_SHA, "DECAM_PARENT_DIFFERENTIAL_PLAN_PIN")
        plan = json.loads(body)
        require(plan["armOrder"] == list(ARMS), "DECAM_PARENT_DIFFERENTIAL_PLAN_ORDER")
        stage_scope = MappingProxyType({key: scope[key] for key in ("operation", "reservation", "session", "request")})
        full_scope = MappingProxyType(dict(scope))
        require(assert_admitted(full_scope) is True, "DECAM_PARENT_DIFFERENTIAL_ADMISSION")

        def artifact_admission(observed):
            return observed == stage_scope and assert_admitted(full_scope) is True and producer.observe() == launch_facts

        self._artifacts = DifferentialArtifacts(directory, session_scope=stage_scope, invocations=invocations,
              assert_live=artifact_admission, assert_directory=assert_directory, attested_identity=attested_identity,
              verify_product=verify_product, read_xisf=read_xisf)
        self._pipe = ScientificPipe(connection, producer, scope=full_scope, launch_facts=launch_facts,
              invocations=invocations, input_pins={arm: plan["stages"][arm]["spfc"]["inputFitsSha256"] for arm in ARMS},
              directory=directory, assert_directory=assert_directory, assert_admitted=assert_admitted,
              hold_spfc=self._artifacts.hold_spfc, verify_artifacts=self._artifacts.verify_final)
        self._attempted = False

    def run(self, request_digests, *, stage_seconds=30):
        require(not self._attempted, "DECAM_PARENT_DIFFERENTIAL_CONSUMED")
        self._attempted = True
        require(set(request_digests) == set(ARMS), "DECAM_PARENT_DIFFERENTIAL_REQUESTS")
        results = []
        for arm in ARMS:
            self._pipe.receive_spfc(arm, seconds=stage_seconds)
            result = self._pipe.receive_stage(arm, request_sha256=request_digests[arm], seconds=stage_seconds)
            results.append(result)
            if not result["modelReviewed"]:
                break
        return results

    def release_original(self, confirm_exit):
        self._artifacts.release_original(confirm_exit)
