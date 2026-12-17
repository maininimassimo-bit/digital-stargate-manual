"""Compare HLA mosaic inputs with the pinned F660N exposure-pair roster."""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

from astropy.io.fits import Header


EXPECTED_ROSTER_HASH = "06acd30bf6c3add43db77f0099a5a98b7a8821a8fd18eb527792cdad06cde5cf"
DATASET = "hst_mos_0037140_acs_wfc_f660n"
URL = f"https://hla.stsci.edu/cgi-bin/getdata.cgi?config=ops&dataset={DATASET}"


def primary_header(path):
    with path.open("rb") as stream:
        blocks = []
        for _ in range(32):
            block = stream.read(2880)
            if len(block) != 2880:
                raise ValueError("Incomplete FITS header block")
            blocks.append(block)
            if any(block[offset:offset + 80] == b"END" + b" " * 77
                   for offset in range(0, 2880, 80)):
                return b"".join(blocks)
    raise ValueError("Missing end marker within 32 FITS header blocks")


def compare(raw_header, raw_roster):
    if sha256(raw_roster).hexdigest() != EXPECTED_ROSTER_HASH:
        raise ValueError("Exposure-pair roster hash differs")
    roster = json.loads(raw_roster)["exposures"]
    expected = {name: {"visit": row["visit"], "seconds": row["exposureSeconds"]}
                for name, row in roster.items() if row["filter"] == "f660n"}
    if {(row["visit"], row["seconds"]) for row in expected.values()} != {
            ("01", 348), ("01", 465), ("02", 348), ("02", 465)} or len(expected) != 4:
        raise ValueError("Invalid F660N exposure-pair roster")
    header = Header.fromstring(raw_header.decode("ascii"))
    if (header["FILENAME"] != f"{DATASET}_drc.fits" or header["PROPOSID"] != 9419
            or header["NDRIZIM"] != 8 or header["NEXTEND"] != 4 or header["NAXIS"] != 0):
        raise ValueError("Unexpected mosaic identity or structure")
    cards = {card.keyword: card.value for card in header.cards
             if re.fullmatch(r"D[0-9]{3}DATA", card.keyword)}
    if len(cards) != 8 or set(cards) != {f"D{index:03d}DATA" for index in range(1, 9)}:
        raise ValueError("Unexpected drizzle input cards")
    chips = defaultdict(list)
    for spec in cards.values():
        match = re.fullmatch(r"([a-z0-9]{9}_flc\.fits)\[sci,([12])\]", spec)
        if match is None:
            raise ValueError(f"Unexpected drizzle input descriptor: {spec}")
        name, chip = match.groups()
        chips[name].append(int(chip))
    if set(chips) != set(expected) or any(sorted(items) != [1, 2] for items in chips.values()):
        raise ValueError("Mosaic and paired exposure rosters differ")
    return {
        "protocol": "BKL046_N11B_HLA_MOSAIC_EXPOSURE_PROVENANCE_V1",
        "sourceUrl": URL,
        "internalFilename": header["FILENAME"],
        "primaryHeaderSha256": sha256(raw_header).hexdigest(),
        "priorExposureRosterSha256": EXPECTED_ROSTER_HASH,
        "proposal": header["PROPOSID"],
        "cards": cards,
        "exposures": expected,
        "identicalUniqueExposureRoster": True,
        "newIndependentExposures": 0,
        "nativeExecutions": 0,
        "scientificClosure": False,
    }


if __name__ == "__main__":
    source, roster, output = map(Path, sys.argv[1:])
    header = primary_header(source)
    result = compare(header, roster.read_bytes())
    with (output / "primary-header.bin").open("xb") as stream:
        stream.write(header)
    with (output / "riscontro.json").open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(result, indent=2, sort_keys=True) + "\n")
