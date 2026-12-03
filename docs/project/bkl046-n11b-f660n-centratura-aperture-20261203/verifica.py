import json
from hashlib import sha256
from pathlib import Path
import sys


def main(root, runtime, engine, scratch, protocol, destination):
    spec = json.loads(protocol.read_bytes())
    prior = root / "BKL046-N11B-F660N-nucleo-fondo-20261203"

    def read_pinned(path, pin):
        contents = path.read_bytes()
        if sha256(contents).hexdigest() != pin:
            raise ValueError(f"Pin differs: {path.name}")
        return contents

    source = read_pinned(prior / "verifica.py", spec["programSha256"]).decode().replace("\r\n", "\n")
    reference = json.loads(read_pinned(prior / "riscontro.json", spec["reportSha256"]))

    def insert(old, new):
        nonlocal source
        if source.count(old) != 1:
            raise ValueError("Frozen experiment boundary changed")
        source = source.replace(old, new)

    insert("def measure(pair,common,scale,phase,models,np):",
           "def measure(pair,common,scale,phase,models,np,fixed_center=None):")
    insert("    points=np.stack([x.ravel(),y.ravel()],axis=-1)",
           "    if fixed_center is not None:\n        center=np.asarray(fixed_center)\n"
           "    points=np.stack([x.ravel(),y.ravel()],axis=-1)")
    insert("                results.append(dict(parameters=parameters,exposures=values,withinVisit=visits))",
           """                alternatives = []
                for visit, pair in enumerate(products):
                    centers = [np.array(row["centerArcsec"]) for row in values[visit]]
                    origin = np.zeros(2)
                    midpoint = (centers[0]+centers[1])/2
                    comparisons = {}
                    for label, center in (("midpoint", midpoint), ("first", centers[0]),
                                          ("second", centers[1]), ("frameOrigin", origin)):
                        left, right = [measure(item, support, scale, phase, settings["skyModels"],
                                               np, fixed_center=center) for item in pair]
                        comparisons[label] = [compare(a,b,np) for a,b in
                                              zip(left["fits"],right["fits"],strict=True)]
                    alternatives.append(dict(separationArcsec=float(np.linalg.norm(centers[1]-centers[0])),
                                             comparisons=comparisons))
                results.append(dict(parameters=parameters,exposures=values,withinVisit=visits,
                                    alternatives=alternatives))""")
    scope = {"__name__": "pinned_centres", "__file__": str(prior / "verifica.py")}
    exec(compile(source, scope["__file__"], "exec"), scope)
    scope["main"](root, runtime, engine, scratch, protocol, destination)
    new = json.loads(destination.read_bytes())
    for name in reference["fields"]:
        for got, frozen in zip(new["fields"][name], reference["fields"][name], strict=True):
            for key, value in frozen.items():
                if got[key] != value:
                    raise ValueError(f"Independent centres did not replay: {key}")


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
