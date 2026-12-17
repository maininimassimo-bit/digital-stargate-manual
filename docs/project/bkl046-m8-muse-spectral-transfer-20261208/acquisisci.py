"""Read paired MUSE spectra while exactly reproducing the current residual report."""
from hashlib import sha256
import json
from pathlib import Path
import sys

PIN = "61c5d0dbdf62cfa3c40b64afcba57aac0b5796113d518de35bf03bacf495065a"


def read(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"SOURCE_PIN: {path.name}")
    return raw


def main(runtime,cubes,baseline,previous,output):
    policy = json.loads(read(Path(__file__).with_name("protocollo.json"),PIN))
    pins = policy["inputs"]
    read(previous/"protocollo-spettri.json",pins["spectraPolicy"])
    known = read(previous/"riscontro.json",pins["spectraResult"])
    verified = read(previous/"misura.py",pins["spectraCode"])
    scope = dict(__file__=str(previous/"misura.py"),__name__="m8_pinned_spectra")
    exec(compile(verified,str(previous/"misura.py"),"exec"),scope)
    compare = scope["compare_grid"]
    emitted = []

    def export(np,x,y,a,b,observed,base,original,wave,config,prefix):
        result = compare(np,x,y,a,b,observed,base,original,wave,config,prefix)
        phase = observed["phaseArcsec"]
        width = base["blockWidthArcsec"]
        valid = np.isfinite(a).all(axis=0) & np.isfinite(b).all(axis=0)
        gx,gy = np.floor_divide(x-phase,width),np.floor_divide(y-phase,width)
        rows = []
        for record,residual in zip(observed["rows"],result["rawResiduals"],strict=True):
            i,j = record["cell"]
            sel = valid & (gx==i) & (gy==j)
            assert sel.sum() == record["commonPoints"]
            left,right = [samples[prefix:,sel].mean(axis=1)/config["surfaceBrightnessScale"] for samples in (a,b)]
            assert np.allclose(right-left,residual,rtol=1e-10,atol=1e-10)
            rows.append(dict(cell=record["cell"],commonPoints=record["commonPoints"],
                             left=left.tolist(),right=right.tolist()))
        emitted.append(dict(phaseArcsec=phase,rows=rows))
        return result

    scope["compare_grid"]=export
    diagnostic=output.with_suffix(".diagnostic.json")
    scope["main"](runtime,cubes,baseline,diagnostic)
    assert diagnostic.read_bytes()==known
    original=json.loads(known)
    grids=iter(emitted)
    pairs=[]
    for pair in original["pairs"]:
        records=[next(grids) for _ in pair["grids"]]
        assert [row["phaseArcsec"] for row in records] == [row["phaseArcsec"] for row in pair["grids"]]
        pairs.append(dict(left=pair["left"],right=pair["right"],grids=records))
    assert next(grids,None) is None
    report=dict(schema="BKL046_M8_MUSE_PAIRED_SPECTRA_V1",pairs=pairs,protocolSha256=PIN,
                parentSpectraSha256=pins["spectraResult"],wave=original["commonWavelengthsAirAngstrom"],
                cubes=original["cubes"])
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(report,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))