"""Reproduce the v471/v472 measurements on the two intermediate exposures."""

from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


ROOT = Path(__file__).resolve().parent
PLAN = "5267cd578baa4182a339e4aa000a25eb90417905505ba1a60f3072e3ccf40fbd"
ASTRO = "763d3f0ed03332598d864f63ad3caf28a154f77652a0c16ce39b995368d516ad"
PHOTO = "82004e0f8427cda9fdf2a7f0a348981424ffe62f3b2acedc5b4b910396c673f9"
A8_REPORT = "d968a1118948cf8e0f28965f0c579ed6ccecd3c687a81cf05616887f39e2e375"
PINS = "7739adb52b50e127a05b040dd2caa40b2cf784a00ae664e9e0b5d2bb19690b02"
EXPOSURES = ("j8c002o6q","j8c012pnq")


def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Bad pin for {path.name}")
    return raw


def verify_headers(fits, path, seconds, gain, programme):
    h = fits.getheader(path)
    if (h["EXPTIME"],h["CCDGAIN"],h["PROPOSID"]) != (seconds,gain,programme):
        raise ValueError("Unexpected calibration family")
    return {key: h.get(key) for key in ("EXPTIME","CCDGAIN","CCDAMP","DATE-OBS","PHOTFLAM","PHOTPLAM",
                                        "PFLTFILE","BPIXTAB","CCDTAB","ATODCORR","CAL_VER","CTECORR")}


def compare(first, reference, duration_ratio, np):
    ratios = {}
    for r, observed in first.get("apertures",{}).items():
        baseline = reference.get("apertures",{}).get(r,{})
        if observed["status"] == baseline.get("status") == "measured":
            f, b = observed["electrons"],baseline["electrons"]
            val = f/(duration_ratio*b)
            rel = np.hypot(observed["conditionalSigmaElectrons"]/f,baseline["conditionalSigmaElectrons"]/b)
            ratios[r] = {"ratio":val,"conditionalSigma":float(val*rel)}
    return ratios


if __name__ == "__main__":
    archive, raw_dir, a8_path, runtime, output = map(Path,sys.argv[1:])
    checked(ROOT / "PROTOCOLLO.md",PLAN)
    astrometry = ROOT.parent / "BKL046-GO9433-A8-Registrazione-20261210/registra.py"
    previous = ROOT.parent / "BKL046-GO9433-A8-Fotometria-20261210"
    checked(astrometry,ASTRO)
    checked(previous / "misura.py",PHOTO)
    astro, photo = runpy.run_path(str(astrometry)),runpy.run_path(str(previous / "misura.py"))
    coords = ROOT.parent / "BKL046-GO9433-Scie-MAST-20261210/coordinate-0.json"
    regions = json.loads(checked(coords,astro["POSITIONS"]))
    pins = json.loads(checked(ROOT.parent / "BKL046-GO9433-Pose-Brevi-Indipendenti-20261210/impronte.json",PINS))
    a8_rows = {row["ordinal"]:row for row in json.loads(checked(previous / "riscontro-0.json",A8_REPORT))["rows"]}
    source = archive / "bkl046-ngc104-go9433-aperture-v762/flux-aperture.py"
    code = checked(source,photo["APERTURE"]).decode().split("\none,reg1=visit(",1)[0]
    base = archive / "bkl046-ngc104-go9433-fits-v756"
    sys.argv = [str(source),str(base),str(archive / "bkl046-ngc104-go9433-short-matches-v757/short-matches.json"),
                str(output),str(runtime),str(archive / "bkl046-ngc104-go9433-pam-v759")]
    api = {"__name__":"pinned_aperture","__file__":str(source)}
    exec(compile(code,str(source),"exec"),api)
    np, fits = api["np"],api["fits"]
    astro["image"].__globals__.update({name:api[name] for name in ("fits","WCS","np")})
    photo["measure"].__globals__["np"] = np
    astro["image"](a8_path,astro["A8"],1.0,"j6mfa8v8q")
    a8 = verify_headers(fits,a8_path,1.0,2,9433)
    short = {}
    for visit,(name,field,chip_field) in astro["VISITS"].items():
        info = api["manifest"][name]
        short[visit] = astro["image"](base / info["file"],info["sha256"],10.0,name),field,chip_field
    observations = []
    for name in EXPOSURES:
        leaf = name+"_flt.fits"
        path = raw_dir / leaf
        image = astro["image"](path,pins[leaf],5.0,name)
        metadata = verify_headers(fits,path,5.0,1,9018)
        rows = []
        with fits.open(path,memmap=False) as hdus:
            for region in regions:
                short_image,field,chip_field = short[region["visit"]]
                reg = astro["register"](region,api["pairs"]["sources"],short_image,image,field,chip_field)
                result = {"ordinal":region["ordinal"],"registration":reg}
                if reg["qualified"]:
                    ext, chip = reg["a8Extension"],reg["ccdChip"]
                    if hdus["SCI",ext].header["BUNIT"].strip().upper() != "ELECTRONS":
                        raise ValueError("Unexpected science units")
                    planes = tuple(hdus[key,ext].data for key in ("SCI","DQ","ERR"))
                    measured = photo["measure"](reg,planes,api["pams"][chip],api)
                    result.update(photometry=measured,normalizedToA8=compare(measured,a8_rows[reg["ordinal"]],5,np))
                rows.append(result)
        indexed = {r["ordinal"]:r.get("photometry",{}) for r in rows}
        left, right = indexed[1079],indexed[1152]
        same = ("peakXY" in left and "peakXY" in right and left["ccdChip"]==right["ccdChip"] and
                left["peakXY"]==right["peakXY"])
        observations.append({"exposure":name,"sha256":pins[leaf],"headers":metadata,"rows":rows,
                             "samePeak1079And1152":same})
    repeat = {str(first["ordinal"]):compare(second.get("photometry",{}),first.get("photometry",{}),1,np)
              for first,second in zip(observations[0]["rows"],observations[1]["rows"])}
    report = {"schema":"BKL046_GO9433_FIVE_SECOND_PHOTOMETRY_V1","protocolSha256":PLAN,
              "observations":observations,"a8Headers":a8,"repeatabilitySecondToFirst":repeat,
              "absoluteLinearityValidated":False,"nativeExecutions":0,"scientificClosures":0}
    with output.open("x",encoding="utf-8",newline="\n") as file:
        json.dump(report,file,indent=2,sort_keys=True,allow_nan=False)
        file.write("\n")
    for obs in observations:
        print(obs["exposure"],obs["samePeak1079And1152"])
        for r in obs["rows"]:
            print(r["ordinal"],r["registration"].get("heldOutP90Px"),
                  {key:value["status"] for key,value in r.get("photometry",{}).get("apertures",{}).items()},
                  r.get("normalizedToA8"))
    print("repeat",repeat)
