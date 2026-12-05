from hashlib import sha256
import json
from math import fsum, isfinite, sqrt
from pathlib import Path
from statistics import median
import sys
from zipfile import ZipFile


NATIVE_PIN = "49940c393d2c08f39ef8809bc7179b7d5ada2980b233c4791b0e64316784d568"
REFERENCE = (
    ("4020213706885583488", "813f7792ebf39e1ac851159815c8bb5f9e8f506ecb5772a70aae55a3a17307b2"),
    ("4020214256641398016", "a09e02ba6a890b60ebbf08730199884a8ee09653a1d6f27fcc2991efe3333fe6"),
)
HC = 6.62607015e-34 * 299792458


def spectrum(raw, expected):
    grid = {}
    for line in raw.decode("utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        row = line.split()
        if len(row) != 4 or not row[0].isdigit():
            continue
        source, wave, flux, uncertainty = row
        wave, flux, uncertainty = int(wave), float(flux), float(uncertainty)
        if source != expected or wave in grid or not isfinite(flux) or not isfinite(uncertainty) or uncertainty <= 0:
            raise ValueError("Unexpected source, wavelength or uncertainty")
        grid[wave] = (flux, uncertainty)
    if sorted(grid) != list(range(336, 1021, 2)):
        raise ValueError("Unexpected XP sample grid")
    return grid


def diagnostics(native, model, errors, core, wave, fixed_scale=None):
    # Fit just one amplitude on a fixed central interval. Apply it intact to all samples.
    scale = fsum(native[i] * model[i] for i in core) / fsum(model[i]**2 for i in core)
    if fixed_scale is not None:
        scale = fixed_scale
    prediction = [scale * x for x in model]
    residual = [y - x for x, y in zip(prediction, native, strict=True)]

    def band(lo, hi):
        indexes = [i for i, wl in enumerate(wave) if lo <= wl <= hi]
        denom = fsum(prediction[i]**2 for i in indexes)
        return sqrt(fsum(residual[i]**2 for i in indexes) / denom)

    return dict(scale=scale, relativeRmsAll=band(336,1020), relativeRmsCore=band(400,900),
                relativeRmsBlueEdge=band(336,398), relativeRmsRedEdge=band(902,1020),
                medianAbsResidualOverCataloguePointError=median(
                    abs(r) / abs(scale * e) for r, e in zip(residual, errors, strict=True)))


def main():
    archive, inputs = map(Path, sys.argv[1:])
    with ZipFile(archive) as z:
        native_raw = z.read("originali/0460.json")
    if sha256(native_raw).hexdigest() != NATIVE_PIN:
        raise ValueError("Frozen native receipt changed")
    native = json.loads(native_raw)
    if native["query"]["photonFluxUnits"] is not True:
        raise ValueError("Unexpected native query units")
    rows = []
    for row, (source_id, pin) in zip(native["sources"], REFERENCE, strict=True):
        raw = (inputs / f"xp-{source_id}.tsv").read_bytes()
        if sha256(raw).hexdigest() != pin:
            raise ValueError("Frozen catalogue response changed")
        grid = spectrum(raw, source_id)
        wave = sorted(grid)
        values = row["fluxValues"]
        if row["wavelengthStartNm"] != wave[0] or row["wavelengthStepNm"] != 2 or len(values) != len(wave):
            raise ValueError("Native wavelength grid changed")
        if not all(isfinite(x) for x in values):
            raise ValueError("Nonfinite native sample")
        energy = [grid[x][0] for x in wave]
        error = [grid[x][1] for x in wave]
        photon = [f * wl * 1e-9 / HC for f, wl in zip(energy, wave, strict=True)]
        photon_error = [f * wl * 1e-9 / HC for f, wl in zip(error, wave, strict=True)]
        core = [i for i, wl in enumerate(wave) if 400 <= wl <= 900]
        rows.append(dict(nativeRow=row["rowIndex"], gaiaSourceId=source_id, referenceSha256=pin,
                         samples=len(wave), negativeNativeSamples=sum(x < 0 for x in values),
                         negativeReferenceSamples=sum(x < 0 for x in energy),
                         energyShape=diagnostics(values, energy, error, core, wave),
                         photonShape=diagnostics(values, photon, photon_error, core, wave),
                         photonWithFixedMillion=diagnostics(values, photon, photon_error, core, wave, 1_000_000)))
    print(json.dumps(dict(schema="BKL046_GAIADR3_HISTORICAL_NATIVE_SPECTRUM_SHAPE_V1",
                          sourceArchiveMemberSha256=NATIVE_PIN, catalog="VizieR I/355/xpsample, Gaia DR3",
                          scaleFitRangeNm=[400,900], spectraRepublished=False, scientificClosures=0,
                          results=rows), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
