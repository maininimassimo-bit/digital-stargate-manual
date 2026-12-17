"""Compare shared-aperture B-R with pinned Gaia XP predictions on held-out stars."""
from hashlib import sha256
import json
from pathlib import Path
import sys

JOIN = "a7f6cf854bd974f6eda3f37efbb3908897f1fdae394b52cab12273452aaeca08"
PASSBAND = "85cb3da99a2aae435b45615404d50362db21727daf89fb8ed077903a9113ec4b"
M8 = "951a588ea4107e4fab0801c64480b4397869b4e72420a87d87625da99377c321"
IC = "c6d978bb1188c67cab5b251b1282ffd379a07181111e240129b1e8af789e01c9"
RESPONSES = {
    "M8M20": ("pixSonyQE_UVIR_LPro","sirilIMX571_LPro"),
    "IC1805": ("stockCanon400to720","stockCanon410to690"),
}
MODES = ("directCfa","debayerFirst")

def text(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest()!=expected:
        raise ValueError(f"{path.name}: pin differs")
    return raw.decode("utf-8-sig")

source, packages, dll, output = map(Path, sys.argv[1:])
ref = source/"BKL046-CFA-fase-Gaia-XP-v1"
join = json.loads(text(ref/"gaia.json",JOIN))
prediction = json.loads(text(ref/"passband.json",PASSBAND))
if prediction["inputSha256"]["prior"] != JOIN:
    raise ValueError("Spectral predictions and identities differ")

def run(code,path,args,env):
    previous = sys.argv
    try:
        sys.argv = [str(path),*map(str,args)]
        exec(compile(code,str(path),"exec"),env)
    finally:
        sys.argv = previous

m8 = source/"BKL046-CFA-M8-M20-Debayer-Sensibilita-Temporale-20261207"/"sensibilita-temporale.py"
ic = source/"BKL046-CFA-IC1805-Debayer-Ordine-Reale-20261207"/"debayer-ic1805.py"
left,right = {},{}
run(text(m8,M8).split("\narchive = ",1)[0],m8,(source,output),left)
np = left["np"]

def color(data,env):
    rows = {}
    n = env["N"]
    for cal,name in enumerate("AB"):
        layers = data[cal,[2,0]]
        cover = layers[:,:,:,0]>1e-8
        common = cover.all(axis=(0,1,2))
        normalized = np.divide(layers[:,:,:,1],layers[:,:,:,0],out=np.zeros_like(layers[:,:,:,1]),where=cover)
        flux = env["measure"](normalized.reshape(-1,n,n),common)
        if flux is None:
            rows[name] = {"state":"INSUFFICIENT_SHARED_COLOR_APERTURE"}
            continue
        if min(flux) <= 0:
            rows[name] = {"state":"NONPOSITIVE_FLUX"}
            continue
        flux = flux.reshape(2,2,2)
        br = -2.5*np.log10(flux[0]/flux[1])
        rows[name] = {"state":"MEASURED","magnitudesByRouteHalf":br.tolist(),
                      "corePixels":int((common&env["AP"]).sum()),"backgroundPixels":int((common&env["RING"]).sum())}
    return rows

def m8_data(targets):
    archive = source/"BKL046-CFA-M8-M20-input-calibrati-v2"/"BKL046-CFA-M8-M20-mosaici-calibrati-v2.zip"
    with archive.open("rb") as stream:
        if left["file_digest"](stream,"sha256").hexdigest()!=left["ZIP_PIN"]:
            raise ValueError("Changed M8/M20 mosaic archive")
    with left["ZipFile"](archive) as z:
        files,maps = left["load_inputs"](z)
        return {key:color(left["build"](z,[m[key] for m in maps],files).sum(axis=3),left) for key in targets}

def ic_data(targets):
    script = text(ic,IC)
    start = script[:script.index("sums, counts =")]
    run(start,ic,(output,source,packages,dll),right)
    sums, visits = {},{}
    n, size = right["N"],right["SIZE"]
    def consume(state,j,shift,q,half,a,b,valid):
        key = state["ids"][j]
        if key not in targets:
            return
        origin = state["starts"][q]
        if np.any(origin%2) or a.shape!=(size,size):
            raise ValueError("Unexpected crop phase or shape")
        if key not in sums:
            sums[key] = np.zeros((2,3,2,2,2,n,n))
            visits[key] = [0,0]
        visits[key][half] += 1
        x,y = origin-shift-state["ref"][j]
        taps = right["geometry"](right["X"]+x,right["Y"]+y)
        for cal,values in enumerate((a,b)):
            if not np.all(np.isfinite(values)):
                raise ValueError("Nonfinite calibrated data")
            for c,label in ((0,"R"),(2,"B")):
                for mode,name in enumerate(MODES):
                    samples,good = right["sampled_native"](values[None],valid,label,name)
                    sums[key][cal,c,mode,half] += right["deposit"](samples,good,taps)
    right["consume"] = consume
    block = script[script.index("source_text ="):script.index("expected = {")]
    run(block,ic,(output,source,packages,dll),right)
    state = right["state"]
    if visits != {key:state["row_by_id"][key]["matchedPerHalf"] for key in targets}:
        raise ValueError("Changed IC 1805 frame associations")
    return {key:color(value,right) for key,value in sums.items()}

def compare(field, cohort, data):
    predictions = {r["sourceId"]:r for r in prediction["fields"][field]["perStar"]}
    source_ids = {row["sourceId"] for row in cohort}
    if set(predictions)!=source_ids or len(source_ids)!=len(cohort):
        raise ValueError("Cohort identity mismatch")
    if any(row["fit"]!=predictions[row["sourceId"]]["fit"] for row in cohort):
        raise ValueError("Gaia training split mismatch")
    trained = [row for row in cohort if row["fit"] and data[row["rawId"]]["A"]["state"]=="MEASURED"]
    tested = [row for row in cohort if not row["fit"] and all(d["state"]=="MEASURED" for d in data[row["rawId"]].values())]
    if min(len(trained),len(tested))<5:
        raise ValueError("Insufficient independent spectral overlap")
    models = {}
    for model in RESPONSES[field]:
        def predicted(row):
            return predictions[row["sourceId"]]["colors"][model]
        def measured(row,cal):
            return np.asarray(data[row["rawId"]][cal]["magnitudesByRouteHalf"]).mean(axis=1)
        offsets = np.median([measured(row,"A")-predicted(row) for row in trained],axis=0)
        by_cal = {}
        for cal in "AB":
            measured_error = np.asarray([measured(row,cal)-predicted(row) for row in tested])
            results = {}
            for k,offset in (("sharedCfaOffset",offsets[0]),("routeSpecificOffsets",offsets)):
                residuals = measured_error-offset
                results[k] = {"p90AbsoluteResidualMagByRoute":np.quantile(np.abs(residuals),.9,axis=0).tolist(),
                              "medianSignedResidualMagByRoute":np.median(residuals,axis=0).tolist()}
            by_cal[cal] = results
        models[model] = {"offsetsFromFitCalibrationAByRoute":offsets.tolist(),"heldout":by_cal}
    common = {row["rawId"] for row in trained+tested}
    return {"fitExpected":sum(r["fit"] for r in cohort),"heldoutExpected":sum(not r["fit"] for r in cohort),
            "fitUsed":len(trained),"heldoutUsed":len(tested),"models":models,
            "excluded":[{"fit":row["fit"],"statusByCalibration":{k:v["state"] for k,v in data[row["rawId"]].items()}}
                        for row in cohort if row["rawId"] not in common]}

evidence = {}
for field,build in (("M8M20",m8_data),("IC1805",ic_data)):
    cohort = join[field]["rows"]
    targets = {row["rawId"] for row in cohort}
    if len(targets)!=len(cohort):
        raise ValueError("Duplicate raw identity")
    evidence[field] = compare(field,cohort,build(targets))
report = {"schema":"BKL046_RGGB_GAIA_XP_HELDOUT_COLOR_V1",
          "pins":{"gaiaJoin":JOIN,"gaiaPassband":PASSBAND,"m8Driver":M8,"icDriver":IC},
          "methods":MODES,"sameSupportAcrossChannelsRoutesAndHalves":True,
          "offsetEstimatedOnHeldoutStars":False,"colorSlopeFitted":False,
          "absoluteThroughputMeasured":False,"fields":evidence,"nativeExecutions":0,"scientificClosures":0}
with output.open("x", encoding="utf-8",newline="\n") as writer:
    writer.write(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n")
