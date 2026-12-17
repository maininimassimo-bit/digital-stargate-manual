from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).parent
SOURCE_SHA = "49cba74002672dd403dd5c8c7864aee8b2d265441c1aa22407dab255944e4c0e"
PLAN_SHA = "fab48786eeeac9fda87cfa6e1f79a6bb102675e3734ac2fd4ff0be6dd1dd258d"


def checked(name, digest):
    raw = (HERE / name).read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Impronta inattesa per {name}")
    return json.loads(raw)


def main():
    report = checked("riscontro-flag.json", SOURCE_SHA)
    plan = checked("protocollo.json", PLAN_SHA)
    minimum = plan["minimumPerGroup"]
    geometry = {
        tuple(row["pair"]): row["pooledCountsDiagnostic"]["projected"]["groups"]
        for row in report["rows"]
    }
    diagnostics = {tuple(row["pair"]): row for row in report["flagAttritionAtThreePixels"]}
    if list(geometry) != list(diagnostics) or list(geometry) != list(map(tuple, plan["pairs"])):
        raise ValueError("Coppie difformi dal protocollo")
    rows = []
    for pair, groups in geometry.items():
        row = diagnostics[pair]
        if sum(groups) != row["common"]:
            raise ValueError("Conteggio geometrico incoerente")
        # A recovered aperture must have contained the ignored bit.
        # Overlap with other bits can only decrease this upper bound.
        bound = row["intact"] + max(row["overlappingBitCounts"].values(), default=0)
        rows.append({
            "pair": pair,
            "geometryByGroup": groups,
            "geometryMeetsThreshold": min(groups) >= minimum,
            "acceptedStrict": row["intact"],
            "acceptedIgnoringOnly4096": row["intact"] + row["sole4096"],
            "upperBoundIgnoringAnyOneBit": min(bound, row["common"]),
        })
    necessary = 3 * minimum
    result = {
        "sourceSha256": SOURCE_SHA,
        "planSha256": PLAN_SHA,
        "radiusPixels": 3,
        "necessaryTotal": necessary,
        "minimumPerGroup": minimum,
        "bestTotalIgnoringOnly4096": max(row["acceptedIgnoringOnly4096"] for row in rows),
        "pairsNotRuledOutWhenIgnoringAnyOneBit": sum(
            row["geometryMeetsThreshold"] and row["upperBoundIgnoringAnyOneBit"] >= necessary
            for row in rows
        ),
        "pairs": rows,
    }
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()