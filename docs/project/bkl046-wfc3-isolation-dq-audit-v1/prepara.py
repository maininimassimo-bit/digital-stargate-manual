from hashlib import sha256
import json
from pathlib import Path
import sys

SPEC = {
    "schema": "BKL046_WFC3_DQ_ISOLATION_DIAGNOSTIC_V1",
    "excludedPeakDqValues": [4096, 8192, 12288],
    "mixedFlagsRemainVeto": True,
    "coreBackgroundAperturesUnchanged": True,
    "allNonzeroDq": "Classification only. Never suppress these neighbors operationally.",
}
BASELINES={
    "stephan":"0cd48a479f89ba8d4cc657fae090972232d76da2488a24b90fc9d4eb59b73dd7",
    "ammassi":"bfcd66295d7798b0aba65a28485bdb40b3ce1e7230dd8e854d1c62301c0aac76",
}
BRIGHT = """    bright = local & ((values - sky) > neighbor)
    if bright.any():
        flags_of_peaks = quality[1:-1,1:-1][bright]
        peak_codes = {int(flag) for flag in flags_of_peaks}
        neighbor_audit["strictVeto"] += 1
        if 0 in peak_codes:
            neighbor_audit["hasUnflaggedPeak"] += 1
        else:
            neighbor_audit["onlyNonzeroDQ"] += 1
        if peak_codes <= {4096, 8192, 12288}:
            neighbor_audit["pureCosmicOnly"] += 1
        for flag in flags_of_peaks:
            neighbor_audit[f"peaksDQ{int(flag)}"] += 1
        if peak_codes - excluded_codes:
            return None,"NEIGHBOR_IN_ISOLATION_RADIUS"
        neighbor_audit["continuedAfterExclusion"] += 1"""
ARGS = """    cli.add_argument("diagnostic",type=Path)
    cli.add_argument("mode",choices=("strict","pure_cosmic"))
    a=cli.parse_args()
    diagnostic=json.loads(pin(a.diagnostic.read_bytes(),"DIAGNOSTIC_PIN"))
    excluded_codes=set(diagnostic["excludedPeakDqValues"]) if a.mode=="pure_cosmic" else set()"""

def digest(raw):
    return sha256(raw).hexdigest()

def write(path,data):
    with path.open("xb") as f:
        f.write(data)

def generate(source, pin):
    changes = (
        ('def measure(np,frame,errs,dq,pam,seed,p):','def measure(np,frame,errs,dq,pam,seed,p,neighbor_audit,excluded_codes):'),
        ('    if (values[local]-sky>neighbor).any():\n        return None,"NEIGHBOR_IN_ISOLATION_RADIUS"',BRIGHT),
        ('    a=cli.parse_args()',ARGS.replace("DIAGNOSTIC_PIN",pin)),
        ('            counters=Counter()','            counters=Counter()\n            neighbor_audit={band:Counter() for band in p["bands"]}'),
        ('value,status=measure(np,*b[:4],seed,p)','value,status=measure(np,*b[:4],seed,p,neighbor_audit[band],excluded_codes)'),
        ('bandVetoCounts=counters,summary=summary','bandVetoCounts=counters,summary=summary,neighborAudit=neighbor_audit'),
        ('    with a.report.open','    report.update(mode=a.mode, diagnosticSha256=sha256(a.diagnostic.read_bytes()).hexdigest())\n    with a.report.open'),
    )
    for old,new in changes:
        if source.count(old)!=1:
            raise ValueError(f"Missing or repeated original expression: {old}")
        source=source.replace(old,new)
    compile(source,"diagnostic","exec")
    return source.encode()

def main():
    root,*sources=map(Path,sys.argv[1:])
    assert len(sources)==len(BASELINES)
    old={}
    pins={}
    for (name,baseline_pin),data in zip(BASELINES.items(),sources,strict=True):
        baseline=(data/"riscontro.json").read_bytes()
        program=(data/"misura.py").read_bytes()
        acq=(data/"acquisizione.json").read_bytes()
        record=json.loads(baseline)
        assert digest(baseline)==baseline_pin
        assert digest(program)==record["programSha256"]
        assert digest(acq)==record["acquisitionSha256"]
        pins[name]=dict(programSha256=digest(program),baselineSha256=baseline_pin,acquisitionSha256=digest(acq))
        write(root/f"{name}-congelato.json",baseline)
        write(root/f"{name}-originale.py",program)
        old[name]=program
    raw=(json.dumps(dict(SPEC,cohorts=pins),indent=2,sort_keys=True)+"\n").encode()
    write(root/"protocollo.json",raw)
    for name,source in old.items():
        write(root/f"{name}-diagnosi.py",generate(source.decode(),digest(raw)))
    print(digest(raw))

if __name__=="__main__":
    main()

