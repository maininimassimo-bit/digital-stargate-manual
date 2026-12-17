from datetime import datetime
import json
from os import utime
from pathlib import Path
import sys
from zipfile import ZipFile

source, root = map(Path, sys.argv[1:])
context = json.loads((source / "context-exact.json").read_bytes())
request = context["requestId"]
numerical = root / "numerical" / request
(numerical / "numerical").mkdir(parents=True)
with ZipFile(source / "archivio-fixture" / "numerical.zip") as archive:
    for name in archive.namelist():
        with (numerical / name).open("xb") as target:
            target.write(archive.read(name))
exit = json.loads((source / "finestra" / "positive" / "exit.json").read_bytes())
stamp = datetime.fromisoformat(exit["closedUtc"]).timestamp() - 0.5
utime(numerical / "numerical-seal.json", (stamp, stamp))
