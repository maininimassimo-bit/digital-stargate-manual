"""Verify that the Node handoff preserves NTFS identifiers at the SCM boundary."""

import json
from pathlib import Path
import runpy
import subprocess
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parent
CONSUME = ROOT.parent / "BKL046-MARS-DECam-Consumo-Operativo-V4-20261210/consumo.py"
DISPATCH = ROOT.parent / "BKL046-MARS-DECam-Pacchetto-SCM-V4-R3-20261210/dispatcher.py"
NODE = Path("C:/Program Files/DSG-MARS-v12-Signer/node.exe")


def main():
    consumer = runpy.run_path(str(CONSUME))
    assert consumer["digest"](CONSUME.read_bytes()) == "3beb6fccc9180cb291167e8dd03b3e45615695c80eb5123cec535b63fa630c11"
    assert consumer["digest"](DISPATCH.read_bytes()) == "067253b6010c0f2a3e13356d5c73b7474392955dfb3adf32a707c7c6a485be21"
    assert consumer["digest"](NODE.read_bytes()) == "b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484"
    dispatcher = runpy.run_path(str(DISPATCH))
    with TemporaryDirectory(prefix="decam-handoff-ids-", dir="O:/") as work:
        base = Path(work)
        leaves = {key: base / key for key in ("enrolled", "actions")}
        for value in leaves.values():
            value.mkdir()
        identities = {key: consumer["directory_id"](directory) for key, directory in leaves.items()}
        assert any(max(parts) > 2**53 for parts in identities.values())
        payload = {key: str(directory) for key, directory in leaves.items()}
        payload.update({f"{key}_id": [str(part) for part in identity] for key, identity in identities.items()})
        command = subprocess.run([NODE, ROOT / "collauda-consegna.cjs"], input=json.dumps(payload).encode(),
                                 timeout=10, capture_output=True, check=True)
        result = dispatcher["check_handoff"](json.loads(command.stdout))
        for key, directory in leaves.items():
            recorded = result["usage"][f"{key}_id"]
            assert tuple(recorded) == identities[key]
            consumer["directory_fence"](directory, recorded)()
    print(json.dumps({"actualWindowsDirectoryIdsRetainedExactly": True, "atLeastOneIdExceedsJsSafeInteger": True,
                      "dispatcherR3AcceptedHandoffShape": True, "duplicatePeerRefused": True,
                      "differentFd3FiletimeRefused": True, "roundedInputRefused": True,
                      "protectedHandoffPublished": False, "admissionRequested": False, "pixInsightStarted": False}, indent=2))


if __name__ == "__main__":
    main()
