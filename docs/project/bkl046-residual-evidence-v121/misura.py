"""Replay the exact GD153 fitter with its centroid search expanded."""
from hashlib import sha256
import json
from pathlib import Path
import sys

DESIGN="7971117ce03bec151724b100bd2e61a96854207da9699f4173bf141711f4f760"


def pin(raw):
    return sha256(raw).hexdigest()


def read(path,expected):
    raw=path.read_bytes()
    if pin(raw)!=expected:
        raise ValueError(f"Unexpected SHA256 for {path.name}")
    return raw


def replacement(source,before,after):
    assert source.count(before)==1,before
    return source.replace(before,after)


def main(root,prior,deps,science,phot,spectrum,model):
    design=json.loads(read(root/"disegno.json",DESIGN))
    source=read(prior/"misura.py",design["sourceCodeSha256"]).decode()
    read(model,design["referenceModelPin"])
    earlier=json.loads(read(prior/"protocollo.json",design["sourceProtocolSha256"]))
    for role,offset in design["rangesQuarterPixels"].items():
        target=root/role
        target.mkdir()
        if role=="narrow":
            assert offset==earlier["centroidOffsetQuarterPixels"]
        spec={**earlier,"centroidOffsetQuarterPixels":offset}
        payload=(json.dumps(spec,indent=2,sort_keys=True)+"\n").encode()
        (target/"protocollo.json").write_bytes(payload)
        candidate=replacement(source,f'PLAN="{design["sourceProtocolSha256"]}"',f'PLAN="{pin(payload)}"')
        candidate=replacement(candidate,"            saved[role]=dict(psf=",
            "            result[role]['trainingWeightedResidual']=float("
            "np.sum(weights*(amplitude*design[pick]-observed[fit])**2))\n"
            "            saved[role]=dict(psf=")
        scope={"__name__":"pinned_center_range"}
        exec(compile(candidate,str(prior/"misura.py"),"exec"),scope)
        scope["main"](target,deps,science,phot,spectrum,model)


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
