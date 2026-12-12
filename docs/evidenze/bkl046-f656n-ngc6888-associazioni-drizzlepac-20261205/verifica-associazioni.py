from hashlib import sha256
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, sys.argv[2])
from astropy.io import fits


VISITS = {
    "ifiv01040": ("ifiv01leq", "ifiv01lmq", "ifiv01lqq"),
    "ifiv02020": ("ifiv02ifq", "ifiv02iiq"),
}
FIELDS = ("crbit", "resetbits", "driz_cr", "driz_cr_snr", "driz_cr_scale", "updatewcs",
          "wcskey", "skysub", "combine_type", "driz_sep_bits", "final_bits", "final_pixfrac")
PASS = re.compile(r"Processing (\w+)_pipeline_(flt|flc)_asn\.fits with astrodrizzle Version ([\d.]+)")
PARAM = re.compile(r"\[INFO\s*\]\s+(\w+)\s*:\s*(.*)")
MDRIZ = re.compile(r"AstroDrizzle parameters read from row (\d+)")


def summarize(visit, rows):
    passes = [(index, match) for index, row in enumerate(rows) if (match := PASS.search(row))]
    result = []
    for (begin, match), (end, _) in zip(passes, passes[1:] + [(len(rows), None)]):
        root, kind, version = match.groups()
        assert root == visit
        lines = rows[begin:end]
        fields = {}
        for line in lines:
            entry = PARAM.fullmatch(line)
            if entry and entry[1] in FIELDS:
                key, value = entry.groups()
                values = fields.setdefault(key, [])
                if value not in values:
                    values.append(value)
        mdriz_rows = [int(value) for line in lines for value in MDRIZ.findall(line)]
        output = "drz" if kind == "flt" else "drc"
        result.append({
            "line": begin + 1,
            "stage": kind,
            "version": version,
            "mdrizRows": mdriz_rows,
            "parameters": fields,
            "finalDrizzleFinished": any("Processing Step 'Final Drizzle' finished" in line for line in lines),
            "expectedOutputMentioned": any(f"Writing out to disk: {visit}_{output}.fits" in line for line in lines),
        })
    assert all(row["version"] == "3.11.0" for row in result)
    assert [row["stage"] for row in result[-2:]] == ["flt", "flc"]
    assert all(row["parameters"]["resetbits"] == ["4096"]
               and row["parameters"]["crbit"][0] == "4096"
               and row["parameters"]["driz_cr"] == ["True"]
               and len(row["mdrizRows"]) == 1
               and row["expectedOutputMentioned"] and row["finalDrizzleFinished"] for row in result[-2:]), (visit, result[-2:])
    return result


def main():
    directory = Path(sys.argv[1])
    raw = (directory / "associazioni-ingressi.json").read_bytes()
    pin = "ec92748dc3b6f3dc1b2bb78ca8ff50876bc5db03c550b88bbc491da6ae8f2de9"
    assert sha256(raw).hexdigest() == pin
    records = {row["filename"]: row for row in json.loads(raw)["files"]}
    assert set(records) == {f"{visit}_{suffix}.fits" for visit in VISITS for suffix in ("asn", "trl")}
    for name, row in records.items():
        data = (directory / name).read_bytes()
        assert len(data) == row["size"] and sha256(data).hexdigest() == row["sha256"]
    result = {}
    for visit, expected in VISITS.items():
        with fits.open(directory / f"{visit}_asn.fits", memmap=False) as association:
            association.verify("exception")
            members = [(name.strip().lower(), kind.strip(), bool(present))
                       for name, kind, present in association[1].data]
            assert members == [(name, "EXP-DTH", True) for name in expected] + [(visit, "PROD-DTH", True)]
        with fits.open(directory / f"{visit}_trl.fits", memmap=False) as trailer:
            trailer.verify("exception")
            rows = [str(value).strip() for value in trailer[1].data["TEXT_FILE"]]
        result[visit] = {"members": list(expected), "trailerRows": len(rows),
                         "passes": summarize(visit, rows)}
    with Path(sys.argv[3]).open("x", encoding="utf-8", newline="\n") as out:
        print(json.dumps({"inputManifestSha256": pin, "visits": result}, indent=2, sort_keys=True), file=out)


if __name__ == "__main__":
    main()
