import csv,json,runpy,sys
from pathlib import Path

base=Path(sys.argv[1])
prior=Path(r"O:\BKL046-NGC104-controlli-positivi-v1")
astro=runpy.run_path(str(prior/"verifica-astrometria.py"))
np,fits,WCS,Time=(astro[k] for k in ("np","fits","WCS","Time"))
parent=runpy.run_path(str(base/"verifica-flusso-tre-epoche.py"))
roots,paths,points,pins=parent["load_sources"]()
protocol=json.loads((prior/"protocollo-astrometria-ngc104.json").read_bytes())
catalogue=astro["prior"]/"gaia-dr3.csv"
ids,values=astro["catalogue"](catalogue,protocol)
sat="4689641809458000768"
i,=np.flatnonzero(ids==int(sat))
ra,dec=values[i,:2]
arcsec=3600*np.hypot((values[:,0]-ra)*np.cos(np.deg2rad(dec)),values[:,1]-dec)
available=np.flatnonzero((arcsec>0)&(arcsec<=2.5))
other=int(available[np.argmin(arcsec[available])])
if int(ids[other])!=4689641809465475072:raise ValueError("Companion changed")
out={}
for key in ("jfdp02vwq","jfdp02w3q","jfln06uxq","jfln06v3q"):
    path=paths[key]
    if astro["sha"](path)!=roots[key]["sha256"]:raise ValueError(key)
    point=points[key][sat]
    with fits.open(path,memmap=False) as h:
        ext=point["extver"]
        sci,err,dq=(h[k,ext] for k in ("SCI","ERR","DQ"))
        year=float(Time(h[0].header["EXPSTART"],format="mjd",scale="utc").tcb.jyear)
        posra,posdec,_,_=astro["sky"](values[[other]],year)
        w=WCS(sci.header,fobj=h)
        xy=np.array(w.all_world2pix(posra,posdec,0,quiet=False)).T[0]
        fit=roots[key]["chips"][str(point["chip"])]
        if fit["status"]!="PASS":raise ValueError(key)
        predict=xy+astro["astro"]["design"](xy.reshape(1,2))[0]@np.asarray(fit["affineDeltaCoefficients"])
        measured=astro["astro"]["centroid"](sci,err,dq,predict,protocol)
        ctr=np.asarray(point["xy"])
        out[key]=dict(predictedOffsetPx=(predict-ctr).tolist(),
            predictedDistancePx=float(np.linalg.norm(predict-ctr)),
            measuredOffsetPx=None if measured is None else (measured-ctr).tolist(),
            measuredDistancePx=None if measured is None else float(np.linalg.norm(measured-ctr)),
            distanceFromRoundedApertureCenterPx=None if measured is None else float(np.linalg.norm(measured-np.rint(ctr))))
result=dict(gaiaDR3Source=sat,gaiaDR3CloseNeighbour=str(ids[other]),
            catalogueSeparationArcsec=float(arcsec[other]),
            sourceG=float(values[i,5]),neighbourG=float(values[other,5]),exposures=out,
            closePairIdentified=True,independentFluxOfNeighbourMeasured=False,scientificClosures=0)
data=(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
report=base/"riscontro-vicino-ngc104.json"
if sys.argv[2:]==["--verify"]:
    if report.read_bytes()!=data:raise ValueError("Replay differs")
else:
    with report.open("xb") as f:f.write(data)
print(json.dumps(result))
