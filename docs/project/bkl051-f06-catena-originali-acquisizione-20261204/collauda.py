from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile

here = Path(__file__).parent
module = runpy.run_path(str(here / "lega-originali.py"))
fixture = Path(sys.argv[1])
destination = Path(sys.argv[2])
plan_path = fixture / "plan.json"
telemetry_path = fixture / "telemetry.json"
plan = json.loads(plan_path.read_bytes())
sessions = json.loads(telemetry_path.read_bytes())


def reject(function, error):
    try:
        function()
    except ValueError as exc:
        assert str(exc) == error, str(exc)
    else:
        raise AssertionError(error)
    return error


with tempfile.TemporaryDirectory(prefix="DSG-F06-source-binding-") as directory:
    sources = Path(directory)
    contents = {"camera-attestation.original": "fixture camera"}
    for index in (1, 2):
        contents[f"session-{index}-acquisition.original"] = f"fixture log {index}"
        contents[f"session-{index}-clock.original"] = f"fixture clock {index}"
    for name, body in contents.items():
        (sources / name).write_bytes(body.encode())

    report = module["check"](plan_path, telemetry_path, fixture / "originals", sources)
    assert len(report["slots"]) == 240 and len(report["sourceFiles"]) == 5
    assert len({item["sha256"] for item in report["slots"]}) == 240
    assert report["headerBridge"]["maxHeaderStartErrorMs"] == 0
    assert report["slots"][0]["slot"] == "F06-S01-B01-F00.xisf"

    first_log = sources / "session-1-acquisition.original"
    first_log.write_bytes(contents["session-2-acquisition.original"].encode())
    wrong_log = reject(lambda: module["bind_sources"](plan, sessions, sources), "SOURCE_HASH")
    first_log.write_bytes(contents[first_log.name].encode())

    duplicated = deepcopy(sessions)
    wrong_clock = sources / "session-2-clock.original"
    wrong_clock.write_bytes(contents["session-1-clock.original"].encode())
    duplicated[1]["clockAlignmentAttestationSha256"] = duplicated[0]["clockAlignmentAttestationSha256"]
    reused_clock = reject(lambda: module["bind_sources"](plan, duplicated, sources), "SOURCE_REUSE")
    wrong_clock.write_bytes(contents[wrong_clock.name].encode())

    order = deepcopy(sessions)
    blocks = order[0]["blocks"]
    blocks[0], blocks[1] = blocks[1], blocks[0]
    roster = module["ROSTER"].read_bytes()
    wrong_order = reject(lambda: module["join_slots"](roster, order), "CAPTURE_SLOT_ORDER")
    wrong_roster = reject(lambda: module["join_slots"](roster + b"\n", sessions), "CAPTURE_ROSTER_PIN")
    short = deepcopy(sessions)
    short[0]["blocks"][0]["frames"].pop()
    wrong_count = reject(lambda: module["join_slots"](roster, short), "CAPTURE_SLOT_COUNT")

    result = {"schema": "BKL051_F06_CAPTURE_SOURCE_BINDING_FIXTURE_V1",
              "sourceFiles": 5, "phaseSlots": len(report["slots"]),
              "headers": report["headerBridge"]["checkedHeaders"],
              "maxSyntheticHeaderStartErrorMs": report["headerBridge"]["maxHeaderStartErrorMs"],
              "slotMappingSha256": sha256(json.dumps(report["slots"], sort_keys=True).encode()).hexdigest(),
              "negativeControls": [wrong_log, reused_clock, wrong_order, wrong_roster, wrong_count],
              "physicalAttestationsVerified": False, "syntheticFixtureOnly": True,
              "nativeExecutions": 0, "scientificClosures": 0}
with destination.open("x", encoding="utf-8", newline="\n") as out:
    print(json.dumps(result, indent=2, sort_keys=True), file=out)
print(json.dumps(result, sort_keys=True))
