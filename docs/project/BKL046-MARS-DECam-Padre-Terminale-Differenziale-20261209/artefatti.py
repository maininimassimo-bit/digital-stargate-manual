"""Verify and retain the actual files referenced by each differential reply."""

from hashlib import sha256
from math import isfinite
from pathlib import Path
from types import MappingProxyType

from astropy.wcs import WCS
import numpy as np

from custodia import NativeReadLocks, file_identity
from pubblica import decode
from trasporto import ARMS, HEX, canonical, require


FILES = {
    "calibration": ("calibration.json", 32768),
    "calibratedImage": ("calibrated.xisf", 80*1024**2),
    "console": ("console.txt", 1024**2),
    "model": ("model.xisf", 80*1024**2),
}

def same_format_proof(expected, actual):
    if type(actual) is not dict or set(expected) != set(actual):
        return False
    coordinate = "wcsKeywordMaximumArcsec"
    maximum = actual.get(coordinate)
    if type(maximum) not in (int, float) or not isfinite(maximum) or maximum != expected[coordinate]:
        return False
    return all(type(actual[key]) is type(value) and actual[key] == value
               for key, value in expected.items() if key != coordinate)


class DifferentialArtifacts:
    def __init__(self, directory, *, session_scope, invocations, assert_live,
                 assert_directory, attested_identity, verify_product, read_xisf):
        self._directory = Path(directory)
        require(self._directory.is_absolute() and set(invocations) == set(ARMS), "DECAM_ARTIFACT_PLAN")
        self._scope = MappingProxyType(dict(session_scope))
        self._invocations = dict(invocations)
        self._assert_live = assert_live
        self._assert_directory = assert_directory
        self._attested_identity = attested_identity
        self._verify_product = verify_product
        self._read_xisf = read_xisf
        self._held = {}
        self._identities = set()
        self._preverified = {}
        self._finished = set()
        self._closing = False

    def _live(self):
        require(not self._closing and self._assert_live(self._scope) is True, "DECAM_ARTIFACT_ADMISSION")

    def _directory_guard(self):
        self._live()
        require(self._assert_directory(self._directory) is True, "DECAM_ARTIFACT_DIRECTORY")

    def _arm(self, slot):
        arm = slot.get("arm")
        require(isinstance(arm, str) and arm in self._invocations and slot.get("field") == "Orion"
                and slot.get("invocation") == self._invocations[arm]
                and all(type(slot.get(key)) is type(value) and slot[key] == value for key, value in self._scope.items()),
                "DECAM_ARTIFACT_SCOPE")
        self._directory_guard()
        return arm

    def _hold(self, slot, kind, ref):
        arm = self._arm(slot)
        suffix, limit = FILES[kind]
        require(type(ref) is dict and set(ref) == {"sha256", "byteLength"} and type(ref["byteLength"]) is int
                and 0 < ref["byteLength"] <= limit and isinstance(ref["sha256"], str)
                and HEX.fullmatch(ref["sha256"]), "DECAM_ARTIFACT_PIN")
        key = (arm, kind)
        require(key not in self._held, "DECAM_ARTIFACT_REPLAY")
        target = self._directory / f"stage-{ARMS.index(arm)+1}-{suffix}"
        identity = self._attested_identity(slot, kind, ref)
        require(type(identity) is tuple and len(identity) == 5 and all(type(value) is int for value in identity)
                and identity[-1] == ref["byteLength"] and identity[:2] not in self._identities,
                "DECAM_ARTIFACT_IDENTITY")

        def verify_path():
            self._directory_guard()
            require(file_identity(target) == identity, "DECAM_ARTIFACT_IDENTITY")

        lock = NativeReadLocks([{"path": target.as_posix(), **ref}], guard=verify_path, progress_guard=self._live)
        self._held[key] = (lock, target, dict(ref), identity)
        self._identities.add(identity[:2])
        return self._read(key)

    def _read(self, key):
        lock, target, ref, _ = self._held[key]
        lock.verify()
        with target.open("rb") as stream:
            data = stream.read(ref["byteLength"]+1)
        require(len(data) == ref["byteLength"] and sha256(data).hexdigest() == ref["sha256"],
                "DECAM_ARTIFACT_READBACK")
        return data

    def hold_spfc(self, slot, length, pin):
        arm = self._arm(slot)
        require(arm not in self._preverified, "DECAM_ARTIFACT_PRE_MGC_REPLAY")
        pixels = self._hold(slot, "calibratedImage", {"byteLength": length, "sha256": pin})
        proof = self._verify_product(slot, pixels)
        require(proof.get("arm") == arm and proof.get("xisfSha256") == pin, "DECAM_ARTIFACT_PRE_MGC_PROOF")
        self._preverified[arm] = dict(proof)
        return dict(proof)

    def verify_final(self, slot, reply):
        arm = self._arm(slot)
        require(arm in self._preverified and arm not in self._finished, "DECAM_ARTIFACT_FINAL_ORDER")
        self._finished.add(arm)
        evidence, refs = reply["evidence"], reply["artifacts"]
        record = evidence["record"]
        proof = self._preverified[arm]
        has_model = evidence.get("nativeOutcome") == "MODEL_READ_BACK"
        required = set(FILES) if has_model else set(FILES)-{"model"}
        require(set(refs) == required and refs["calibratedImage"] == self._held[(arm, "calibratedImage")][2]
                and same_format_proof(proof, evidence.get("formatReadback"))
                and record.get("consoleSha256") == refs["console"]["sha256"]
                and record.get("scope", {}).get("spfcReceiptSha256") == refs["calibration"]["sha256"]
                and type(record.get("startOrdinal")) is int and type(record.get("endOrdinal")) is int
                and 0 < record["startOrdinal"] < record["endOrdinal"], "DECAM_ARTIFACT_FINAL_BINDING")
        for key, value in slot.items():
            require(type(record["scope"].get(key)) is type(value) and record["scope"][key] == value,
                    "DECAM_ARTIFACT_FINAL_SCOPE")
        calibrated = self._read((arm, "calibratedImage"))
        raw_calibration = self._hold(slot, "calibration", refs["calibration"])
        self._hold(slot, "console", refs["console"])
        calibration = decode(raw_calibration)
        readback = calibration.get("xisfReadback", {})
        require(calibration.get("executeGlobal") is True and calibration.get("isValid") is True
                and readback.get("sha256") == refs["calibratedImage"]["sha256"]
                and type(readback.get("endOrdinal")) is int and readback["endOrdinal"] < record["startOrdinal"]
                and calibration.get("scope", {}).get("calibratedImageSha256") == readback["sha256"]
                and canonical(readback.get("scope")) == canonical(calibration["scope"])
                and all(calibration["scope"].get(key) == value for key, value in slot.items()),
                "DECAM_ARTIFACT_CALIBRATION_SCOPE")
        if not has_model:
            require(evidence["nativeOutcome"] == "NATIVE_CAUSE_UNPROVEN"
                    and type(record.get("executeGlobal")) is bool and type(record.get("isValid")) is bool
                    and not (record["executeGlobal"] and record["isValid"]) and evidence["modelReadback"] is None,
                    "DECAM_ARTIFACT_DIAGNOSTIC")
            return False
        model = self._hold(slot, "model", refs["model"])
        model_readback = evidence["modelReadback"]
        require(record.get("executeGlobal") is True and record.get("isValid") is True
                and model_readback.get("readWithoutNormalization") is True
                and model_readback.get("modelSha256") == refs["model"]["sha256"]
                and canonical(model_readback.get("scope")) == canonical(record["scope"])
                and type(model_readback.get("endOrdinal")) is int and model_readback["endOrdinal"] > record["endOrdinal"],
                "DECAM_ARTIFACT_MODEL_READBACK")
        reference_header, _ = self._read_xisf(calibrated, refs["calibratedImage"]["sha256"])
        model_header, plane = self._read_xisf(model, refs["model"]["sha256"])
        require(plane.shape == (4094, 2046) and np.isfinite(plane).all(), "DECAM_ARTIFACT_MODEL_PIXELS")
        grids = np.meshgrid(np.linspace(0, 2045, 33), np.linspace(0, 4093, 33))
        reference, result = (WCS(header).celestial for header in (reference_header, model_header))
        require(reference.has_celestial and result.has_celestial, "DECAM_ARTIFACT_MODEL_WCS")
        separation = reference.pixel_to_world(*grids).separation(result.pixel_to_world(*grids)).arcsec
        require(np.isfinite(separation).all() and np.max(separation) <= 1e-6, "DECAM_ARTIFACT_MODEL_WCS")
        self._directory_guard()
        return True

    def terminal_custody(self, stages):
        self._directory_guard()
        expected = set()
        for stage in stages:
            arm = stage["arm"]
            require(arm in self._finished, "DECAM_ARTIFACT_TERMINAL_STAGE")
            kinds = FILES if stage["modelReviewed"] else set(FILES)-{"model"}
            expected.update((arm, kind) for kind in kinds)
        require(expected == self._held.keys(), "DECAM_ARTIFACT_TERMINAL_ROSTER")
        for _, target, _, identity in self._held.values():
            require(file_identity(target) == identity, "DECAM_ARTIFACT_TERMINAL_IDENTITY")
        self._directory_guard()
        return True

    def release_original(self, confirm_exit):
        require(confirm_exit(self._scope) is True, "DECAM_ARTIFACT_EXIT_REQUIRED")
        self._closing = True
        for key in tuple(self._held):
            self._held[key][0].release()
            del self._held[key]
