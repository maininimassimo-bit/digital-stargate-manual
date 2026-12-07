"""Recompute the spatial-block statistics from the archived held residual rows."""

import json
from pathlib import Path
import runpy
import sys


def main(root, folder):
    sys.path.insert(0,str(root/"BKL046-ACS-WFC-runtime-7.2.0"))
    import numpy as np
    tools=runpy.run_path(str(folder/"valuta.py"))
    original=json.loads((folder/"riscontro.json").read_bytes())
    rows=original["result"]["heldResiduals"]
    seen={}
    tools["verify_blocks"](np,
        np.array([r["residuals"] for r in rows]),
        np.array([r["pixel"] for r in rows]),
        np.array([r["quadrant"] for r in rows]),seen)
    if json.loads(json.dumps(seen,allow_nan=False))!=original["result"]:
        raise ValueError("Block statistics differ from the FITS replay report")
    return dict(blockStatisticsReproduced=True,heldResidualSha256=seen["heldResidualSha256"],
                skyPixelAndQuadrantSha256=seen["skyPixelAndQuadrantSha256"])


if __name__=="__main__":
    print(json.dumps(main(*(Path(arg) for arg in sys.argv[1:])),indent=2,sort_keys=True))