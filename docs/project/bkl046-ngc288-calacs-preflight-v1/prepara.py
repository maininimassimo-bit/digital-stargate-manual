from hashlib import sha256, file_digest
from io import BytesIO
from pathlib import Path
import json
import sys

sys.path.insert(0, r"O:\BKL046-ACS-WFC-runtime-7.2.0")
from astropy.io import fits

source, dest = map(Path, sys.argv[1:])


def digest(data):
    return sha256(data).hexdigest()


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def prepare():
    inputs = json.loads((source / "manifest.json").read_bytes())
    expected = inputs["files"]
    for name, item in expected.items():
        with (source / name).open("rb") as stream:
            actual = file_digest(stream, "sha256").hexdigest()
            require(actual == item["sha256"] and stream.tell() == item["bytes"], name)

    trials = []
    for root, exposure in sorted(inputs["exposures"].items()):
        name = f"{root}_raw.fits"
        data = (source / name).read_bytes()
        require(digest(data) == expected[name]["sha256"], name)
        with fits.open(BytesIO(data)) as fits_raw:
            header = fits_raw[0].header
            boundary = fits_raw[0].fileinfo()["datLoc"]
            require("CHECKSUM" not in header, f"{name} has primary CHECKSUM")
            locations = [i for i in range(0, boundary, 80) if data[i:i+8] == b"DRIZCORR"]
            require(len(locations) == 1, "DRIZCORR must occur once")
            require(header["DRIZCORR"] == "PERFORM", "Unexpected original DRIZCORR")
            require(header["CRCORR"] == header["RPTCORR"] == "OMIT", "Unexpected association switches")
            require(header["PCTECORR"] == "PERFORM" and not header["SUBARRAY"], "Expected full frame CTE")
            for key, ref in exposure["archiveReferences"].items():
                require(header[key] == "jref$" + ref, f"{root} {key}")
            offset = locations[0]
            card = str(fits.Card("DRIZCORR", "OMIT", header.comments["DRIZCORR"])).encode("ascii")
            require(len(card) == 80, "Invalid card length")
            modified = data[:offset] + card + data[offset+80:]
            with fits.open(BytesIO(modified)) as isolated:
                isolated.verify("exception")
                original_header = header.copy()
                original_header["DRIZCORR"] = "OMIT"
                require(original_header == isolated[0].header, "Unexpected header difference")
        payload = digest(data[boundary:])
        require(digest(modified[boundary:]) == payload, "FITS extension data changed")
        for label, blob in (("archive-switches", data), ("driz-omit", modified)):
            path = dest / root / label / name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as stream:
                stream.write(blob)
            require(digest(path.read_bytes()) == digest(blob), str(path))
            trials.append(dict(root=root, variant=label, file=path.relative_to(dest).as_posix(),
                               bytes=len(blob), sha256=digest(blob), originalSha256=digest(data),
                               unchangedFitsTailSha256=payload, drizcorrCardOffset=offset,
                               referencesVerified=len(exposure["archiveReferences"])))
    return dict(calibrationExecuted=False, shortPhotometryQualified=False,
                hstcalCandidate="3.2.0", hstcalCommit="7b0dce9665e2d5aebdb37f7c304a892f79c56179",
                candidateCalVersion="10.4.1 (08-Aug-2025)", historicalBinaryIdentityVerified=False,
                sourceManifestSha256=digest((source/"manifest.json").read_bytes()), inputFitsVerified=len(expected),
                variants=trials)


report = prepare()
with (dest / "preflight.json").open("x", encoding="utf-8", newline="\n") as stream:
    json.dump(report, stream, sort_keys=True, indent=2)
    stream.write("\n")
print(json.dumps({"inputsVerified": report["inputFitsVerified"], "variants": len(report["variants"])}))
