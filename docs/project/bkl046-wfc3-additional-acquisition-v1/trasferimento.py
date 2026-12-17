from hashlib import sha256
import json
from pathlib import Path
from statistics import median, quantiles
import sys

STANDARD_SHA256 = "4404d50a999f7d7c2e0e18c9496cacee734267d4b6e88dce7434abde4b270cbe"

def main():
    root, standard_path = map(Path, sys.argv[1:])
    standard_bytes = standard_path.read_bytes()
    if sha256(standard_bytes).hexdigest() != STANDARD_SHA256:
        raise ValueError("The frozen empirical correction differs")
    standard = json.loads(standard_bytes)
    measurements = (root / "riscontro.json").read_bytes()
    if measurements != (root / "replay.json").read_bytes():
        raise ValueError("Measurement replay differs")
    fields = []
    for field in json.loads(measurements)["fields"]:
        chips = []
        for chip in field["chips"]:
            sample = chip["sourceRows"]
            prediction = standard["chips"][str(chip["chip"])]["prediction"]
            results = {}
            for color, offset in prediction.items():
                observed = [row["observed"][color] for row in sample]
                corrected = [row["errors"]["physicalChip"][color] for row in sample]
                errors = {"zero": observed, "tabulated": corrected,
                          "empirical": [value - offset for value in observed]}
                results[color] = {}
                for method, values in errors.items():
                    absolute = list(map(abs, values))
                    results[color][method] = {
                        "medianSigned": median(values) if values else None,
                        "medianAbsolute": median(absolute) if values else None,
                        "p90Absolute": quantiles(absolute, n=10, method="inclusive")[8] if len(values) > 1 else None,
                    }
            chips.append(dict(chip=chip["chip"], candidates=chip["candidates"],
                              sampleSize=len(sample), bandVetoCounts=chip["bandVetoCounts"], errorsMmag=results))
        fields.append(dict(target=field["target"], visit=field["visit"], state=field["state"],
                           spanDays=field.get("spanDays"), chips=chips))
    result = dict(standardSha256=STANDARD_SHA256, measurementSha256=sha256(measurements).hexdigest(),
                  scientificClosures=0, nativeExecutions=0, fields=fields)
    with (root / "trasferimento.json").open("x", encoding="utf-8", newline="\n") as output:
        json.dump(result, output, sort_keys=True, indent=2, allow_nan=False)
        output.write("\n")

if __name__ == "__main__":
    main()

