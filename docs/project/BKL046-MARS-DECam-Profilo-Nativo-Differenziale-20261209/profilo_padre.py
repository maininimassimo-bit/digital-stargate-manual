"""Verify the live profile on the original pipe before accepting SPFC frames."""

from hashlib import sha256
from pathlib import Path

from pubblica import decode
from server import ScientificPipe
from trasporto import ARMS, canonical, require


class ProfiledScientificPipe(ScientificPipe):
    def __init__(self, *args, make_profile, verify_artifacts, **kwargs):
        require(callable(make_profile) and callable(verify_artifacts), "DECAM_PARENT_PROFILE_CONFIGURATION")
        self._profile_ready = None
        self._profile_attempted = False

        def verify_bound_artifacts(slot, reply):
            profile = self._profile_ready
            require(profile is not None, "DECAM_PARENT_PROFILE_REQUIRED")
            record = reply["evidence"]["record"]
            require(record["scope"]["settingsSha256"] == profile["settingsSha256"]
                    and record["scope"]["catalogSha256"] == profile["catalogSha256"],
                    "DECAM_PARENT_PROFILE_EVIDENCE")
            verified = verify_artifacts(slot, reply)
            self._guard_publication()
            leaf = f"stage-{ARMS.index(slot['arm'])+1}-calibration.json"
            with (Path(self._directory) / leaf).open("rb") as stream:
                raw = stream.read(32769)
            ref = reply["artifacts"]["calibration"]
            require(len(raw) <= 32768 and ref["byteLength"] == len(raw) and ref["sha256"] == sha256(raw).hexdigest(),
                    "DECAM_PARENT_PROFILE_CALIBRATION_PIN")
            calibration = decode(raw)
            require(calibration["scope"]["settingsSha256"] == profile["settingsSha256"]
                    and calibration["scope"]["catalogSha256"] == profile["catalogSha256"]
                    and calibration["configuredGaiaSha256"] == profile["configuredGaiaSha256"]
                    and canonical(calibration["filterExports"]) == canonical(profile["filterExports"]),
                    "DECAM_PARENT_PROFILE_CALIBRATION")
            self._guard_publication()
            return verified

        super().__init__(*args, verify_artifacts=verify_bound_artifacts, **kwargs)
        self._make_profile = make_profile

    def check_spfc(self, connection, field):
        # Interface used by the existing verifier for its three profile frames.
        require(connection is self._connection and field == "Orion" and self._next == 0,
                "DECAM_PARENT_PROFILE_CHANNEL")
        self._guard_publication()

    def receive_profile(self, *, seconds=20):
        require(not self._profile_attempted and self._next == 0, "DECAM_PARENT_PROFILE_ORDER")
        self._profile_attempted = True
        self._guard_publication()
        verifier = self._make_profile(self._connection, self)
        proof = verifier.run(seconds=seconds)
        self._guard_publication()
        after = sha256(proof["filters_after"]).hexdigest()
        self._profile_ready = {
            "settingsSha256": proof["approved_settings_sha256"],
            "configuredGaiaSha256": sha256(canonical(proof["configured_gaia"])).hexdigest(),
            "catalogSha256": after,
            "filterExports": {"baselineCatalogSha256": sha256(proof["filters_before"]).hexdigest(),
                              "readbackCatalogSha256": after},
        }
        return {**self._profile_ready, "filterExports": dict(self._profile_ready["filterExports"])}

    def receive_spfc(self, arm, *, seconds=5):
        require(self._profile_ready is not None, "DECAM_PARENT_PROFILE_REQUIRED")
        return super().receive_spfc(arm, seconds=seconds)

    def receive_stage(self, arm, *, request_sha256, seconds=5):
        require(self._profile_ready is not None, "DECAM_PARENT_PROFILE_REQUIRED")
        return super().receive_stage(arm, request_sha256=request_sha256, seconds=seconds)
