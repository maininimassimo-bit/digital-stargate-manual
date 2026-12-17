"""Compare native offset, nearest and conservative bilinear DQ support in a common sky grid."""
from contextlib import ExitStack
from hashlib import file_digest
import json
from pathlib import Path
import runpy
import sys

base=Path(__file__).resolve().parent
audit=runpy.run_path(str(base/"verifica-dither.py"))
parent=audit["parent"]
np,fits=parent["np"],parent["fits"]
from astropy.coordinates import SkyCoord
from astropy.wcs import WCS
from astropy.wcs.utils import wcs_to_celestial_frame

radius=audit["local_radius"]
offsets=np.stack(np.meshgrid(np.arange(-radius,radius+1),np.arange(-radius,radius+1)),axis=-1)
visits={
    "2018_2025":(("jdg302ctq",),("jfdp02vwq","jfdp02w3q")),
    "2018_2026":(("jdg302ctq",),("jfln06uxq","jfln06v3q")),
    "2025_2026":(("jfdp02vwq","jfdp02w3q"),("jfln06uxq","jfln06v3q")),
    "2018_2025_2026":(("jdg302ctq",),("jfdp02vwq","jfdp02w3q"),("jfln06uxq","jfln06v3q")),
}


def need(ok,detail):
    if not ok:
        raise ValueError(detail)


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def skies(wcs, xy):
    return SkyCoord.from_pixel(xy[...,0],xy[...,1],wcs,origin=0,mode="all").icrs


def mapping(wcs, center, dx, dy):
    loc=skies(wcs,np.asarray(center))
    projected=loc.spherical_offsets_by(dx,dy)
    original_frame=wcs_to_celestial_frame(wcs)
    directional=projected.transform_to(original_frame).spherical
    x,y=wcs.all_world2pix(directional.lon.deg,directional.lat.deg,0,
                          tolerance=1e-9,maxiter=50,ra_dec_order=True)
    xy=np.stack((x,y),axis=-1)
    round_trip=skies(wcs,xy).separation(projected).degree
    need(np.isfinite(xy).all() and np.max(round_trip)<1e-7,"WCS round-trip")
    rounded=np.rint(xy)
    return np.where(np.abs(xy-rounded)<1e-6,rounded,xy)


def pixel_validity(h, ext, xy):
    floored=np.floor(xy).astype(int)
    nearest=np.rint(xy).astype(int)
    weight=xy-floored
    sci,err,dq=(h[k,ext] for k in ("SCI","ERR","DQ"))
    lo=np.maximum(floored.min(axis=(0,1)),0)
    hi=np.minimum(floored.max(axis=(0,1))+2,[sci.shape[1],sci.shape[0]])
    need(np.all(hi>lo),"No detector overlap")
    sl=np.s_[lo[1]:hi[1],lo[0]:hi[0]]
    data,error,flag=(np.asarray(obj.section[sl]) for obj in (sci,err,dq))
    good=np.isin(flag,[0,64]) & np.isfinite(data) & np.isfinite(error) & (error>0)

    def lookup(which):
        x,y=np.moveaxis(which-lo,-1,0)
        inside=(x>=0)&(x<good.shape[1])&(y>=0)&(y<good.shape[0])
        ans=np.zeros(inside.shape,dtype=bool)
        ans[inside]=good[y[inside],x[inside]]
        return ans

    nn=lookup(nearest)
    acceptable=np.ones(nn.shape,dtype=bool)
    for dx,dy in ((0,0),(1,0),(0,1),(1,1)):
        wx=weight[...,0] if dx else 1-weight[...,0]
        wy=weight[...,1] if dy else 1-weight[...,1]
        acceptable&=(wx*wy<=1e-12)|lookup(floored+[dx,dy])
    return dict(nearest=nn,bilinearAllContributors=acceptable)


def common(mask, groups, method):
    epochs=[np.logical_or.reduce([mask[r][method] for r in group]) for group in groups]
    return np.logical_and.reduce(epochs)


def main():
    roots,paths,points,pins=parent["load_sources"]()
    native_path=base/"riscontro-dither-ngc104.json"
    native=json.loads(native_path.read_bytes())
    need(native["astrometryPins"]==pins,"Input association changed")
    rows=[]
    with ExitStack() as stack:
        hdus={}
        geometry={}
        for root,path in paths.items():
            need(sha(path)==roots[root]["sha256"]==native["inputsSha256"][root],path)
            hdus[root]=stack.enter_context(fits.open(path,memmap=False))
            for ext in (1,2):
                hd=hdus[root]["SCI",ext]
                geometry[root,ext]=WCS(hd.header,fobj=hdus[root])
        for row in native["sources"]:
            sid=row["gaiaDR3"]
            reference=points["jdg302ctq"][sid]
            wcs=geometry["jdg302ctq",reference["extver"]]
            center=np.asarray(reference["xy"])
            sky_center=skies(wcs,center)
            orbit_grid=skies(wcs,np.rint(center)+offsets)
            delta=sky_center.spherical_offsets_to(orbit_grid)
            masks={}
            for root,h in hdus.items():
                point=points[root][sid]
                ext=point["extver"]
                mapped=mapping(geometry[root,ext],point["xy"],*delta)
                if root=="jdg302ctq":
                    need(np.max(np.abs(mapped-np.rint(center)-offsets))<1e-6,sid)
                masks[root]=pixel_validity(h,ext,mapped)
            measures={}
            for case,groups in visits.items():
                measures[case]={"native":row["cases"][case]["union"]}
                for name in ("nearest","bilinearAllContributors"):
                    measures[case][name]=audit["summarize"](common(masks,groups,name))
            rows.append(dict(gaiaDR3=sid,cases=measures))
    summary={}
    for case in visits:
        table=[x["cases"][case] for x in rows]
        summary[case]={name:dict(passCount=sum(x[name]["passes"] for x in table),
                                 maximumSupport=max(x[name]["apertureValid"] for x in table))
                       for name in ("native","nearest","bilinearAllContributors")}
    result=dict(nativeMaskSha256=sha(native_path),evaluated=len(rows),skyGridReference="jdg302ctq",
                referenceGridUses2018NativePixelCenters=True,conservativeAllBilinearContributors=True,
                apertureRadiusPx=12,minimumSupport=.97,summary=summary,sources=rows,
                fluxMeasured=False,scientificClosures=0)
    data=(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    output=base/"riscontro-supporto-subpixel-ngc104.json"
    if sys.argv[1:]==["--verify"]:
        need(output.read_bytes()==data,"Replay differs")
    else:
        need(not sys.argv[1:],"Unknown argument")
        with output.open("xb") as stream:
            stream.write(data)
    print(json.dumps(summary))


if __name__=="__main__":
    main()
