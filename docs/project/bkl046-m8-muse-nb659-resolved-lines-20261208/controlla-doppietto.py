"""Check whether the resolved M8 result depends on poorly constrained line ratios."""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE=Path(__file__).parent
PIN="33ddfe64d1019af1d83ae5ec7ee108e45b86fb0a2d2e11a670e041dd8e7d8ee4"
sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
import numpy as np


def main(output):
    raw=(HERE/"riscontro.json").read_bytes()
    if sha256(raw).hexdigest()!=PIN:
        raise ValueError("Spectral result hash mismatch")
    report=json.loads(raw)
    output_cubes={}
    for cube in report["cubes"]:
        base=cube["bins"]
        rows={}
        for label,sample in (
            ("nativeSelection",base),
            ("doublet2_7To3_4",[b for b in base if 2.7<=b["niiDoubletRatio"]<=3.4]),
            ("doublet2_7To3_4HighHa",[b for b in base if 2.7<=b["niiDoubletRatio"]<=3.4 and b["diagonalSnr"][1]>=40]),
        ):
            if not sample:
                rows[label]=dict(bins=0)
                continue
            values=np.array([[b["nii6583PerHalpha"],b["nominal"][2],b["nominal"][0],b["nominal"][0]/b["nominal"][1]-1]
                             for b in sample])
            rows[label]=dict(bins=len(sample),q05Q50Q95=np.percentile(values,[5,50,95],axis=0).tolist())
        output_cubes[cube["cube"]]=rows
    value=dict(schema="BKL046_M8_MUSE_DOUBLET_SENSITIVITY_V1",sourceSha256=PIN,byCube=output_cubes,
               columns=["Nii6583PerHalpha","NiiShareNb659","RemovedLineFraction","RemovedRelativeChangeVsHalphaOnly"],
               selectionIsSensitivityOnly=True,scientificClosures=0,nativeExecutions=0)
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(value,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main(Path(sys.argv[1]))
