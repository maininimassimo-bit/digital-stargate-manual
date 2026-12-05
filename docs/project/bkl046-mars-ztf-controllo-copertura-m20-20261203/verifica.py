import copy
from hashlib import file_digest, sha256
import json
from pathlib import Path
import shutil
import sys
import tempfile


COVERAGE_PIN = "c33b512e9b5a0150a76431ddfd6e2b0de6fa5cb2f1805abcee00dee0b499602c"
ORACLE_PIN = "ffff9b8620ef4d90691ab75281ec14a35484c30e6153c5c80e94eee803665512"
WRAPPER_PIN = "be6aef58f85ce86cd174bf6354529fc43a63acb598aae543f5cff7541284182a"


def digest(path):
    with path.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


def read_pinned(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def token(directory, leaf):
    return {"file": leaf, "sha256": digest(directory / leaf), "byteLength": (directory / leaf).stat().st_size}


def checked_snapshot(directory, record):
    leaf = record["file"]
    if Path(leaf).name != leaf or any(x in leaf for x in ("/", "\\", ":")) or not leaf.lower().endswith(".fits"):
        raise ValueError("INVALID_SNAPSHOT_LEAF")
    path = directory / leaf
    if path.stat().st_size != record["byteLength"] or digest(path) != record["sha256"]:
        raise ValueError("SNAPSHOT_PIN_DIFFERS")
    return record["sha256"]


def evaluate(directory, expected, observation):
    if observation is None:
        return "INCONCLUSIVE_MISSING_ATTEMPT"
    for field in ("field", "inputSha256", "atlasSha256", "channel", "stage", "request", "reservation"):
        if observation.get(field) != expected[field]:
            raise ValueError("OBSERVATION_SCOPE_DIFFERS:" + field)
    if observation.get("attempted") is not True:
        return "INCONCLUSIVE_MISSING_ATTEMPT"
    before, after = observation["before"], observation["after"]
    if before["file"].casefold() == after["file"].casefold():
        raise ValueError("ALIASED_SNAPSHOTS")
    if checked_snapshot(directory, before) != checked_snapshot(directory, after):
        return "UNEXPECTED_REFERENCE_CHANGE"
    if observation.get("treatmentPublished") is not False:
        return "UNEXPECTED_TREATMENT_PUBLICATION"
    if observation.get("modelValid") is not False:
        return "UNEXPECTED_MODEL_OUTCOME"
    if observation.get("diagnosticClass") != "REVIEWED_EXPLICIT_NO_ATLAS_COVERAGE":
        return "INCONCLUSIVE_FAILURE_REASON"
    console = observation.get("console")
    if not console:
        return "INCONCLUSIVE_MISSING_DIAGNOSTIC"
    leaf = console["file"]
    if Path(leaf).name != leaf or any(x in leaf for x in ("/", "\\", ":")) or not leaf.endswith(".txt"):
        raise ValueError("INVALID_DIAGNOSTIC_LEAF")
    path = directory / leaf
    if path.stat().st_size != console["byteLength"] or digest(path) != console["sha256"]:
        raise ValueError("DIAGNOSTIC_PIN_DIFFERS")
    return "EXPECTED_REFUSAL_WITH_UNCHANGED_SNAPSHOTS"


def main(root, wrapper, protocol, scratch, out):
    settings = json.loads(protocol.read_bytes())
    coverage = json.loads(read_pinned(root / "BKL046-MARS-ZTF-rapporto-campo-20261203/riscontro.json", COVERAGE_PIN))
    prior = json.loads(read_pinned(root / "BKL046-MARS-ZTF-oracolo-post-SPFC-20261203/riscontro.json", ORACLE_PIN))
    engine = read_pinned(wrapper, WRAPPER_PIN)
    if b"MARS reference data check failed" not in engine or b"failed: see the console." not in engine:
        raise ValueError("Expected generic wrapper failures missing")
    if coverage["catalogSha256"] != settings["atlasSha256"] or any(
            row["coveredGridPoints"] != 0 for row in coverage["fields"]["M20"]["bands"].values()):
        raise ValueError("Negative field premise differs")
    if any(row["coveredGridPoints"] != coverage["gridSamples"]
           for row in coverage["fields"]["Orion"]["bands"].values()):
        raise ValueError("Positive field premise differs")
    expected = dict(field="M20", inputSha256=coverage["fields"]["M20"]["fitsSha256"],
                    atlasSha256=settings["atlasSha256"], channel="R", stage="POST_SPFC_BEFORE_MGC",
                    request="SYNTHETIC_OFFLINE_REQUEST", reservation="SYNTHETIC_OFFLINE_RESERVATION")
    with tempfile.TemporaryDirectory(prefix="MARS-no-coverage-", dir=scratch) as name:
        directory = Path(name)
        original = root / "BKL046-MARS-ZTF-coppia-continua-v1-input/M20-sci.fits"
        if digest(original) != expected["inputSha256"]:
            raise ValueError("M20 fixture input differs")
        shutil.copyfile(original, directory / "before.fits")
        shutil.copyfile(original, directory / "after.fits")
        shutil.copyfile(original, directory / "changed.fits")
        with (directory / "changed.fits").open("ab") as f:
            f.write(b"synthetic write marker")
        (directory / "diagnostic.txt").write_text("SYNTHETIC fixture: explicit no atlas coverage\n",
                                                  encoding="utf-8", newline="\n")
        observation = dict(**expected, attempted=True, modelValid=False, treatmentPublished=False,
                           before=token(directory, "before.fits"), after=token(directory, "after.fits"),
                           console=token(directory, "diagnostic.txt"),
                           diagnosticClass="REVIEWED_EXPLICIT_NO_ATLAS_COVERAGE")
        cases = {}
        def tested(label, candidate, wanted):
            actual = evaluate(directory, expected, candidate)
            if actual != wanted:
                raise ValueError(f"{label}: {actual}")
            cases[label] = actual
        tested("expectedRefusal", observation, "EXPECTED_REFUSAL_WITH_UNCHANGED_SNAPSHOTS")
        tested("offlineScreenAlone", None, "INCONCLUSIVE_MISSING_ATTEMPT")
        tested("genericWrapperFailure", observation | {"diagnosticClass": "GENERIC_WRAPPER_FAILURE"},
               "INCONCLUSIVE_FAILURE_REASON")
        tested("noConsole", observation | {"console": None}, "INCONCLUSIVE_MISSING_DIAGNOSTIC")
        tested("unexpectedTreatment", observation | {"treatmentPublished": True}, "UNEXPECTED_TREATMENT_PUBLICATION")
        tested("unexpectedValidModel", observation | {"modelValid": True}, "UNEXPECTED_MODEL_OUTCOME")
        tested("changedReference", observation | {"after": token(directory, "changed.fits")}, "UNEXPECTED_REFERENCE_CHANGE")
        for label, candidate, wanted in (
                ("wrongReservation", observation | {"reservation": "UNRELATED"}, "OBSERVATION_SCOPE_DIFFERS:reservation"),
                ("aliasedSnapshots", observation | {"after": observation["before"]}, "ALIASED_SNAPSHOTS"),
                ("alteredConsole", observation | {"console": copy.copy(observation["console"]) | {"sha256": "0"*64}},
                 "DIAGNOSTIC_PIN_DIFFERS")):
            try:
                evaluate(directory, expected, candidate)
            except ValueError as exc:
                if str(exc) != wanted:
                    raise
                cases[label] = wanted
            else:
                raise ValueError(f"{label} was accepted")
    result = dict(schema="BKL046_MARS_M20_COVERAGE_CONTROL_FIXTURE_V1", results=cases,
                  protocolSha256=sha256(protocol.read_bytes()).hexdigest(),
                  pairedPositiveFixtureGain=prior["results"]["results"]["Orion"]["pixelRegistration"]["medianEstimatedGainPercent"],
                  admittedRunVerified=False, diagnosticProvenanceVerified=False, nativeExecutions=0, scientificClosures=0)
    with out.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, sort_keys=True, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
