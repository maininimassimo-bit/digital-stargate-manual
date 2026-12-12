from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest
import json
from pathlib import Path
import subprocess
import sys

root=Path(sys.argv[1])
gzip=Path(sys.argv[2])
manifest=json.loads((root/"manifest-grezzi.json").read_bytes())
folder=root/"fits"
folder.mkdir()


def run(item):
    source=root/"grezzi"/item["file"]
    with source.open("rb") as f:
        assert file_digest(f,"sha256").hexdigest()==item["sha256"]
    out=folder/(source.stem+".fits")
    with out.open("xb") as f:
        subprocess.run([str(gzip),"-dc","--",source.as_posix()],stdout=f,check=True)
    with out.open("rb") as f:
        assert f.read(9)==b"SIMPLE  ="
        f.seek(0)
        checksum=file_digest(f,"sha256").hexdigest()
    assert out.stat().st_size==141549120
    return dict(id=item["id"],file=out.name,length=out.stat().st_size,sha256=checksum)


with ThreadPoolExecutor(max_workers=2) as pool:
    result=list(pool.map(run,manifest["files"]))
with (root/"manifest-fits.json").open("x", encoding="utf-8", newline="\n") as f:
    f.write(json.dumps(result,indent=2)+"\n")
