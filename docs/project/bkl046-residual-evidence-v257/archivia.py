from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

root = Path(__file__).resolve().parent
mirror = Path("U:/coordinatore-r4-bkl046")
archive = root.name + ".zip"
leaves = ("README.md", "archivia.py", "fasci-v256.json", "misura.py", "protocollo.json", "riscontro.json")

def replay(raw):
    with ZipFile(BytesIO(raw)) as z:
        assert sorted(z.namelist()) == sorted(leaves) and z.testzip() is None
        assert all(z.read(name) == (root / name).read_bytes() for name in leaves)
        data = z.read("riscontro.json")
        assert subprocess.check_output([sys.executable, "-I", "-B", str(root / "misura.py")]).replace(b"\r\n", b"\n") == data
        result = json.loads(data)
        assert result["protocolSha256"] == sha256(z.read("protocollo.json")).hexdigest()
        return {key: result[key] for key in ("stripPassCounts", "minimumDisjointFibersForCoverage", "scientificClosures")}

if __name__ == "__main__":
    with ZipFile(root / archive, "x") as z:
        for name in sorted(leaves):
            z.writestr(ZipInfo(name), (root / name).read_bytes(), compress_type=ZIP_DEFLATED, compresslevel=9)
    raw = (root / archive).read_bytes()
    summary = dict(replay(raw), archiveSha256=sha256(raw).hexdigest())
    with (mirror / archive).open("xb") as out:
        out.write(raw)
    assert (mirror / archive).read_bytes() == raw
    with (root / "verifica.json").open("x", encoding="utf-8") as out:
        print(json.dumps(summary, indent=2, sort_keys=True), file=out)
    print(json.dumps(summary))
