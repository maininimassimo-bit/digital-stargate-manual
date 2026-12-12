from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZipFile


PINS = {
    "UVIS.zip": "573fa11667da5501801d2d4cd92f3a7686e8069b4a37bd8c80acc759dc792e8e",
    "Gaia.zip": "d22a1d765a2e3e6815a9cb7e9bf0cf999c4bd1473148c0b031e57e6aac0e3b8f",
    "response.dat": "8326c41a3b57a7444d075bdb823deec945dbca45e70ad128dc0546513e855410",
    "riscontro.json": "f9d4bfa59979286a7f77423a9a850ec0886d9148ab4acafd3c678b882d8c3023",
}


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Frozen input differs: {path.name}")
    return raw


def signed_grid(np, raw, source):
    rows = []
    for line in raw.decode("utf-8").splitlines():
        bits = line.split()
        if len(bits) == 6 and bits[0] == source:
            rows.append((int(bits[3]), float(bits[4])))
    rows.sort()
    data = np.array(rows)
    if not np.array_equal(data[:, 0], np.arange(336,1021,2)) or not np.isfinite(data).all():
        raise ValueError("Unexpected XP samples")
    return data[:, 1]


def passbands(np, root):
    with ZipFile(BytesIO(pinned(root / "Gaia.zip", PINS["Gaia.zip"]))) as z:
        a = np.loadtxt(BytesIO(z.read("GaiaEDR3_passbands_zeropoints_version2/passband.dat")))
    for name, col in (("Gaia G",1),("Gaia BP",3),("Gaia RP",5)):
        good = a[:,col] != 99.99
        if not np.any(good) or np.any(a[good,col] < 0):
            raise ValueError("Unexpected Gaia passband")
        yield name, a[:,0], np.where(good,a[:,col],0), True

    with ZipFile(BytesIO(pinned(root / "UVIS.zip", PINS["UVIS.zip"]))) as z:
        for name in ("F336W","F390M","F390W","F438W","F606W"):
            curve = np.loadtxt(BytesIO(z.read(f"wfc3_uvis1_{name.lower()}.txt")))
            yield "WFC3 UVIS1 " + name, curve[:,0]/10, curve[:,1], True

    curve = np.loadtxt(BytesIO(pinned(root / "response.dat", PINS["response.dat"])))
    for index,name in enumerate(("R","G","B"),1):
        yield "EOS 6D " + name, curve[:,0], curve[:,index], False


def integrate(np, samples, response, photon):
    x = np.asarray(samples)
    f = response(x)
    f_mid = response((x[:-1]+x[1:])/2)
    if photon:
        f *= x
        f_mid *= (x[:-1]+x[1:])/2
    return np.sum(np.diff(x)*(f[:-1]+4*f_mid+f[1:])/6)


def measure(np, curve_name, wavelengths, transmission, photon, spectra, wave):
    if np.any(np.diff(wavelengths) <= 0) or np.any(transmission < 0):
        raise ValueError(f"Unexpected response curve: {curve_name}")
    knots = np.union1d(wavelengths, wave)
    use = knots[(knots >= max(wave[0],wavelengths[0])) & (knots <= min(wave[-1],wavelengths[-1]))]

    def response(x):
        return np.interp(x,wavelengths,transmission,left=0,right=0)

    domain = integrate(np,use,response,photon) / integrate(np,wavelengths,response,photon)
    rows = []
    for source, spectral_y in spectra:
        def energy(x):
            return response(x)*np.interp(x,wave,spectral_y)
        def delta(x):
            return response(x)*np.interp(x,wave,np.maximum(0,-spectral_y))
        value = integrate(np,use,energy,photon)
        increment = integrate(np,use,delta,photon)
        relative = increment/value if value>0 else None
        magnitude = -2500*np.log10(1+relative) if relative is not None else None
        rows.append(dict(nativeRow=source, signedIntegralPositive=bool(value>0),
                         relativeFluxChange=float(relative) if relative is not None else None,
                         magnitudeChangeMmag=float(magnitude) if magnitude is not None else None))
    magnitudes = [abs(row["magnitudeChangeMmag"]) for row in rows if row["magnitudeChangeMmag"] is not None]
    return dict(passband=curve_name, photonWeight=photon, coveredResponseWeight=float(domain),
                maxAbsMmag=max(magnitudes), medianAbsMmag=float(np.median(magnitudes)),
                nonzeroEffects=sum(m>0 for m in magnitudes), measurements=rows)


def main():
    root, upstream, packages = map(Path, sys.argv[1:])
    sys.path.insert(0,str(packages))
    import numpy as np
    reference = json.loads(pinned(upstream / "riscontro.json",PINS["riscontro.json"]))
    wave = np.arange(336,1021,2)
    spectra = []
    for row in reference["matches"]:
        raw = pinned(upstream/f"xp-{row['nativeRow']:03}.tsv", row["responseSha256"])
        data = signed_grid(np,raw,row["gaiaDr3SourceId"])
        if list(wave[data<0]) != row["catalogueNegative"]:
            raise ValueError("Catalogue sign pattern differs")
        spectra.append((row["nativeRow"], data))
    results = [measure(np,*curve,spectra,wave) for curve in passbands(np,root)]
    print(json.dumps(dict(schema="BKL046_GAIADR3_NEGATIVE_CLIPPING_PASSBAND_V1",
                          inputsSha256=PINS, selectedNegativeSources=len(spectra),
                          magnitudeShiftDefinition="-2500 log10(clipped/signed)",
                          wavelengthCoverageNm=[336,1020],results=results,scientificClosures=0),
                     indent=2,allow_nan=False))


if __name__ == "__main__":
    main()
