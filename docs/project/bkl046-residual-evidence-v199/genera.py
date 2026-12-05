import hashlib
import json
from pathlib import Path
from render import render

root = Path(__file__).resolve().parent
spec = json.loads((root / "protocollo.json").read_bytes())
pins = {key: (row["path"], row["sha256"]) for key, row in spec["pins"].items()}
pin = lambda value: hashlib.sha256(value.encode()).hexdigest()
raw = render("O:/BKL046-Drizzle-pipe-smoke-mock", pin("test launch"), pin("test descriptor"), pins)
with (root / "candidato-fixture.js").open("xb") as out:
    out.write(raw)
