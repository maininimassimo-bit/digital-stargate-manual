"""Replay the same stellar fit on expanded cutouts and verify the shared pixels."""
from hashlib import sha256
import json
from pathlib import Path
import sys

home=Path(__file__).parent
runner=home/"verifica.py"
raw=runner.read_bytes()
pin="6812fafd36405db3a961a1e6f5a6bc441a6bccf24e7aeca66e8a0091effaa18f"
manifest_pin="a0ab1c2474105059e1b89c01e6c5ab68365bfa0c2ebcf71a52494a280cc958ec"
if sha256(raw).hexdigest()!=pin:
    raise ValueError("Pinned stellar fit differs")
manifest=(home/"campo-esteso"/"acquisizione.json").read_bytes()
if sha256(manifest).hexdigest()!=manifest_pin:
    raise ValueError("Pinned expanded acquisition differs")
prefix,point,post=raw.decode("utf-8-sig").partition("\nfor label in (key for pair in pairs for key in pair):")
if not point:
    raise ValueError("Stellar fit entrance differs")
scope={"__file__":str(runner),"__name__":"muse_expanded"}
exec(compile(prefix,str(runner),"exec"),scope)
np=scope["np"]
continuum=scope["continuum"]
old={row["label"]:continuum(row["label"]) for row in json.loads(manifest)}
new={row["label"]:row for row in json.loads(manifest)}
if any(row["archiveId"]!=scope["muse_rows"][label]["archiveId"] for label,row in new.items()):
    raise ValueError("Cube identity differs")
scope.update(series=home/"campo-esteso",muse_rows=new)
overlap={}
for label in new:
    previous=old[label]
    expanded=continuum(label)
    details={}
    for band in ("blue","red"):
        _,w1,a,_=previous[band]
        _,w2,b,_=expanded[band]
        h,w=a.shape
        xy=np.array([(0,0),(w-1,0),(0,h-1),(w-1,h-1),(w/2,h/2)])
        displacement=w2.all_world2pix(w1.all_pix2world(xy,0),0)-xy
        dx,dy=np.rint(displacement[0]).astype(int)
        resid=float(np.max(np.abs(displacement-[dx,dy])))
        if resid>1e-5 or min(dx,dy)<0 or w+dx>b.shape[1] or h+dy>b.shape[0]:
            raise ValueError("Expanded spatial grid does not embed old image")
        cropped=b[dy:dy+h,dx:dx+w]
        finite=np.isfinite(a)&np.isfinite(cropped)
        if int(finite.sum())<100 or not np.array_equal(a[finite],cropped[finite]):
            raise ValueError("Shared finite continuum pixels differ")
        details[band]=dict(commonFinite=int(finite.sum()),maxWcsResidualPixels=resid,
                           spatialShiftPixels=[int(dx),int(dy)],oldShape=[h,w],newShape=list(b.shape))
    overlap[label]=details
tail,point,write=post.partition('\nwith out.open("x"')
if not point:
    raise ValueError("Stellar fit output boundary differs")
exec(compile("\nfor label in (key for pair in pairs for key in pair):"+tail,str(runner),"exec"),scope)
scope["result"].update(schema="BKL046_30DOR_MUSE_PAIRED_CONTINUUM_CORE_EXPANDED_V1",
                       expandedManifestSha256=manifest_pin,overlap=overlap)
exec(compile(point+write,str(runner),"exec"),scope)
