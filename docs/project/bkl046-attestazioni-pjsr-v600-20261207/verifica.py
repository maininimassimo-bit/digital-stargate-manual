"""Verify documentary evidence integrity and the recorded PJSR closure scope."""
from collections import Counter
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import sys

MATRIX_PIN = "8edad5a01e6df245af5631fb7b33f1274cf295abba92cd62c468220ad8437035"
REHASH_PIN = "f9e130ed1e35d2855367e178e2765139ae36b247458916d02712065cb47e545d"
PENDING = "MET_EXACT_TWO_OBJECT_DEFINITION_REVIEW_CRITERIA_IN_LOCAL_STAGING_PENDING_AUTHORITATIVE_ATTESTATION"

def checked(path, expected):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"Unexpected digest: {path.name}")
    return json.loads(data)

def main(study_root, matrix, row_replay):
    audited = checked(row_replay, REHASH_PIN)
    data = checked(matrix, MATRIX_PIN)
    objects = {f"pjsr_object:{row['id']}": row["objectDefinitionCriterionAttestation"]
               for row in data["rows"] if row["kind"] == "pjsr_object"}
    if set(objects) != {item["requirement"] for item in audited["v599ToV600DocumentaryChanges"]} or len(objects) != 239:
        raise ValueError("Unexpected documentary attestation coverage")

    refs = {}
    occurrences = 0
    criteria = Counter()
    consumer_exceptions = []
    for identity, entry in objects.items():
        if entry["status"] != PENDING or entry["scientificAdmission"] is not False:
            raise ValueError(f"Unexpected attestation scope: {identity}")
        if len(entry["literalCriteria"]) != 2 or len(set(entry["literalCriteria"])) != 2:
            raise ValueError(f"Unexpected criteria count: {identity}")
        criteria.update(entry["literalCriteria"])
        if "nativeConsumerValidation" in entry:
            consumer_exceptions.append(identity)
        elif entry["memberProcessRuntimeCriteriaChanged"] is not False:
            raise ValueError(f"Unexpected runtime criterion state: {identity}")
        for evidence in entry["evidence"]:
            locator = PurePosixPath(evidence.get("file", evidence.get("path")))
            digest = evidence["sha256"]
            if (not locator.parts or locator.parts[0] != "work" or ".." in locator.parts
                or ":" in locator.as_posix() or not re.fullmatch(r"[a-f0-9]{64}", digest)):
                raise ValueError(f"Invalid evidence locator: {identity}")
            if refs.setdefault(locator, digest) != digest:
                raise ValueError(f"Conflicting digest: {locator.name}")
            occurrences += 1

    verified_bytes = 0
    errors = []
    for locator, expected in sorted(refs.items()):
        source = study_root.joinpath(*locator.parts)
        try:
            if not source.resolve(strict=True).is_relative_to(study_root):
                raise ValueError("Evidence leaves study root")
            with source.open("rb") as stream:
                actual = hashlib.file_digest(stream, "sha256").hexdigest()
                size = stream.tell()
            if actual != expected:
                errors.append({"file": locator.name, "expectedSha256": expected, "actualSha256": actual})
            else:
                verified_bytes += size
        except (OSError, ValueError) as error:
            errors.append({"file": locator.name, "expectedSha256": expected, "errorType": type(error).__name__})

    return {
        "schema": "BKL046_PJSR_OBJECT_DOCUMENTARY_EVIDENCE_INTEGRITY_V1",
        "matrixSha256": MATRIX_PIN,
        "rowReplaySha256": REHASH_PIN,
        "documentaryAttestationsPendingAuthoritativeAcceptance": len(objects),
        "documentaryCriteria": dict(sorted(criteria.items())),
        "objectsWithScopedNativeConsumerField": sorted(consumer_exceptions),
        "evidenceReferenceOccurrences": occurrences,
        "evidenceFilesVerified": len(refs) - len(errors),
        "verifiedBytes": verified_bytes,
        "errors": errors,
        "scientificAdmissionsInAttestations": 0,
        "scientificAdjudicationPerformed": False,
    }

if __name__ == "__main__":
    root, matrix, row_replay = (Path(arg).resolve(strict=True) for arg in sys.argv[1:])
    print(json.dumps(main(root, matrix, row_replay), indent=2))
