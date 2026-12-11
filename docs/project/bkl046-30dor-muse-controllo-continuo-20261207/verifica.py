"""Check continuum model and line-channel sensitivity on paired 30 Dor apertures."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

runtime, scipy, archive, output = map(Path, sys.argv[1:])
root = Path(__file__).parent
bank = root.parent/"BKL046-30Dor-Nuove-Aperture-MUSE-20261207"
driver = bank/"verifica.py"
pins = {
    "protocol": "12613d140a74f3757335e6cf89b2b91edd3f380d2ec4a7718dc20c2ec660f48b",
    "lineProgram": "7b6d48b8618a5fe5ba385b2f384cdf29f9556c48a6962d4fb7e94630791e6e4f",
    "lineResult": "c29472770134767f49049d8c9ea2b8f23a7e906cfb1cbb1149482a64f92445a6",
}


def pinned(path,key):
    raw = path.read_bytes()
    if sha256(raw).hexdigest()!=pins[key]:
        raise ValueError(f"{path.name} digest differs")
    return raw


protocol = json.loads(pinned(root/"protocollo.json","protocol"))
source = pinned(driver,"lineProgram").decode("utf-8-sig")
previous = pinned(bank/"riscontro.json","lineResult")
needle = '        design = np.stack((np.ones(int(used.sum())),wave[used]-6568),axis=1)'
if source.count(needle)!=1:
    raise ValueError("Spectral sampling boundary differs")
hook = ('        capture(item["label"], shape, ids[valid], wave[used], z[:,valid],'
        ' blue[used],red[used],line[used],step)\n')
roster_anchor = '    maps, windows = {}, {}'
if source.count(roster_anchor)!=1:
    raise ValueError("Aperture boundary differs")
source = source.replace(roster_anchor,'    select_radius(radius)\n'+roster_anchor)
captured = {}
current = None


def select_radius(radius):
    global current
    current = radius


def capture(label,shape,places,wave,spectra,blue,red,line,step):
    if label in ("A818","A785"):
        captured[current,label] = (shape,places,wave,spectra,blue,red,line,step)


context = {"__file__":str(driver),"capture":capture,"select_radius":select_radius}
args = sys.argv
with TemporaryDirectory(dir=root,prefix="line-replay-") as work:
    temporary = Path(work)/"sample.json"
    try:
        sys.argv = [str(driver),str(runtime),str(scipy),str(archive),str(temporary)]
        exec(compile(source.replace(needle,hook+needle),str(driver),"exec"),context)
    finally:
        sys.argv = args
    if temporary.read_bytes()!=previous:
        raise ValueError("Entire previous line report differs")
if len(captured)!=4:
    raise ValueError("Paired spectral cohort differs")
np = context["np"]
prior = json.loads(previous)
by_aperture = {}
for (subset,radius), entry in context["scope"]["qualified"].items():
    supports = {}
    derived = {}
    for exposure in ("A818","A785"):
        shape,places,wave,spectra,blue,red,line,step = captured[radius,exposure]
        xy = (wave-6568)/20.
        basis = np.stack((np.ones(len(wave)),xy,xy**2),axis=1)
        side = blue|red
        core = line&(wave>=6565)&(wave<=6570)
        if core.sum()<2:
            raise ValueError("H-alpha core sparse")

        def residual(fit,degree):
            pattern = basis[:,:degree+1]
            return spectra-pattern@np.linalg.lstsq(pattern[fit],spectra[fit],rcond=None)[0]

        support = np.zeros(int(np.prod(shape)),dtype=bool)
        support[places] = True
        supports[exposure] = support.reshape(shape)
        sets = {}
        for name,degree in (("constant",0),("affine",1),("quadratic",2)):
            rem = residual(side,degree)
            measures = {"full":(rem,line),"core":(rem,core)}
            for index in np.flatnonzero(line):
                chosen = line.copy()
                chosen[index] = False
                measures[f"omitted_{wave[index]:.6f}"] = (rem,chosen)
            sets[name] = measures
        halves = np.zeros(len(wave),dtype=bool)
        for mask in (blue,red):
            halves[np.flatnonzero(mask)[::2]] = True
        for name,fit in (("fitEven",side&halves),("fitOdd",side&~halves)):
            test = side&~fit
            if min((fit&blue).sum(),(fit&red).sum(),(test&blue).sum(),(test&red).sum())<2:
                raise ValueError("Cross-fit is too sparse")
            rem = residual(fit,1)
            sets[name] = {"full":(rem,line),"heldOutBlue":(rem,test&blue),"heldOutRed":(rem,test&red)}
        derived[exposure] = (shape,places,step,sets)
    visits = {}
    common = supports["A818"]&supports["A785"]
    for scenario,(base_a,base_b) in entry["sample"].items():
        a,b = base_a&common,base_b&common
        if not (np.array_equal(a,base_a) and np.array_equal(b,base_b)):
            raise ValueError("MUSE common mask no longer covers the selected aperture and annulus")
        checks = {}
        for exposure,(shape,places,step,sets) in derived.items():
            results = {}
            for model,measurements in sets.items():
                results[model] = {}
                for name,(rem,channels) in measurements.items():
                    grid = np.full(int(np.prod(shape)),np.nan)
                    grid[places] = rem[channels].sum(axis=0)*step
                    grid = grid.reshape(shape)
                    mean = float(grid[a].mean())
                    out = [mean-float(np.median(grid[b])),mean-float(grid[b].mean())]
                    if (model,name)==("affine","full"):
                        old = prior["results"][str(radius)]["scenarios"][scenario]["A_pair"]
                        np.testing.assert_allclose(out,[old["contrastMedianRing"][exposure],
                            old["contrastMeanRing"][exposure]],atol=2e-8,rtol=0.)
                    results[model][name] = dict(channels=int(channels.sum()),signedContrast=out,
                                     signedContrastPerChannel=[v/channels.sum() for v in out])
            checks[exposure] = results
        visits[scenario] = checks
    by_aperture[str(radius)] = dict(scenarios=visits,sourceCandidateIndex=entry["candidate"])
report = dict(schema="BKL046_30DOR_MATCHED_MUSE_CONTINUUM_CONTROLS_RESULT_V1",pins=pins,
              entirePreviousLineReportReplayed=True, commonApertureAndAnnulusUnchanged=True,
              endpointOrder=["medianRing","meanRing"], byAperture=by_aperture,
              psfMatchingQualified=False, nativeExecutions=0, scientificClosures=0)
with output.open("x", encoding="utf-8", newline="\n") as out:
    json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
    out.write("\n")