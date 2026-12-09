"""Own the Gaia profile, ordered scientific requests and terminal evidence."""

from hashlib import sha256
import json
import os
from pathlib import Path
from time import monotonic
from types import MappingProxyType

from artefatti import DifferentialArtifacts, NativeReadLocks
from budget import load_budget
from profilo_padre import ProfiledScientificPipe
from terminale import DifferentialTerminal
from trasporto import ARMS, canonical, require


PLAN_SHA = "44295affa83d40494c39610e7f807b8473bd4cce20658d47eb9d34fb2deee63a"


class DifferentialScientificParent:
    def __init__(self, connection, producer, *, plan_file, scope, launch_facts, invocations, directory,
                 binding_sha256, budget_raw, budget_sha256, make_profile, assert_admitted, assert_directory, attested_identity,
                 verify_product, read_xisf):
        body = Path(plan_file).read_bytes()
        require(sha256(body).hexdigest() == PLAN_SHA, "DECAM_PARENT_DIFFERENTIAL_PLAN_PIN")
        plan = json.loads(body)
        require(plan["armOrder"] == list(ARMS), "DECAM_PARENT_DIFFERENTIAL_PLAN_ORDER")
        self._budget = load_budget(budget_raw, budget_sha256, PLAN_SHA)
        self._stage_scope = MappingProxyType({key: scope[key] for key in ("operation", "reservation", "session", "request")})
        self._scope = MappingProxyType(dict(scope))
        self._invocations = dict(invocations)
        self._directory = Path(directory)
        self._attempted = False
        self._stages = []

        def artifact_admission(observed):
            return observed == self._stage_scope and assert_admitted(self._scope) is True and producer.observe() == launch_facts

        self._guard = lambda: artifact_admission(self._stage_scope) and assert_directory(self._directory) is True
        require(self._guard(), "DECAM_PARENT_DIFFERENTIAL_ADMISSION")
        self._artifacts = DifferentialArtifacts(directory, session_scope=self._stage_scope, invocations=invocations,
                assert_live=artifact_admission, assert_directory=assert_directory, attested_identity=attested_identity,
                verify_product=verify_product, read_xisf=read_xisf)
        self._pipe = ProfiledScientificPipe(connection, producer, scope=self._scope, launch_facts=launch_facts,
                invocations=invocations, input_pins={arm: plan["stages"][arm]["spfc"]["inputFitsSha256"] for arm in ARMS},
                directory=directory, assert_directory=assert_directory, assert_admitted=assert_admitted,
                make_profile=make_profile, hold_spfc=self._artifacts.hold_spfc, verify_artifacts=self._artifacts.verify_final)
        self._terminal = DifferentialTerminal(self._directory, scope, invocations, binding_sha256,
                assert_live=self._guard, assert_artifacts=lambda: self._artifacts.terminal_custody(self._stages),
                open_locks=NativeReadLocks)

    def _publish_request(self, arm, sequence):
        require(self._guard(), "DECAM_PARENT_DIFFERENTIAL_ADMISSION")
        slot = dict(self._stage_scope, field="Orion", arm=arm, invocation=self._invocations[arm])
        request = canonical(dict(descriptorSha256=self._scope["descriptorSha256"], nonce=self._scope["nonce"],
                                 schema="BKL046_DECAM_DIFFERENTIAL_REQUEST_V1", scope=slot, sequence=sequence))
        destination = self._directory / f"stage-{sequence}-request.json"
        temporary = self._directory / f"stage-{sequence}-request.incoming"
        stream = temporary.open("xb")
        try:
            with stream:
                stream.write(request)
                stream.flush()
                os.fsync(stream.fileno())
            require(self._guard(), "DECAM_PARENT_DIFFERENTIAL_ADMISSION")
            os.link(temporary, destination)
        finally:
            temporary.unlink()
        require(self._guard() and destination.read_bytes() == request, "DECAM_PARENT_DIFFERENTIAL_REQUEST_READBACK")
        return sha256(request).hexdigest()

    def run(self):
        require(not self._attempted, "DECAM_PARENT_DIFFERENTIAL_CONSUMED")
        self._attempted = True
        overall=monotonic()+self._budget.overall

        def seconds(cap):
            remaining=min(cap,overall-monotonic())
            require(remaining>0,"DECAM_PARENT_DIFFERENTIAL_DEADLINE")
            return remaining

        self._pipe.receive_profile(seconds=seconds(self._budget.profile))
        request_digests = {}
        for sequence, arm in enumerate(ARMS, 1):
            seconds(self._budget.spfc)
            request_digests[arm] = self._publish_request(arm, sequence)
            self._pipe.receive_spfc(arm, seconds=seconds(self._budget.spfc))
            result = self._pipe.receive_stage(arm, request_sha256=request_digests[arm], seconds=seconds(self._budget.mgc))
            self._stages.append(result)
            if not result["modelReviewed"]:
                break
        # A diagnostic stop still needs a sealed receipt to authorize ordinary close.
        seconds(self._budget.overall)
        terminal=self._terminal.seal(self._stages, request_digests)
        seconds(self._budget.overall)
        return terminal

    def observe(self):
        return self._terminal.observe()

    def release_original(self, confirm_exit):
        require(confirm_exit(self._stage_scope) is True, "DECAM_PARENT_DIFFERENTIAL_EXIT_REQUIRED")
        self._terminal.release(lambda: confirm_exit(self._stage_scope) is True)
        self._artifacts.release_original(confirm_exit)
