"""Verify that an ordinary process cannot construct the protected window relay."""

import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
API = runpy.run_path(str(ROOT / "ingresso.py"))
options = dict(configuration={}, observer={}, read_window=lambda: {}, usage=dict.fromkeys(
    ("enrolled", "enrolled_id", "actions", "actions_id")), acquisition_sha256="", fd3={}, caller_pid=0,
    caller_filetime="", image_path_sha256="b" * 64, bridge={}, operator_sid="", scope={},
    enrollment_nonce="", expires_ms=0, ready=None, confirmed=None)


if __name__ == "__main__":
    try:
        API["serve"](**options)
    except ValueError as error:
        assert str(error) == "DECAM_OPERATOR_TOKEN_SCOPE", str(error)
    else:
        raise AssertionError("Unexpected authorization under the ordinary token")
    print(json.dumps({"ordinaryTokenRejected": True, "productionRelayStarted": False,
                      "canonicalAdmissionRequested": False, "pixInsightStarted": False}, indent=2))
