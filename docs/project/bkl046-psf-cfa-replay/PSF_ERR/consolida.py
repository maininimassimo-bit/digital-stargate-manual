"""Read the two identical reports and consolidate stability by field."""
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
import sys

root=Path(sys.argv[1])
raw=(root/"riscontro-1.json").read_bytes()
assert raw==(root/"riscontro-2.json").read_bytes()
report=json.loads(raw)
draws=report["draws"]
minimum=ceil(.95*draws)
groups=[]
for field in ("47 Tuc","LMC"):
    rows=[r for r in report["records"] if (r["exposure"]=="iaby01kjq")==(field=="47 Tuc")]
    for r in rows:
        assert len(r["cases"])==5 and all(sum(v["signs"].values())==draws for v in r["cases"].values())
    shared=[r["allSkyTradeoff"] for r in rows]
    groups.append(dict(
        field=field,rows=len(rows),baselineTradeoff=sum(r["baselineTradeoff"] for r in rows),
        annulusTradeoff95=sum(r["cases"]["annulus"]["signs"].get("-1:1",0)>=minimum for r in rows),
        allSkyTradeoff95=sum(n>=minimum for n in shared),
        bothBetterEverySkyMarginal95=sum(all(v["signs"].get("-1:-1",0)>=minimum for v in r["cases"].values())
                                          for r in rows),
        empiricalSharedDrawRange=[min(shared),max(shared)]))
summary=dict(groups=groups,replayVerified=True,runsPerSky=draws,minConsistentDraws=minimum,
             reportSha256=sha256(raw).hexdigest(),scientificClosures=0,nativeExecutions=0)
print(json.dumps(summary,ensure_ascii=False,indent=2,allow_nan=False))
