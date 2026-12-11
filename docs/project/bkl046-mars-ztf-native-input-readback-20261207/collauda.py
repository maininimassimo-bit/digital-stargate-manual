from hashlib import sha256
from pathlib import Path
import runpy
import tempfile

verify = runpy.run_path(str(Path(__file__).with_name("verifica.py")))["manifest_member"]
with tempfile.TemporaryDirectory(prefix="pin-fixture-",dir=Path(__file__).parent) as temporary:
    directory = Path(temporary)
    data = b"frozen input"
    (directory / "candidate").write_bytes(data)
    descriptor = {"path": "candidate", "byteLength": len(data), "sha256": sha256(data).hexdigest()}
    assert verify(directory, descriptor)[0]["sha256"] == descriptor["sha256"]
    for change in ({"sha256": "0"*64}, {"byteLength": len(data)+1}, {"path": "../candidate"}):
        try:
            verify(directory, {**descriptor, **change})
        except ValueError:
            continue
        raise AssertionError(change)
print("MANIFEST_MEMBER_CONTROL_OK")
