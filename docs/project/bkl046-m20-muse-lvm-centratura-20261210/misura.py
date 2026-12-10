"""Vary centering and bound monotone radial weighting on the fixed M20 apertures."""

from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent
PLAN = "271d0525efa9ceb1d6b33b5945f1b4299f4cad2326d507698e1c60058c7c2345"
SOURCE = "c6240a344f842e7c5347fc5325188e70d2011f5a3dc3562a8524deb6dedbb88a"
REFERENCE = "d2feb04bc7bdbc9fa167685e80aef8fc558a83326d626988425c0104f873a284"
RATIOS = ("nii6548ToHalpha", "nii6583ToHalpha", "niiDoublet")


def aperture_limits(row):
    disks = [row["ratios"], *(variant["ratios"] for variant in row["radialVariants"]
                              if variant["inner"] == 0 and variant["status"] == "measured")]
    if len(disks) != 4:
        raise ValueError("Frozen concentric disks not all usable")
    return {ratio: [min(item[ratio]["pairedLogGapRange"][0] for item in disks),
                    max(item[ratio]["pairedLogGapRange"][1] for item in disks)]
            for ratio in RATIOS}


def main():
    if sha256((ROOT / "PROTOCOLLO.md").read_bytes()).hexdigest() != PLAN:
        raise ValueError("Frozen centering protocol changed")
    source = ROOT.parent / "BKL046-M20-MUSE-LVM-Raggi-20261210/misura.py"
    code = source.read_bytes()
    if sha256(code).hexdigest() != SOURCE:
        raise ValueError("Frozen v498 source changed")
    source_text = code.decode()
    extraction_hook = "            alternates.append(rows)"
    comparison_hook = "        comparisons.append(records)"
    for insertion in (extraction_hook, comparison_hook):
        if source_text.count(insertion) != 1:
            raise ValueError("v498 hook missing")
    extractions, results = [], []

    def offset_apertures(radial, file, identifier, center):
        from astropy import units

        measured = []
        for east, north in product(range(-2, 3), repeat=2):
            shifted = center.spherical_offsets_by(east * units.arcsec, north * units.arcsec) if (east or north) else center
            row = {"eastArcsec": east, "northArcsec": north}
            try:
                data, coverage, pixels = radial(file, identifier, shifted, 0, 12)
            except (ValueError, KeyError) as error:
                measured.append(dict(row, status="coverage-refused", reason=str(error)))
            else:
                measured.append(dict(row, data=data, coverage=coverage, pixels=pixels, status="measured"))
        extractions.append(measured)

    def offset_ratios(muse, lvm, compare, measure):
        records = []
        for candidate in extractions[len(results)]:
            row = {key: value for key, value in candidate.items() if key != "data"}
            if row["status"] == "measured":
                try:
                    alt = measure(candidate["data"], muse["integrate"], muse["nominal"]["centroidHalphaAngstrom"])
                    row["ratios"] = compare(alt, lvm)
                except ValueError as error:
                    row.update(status="spectral-refused", reason=str(error))
            records.append(row)
        results.append(records)

    root, runtime, output = sys.argv[1:]
    output = Path(output)
    replay = output.with_name(output.stem + "-v498.json")
    sys.argv = [str(source), root, runtime, str(replay)]
    scope = {"__file__": str(source), "__name__": "__main__",
             "offset_apertures": offset_apertures, "offset_ratios": offset_ratios}
    hooked = source_text.replace(extraction_hook,
        "            offset_apertures(radial, file, identifier, center)\n" + extraction_hook)
    hooked = hooked.replace(comparison_hook,
        "        offset_ratios(muse, lvm, original_compare, measure)\n" + comparison_hook)
    exec(compile(hooked, str(source), "exec"), scope)
    raw = replay.read_bytes()
    if sha256(raw).hexdigest() != REFERENCE:
        raise ValueError("Exact v498 replay failed")
    prior = json.loads(raw)["apertures"]
    apertures = []
    for pair, rows in zip(prior, results, strict=True):
        nominal, = [row for row in rows if row["eastArcsec"] == row["northArcsec"] == 0]
        center, = [row for row in pair["radialVariants"] if row["inner"] == 0 and row["outer"] == 12]
        if nominal["ratios"] != center["ratios"]:
            raise ValueError("Zero centering shift changed the fixed disk")
        valid = [row for row in rows if row["status"] == "measured"]
        hull = {ratio: [min(row["ratios"][ratio]["pairedLogGapRange"][0] for row in valid),
                        max(row["ratios"][ratio]["pairedLogGapRange"][1] for row in valid)]
                for ratio in RATIOS}
        apertures.append({"fiber": pair["fiber"], "cube": pair["cube"], "offsets": rows,
                          "measuredOffsets": len(valid), "offsetEnvelope": hull,
                          "monotoneRadialEnvelope": aperture_limits(pair)})
    report = {"schema": "BKL046_M20_MUSE_LVM_CENTERING_V1",
              "protocolSha256": PLAN, "exactReplaySha256": REFERENCE, "apertures": apertures,
              "scientificClosures": 0, "nativeExecutions": 0}
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(report, file, indent=2, sort_keys=True, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main()
