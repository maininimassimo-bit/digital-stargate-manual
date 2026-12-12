"""Compare four archived OH controls with the local A826 spectral depression."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

root, work, runtime, output = map(Path, sys.argv[1:])
prior = root / "BKL046-30Dor-OH-modelli-cielo-e-controlli-20261204"
source = prior / "verifica.py"
source_bytes = source.read_bytes()
source_pin = "7c1be942c33beac45a28396200b37049827c27f36600fc25019f5ef1477f72c4"
if sha256(source_bytes).hexdigest() != source_pin:
    raise ValueError("Changed source for the fixed H-alpha extraction")
prefix = source_bytes.decode().split("\ndef distribution(", 1)[0].replace(
    "root,work,runtime,output=map(Path,sys.argv[1:])", "root,work,runtime,output=paths")
context = {"paths": (root, prior, runtime, output)}
exec(compile(prefix, str(source), "exec"), context)
np, fits, WCS = (context[key] for key in ("np","fits","WCS"))
verify, sky, target, distance, provenance, reference = (context[key] for key in
    ("verify","sky","target","distance","provenance","reference"))
resample = context["ns"]["resample"]

acq_pin = "68af2f30868a224938a698c5e72262531b9daf7718983a627a898f7e394b1515"
manifest = json.loads(verify(work / "acquisizione.json", acq_pin))
catalog_pin = "dd241dca0e030cde6d05b77091904cfd90cf49a6648a86bf79734597b7dd054b"
catalog = json.loads(verify(root / "BKL046-30Dor-A826-OH-controlli-gruppo3-20261204" /
                            "riscontro-grezzi.json", catalog_pin))
catalog = {item["label"]: item for item in catalog["controls"]}
bands = ("6499", "8345", "8399", "8452")
labels = ("A785", "A818", "A826")
records = {(item["label"],item["band"]): item for item in manifest}
if len(manifest) != 8 or set(records) != {(l,b) for l in labels[:2] for b in bands}:
    raise ValueError("Unexpected acquisition roster")
modes = ("bilinear", "nearest")
maps = {}
centers = {}

def register(file, label, band, expected_id):
    primary, h = file[0].header, file["DATA"].header
    actual = {primary[f"PROV{i}"].removesuffix(".fits") for i in range(1,5)}
    if primary["ARCFILE"] != expected_id + ".fits" or actual != set(provenance[label]["scienceRawIds"]):
        raise ValueError("Unexpected product or parents")
    if (h["CTYPE3"], h["CD3_3"], h["BUNIT"]) != ("AWAV", 1.25, "10**(-20)*erg/s/cm**2/Angstrom"):
        raise ValueError("Unexpected wavelength axis")
    wave = h["CRVAL3"] + (np.arange(h["NAXIS3"]) + 1 - h["CRPIX3"]) * h["CD3_3"]
    beta = -.74 / 299792.458
    desired = catalog[band]["catalogWeightedCentroidAngstrom"] * np.sqrt((1+beta)/(1-beta))
    k = int(np.argmin(abs(wave-desired)))
    if k < 2 or k+2 >= len(wave) or abs(wave[k]-desired) > .626:
        raise ValueError("Control cutout lacks the frozen interval")
    centers[f"{label}-{band}"] = float(wave[k])
    xx, yy = WCS(h).celestial.world_to_pixel(sky)
    for mode in modes:
        maps[label,band,mode] = resample(xx,yy,file["DATA"].data[k-2:k+3],
                                         file["STAT"].data[k-2:k+3],mode)

for (label, band), record in records.items():
    data = verify(work / record["file"],record["sha256"])
    with fits.open(BytesIO(data),memmap=False) as file:
        register(file,label,band,record["archiveId"])
reference_pin = "c8c26b9698ad05b9aa9cf030da85e43c91c877dea4d75bf692b071263d3686a1"
with reference.open("rb") as stream:
    digest = sha256()
    for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
        digest.update(chunk)
if digest.hexdigest() != reference_pin:
    raise ValueError("Changed reference cube")
with fits.open(reference,memmap=True) as file:
    for band in bands:
        register(file,"A826",band,"ADP.2016-07-14T14:17:17.826")

def contrast(values, half):
    k = len(values)//2
    return values[k] - .5*(values[k-half] + values[k+half])

def metric(values, local, field):
    return float(np.median(values[local]) - np.median(values[field]))

rows = []
for lhs,rhs in (("A826","A785"),("A826","A818"),("A785","A818")):
    for mode in modes:
        left,lv = context["M"][lhs][mode]
        right,rv = context["M"][rhs][mode]
        support = lv & rv
        for band in bands:
            support &= maps[lhs,band,mode][1] & maps[rhs,band,mode][1]
        local = support & target
        if local.sum() != 25:
            raise ValueError("Common support did not retain the 25 fixed pixels")
        for low,high in ((1.5,6),(6,10),(10,15)):
            field = support & (distance>=low) & (distance<high)
            if field.sum() < 50:
                raise ValueError("Insufficient matched annulus support")
            for half in (1,2):
                ha = contrast(left,half) - contrast(right,half)
                observed = metric(ha,local,field)
                shift = 1_000_000
                flat = metric(ha+shift,local,field)
                localized = metric(ha+np.where(target,shift,0),local,field)
                if abs(flat-observed)>1e-8 or abs(localized-observed-shift)>1e-8:
                    raise ValueError("Additive control failed")
                measured = {}
                transferred = {}
                for band in bands:
                    diff = contrast(maps[lhs,band,mode][0],half) - contrast(maps[rhs,band,mode][0],half)
                    measured[band] = metric(diff,local,field)
                    transferred[band] = measured[band] * catalog["ha-adjacent"]["catalogGroup3FluxWithinWindow"] / catalog[band]["catalogGroup3FluxWithinWindow"]
                rows.append(dict(pair=[lhs,rhs],resampling=mode,annulusArcsec=[low,high],
                                 halfWidthAngstrom=1.25*half,targetPixels=int(local.sum()),
                                 annulusPixels=int(field.sum()),observed=observed,measured=measured,
                                 fluxRatioTransferred=transferred,largestAbsoluteTransferred=max(map(abs,transferred.values())),
                                 uniformInjectionError=flat-observed,localInjectionError=localized-observed-shift))
report = dict(scope="Diagnostic matched support. Catalog ratios do not calibrate transfer to H-alpha.",
              unit="1e-20 erg/s/cm2/Angstrom per spatial pixel",acquisitionSha256=acq_pin,
              referenceSha256=reference_pin,referenceExtractorSha256=source_pin,catalogSha256=catalog_pin,
              centersAngstrom=centers,rows=rows,nativeAdmission=False,scientificClosure=False)
with output.open("x", encoding="utf-8", newline="\n") as file:
    file.write(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n")
