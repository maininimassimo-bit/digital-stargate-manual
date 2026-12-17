"""Reuse the pinned Gaia queries for the paired-background footprints."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys

FETCH="cd0f34c9642d2993bcf968e47781d12029ba9427c25c29b47e634620c55d93e6"


def main(root,helper,tiles_pin):
    raw=helper.read_bytes()
    assert sha256(raw).hexdigest()==FETCH
    scope={"__name__":"gaia_pinned_fetch"}
    exec(compile(raw,str(helper),"exec"),scope)
    data=(root/"finestre.json").read_bytes()
    assert sha256(data).hexdigest()==tiles_pin
    fields=json.loads(data)["fieldMeasurements"]
    assert len(fields)==22
    with ThreadPoolExecutor(max_workers=3) as pool:
        jobs={name:pool.submit(scope["fetch"],root,name,field) for name,field in fields.items() if field["tiles"]}
        records=[jobs[name].result() if name in jobs else dict(field=name,rows=0,reason="NO_BACKGROUND_WINDOWS")
                 for name in sorted(fields)]
    payload=(json.dumps(records,sort_keys=True,indent=2)+"\n").encode()
    scope["save"](root/"cataloghi.json",payload)
    print(sha256(payload).hexdigest(),[(row["field"],row["rows"]) for row in records])


if __name__=="__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])
