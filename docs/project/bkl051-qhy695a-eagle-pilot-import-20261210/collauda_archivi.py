"""Verify durable writes and verified publication on the two target volumes."""

import json
import os
from pathlib import Path
import sys
from tempfile import mkdtemp
from uuid import uuid4

from importa import canonical_directory, copy_checked, digest, marker, publish, readback, write


def remove_probe(folder, root):
    if not os.path.lexists(folder):
        return
    if folder.parent != root or folder.resolve(strict=True) != folder:
        raise ValueError("PROBE_CLEANUP_SCOPE")
    probe = folder / "test.bin"
    if os.path.lexists(probe):
        marker(probe)
        probe.unlink()
    folder.rmdir()


def main(raw_h, raw_k):
    h, k = (canonical_directory(Path(path)) for path in (raw_h, raw_k))
    if h.samefile(k):
        raise ValueError("PROBE_ROOT_ALIAS")
    payload = uuid4().bytes
    hstage = Path(mkdtemp(prefix=".qhy695a-pilot-probe-", dir=h))
    hfinal = h / ("qhy695a-pilot-probe-" + uuid4().hex)
    kfinal = k / hfinal.name
    kstage = None
    try:
        kstage = Path(mkdtemp(prefix=".qhy695a-pilot-probe-", dir=k))
        source = hstage / "test.bin"
        write(source, payload)
        pins = {"test.bin": digest(source)}
        copy_checked(source, kstage / source.name, marker(source), pins[source.name])
        publish(kstage, kfinal, pins)
        publish(hstage, hfinal, pins)
        for folder in (hfinal, kfinal):
            readback(folder, pins)
            if (folder / source.name).read_bytes() != payload:
                raise ValueError("PROBE_PAYLOAD_CHANGED")
    finally:
        for folder, root in ((hstage, h), (hfinal, h), (kstage, k), (kfinal, k)):
            if folder is not None:
                remove_probe(folder, root)
    print(json.dumps({"physicalWritesVerified": 2, "physicalRenamesVerified": 2,
                      "physicalReadbacksVerified": 2, "temporaryProbesRemoved": True,
                      "actualEagleFITS": False, "nativeAdmissionRequested": False}))


if __name__ == "__main__":
    main(*sys.argv[1:])
