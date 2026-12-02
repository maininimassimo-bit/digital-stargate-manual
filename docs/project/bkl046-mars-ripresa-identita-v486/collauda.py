import json
from pathlib import Path
import runpy
import sys
from uuid import UUID

candidate = runpy.run_path(str(Path(__file__).with_name("contratto.py")))["record_candidate"]
inspection, audit = (Path(arg).read_bytes() for arg in sys.argv[1:])
attempt = UUID("d7597be6-63a1-44ed-a20d-2b387bdc1b31")
row = candidate(inspection, audit, attempt)
assert row["dispatchAuthorized"] is False and row["pixInsightAuthorized"] is False
assert row["priorStartExclusionProven"] is False and row["observedBootId"] == 24
assert row["attempt"] == str(attempt) and row["reservation"] != row["attempt"]
rejected = {}
for args, expected in (((inspection + b"x", audit, attempt), "INSPECTION_PIN"),
                       ((inspection, audit + b"x", attempt), "AUDIT_PIN"),
                       ((inspection, audit, "unqualified"), "ATTEMPT_ID")):
    try:
        candidate(*args)
    except ValueError as exc:
        assert str(exc) == expected
        rejected[expected] = True
    else:
        raise AssertionError(expected)
print(json.dumps({"candidate": row, "negativeCases": rejected}, sort_keys=True))