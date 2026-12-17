"""Read the pinned metadata inventory and establish remaining support."""
from hashlib import sha256
import json
from pathlib import Path
import sys

PIN="6c8998e9d1021d1997eb9332ea00e6c0e1a5fd51eff4bc221daa2c7c9f3ec3a3"
COHORT="f24d266b05e6848a6b8dcbd5d5c772123f27443db8979a85038867a3368e5bf5"


def read(path,pin):
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==pin
    return json.loads(raw)


def main(root,source):
    inventory=read(source/"inventario.json",PIN)
    cohort=read(source/"coorte.json",COHORT)
    used={item["nominalFirst"]["night"] for item in cohort["nights"]}
    reversals={row["night"] for row in inventory["reversedPairs"]}
    unused_matches={night:count for night,count in inventory["sameNightOtherFieldMatchCounts"].items()
                    if night not in used}
    blocked={row["night"] for row in cohort["explicitExclusions"] if row["blockedFamilies"]}
    assert len(reversals)==20 and len(used)==11 and used<=reversals
    assert unused_matches=={"2013-10-28":1} and set(unused_matches)==blocked
    assert len(reversals-used)==9
    report=dict(inventorySha256=PIN,cohortSha256=COHORT,reversalNights=len(reversals),
                alreadyMeasuredNights=len(used),unusedReversalNights=sorted(reversals-used),
                unusedSameNightMatches=unused_matches,excludedReservedFieldNights=sorted(blocked),
                unusedAdmissibleMetadataMatches=0,pixelArraysRead=0)
    raw=(json.dumps(report,indent=2,sort_keys=True)+"\n").encode()
    with (root/"supporto.json").open("xb") as output:
        output.write(raw)
    print(sha256(raw).hexdigest())


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
