from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile

import numpy as np

PARENT="82c060652d7de7b6af5cac0b9dfc3bac667d429793ad32375fd6e2fc2ce43ae8"
BASELINE="1ba25429bece876dba33b1c1173862e0e93982a6c1dff6fcd85d43e88c8ba39c"
COEFFICIENTS="d00f282bef19183d3ce65d63b64edbf7196509acd96d780a3f7848144a3e87f3"


def main(parent, spectra_path, output):
    original=parent/"measure.py"
    source=original.read_bytes()
    baseline=(parent/"riscontro.json").read_bytes()
    assert sha256(source).hexdigest()==PARENT and sha256(baseline).hexdigest()==BASELINE
    sampled_raw=spectra_path.read_bytes()
    sampled=json.loads(sampled_raw)
    assert sampled["observedDr4"] and sampled["release"]=="dr4" and sampled["inputSha256"]==COEFFICIENTS
    spectra={str(row["source_id"]):row["flux"] for row in sampled["spectra"]}
    rows={}

    def collect(identity, grid, design, names, dr3_flux):
        assert np.array_equal(grid,sampled["sampling_nm"])
        assert names==("f606w","f658n","f660n")
        values=(design@dr3_flux,design@np.asarray(spectra[identity]))
        if any(np.min(v)<=0 or not np.isfinite(v).all() for v in values):
            raise ValueError("Invalid synthesized count rates")
        ratios={}
        for i,j in ((1,2),(1,0),(2,0)):
            first,second=(float(v[i]/v[j]) for v in values)
            ratios[f"{names[i]}/{names[j]}"]=dict(dr3=first,dr4=second,relativeChange=second/first-1)
        rows[identity]=ratios

    needle="        fluxes=design@flux\n"
    text=source.decode().replace("\r\n","\n")
    assert text.count(needle)==1
    text=text.replace(needle,needle+"        collect(identity, grid, design, names, flux)\n")
    globals_out=dict(__file__=str(original),__name__="frozen_gaia_cohort",collect=collect)
    exec(compile(text,str(original),"exec"),globals_out)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        target=Path(temp)
        (target/"protocol.json").write_bytes((parent/"protocol.json").read_bytes())
        globals_out["main"](target)
        replay=(target/"riscontro.json").read_bytes()
    deviations=[]
    def reconcile(actual, reference):
        if type(actual) is not type(reference):
            raise ValueError("Changed baseline value type")
        if isinstance(reference, dict):
            assert actual.keys()==reference.keys()
            for key in reference:
                reconcile(actual[key],reference[key])
        elif isinstance(reference,list):
            for value, expected in zip(actual,reference,strict=True):
                reconcile(value,expected)
        elif isinstance(reference,float):
            np.testing.assert_allclose(actual,reference,rtol=1e-10,atol=1e-14)
            deviations.append(abs(actual-reference))
        else:
            assert actual==reference
    reconcile(json.loads(replay),json.loads(baseline))
    assert rows.keys()==spectra.keys()
    report=dict(schema="BKL046_GAIA_DR4_ACS_HELD_COHORT_V1",cohort=len(rows),sourceBaselineSha256=BASELINE,
                calibratedSpectraSha256=sha256(sampled_raw).hexdigest(),gaiaRelease3ReplayByteExact=replay==baseline,
                gaiaRelease3ReplayNumericallyEquivalent=True,baselineNumericalFields=len(deviations),
                baselineMaxAbsoluteDeviation=max(deviations),
                scientificClosures=0,nativeExecutions=0,comparisons=rows)
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,allow_nan=False,indent=2)
        out.write("\n")

if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))
