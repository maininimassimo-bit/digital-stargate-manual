from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import zipfile


NAME="Matrici-GaiaXPy-campionamento-reale-v1.npz"
PIN="8c169c67b5220423de33c46475568d6942e3cc2d9a0e56669bf9fd7ecd11637f"
OID="755f9cac253d80024faf145cc1741b0c9fa88277"
FIELDS={"gridNm":(343,), "predictedFlux":(343,), "predictedError":(343,),
        "ESAFlux":(343,), "ESAError":(343,),
        "conditionalCovariance":(343,343), "pinnedSourceCovariance":(343,343)}


def main():
    parser=ArgumentParser()
    parser.add_argument("archive",type=Path)
    parser.add_argument("copy",type=Path)
    parser.add_argument("runtime",type=Path)
    parser.add_argument("report",type=Path)
    parser.add_argument("--capsule",type=Path)
    args=parser.parse_args()
    sys.path.insert(0,str(args.runtime))
    import numpy as np
    raw=args.archive.read_bytes()
    if sha256(raw).hexdigest()!=PIN or len(raw)!=931444:
        raise ValueError("File differs from the v571 inventory")
    if args.capsule:
        with zipfile.ZipFile(args.capsule) as box:
            if box.read("objects/"+NAME)!=raw:
                raise ValueError("v571 capsule bytes differ")
    with zipfile.ZipFile(BytesIO(raw)) as archive:
        members=archive.infolist()
        if len(members)!=7 or {row.filename for row in members}!={key+".npy" for key in FIELDS}:
            raise ValueError("Unexpected archive members")
        for member in members:
            if (member.file_size>1024*1024 or member.is_dir() or member.comment or member.extra):
                raise ValueError("Unreviewed member metadata")
        if archive.comment:
            raise ValueError("Unreviewed archive metadata")
    numeric = {}
    with np.load(BytesIO(raw),allow_pickle=False) as arrays:
        for field,shape in FIELDS.items():
            value=arrays[field]
            if value.shape!=shape or value.dtype!=np.dtype("float64") or not np.isfinite(value).all():
                raise ValueError(f"{field}: unexpected shape, type or nonfinite value")
            numeric[field]={"shape":list(shape),"dtype":str(value.dtype)}
        grid=arrays["gridNm"]
        if not (np.diff(grid)>0).all():
            raise ValueError("Nonmonotonic grid")
        conditional=arrays["conditionalCovariance"]
        magnitude = float(np.max(np.abs(conditional)))
        if not magnitude > 0:
            raise ValueError("Conditional covariance is zero")
        relative_asymmetry = float(np.max(np.abs(conditional-conditional.T)))/magnitude
        if relative_asymmetry > 1e-12:
            raise ValueError("Conditional covariance is asymmetric")
        error=arrays["predictedError"]
        if not np.allclose(np.diag(conditional),error**2,rtol=1e-12,atol=0):
            raise ValueError("Predicted errors and covariance diagonal differ")
        relative_l2=float(np.linalg.norm(arrays["predictedFlux"]-arrays["ESAFlux"])/np.linalg.norm(arrays["ESAFlux"]))
    with args.copy.open("xb") as file:
        file.write(raw)
    if args.copy.read_bytes()!=raw:
        raise ValueError("Copy differs")
    report={"v571Member":NAME,"byteLength":len(raw),"sha256":PIN,"expectedGitBlob":OID,
            "capsuleBytesMatched":bool(args.capsule),"arrayInventory":numeric,
            "dataRelease":"Gaia DR3","publicSourceId":"4458990005388621952",
            "fluxRelativeL2Difference":relative_l2,"covarianceRelativeMaxAsymmetry":relative_asymmetry,"independentPhysicalReference":False,
            "scientificClosure":False}
    with args.report.open("x", encoding="utf-8", newline="\n") as out:
        print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False),file=out)


if __name__=="__main__":
    main()
