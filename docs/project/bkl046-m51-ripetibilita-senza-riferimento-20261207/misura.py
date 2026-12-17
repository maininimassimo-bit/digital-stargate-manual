"""Measure paired within-series color contrasts independently of Gaia colors."""
from hashlib import sha256
import json
from pathlib import Path
import sys

root = Path(__file__).parent
pins = {
    "protocol": "2359da9c59063de3f815b599079a26bd001512ddea2480c9a0a04ecc9d5dff1f",
    "loader": "6caf071b9b062c41e310c31a9142931548fd05c2aa8b063cf7210d46e772f892",
}
loader = Path("O:/BKL046-M51-Colore-Verifica-Spaziale-20261207/verifica-spaziale.py")


def read_pinned(path, key):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pins[key]:
        raise ValueError(f"{key} digest differs")
    return raw


protocol = json.loads(read_pinned(root / "protocollo.json", "protocol"))
text = read_pinned(loader, "loader").decode("utf-8-sig")
prefix, marker, _ = text.partition("\nreport={}")
if not marker:
    raise ValueError("Loader marker absent")
scope = {"__file__": str(loader)}
exec(compile(prefix, str(loader), "exec"), scope)
np = scope["np"]
routes = ("direct", "bilinear")
data = np.stack([scope["colors"][name] for name in routes])
if data.shape != (2, 3, 58) or not np.isfinite(data).all():
    raise ValueError("Expected 58 valid measurements in every route and exposure")


def endpoints(delta):
    samples = delta.shape[-1]
    others = ~np.eye(samples, dtype=bool)
    center = np.median(delta[:, np.where(others)[1]].reshape(2, samples, samples-1), axis=-1)
    first, second = np.triu_indices(samples, k=1)
    primary = np.quantile(abs(delta-center), .9, axis=-1)
    secondary = np.quantile(abs(delta[:,first]-delta[:,second]), .9, axis=-1)
    return np.stack((primary, secondary), axis=-1)


def paired_gap(scores):
    return scores[1]-scores[0]


def envelope(rows):
    array = np.stack(rows)
    return dict(minimum=array.min(axis=0).tolist(), maximum=array.max(axis=0).tolist(),
                bilinearLowerCounts=(array<0).sum(axis=0).tolist(), cases=len(rows))


quadrants = scope["families"]["quadrants"]
stars = np.arange(data.shape[-1])
if not np.all(np.stack(list(quadrants.values())).sum(axis=0) == 1):
    raise ValueError("Coordinate quadrants do not partition the cohort")
constant_star_color = np.linspace(-2., 2., len(stars))
observation_offset = np.asarray([[.2, -.8, .3], [-.3, .1, -.4]])
results = {}
for earlier, later in protocol["pairs"]:
    a, b = earlier-1, later-1
    delta = data[:,b]-data[:,a]
    scores = endpoints(delta)
    modified = data + constant_star_color[None,None,:] + observation_offset[:,:,None]
    np.testing.assert_allclose(endpoints(modified[:,b]-modified[:,a]), scores, rtol=0, atol=2e-15)
    np.testing.assert_allclose(endpoints(-delta), scores, rtol=0, atol=2e-15)
    individual = [paired_gap(endpoints(delta[:,stars!=j])).tolist() for j in stars]
    by_region = {name: dict(removed=int(mask.sum()), gap=paired_gap(endpoints(delta[:,~mask])).tolist())
                 for name, mask in quadrants.items()}
    results[f"{earlier}-{later}"] = dict(
        commonMedianShiftMag=dict(zip(routes,np.median(delta,axis=-1).tolist(),strict=True)),
        endpointsMag=dict(zip(routes,scores.tolist(),strict=True)),
        bilinearMinusDirectMag=paired_gap(scores).tolist(),
        singleStarDeletion=envelope(individual), singleStarDeletionGaps=individual,
        quadrantDeletion=by_region)
report = dict(schema="BKL046_M51_REFERENCE_FREE_REPEATABILITY_RESULT_V1", pins=pins,
              stars=len(stars), unorderedContrasts=len(stars)*(len(stars)-1)//2, results=results,
              endpointOrder=["leaveOneOutCenteredStarP90", "allPairContrastP90"],
              constantReferenceAndCommonShiftInvarianceVerified=True, signInvarianceVerified=True,
              sharedSeries=True, independentContrastsAssumed=False, nativeExecutions=0, scientificClosures=0)
with Path(sys.argv[1]).open("x", encoding="utf-8", newline="\n") as out:
    json.dump(report, out, sort_keys=True, indent=2, allow_nan=False)
    out.write("\n")