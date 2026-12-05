"""Verify the official superbias ancestry and compare its aligned detector crop."""
from hashlib import file_digest
import json
from pathlib import Path
import re
import sys
import tempfile

HERE=Path(__file__).parent
ROOT=HERE.parent
SAME=ROOT/"BKL046-F656N-NGC1850-bias-stesso-readout-20261205"
NEAR=ROOT/"BKL046-F656N-NGC1850-bias-temporale-20261205"
PINS={
    "superbias":"823419c6779e9b7610924e4e5ae13f7a17e22cf15bdfbe07d09e23366d301380",
    "sameInputs":"d10ae9bf10f9ff992d0b1f93c0a5af4d3705e15f5fdf523bd987bcbc8a8c2ca8",
    "nearInputs":"0cb1750bbfa6b68f76a8f37b4a63c925de31b77d1084713c48c13bfc9d7b4a74",
    "method":"a1dff82ae2db399ee7b835fe7474bc67e7894c5042020bda953832748db2552f",
    "baseline":"25f407b73b2e7be01a423d1f11af1721df0bf22148654bb0de15a52a553ce777",
}


def pinned(path,name):
    with path.open("rb") as stream:
        if file_digest(stream,"sha256").hexdigest()!=PINS[name]:
            raise ValueError(f"Pin differs: {path.name}")
    return path


def main():
    runtime,out=sys.argv[1:]
    sys.path.insert(0,runtime)
    import numpy as np
    from astropy.io import fits

    superbias=pinned(HERE/"1681903ii_bia.fits","superbias")
    with fits.open(superbias,memmap=True) as a:
        h=a[0].header
        if h["FILETYPE"]!="BIAS" or h["CCDAMP"]!="SINGLE_AMP":
            raise ValueError("Reference readout differs")
        ancestry=set(re.findall(r"\bib[a-z0-9]{7}_raw\.fits\b","\n".join(h["HISTORY"]),re.I))
        s,=(x for x in a if x.name=="SCI" and x.header["CCDCHIP"]==2)
        q=a["DQ",s.ver].data
        if s.header["BUNIT"]!="COUNTS" or s.header["LTV1"]!=25 or s.header["LTV2"]!=0:
            raise ValueError("Superbias geometry differs")
        image=np.array(s.data)
        quality=np.array(q)
        pedigree=h["PEDIGREE"]

    same={row["filename"] for row in json.loads(pinned(SAME/"ingressi.json","sameInputs").read_bytes())}
    near={row["root"]+"_raw.fits" for row in json.loads(pinned(NEAR/"ingressi.json","nearInputs").read_bytes())}
    a=sorted(ancestry & same)
    b=sorted(ancestry & near)
    if not ancestry or len(same)!=34 or len(near)!=6:
        raise ValueError("Ancestry scope differs")

    observed=[]
    def capture(loc):
        x0,y0=loc["origin"]
        h,w=loc["common_dy"],loc["common_dx"]
        start_x=x0+25
        reference=image[y0:y0+h,start_x:start_x+w]
        reference_q=quality[y0:y0+h,start_x:start_x+w]
        y,x=loc["a"],loc["b"]
        good=(reference_q[y,x]==0)&np.isfinite(reference[y,x])
        if good.sum()<.8*len(good):
            return
        y,x=y[good],x[good]
        native=(loc["image"][y,x]-2503.3-reference[y,x])*loc["gain"]
        first=(loc["image"][y,x]-loc["first"][y,x])*loc["gain"]
        second=(loc["image"][y,x]-loc["second"][y,x])*loc["gain"]
        observed.append(dict(superbiasPlusDefaultElectrons=float(np.median(native)),
                             firstStackMinusOfficialElectrons=float(np.median(first-native)),
                             secondStackMinusOfficialElectrons=float(np.median(second-native))))

    source=pinned(SAME/"verifica-readout.py","method")
    expected=pinned(SAME/"riscontro.json","baseline").read_bytes()
    code=source.read_text(encoding="utf-8")
    anchor="        rows.append(dict(firstFoldElectronsPerPixel="
    if code.count(anchor)!=1:
        raise ValueError("Annulus reference anchor differs")
    changed=code.replace(anchor,"        capture(locals())\n"+anchor,1)
    with tempfile.TemporaryDirectory(prefix="DSG-superbias-") as work:
        result=Path(work)/"reference.json"
        sys.argv=[str(source),runtime,str(result)]
        exec(compile(changed,str(source),"exec"),dict(__name__="__main__",__file__=str(source),capture=capture))
        if result.read_bytes()!=expected:
            raise ValueError("Recomputed RAW bias result differs")
    if len(observed)!=23:
        raise ValueError("Official reference DQ reduces the paired sample")

    def distribution(key):
        row=[r[key] for r in observed]
        return dict(minimum=min(row),median=float(np.median(row)),maximum=max(row))
    report=dict(schema="BKL046_NGC1850_OFFICIAL_SUPERBIAS_PROVENANCE_V1",pins=PINS,pedigree=pedigree,
                knownAncestryCount=len(ancestry),sameProgramSubarrayBiasOverlap=a,nearFullFrameBiasOverlap=b,
                sameProgramSubarrayBiasCount=len(same),nearFullFrameBiasCount=len(near),
                annuli=len(observed),rawMinusOfficialBiasModel=distribution("superbiasPlusDefaultElectrons"),
                stack1MinusOfficial=distribution("firstStackMinusOfficialElectrons"),
                stack2MinusOfficial=distribution("secondStackMinusOfficialElectrons"),
                comparisonUnits="electrons per pixel pre-flat",rows=observed,calibrationAdopted=False,
                scientificClosures=0)
    with Path(out).open("x",encoding="utf-8",newline="\n") as result:
        json.dump(report,result,sort_keys=True,indent=2,allow_nan=False)
        result.write("\n")
    print(json.dumps({key:v for key,v in report.items() if key!="rows"}),flush=True)


if __name__=="__main__":
    main()