import json
from pathlib import Path
import sys


def main():
    directory,runtime,support=map(Path,sys.argv[1:])
    sys.path.insert(0,str(support))
    sys.path.insert(0,str(runtime))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    data=json.loads((directory/"riscontro.json").read_bytes())
    if data["schema"]!="BKL046_N11B_F660N_FLC_SPATIAL_DIAGNOSTIC_V1":
        raise ValueError("Unexpected spatial report")
    bands=("f658n","f660n")
    grids={band:np.full((13,13),np.nan) for band in bands}
    for row in data["rows"]:
        if row["isMainScienceCenter"] or row["data"] is None:
            continue
        x,y=map(int,row["offsetEastNorthArcsec"])
        for band in bands:
            grids[band][y+6,x+6]=row["data"]["ratio02Over01"][band]
    fig,axes=plt.subplots(1,2,figsize=(8.5,4.8),layout="constrained",sharex=True,sharey=True)
    colors=plt.get_cmap("viridis").copy()
    colors.set_bad("#d9dde1")
    for band,axis in zip(bands,axes,strict=True):
        image=axis.imshow(grids[band],origin="lower",extent=(-6.5,6.5,-6.5,6.5),
                          interpolation="nearest",cmap=colors,vmin=1,vmax=2.4)
        axis.scatter([0],[0],facecolors="none",edgecolors="white",linewidths=1.5,s=70)
        axis.set(title=band.upper(),xlabel="Est rispetto a t30 (″)",xticks=[-6,-3,0,3,6],yticks=[-6,-3,0,3,6])
    axes[0].set_ylabel("Nord rispetto a t30 (″)")
    fig.suptitle("N11B · Rapporto fra le visite ACS nei singoli FLC")
    fig.colorbar(image,ax=axes,shrink=.83,label="Visita 02 / visita 01")
    out=directory/"rapporto-spaziale.png"
    if out.exists():
        raise FileExistsError(out)
    fig.savefig(out,dpi=180,facecolor="white",bbox_inches="tight",pad_inches=.12)


if __name__=="__main__":
    main()