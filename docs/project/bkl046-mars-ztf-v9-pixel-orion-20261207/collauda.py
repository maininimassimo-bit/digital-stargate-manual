"""Compare the PJSR candidate against the independent full Orion pixel reference."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

HERE=Path(__file__).parent
PREVIOUS=Path("O:/BKL046-MARS-ZTF-V9-Trattamento-Orion-20261207/collauda.py")
assert sha256(PREVIOUS.read_bytes()).hexdigest()=="d854870e077c5d5a687eab79c01c2ecb4bf330dc08902e0ff8225885b3990996"
data=runpy.run_path(str(PREVIOUS))
with tempfile.TemporaryDirectory(prefix="orion-pixels-",dir=HERE) as name:
    root=Path(name)
    paths={}
    for role,variable in (("baseline","image"),("model","signed"),("expected","expected")):
        path=root/(role+".f32")
        path.write_bytes(data[variable].astype("<f4",copy=False).tobytes())
        paths[role]=str(path)
    config={**paths,"covered":int(data["mask"].sum()),"median":data["median"]}
    run=subprocess.run([sys.argv[1],str(HERE/"testimone.cjs")],input=json.dumps(config),encoding="utf-8",
                       capture_output=True,timeout=120)
    if run.returncode!=0:
        raise RuntimeError(run.stderr)
    report=json.loads(run.stdout)
print(json.dumps(report,indent=2))
