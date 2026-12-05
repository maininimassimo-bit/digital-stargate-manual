"""Compare the pixel arrays of the four historical CALACS BLV intermediates."""
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys

FILES = {
    "j9l9abyoq": ("92c497dbb53beb152fea8e729cd4270cff1e7c56a67baedc2e2dcf0e3338c203",
                 "d852d057308771a249d39ea3e64ea672270f777f48ce14cda1bf1e4d5064ec75"),
    "j9l9ada9q": ("ae3fd5a1228364cabc63d49a7d9faf269d07f1dea1b9a253057e9b6ed6bda5e8",
                 "da54ff8d5c5f0c95b9f0dbaf88db59f5c30598ab2e88e871ddba7151b2ef3161"),
}


def pin(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def codes(header):
    return {key: header.get(key) for key in ("PCTECORR", "DQICORR", "BLEVCORR", "BIASCORR", "DARKCORR",
                                           "FLATCORR", "DRIZCORR", "EXPTIME", "CCDGAIN")}


def compare(first, second, np):
    a, b = first.data, second.data
    if a.shape != b.shape or a.dtype != b.dtype or a.ndim != 2:
        raise ValueError("Unexpected matrix shape")
    width, entry = a.shape[-1], a.dtype.itemsize
    changed = 0
    lhs, rhs = sha256(), sha256()
    for start in range(0, a.shape[0], 128):
        left = np.ascontiguousarray(a[start:start + 128]).view(np.uint8)
        right = np.ascontiguousarray(b[start:start + 128]).view(np.uint8)
        changed += int(np.count_nonzero(np.any((left != right).reshape(-1, width, entry), axis=2)))
        lhs.update(left)
        rhs.update(right)
    return {"extension": first.name, "version": first.ver, "shape": list(a.shape),
            "storedDtype": str(a.dtype), "pixels": a.size, "changedStoredSamples": changed,
            "arraySha256": [lhs.hexdigest(), rhs.hexdigest()]}


def main():
    source, runtime, output = map(Path, sys.argv[1:])
    sys.path.insert(0, str(runtime))
    import numpy as np
    from astropy.io import fits

    observed = json.loads((source / "esito-confronto-v2.json").read_bytes())
    if observed["shortPhotometryQualified"] is not False or len(observed["attempts"]) != 4 or set(observed["attempts"].values()) != {124}:
        raise ValueError("Historical terminal status changed")
    results = []
    for root, pins in FILES.items():
        modes = ("archive-switches", "driz-omit")
        paths = [source / "export-v2" / "result" / root / mode / f"{root}_blv_tmp.fits" for mode in modes]
        if tuple(map(pin, paths)) != pins:
            raise ValueError(f"Original fingerprints differ: {root}")
        with fits.open(paths[0], memmap=True, do_not_scale_image_data=True) as a, fits.open(
                paths[1], memmap=True, do_not_scale_image_data=True) as b:
            arrays = {key: [next(x for x in h if x.name == key[0] and x.ver == key[1]) for h in (a, b)]
                      for key in ((name, ver) for name in ("SCI", "ERR", "DQ") for ver in (1, 2))}
            measured = [compare(x, y, np) for x, y in arrays.values()]
            results.append({"exposure": root, "variants": list(modes), "fitsSha256": pins,
                            "primarySwitches": [codes(x[0].header) for x in (a,b)], "arrays": measured})
        if tuple(map(pin, paths)) != pins:
            raise ValueError("Input changed during comparison")
    with output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump({"schema":"BKL046_CALACS_TIMEOUT_INTERMEDIATE_COMPARISON_V1","exposures":results,
                   "historicalTimeouts":4,"completeCalacsOutputs":0,"scientificClosure":False},
                  out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
