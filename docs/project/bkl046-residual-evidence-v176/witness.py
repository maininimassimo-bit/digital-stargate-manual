"""Offline witness: never starts PixInsight and only writes to scratch."""

import json
from pathlib import Path
import sys

from original_parent import verify_parent_binding, write_new


def main():
    bank, folder = sys.argv[1:]
    scratch = Path(folder)
    assert scratch.name.startswith("isolated-guardian-")
    binding = verify_parent_binding(bank, scratch / "state")
    pin = write_new(scratch, binding)
    print(json.dumps({"bindingSha256": pin, "scope": "OFFLINE_WITNESS"}))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(3)