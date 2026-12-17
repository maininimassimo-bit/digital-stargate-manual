import hashlib, json, os, sys
from pathlib import Path
launcher, state = map(Path, sys.argv[1:])
source = launcher / "capacita_avvio.py"
pin = "fbcc1a32f939dad4b72d512de768913f102a83e2dd5210a501cc000d2b0ee48a"
if hashlib.sha256(source.read_bytes()).hexdigest() != pin or os.environ.get("COMPUTERNAME", "").upper() != "DSG-SHARED":
    raise ValueError("unverified helper or host")
sys.path.insert(0, str(launcher))
from capacita_avvio import inspect_capacity
out = inspect_capacity(launcher, state)
out.update(helperSha256=pin, passed={name:out["available"][name] >= size for name,size in out["minimum"].items()})
print(json.dumps(out, sort_keys=True))
